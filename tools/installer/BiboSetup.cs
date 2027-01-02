// Bibo installer for Windows.
//
// Built with tools/build_installer.py, which replaces @@VERSION@@ with the
// version from bibo/__init__.py and embeds bibo_payload.zip and
// bibo_vscode.vsix as resources.
// Compiled with the C# compiler that comes with .NET Framework 4.x:
//
//   csc /target:winexe /out:BiboSetup.exe /resource:bibo_payload.zip
//       /resource:bibo_vscode.vsix
//       /r:System.Windows.Forms.dll /r:System.Drawing.dll
//       /r:System.IO.Compression.dll BiboSetup.cs
//
// Command line options:
//   /S            silent install (no window)
//   /D=<folder>   install folder (default: %LOCALAPPDATA%\Programs\Bibo)
//   /NOPATH       do not change the user PATH
//   /NOSTARTMENU  do not create a Start Menu shortcut
//   /NOREG        do not write the uninstall entry
//   /NOVSCODE     do not install (or remove) the Bibo extension for VS Code
//   /UNINSTALL    remove Bibo (add /S for a silent uninstall)

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

namespace BiboSetup
{
    internal sealed class Options
    {
        public bool Silent;
        public bool Uninstall;
        public bool NoPath;
        public bool NoStartMenu;
        public bool NoRegistry;
        public bool NoVsCode;
        public string Dir;

        public static Options Parse(string[] args)
        {
            Options options = new Options();
            foreach (string raw in args)
            {
                string arg = raw.Trim();
                if (arg.Equals("/S", StringComparison.OrdinalIgnoreCase) ||
                    arg.Equals("--silent", StringComparison.OrdinalIgnoreCase))
                    options.Silent = true;
                else if (arg.Equals("/UNINSTALL", StringComparison.OrdinalIgnoreCase) ||
                         arg.Equals("--uninstall", StringComparison.OrdinalIgnoreCase))
                    options.Uninstall = true;
                else if (arg.Equals("/NOPATH", StringComparison.OrdinalIgnoreCase))
                    options.NoPath = true;
                else if (arg.Equals("/NOSTARTMENU", StringComparison.OrdinalIgnoreCase))
                    options.NoStartMenu = true;
                else if (arg.Equals("/NOREG", StringComparison.OrdinalIgnoreCase))
                    options.NoRegistry = true;
                else if (arg.Equals("/NOVSCODE", StringComparison.OrdinalIgnoreCase) ||
                         arg.Equals("--no-vscode", StringComparison.OrdinalIgnoreCase))
                    options.NoVsCode = true;
                else if (arg.StartsWith("/D=", StringComparison.OrdinalIgnoreCase))
                    options.Dir = arg.Substring(3);
                else if (arg.StartsWith("--dir=", StringComparison.OrdinalIgnoreCase))
                    options.Dir = arg.Substring(6);
            }
            return options;
        }

        public static string DefaultInstallDir()
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (string.IsNullOrEmpty(local))
                local = Environment.GetEnvironmentVariable("LOCALAPPDATA");
            if (string.IsNullOrEmpty(local))
                local = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),
                                     Path.Combine("AppData", "Local"));
            return Path.Combine(Path.Combine(local, "Programs"), "Bibo");
        }
    }

    internal static class Paths
    {
        public static string NormalizeDir(string dir)
        {
            dir = (dir ?? "").Trim().Trim('"').Trim();
            if (dir.Length == 0)
                throw new ArgumentException("Please choose an install folder.");
            string full = Path.GetFullPath(dir);
            string root = Path.GetPathRoot(full) ?? "";
            if (string.Equals(full.TrimEnd('\\'), root.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Bibo cannot be installed directly in a drive root like C:\\.");
            return full.TrimEnd('\\');
        }

        public static bool Equal(string a, string b)
        {
            string left = (a ?? "").Trim().Trim('"').TrimEnd('\\');
            string right = (b ?? "").Trim().Trim('"').TrimEnd('\\');
            return string.Equals(left, right, StringComparison.OrdinalIgnoreCase);
        }

        public static bool IsInside(string file, string dir)
        {
            string fullFile = Path.GetFullPath(file);
            string fullDir = Path.GetFullPath(dir).TrimEnd('\\') + "\\";
            return fullFile.StartsWith(fullDir, StringComparison.OrdinalIgnoreCase);
        }
    }

    internal static class InstallManifest
    {
        public const string MarkerName = ".bibo-install";
        public const string ManifestName = "bibo-manifest.txt";
        private static readonly Encoding Utf8NoBom = new UTF8Encoding(false);

        public static string MarkerPath(string dir)
        {
            return Path.Combine(dir, MarkerName);
        }

        public static string ManifestPath(string dir)
        {
            return Path.Combine(dir, ManifestName);
        }

        public static bool HasMarker(string dir)
        {
            return File.Exists(MarkerPath(dir));
        }

        public static string[] Read(string dir)
        {
            string[] lines = File.ReadAllLines(ManifestPath(dir), Utf8NoBom);
            List<string> list = new List<string>();
            foreach (string line in lines)
            {
                string trimmed = line.Trim();
                if (trimmed.Length > 0)
                    list.Add(trimmed);
            }
            return list.ToArray();
        }

        public static void Write(string dir, List<string> payloadFiles)
        {
            HashSet<string> entries = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            entries.Add(MarkerName);
            entries.Add(ManifestName);
            entries.Add("uninstall.exe");
            foreach (string file in payloadFiles)
                entries.Add(file.Replace('\\', '/'));
            List<string> sorted = new List<string>(entries);
            sorted.Sort(StringComparer.OrdinalIgnoreCase);
            File.WriteAllLines(ManifestPath(dir), sorted.ToArray(), Utf8NoBom);
            File.WriteAllText(
                MarkerPath(dir),
                "Bibo Language " + Program.Version + "\r\nThis folder was installed by Bibo Setup.\r\n",
                Utf8NoBom);
        }

        private static bool IsGeneratedCache(string relative)
        {
            string normalized = "/" + relative.Replace('\\', '/').Trim('/') + "/";
            if (normalized.IndexOf("/__pycache__/", StringComparison.OrdinalIgnoreCase) >= 0)
                return true;
            string lower = relative.ToLowerInvariant();
            return lower.EndsWith(".pyc") || lower.EndsWith(".pyo");
        }

        private static string SafeCombine(string dir, string relative)
        {
            if (string.IsNullOrEmpty(relative) || relative.IndexOf('\0') >= 0)
                throw new InvalidOperationException("Bad path in the Bibo install manifest: " + relative);
            string normalized = relative.Replace('/', Path.DirectorySeparatorChar);
            if (Path.IsPathRooted(normalized))
                throw new InvalidOperationException("Bad path in the Bibo install manifest: " + relative);
            string full = Path.GetFullPath(Path.Combine(dir, normalized));
            if (!Paths.IsInside(full, dir) && !Paths.Equal(full, dir))
                throw new InvalidOperationException("Bad path in the Bibo install manifest: " + relative);
            return full;
        }

        public static bool IsLegacyInstall(string dir)
        {
            // Installers before 2.0.0 did not write a manifest. Recognise their
            // folder by the three files every old installation had, so the new
            // installer can update it in place without deleting unknown files.
            return File.Exists(Path.Combine(dir, "bibo.cmd")) &&
                   File.Exists(Path.Combine(dir, "bibo", "__init__.py")) &&
                   File.Exists(Path.Combine(dir, "uninstall.exe"));
        }

        public static string ValidateTarget(string dir)
        {
            if (!Directory.Exists(dir))
                return "fresh";
            if (Directory.GetFileSystemEntries(dir).Length == 0)
                return "fresh";
            if (!HasMarker(dir))
            {
                if (IsLegacyInstall(dir))
                    return "legacy";
                throw new InvalidOperationException(
                    "The install folder already contains files and was not created by Bibo:\n" + dir +
                    "\n\nChoose an empty folder or the folder of an existing Bibo installation.");
            }
            if (!File.Exists(ManifestPath(dir)))
                throw new InvalidOperationException(
                    "The existing Bibo installation has no manifest file, so it cannot be upgraded safely:\n" + dir +
                    "\n\nRemove it with its own uninstaller first, then run this installer again.");

            string root = Path.GetFullPath(dir).TrimEnd('\\');
            string prefix = root + "\\";
            HashSet<string> trackedFiles = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            HashSet<string> trackedDirs = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string relative in Read(dir))
            {
                string normalized = relative.Replace('/', '\\').TrimStart('\\');
                trackedFiles.Add(normalized);
                string parent = Path.GetDirectoryName(normalized);
                while (!string.IsNullOrEmpty(parent))
                {
                    trackedDirs.Add(parent);
                    parent = Path.GetDirectoryName(parent);
                }
            }
            foreach (string file in Directory.GetFiles(dir, "*", SearchOption.AllDirectories))
            {
                string relative = file.Substring(prefix.Length);
                if (IsGeneratedCache(relative))
                    continue;
                if (!trackedFiles.Contains(relative))
                    throw new InvalidOperationException(
                        "The existing Bibo folder contains files that Bibo did not install:\n" + relative +
                        "\n\nMove those files out of the folder and try again.");
            }
            foreach (string folder in Directory.GetDirectories(dir, "*", SearchOption.AllDirectories))
            {
                string relative = folder.Substring(prefix.Length);
                if (!trackedDirs.Contains(relative) && !IsGeneratedCache(relative))
                    throw new InvalidOperationException(
                        "The existing Bibo folder contains a folder that Bibo did not install:\n" + relative +
                        "\n\nMove that folder out and try again.");
            }
            return "managed";
        }

        public static bool CanRemoveFiles(string dir)
        {
            if (!Directory.Exists(dir))
                return true;
            return HasMarker(dir) && File.Exists(ManifestPath(dir));
        }

        public static void RemoveTrackedFiles(string dir, string selfPath)
        {
            if (!Directory.Exists(dir))
                return;
            string root = Path.GetFullPath(dir).TrimEnd('\\');
            string self = string.IsNullOrEmpty(selfPath) ? null : Path.GetFullPath(selfPath);
            List<string> entries = new List<string>();
            if (File.Exists(ManifestPath(dir)))
                entries.AddRange(Read(dir));
            entries.Add(MarkerName);
            entries.Add(ManifestName);
            entries.Add("uninstall.exe");
            HashSet<string> seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string relative in entries)
            {
                string normalized = relative.Replace('/', '\\').TrimStart('\\');
                if (!seen.Add(normalized))
                    continue;
                string full;
                try
                {
                    full = SafeCombine(root, normalized);
                }
                catch
                {
                    continue;
                }
                if (self != null && string.Equals(full, self, StringComparison.OrdinalIgnoreCase))
                    continue;
                if (!File.Exists(full))
                    continue;
                try { File.SetAttributes(full, FileAttributes.Normal); }
                catch { }
                try { File.Delete(full); }
                catch { }
            }

            // Remove generated Python caches, then empty folders bottom-up.
            try
            {
                foreach (string folder in Directory.GetDirectories(root, "__pycache__", SearchOption.AllDirectories))
                {
                    try
                    {
                        bool onlyCache = true;
                        foreach (string file in Directory.GetFiles(folder))
                        {
                            string lower = file.ToLowerInvariant();
                            if (!lower.EndsWith(".pyc") && !lower.EndsWith(".pyo"))
                                onlyCache = false;
                        }
                        if (onlyCache)
                            Directory.Delete(folder, true);
                    }
                    catch { }
                }
            }
            catch { }

            string[] folders = Directory.GetDirectories(root, "*", SearchOption.AllDirectories);
            Array.Sort(folders, delegate(string a, string b) { return b.Length.CompareTo(a.Length); });
            foreach (string folder in folders)
            {
                try
                {
                    if (Directory.Exists(folder) && Directory.GetFileSystemEntries(folder).Length == 0)
                        Directory.Delete(folder, false);
                }
                catch { }
            }
            try
            {
                if (Directory.Exists(root) && Directory.GetFileSystemEntries(root).Length == 0)
                    Directory.Delete(root, false);
            }
            catch { }
        }
    }

    internal static class Program
    {
        public const string Version = "@@VERSION@@";
        public const string PayloadResource = "bibo_payload.zip";
        public const string VsCodeResource = "bibo_vscode.vsix";
        public const string UninstallKey = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\Bibo";

        [STAThread]
        private static int Main(string[] args)
        {
            Options options = Options.Parse(args);
            if (options.Uninstall)
                return Uninstaller.Run(options);

            if (options.Silent)
            {
                try
                {
                    Installer.Install(options, null);
                    return 0;
                }
                catch (Exception error)
                {
                    try
                    {
                        File.WriteAllText(Path.Combine(Path.GetTempPath(), "BiboSetup-error.log"), error.ToString());
                    }
                    catch
                    {
                    }
                    return 1;
                }
            }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupForm());
            return 0;
        }
    }

    internal static class Installer
    {
        public static string LastVsCodeResult = "";

        public static string Install(Options options, Action<string> progress)
        {
            LastVsCodeResult = "";
            string dir = Paths.NormalizeDir(
                string.IsNullOrEmpty(options.Dir) ? Options.DefaultInstallDir() : options.Dir);
            string targetMode = InstallManifest.ValidateTarget(dir);
            bool legacyInstall = targetMode == "legacy";
            string self = Path.GetFullPath(Assembly.GetExecutingAssembly().Location);
            string parent = Path.GetDirectoryName(dir);
            if (string.IsNullOrEmpty(parent))
                throw new InvalidOperationException("The install folder has no parent folder: " + dir);
            Directory.CreateDirectory(parent);
            string leaf = Path.GetFileName(dir);
            string staging = Path.Combine(parent, leaf + ".bibo-staging-" + Guid.NewGuid().ToString("N"));
            string backup = Path.Combine(parent, leaf + ".bibo-backup-" + Guid.NewGuid().ToString("N"));
            string oldDir = null;
            if (!options.NoRegistry)
            {
                try { oldDir = RegistryEntries.ReadInstallDir(); }
                catch { }
            }
            bool existed = Directory.Exists(dir);
            bool movedOld = false;
            bool movedNew = false;
            bool pathChanged = false;
            try
            {
                Report(progress, "Preparing Bibo files...");
                Directory.CreateDirectory(staging);
                List<string> payload = ExtractPayload(staging);

                Report(progress, "Adding the uninstaller...");
                string stagedUninstaller = Path.Combine(staging, "uninstall.exe");
                File.Copy(self, stagedUninstaller, true);
                InstallManifest.Write(staging, payload);

                Report(progress, "Installing files...");
                if (legacyInstall)
                {
                    // Keep a full copy of the old folder, then overlay the new
                    // files. Files that Bibo did not install stay where they
                    // are; old Bibo files not in the new payload also remain
                    // but are not tracked by the new manifest.
                    CopyDirectory(dir, backup);
                    movedOld = true;
                    movedNew = true;
                    CopyDirectory(staging, dir);
                    try { Directory.Delete(staging, true); }
                    catch { }
                }
                else
                {
                    if (existed)
                    {
                        Directory.Move(dir, backup);
                        movedOld = true;
                    }
                    Directory.Move(staging, dir);
                    movedNew = true;
                }

                if (!options.NoPath)
                {
                    Report(progress, "Adding Bibo to PATH...");
                    UserEnvironment.AddToPath(dir);
                    pathChanged = true;
                }
                if (!options.NoStartMenu)
                {
                    Report(progress, "Creating the Start Menu shortcut...");
                    Shortcuts.Create(dir);
                }
                if (!options.NoRegistry)
                {
                    Report(progress, "Registering Bibo in Apps and Features...");
                    RegistryEntries.Register(dir);
                }
                if (!options.NoVsCode)
                {
                    try
                    {
                        LastVsCodeResult = VsCodeExtension.Install(progress);
                    }
                    catch (Exception error)
                    {
                        LastVsCodeResult = "The Bibo extension for VS Code could not be installed: " + error.Message;
                    }
                    if (!string.IsNullOrEmpty(LastVsCodeResult))
                        Report(progress, LastVsCodeResult);
                }

                // When upgrading from a different folder, clean up the old
                // Bibo install (only files listed in its manifest) and remove
                // its PATH entry. Files Bibo did not install are left alone.
                if (!string.IsNullOrEmpty(oldDir) && !Paths.Equal(oldDir, dir))
                {
                    try
                    {
                        if (!options.NoPath)
                            UserEnvironment.RemoveFromPath(oldDir);
                        if (InstallManifest.CanRemoveFiles(oldDir))
                            InstallManifest.RemoveTrackedFiles(oldDir, null);
                    }
                    catch
                    {
                    }
                }
                if (movedOld && Directory.Exists(backup))
                {
                    try { Directory.Delete(backup, true); }
                    catch { }
                }
                Report(progress, "Finished.");
                return dir;
            }
            catch
            {
                // Put the previous installation back and remove anything this
                // run created. The backup folder was validated to contain only
                // files from the previous Bibo manifest.
                try
                {
                    if (movedNew && Directory.Exists(dir))
                        Directory.Delete(dir, true);
                }
                catch { }
                if (movedOld && Directory.Exists(backup) && !Directory.Exists(dir))
                {
                    try { Directory.Move(backup, dir); }
                    catch { }
                }
                try
                {
                    if (Directory.Exists(staging))
                        Directory.Delete(staging, true);
                }
                catch { }
                try
                {
                    if (movedOld && Directory.Exists(dir))
                    {
                        if (!options.NoStartMenu) Shortcuts.Create(dir);
                        if (!options.NoRegistry) RegistryEntries.Register(dir);
                    }
                    else if (movedNew)
                    {
                        if (!options.NoPath && pathChanged) UserEnvironment.RemoveFromPath(dir);
                        if (!options.NoStartMenu) Shortcuts.Remove();
                        if (!options.NoRegistry) RegistryEntries.Unregister();
                    }
                }
                catch { }
                throw;
            }
        }

        private static void Report(Action<string> progress, string message)
        {
            if (progress != null)
                progress(message);
        }

        private static void CopyDirectory(string source, string target)
        {
            Directory.CreateDirectory(target);
            foreach (string folder in Directory.GetDirectories(source, "*", SearchOption.AllDirectories))
            {
                string relative = folder.Substring(Path.GetFullPath(source).TrimEnd('\\').Length + 1);
                Directory.CreateDirectory(Path.Combine(target, relative));
            }
            foreach (string file in Directory.GetFiles(source, "*", SearchOption.AllDirectories))
            {
                string relative = file.Substring(Path.GetFullPath(source).TrimEnd('\\').Length + 1);
                string destination = Path.Combine(target, relative);
                string parent = Path.GetDirectoryName(destination);
                if (!string.IsNullOrEmpty(parent))
                    Directory.CreateDirectory(parent);
                File.Copy(file, destination, true);
            }
        }

        private static List<string> ExtractPayload(string dir)
        {
            List<string> entries = new List<string>();
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(Program.PayloadResource))
            {
                if (stream == null)
                    throw new InvalidOperationException("The installer payload is missing.");
                using (ZipArchive archive = new ZipArchive(stream, ZipArchiveMode.Read))
                {
                    string prefix = Path.GetFullPath(dir).TrimEnd('\\') + "\\";
                    foreach (ZipArchiveEntry entry in archive.Entries)
                    {
                        string relative = entry.FullName.Replace('/', Path.DirectorySeparatorChar);
                        if (relative.EndsWith(Path.DirectorySeparatorChar.ToString()))
                            continue; // folder entry
                        string destination = Path.GetFullPath(Path.Combine(dir, relative));
                        if (!destination.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
                            throw new InvalidOperationException("Bad path in installer payload: " + entry.FullName);
                        string parent = Path.GetDirectoryName(destination);
                        if (!string.IsNullOrEmpty(parent))
                            Directory.CreateDirectory(parent);
                        using (Stream source = entry.Open())
                        using (FileStream target = File.Create(destination))
                        {
                            source.CopyTo(target);
                        }
                        entries.Add(entry.FullName.Replace('\\', '/'));
                    }
                }
            }
            return entries;
        }
    }

    internal static class VsCodeExtension
    {
        public const string ExtensionId = "axdeshwid.bibo";

        public static List<string> FindClis()
        {
            List<string> found = new List<string>();
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string programFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            string programFilesX86 = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86);
            AddIfExists(found, Path.Combine(local, @"Programs\Microsoft VS Code\bin\code.cmd"));
            AddIfExists(found, Path.Combine(programFiles, @"Microsoft VS Code\bin\code.cmd"));
            AddIfExists(found, Path.Combine(programFilesX86, @"Microsoft VS Code\bin\code.cmd"));
            AddIfExists(found, Path.Combine(local, @"Programs\Microsoft VS Code Insiders\bin\code-insiders.cmd"));
            AddIfExists(found, Path.Combine(programFiles, @"Microsoft VS Code Insiders\bin\code-insiders.cmd"));
            AddIfExists(found, Path.Combine(programFilesX86, @"Microsoft VS Code Insiders\bin\code-insiders.cmd"));
            return found;
        }

        public static bool IsAvailable()
        {
            return FindClis().Count > 0;
        }

        private static void AddIfExists(List<string> list, string candidate)
        {
            if (string.IsNullOrEmpty(candidate))
                return;
            try
            {
                if (File.Exists(candidate) && !list.Contains(candidate))
                    list.Add(candidate);
            }
            catch
            {
            }
        }

        public static string Install(Action<string> report)
        {
            List<string> clis = FindClis();
            if (clis.Count == 0)
                return "";

            string vsix = ExtractVsix();
            try
            {
                int installed = 0;
                foreach (string cli in clis)
                {
                    if (report != null)
                        report("Installing the Bibo extension for VS Code...");
                    string output;
                    int code = RunCli(cli, "--install-extension \"" + vsix + "\" --force", out output);
                    if (code == 0)
                        installed++;
                }
                if (installed == clis.Count)
                    return "The Bibo extension for VS Code was installed. Open VS Code again or reload its window to use it.";
                if (installed > 0)
                    return "The Bibo extension for VS Code was installed for one copy of VS Code, but not for all of them.";
                return "The Bibo extension for VS Code could not be installed automatically. You can still run bibo from a terminal.";
            }
            finally
            {
                try { File.Delete(vsix); }
                catch { }
            }
        }

        public static void Uninstall()
        {
            foreach (string cli in FindClis())
            {
                string output;
                RunCli(cli, "--uninstall-extension " + ExtensionId, out output);
            }
        }

        private static string ExtractVsix()
        {
            string path = Path.Combine(Path.GetTempPath(),
                "bibo-vscode-" + Guid.NewGuid().ToString("N") + ".vsix");
            using (Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(Program.VsCodeResource))
            {
                if (stream == null)
                    throw new InvalidOperationException("The VS Code extension payload is missing.");
                using (FileStream target = File.Create(path))
                {
                    stream.CopyTo(target);
                }
            }
            return path;
        }

        private static int RunCli(string cli, string arguments, out string output)
        {
            output = "";
            try
            {
                ProcessStartInfo info = new ProcessStartInfo(
                    "cmd.exe", "/s /c \"\"" + cli + "\" " + arguments + "\"");
                info.UseShellExecute = false;
                info.CreateNoWindow = true;
                info.RedirectStandardOutput = true;
                info.RedirectStandardError = true;
                using (Process process = Process.Start(info))
                {
                    if (process == null)
                        return -1;
                    // Read both pipes concurrently so a child that fills one
                    // pipe cannot deadlock the installer.
                    Task<string> stdoutTask = process.StandardOutput.ReadToEndAsync();
                    Task<string> stderrTask = process.StandardError.ReadToEndAsync();
                    if (!process.WaitForExit(60000))
                    {
                        try { process.Kill(); }
                        catch { }
                        try { Task.WaitAll(new Task[] { stdoutTask, stderrTask }, 2000); }
                        catch { }
                        return -1;
                    }
                    try { Task.WaitAll(new Task[] { stdoutTask, stderrTask }, 5000); }
                    catch { }
                    string stdout = stdoutTask.Status == TaskStatus.RanToCompletion ? stdoutTask.Result : "";
                    string stderr = stderrTask.Status == TaskStatus.RanToCompletion ? stderrTask.Result : "";
                    output = stdout + "\n" + stderr;
                    return process.ExitCode;
                }
            }
            catch
            {
                return -1;
            }
        }
    }

    internal static class Uninstaller
    {
        public static int Run(Options options)
        {
            string dir;
            if (!string.IsNullOrEmpty(options.Dir))
                dir = Paths.NormalizeDir(options.Dir);
            else
                dir = RegistryEntries.ReadInstallDir() ?? Paths.NormalizeDir(Options.DefaultInstallDir());

            if (!options.Silent)
            {
                DialogResult answer = MessageBox.Show(
                    "Remove Bibo from this computer?\n\n" + dir,
                    "Remove Bibo",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question);
                if (answer != DialogResult.Yes)
                    return 0;
            }

            try
            {
                bool directoryExists = Directory.Exists(dir);
                bool canRemoveFiles = InstallManifest.CanRemoveFiles(dir);
                if (!options.NoVsCode)
                {
                    try { VsCodeExtension.Uninstall(); }
                    catch { }
                }
                if (!options.NoRegistry)
                {
                    try { RegistryEntries.Unregister(); }
                    catch { }
                }
                if (!options.NoPath)
                {
                    try { UserEnvironment.RemoveFromPath(dir); }
                    catch { }
                }
                if (!options.NoStartMenu)
                {
                    try { Shortcuts.Remove(); }
                    catch { }
                }

                string self = Path.GetFullPath(Assembly.GetExecutingAssembly().Location);
                bool selfInside = Paths.IsInside(self, dir);
                if (directoryExists && canRemoveFiles)
                {
                    InstallManifest.RemoveTrackedFiles(dir, selfInside ? self : null);
                    if (selfInside)
                        ScheduleSelfDelete(self, dir);
                }
                if (directoryExists && !canRemoveFiles)
                {
                    if (!options.Silent)
                        MessageBox.Show(
                            "The registration was removed, but Bibo did not delete files in this folder because " +
                            "it was not created by Bibo Setup:\n\n" + dir +
                            "\n\nNo files were removed from that folder.",
                            "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                    return 1;
                }
                if (!options.Silent)
                    MessageBox.Show("Bibo was removed.", "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Information);
                return 0;
            }
            catch (Exception error)
            {
                if (!options.Silent)
                    MessageBox.Show("Could not remove Bibo completely:\n" + error.Message,
                                    "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return 1;
            }
        }

        private static void ScheduleSelfDelete(string exePath, string dir)
        {
            string arguments = string.Format(
                "/c ping -n 3 127.0.0.1 >nul & del /f /q \"{0}\" & rmdir \"{1}\"", exePath, dir);
            ProcessStartInfo info = new ProcessStartInfo("cmd.exe", arguments);
            info.CreateNoWindow = true;
            info.UseShellExecute = false;
            info.WindowStyle = ProcessWindowStyle.Hidden;
            Process.Start(info);
        }
    }

    internal static class UserEnvironment
    {
        private const int HWND_BROADCAST = 0xffff;
        private const uint WM_SETTINGCHANGE = 0x001A;
        private const uint SMTO_ABORTIFHUNG = 0x0002;

        [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
        private static extern IntPtr SendMessageTimeout(
            IntPtr hWnd, uint msg, UIntPtr wParam, string lParam,
            uint flags, uint timeout, out UIntPtr result);

        private static void Broadcast()
        {
            UIntPtr result;
            SendMessageTimeout(new IntPtr(HWND_BROADCAST), WM_SETTINGCHANGE, UIntPtr.Zero,
                               "Environment", SMTO_ABORTIFHUNG, 5000, out result);
        }

        private static string ReadUserPath()
        {
            using (RegistryKey key = Registry.CurrentUser.OpenSubKey("Environment", false))
            {
                if (key == null)
                    return "";
                object value = key.GetValue("Path", "", RegistryValueOptions.DoNotExpandEnvironmentNames);
                return (value as string) ?? "";
            }
        }

        private static void WriteUserPath(string value)
        {
            using (RegistryKey key = Registry.CurrentUser.CreateSubKey("Environment"))
            {
                if (key == null)
                    throw new InvalidOperationException("Could not open the user Environment registry key.");
                key.SetValue("Path", value, RegistryValueKind.ExpandString);
            }
            Broadcast();
        }

        private static List<string> Split(string value)
        {
            List<string> parts = new List<string>();
            foreach (string part in (value ?? "").Split(new char[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
            {
                string trimmed = part.Trim();
                if (trimmed.Length > 0)
                    parts.Add(trimmed);
            }
            return parts;
        }

        public static void AddToPath(string dir)
        {
            List<string> parts = Split(ReadUserPath());
            foreach (string part in parts)
            {
                if (Paths.Equal(part, dir))
                    return;
            }
            parts.Add(dir);
            WriteUserPath(string.Join(";", parts.ToArray()));
        }

        public static void RemoveFromPath(string dir)
        {
            string current = ReadUserPath();
            if (current.Length == 0)
                return;
            List<string> parts = Split(current);
            int removed = parts.RemoveAll(delegate(string part) { return Paths.Equal(part, dir); });
            if (removed > 0)
                WriteUserPath(string.Join(";", parts.ToArray()));
        }
    }

    internal static class Shortcuts
    {
        public static string ShortcutFolder()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Bibo");
        }

        public static string ShortcutPath()
        {
            return Path.Combine(ShortcutFolder(), "Bibo Console.lnk");
        }

        public static string LegacyShortcutPath()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Bibo.lnk");
        }

        private static string FindPythonWindowless()
        {
            string path = Environment.GetEnvironmentVariable("PATH") ?? "";
            string[] parts = path.Split(';');
            foreach (string raw in parts)
            {
                string part = raw.Trim().Trim('"');
                if (part.Length == 0)
                    continue;
                try
                {
                    string candidate = Path.Combine(part, "pythonw.exe");
                    if (File.Exists(candidate))
                        return candidate;
                }
                catch (ArgumentException)
                {
                }
            }
            return null;
        }

        private static void CreateShortcut(
            string lnk,
            string target,
            string arguments,
            string workingDirectory,
            string description,
            string iconLocation)
        {
            Type shellType = Type.GetTypeFromProgID("WScript.Shell");
            if (shellType == null)
                throw new InvalidOperationException("Windows Script Host is not available.");
            string parent = Path.GetDirectoryName(lnk);
            if (!string.IsNullOrEmpty(parent))
                Directory.CreateDirectory(parent);

            object shell = Activator.CreateInstance(shellType);
            try
            {
                object shortcut = shellType.InvokeMember(
                    "CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnk });
                try
                {
                    Type shortcutType = shortcut.GetType();
                    shortcutType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, shortcut,
                                              new object[] { target });
                    if (!string.IsNullOrEmpty(arguments))
                        shortcutType.InvokeMember("Arguments", BindingFlags.SetProperty, null, shortcut,
                                                  new object[] { arguments });
                    shortcutType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut,
                                              new object[] { workingDirectory });
                    shortcutType.InvokeMember("Description", BindingFlags.SetProperty, null, shortcut,
                                              new object[] { description });
                    if (!string.IsNullOrEmpty(iconLocation))
                        shortcutType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, shortcut,
                                                  new object[] { iconLocation });
                    shortcutType.InvokeMember("Save", BindingFlags.InvokeMethod, null, shortcut, null);
                }
                finally
                {
                    Marshal.FinalReleaseComObject(shortcut);
                }
            }
            finally
            {
                Marshal.FinalReleaseComObject(shell);
            }
        }

        public static void Create(string installDir)
        {
            string folder = ShortcutFolder();
            Directory.CreateDirectory(folder);
            string legacy = LegacyShortcutPath();
            if (File.Exists(legacy))
                File.Delete(legacy);

            string cmd = Path.Combine(installDir, "bibo.cmd");
            string icon = Path.Combine(installDir, "uninstall.exe") + ",0";
            string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            CreateShortcut(Path.Combine(folder, "Bibo Console.lnk"), cmd, "", home,
                           "Bibo interactive shell (REPL)", icon);
            string pythonw = FindPythonWindowless();
            if (pythonw != null)
                CreateShortcut(Path.Combine(folder, "Bibo IDE.lnk"), pythonw, "-m bibo ide", installDir,
                               "Bibo IDE: editor, shell, runner and debugger", icon);
            else
                CreateShortcut(Path.Combine(folder, "Bibo IDE.lnk"), cmd, "ide", home,
                               "Bibo IDE: editor, shell, runner and debugger", icon);
            CreateShortcut(Path.Combine(folder, "Bibo Manuals.lnk"), cmd, "docs", home,
                           "Bibo offline manual with search", icon);
            CreateShortcut(Path.Combine(folder, "Bibo Module Docs.lnk"), cmd, "docs api", home,
                           "Bibo Python API reference", icon);
        }

        public static void Remove()
        {
            string folder = ShortcutFolder();
            try
            {
                if (Directory.Exists(folder))
                    Directory.Delete(folder, true);
            }
            catch (IOException)
            {
            }
            catch (UnauthorizedAccessException)
            {
            }
            string legacy = LegacyShortcutPath();
            if (File.Exists(legacy))
                File.Delete(legacy);
        }
    }

    internal static class RegistryEntries
    {
        public static void Register(string installDir)
        {
            using (RegistryKey key = Registry.CurrentUser.CreateSubKey(Program.UninstallKey))
            {
                if (key == null)
                    return;
                string uninstaller = Path.Combine(installDir, "uninstall.exe");
                int major = 0;
                int minor = 0;
                string[] parts = Program.Version.Split('.');
                if (parts.Length > 0)
                    int.TryParse(parts[0], out major);
                if (parts.Length > 1)
                    int.TryParse(parts[1], out minor);
                key.SetValue("DisplayName", "Bibo Language " + Program.Version);
                key.SetValue("DisplayVersion", Program.Version);
                key.SetValue("Publisher", "Bibo Language");
                key.SetValue("InstallLocation", installDir);
                key.SetValue("DisplayIcon", uninstaller + ",0");
                key.SetValue("UninstallString", "\"" + uninstaller + "\" /UNINSTALL");
                key.SetValue("QuietUninstallString", "\"" + uninstaller + "\" /UNINSTALL /S");
                key.SetValue("InstallDate", DateTime.Now.ToString("yyyyMMdd"));
                key.SetValue("URLInfoAbout", "https://axdeshwid.github.io/bibo/");
                key.SetValue("HelpLink", "https://github.com/axdeshwid/bibo");
                key.SetValue("Comments", "Bibo programming language with its own compiler, virtual machine and standard library.");
                key.SetValue("Contact", "https://github.com/axdeshwid/bibo/issues");
                key.SetValue("AppPublisher", "Bibo Language");
                key.SetValue("VersionMajor", major, RegistryValueKind.DWord);
                key.SetValue("VersionMinor", minor, RegistryValueKind.DWord);
                key.SetValue("NoModify", 1, RegistryValueKind.DWord);
                key.SetValue("NoRepair", 1, RegistryValueKind.DWord);
                long bytes = 0;
                try
                {
                    foreach (string file in Directory.GetFiles(installDir, "*", SearchOption.AllDirectories))
                        bytes += new FileInfo(file).Length;
                }
                catch
                {
                }
                key.SetValue("EstimatedSize", (int)Math.Max(1, bytes / 1024), RegistryValueKind.DWord);
            }
        }

        public static string ReadInstallDir()
        {
            using (RegistryKey key = Registry.CurrentUser.OpenSubKey(Program.UninstallKey, false))
            {
                if (key == null)
                    return null;
                return key.GetValue("InstallLocation") as string;
            }
        }

        public static void Unregister()
        {
            Registry.CurrentUser.DeleteSubKeyTree(Program.UninstallKey, false);
        }
    }

    internal enum SetupPage
    {
        Welcome,
        Optional,
        Advanced,
        Progress,
        Finish
    }

    internal sealed class LogoBox : Control
    {
        public bool Success;

        public LogoBox()
        {
            SetStyle(ControlStyles.UserPaint | ControlStyles.AllPaintingInWmPaint |
                     ControlStyles.OptimizedDoubleBuffer, true);
        }

        private static GraphicsPath RoundedRect(Rectangle bounds, int radius)
        {
            int diameter = radius * 2;
            GraphicsPath path = new GraphicsPath();
            Rectangle arc = new Rectangle(bounds.Location, new Size(diameter, diameter));
            path.AddArc(arc, 180, 90);
            arc.X = bounds.Right - diameter;
            path.AddArc(arc, 270, 90);
            arc.Y = bounds.Bottom - diameter;
            path.AddArc(arc, 0, 90);
            arc.X = bounds.Left;
            path.AddArc(arc, 90, 90);
            path.CloseFigure();
            return path;
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            base.OnPaint(e);
            Graphics g = e.Graphics;
            g.SmoothingMode = SmoothingMode.AntiAlias;
            Rectangle rect = new Rectangle(2, 2, Width - 5, Height - 5);
            using (GraphicsPath shape = RoundedRect(rect, 12))
            using (LinearGradientBrush brush = new LinearGradientBrush(
                rect, Color.FromArgb(15, 118, 110), Color.FromArgb(11, 77, 72), 45F))
            {
                g.FillPath(brush, shape);
            }
            float scaleX = rect.Width / 64F;
            float scaleY = rect.Height / 64F;
            using (Pen bracket = new Pen(Color.FromArgb(217, 242, 238), Math.Max(2.5F, 4F * scaleX)))
            {
                bracket.StartCap = LineCap.Round;
                bracket.EndCap = LineCap.Round;
                bracket.LineJoin = LineJoin.Round;
                PointF[] left =
                {
                    new PointF(rect.X + 22F * scaleX, rect.Y + 17F * scaleY),
                    new PointF(rect.X + 16F * scaleX, rect.Y + 17F * scaleY),
                    new PointF(rect.X + 16F * scaleX, rect.Y + 47F * scaleY),
                    new PointF(rect.X + 22F * scaleX, rect.Y + 47F * scaleY)
                };
                PointF[] right =
                {
                    new PointF(rect.X + 42F * scaleX, rect.Y + 17F * scaleY),
                    new PointF(rect.X + 48F * scaleX, rect.Y + 17F * scaleY),
                    new PointF(rect.X + 48F * scaleX, rect.Y + 47F * scaleY),
                    new PointF(rect.X + 42F * scaleX, rect.Y + 47F * scaleY)
                };
                g.DrawLines(bracket, left);
                g.DrawLines(bracket, right);
            }
            using (Font font = new Font("Segoe UI", Math.Max(8F, 25F * scaleY), FontStyle.Bold, GraphicsUnit.Pixel))
            using (StringFormat format = new StringFormat())
            {
                format.Alignment = StringAlignment.Center;
                format.LineAlignment = StringAlignment.Center;
                g.DrawString("B", font, Brushes.White,
                    new RectangleF(rect.X, rect.Y - rect.Height * 0.05F, rect.Width, rect.Height), format);
            }
            if (Success)
            {
                float radius = rect.Width * 0.22F;
                float cx = rect.Right - radius * 0.95F;
                float cy = rect.Bottom - radius * 0.95F;
                RectangleF badge = new RectangleF(cx - radius, cy - radius, radius * 2F, radius * 2F);
                using (Brush green = new SolidBrush(Color.FromArgb(22, 163, 74)))
                using (Pen outline = new Pen(Color.White, Math.Max(1.5F, radius * 0.18F)))
                {
                    g.FillEllipse(green, badge);
                    g.DrawEllipse(outline, badge);
                }
                using (Pen check = new Pen(Color.White, Math.Max(1.8F, radius * 0.22F)))
                {
                    check.StartCap = LineCap.Round;
                    check.EndCap = LineCap.Round;
                    check.LineJoin = LineJoin.Round;
                    g.DrawLines(check, new PointF[]
                    {
                        new PointF(cx - radius * 0.45F, cy + radius * 0.02F),
                        new PointF(cx - radius * 0.12F, cy + radius * 0.32F),
                        new PointF(cx + radius * 0.5F, cy - radius * 0.34F)
                    });
                }
            }
        }
    }

    internal sealed class SetupForm : Form
    {
        private readonly Label titleLabel;
        private readonly Label subtitleLabel;
        private readonly LogoBox logoBox;
        private readonly Panel headerPanel;
        private readonly Panel bodyPanel;
        private readonly Panel footerPanel;
        private readonly Panel[] pages;
        private readonly Button backButton;
        private readonly Button nextButton;
        private readonly Button cancelButton;

        private readonly CheckBox welcomePathBox;
        private readonly CheckBox welcomeStartBox;
        private readonly CheckBox vscodeBox;
        private readonly CheckBox optionalRegistryBox;
        private readonly CheckBox advancedPathBox;
        private readonly CheckBox advancedStartBox;
        private readonly CheckBox advancedRegistryBox;
        private readonly TextBox dirBox;
        private readonly Button browseButton;
        private readonly Button getPythonButton;
        private readonly Label pythonLabel;
        private readonly Label infoLabel;

        private readonly ProgressBar progressBar;
        private readonly Label progressLabel;
        private readonly TextBox progressLog;
        private readonly Label finishLabel;
        private readonly Label finishDetails;
        private readonly Button openButton;

        private readonly Panel welcomePage;
        private readonly Panel optionalPage;
        private readonly Panel advancedPage;
        private readonly Panel progressPage;
        private readonly Panel finishPage;

        private readonly bool vsCodeFound;
        private bool pythonFound;
        private bool installed;
        private string installedDir;
        private SetupPage page;
        private bool pathChecked = true;
        private bool startChecked = true;
        private bool registryChecked = true;
        private bool vsCodeChecked;
        private string installDir;

        public SetupForm()
        {
            Text = "Bibo " + Program.Version + " Setup";
            try
            {
                Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
            }
            catch
            {
            }
            ClientSize = new Size(640, 480);
            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.White;
            Font = new Font("Segoe UI", 9F);
            AutoScaleMode = AutoScaleMode.Font;
            vsCodeFound = VsCodeExtension.IsAvailable();
            vsCodeChecked = vsCodeFound;
            installDir = Options.DefaultInstallDir();

            headerPanel = new Panel();
            headerPanel.Dock = DockStyle.Top;
            headerPanel.Height = 86;
            headerPanel.BackColor = Color.White;
            Controls.Add(headerPanel);

            logoBox = new LogoBox();
            logoBox.Location = new Point(22, 16);
            logoBox.Size = new Size(54, 54);
            logoBox.BackColor = Color.White;
            headerPanel.Controls.Add(logoBox);

            titleLabel = new Label();
            titleLabel.Location = new Point(92, 14);
            titleLabel.Size = new Size(524, 26);
            titleLabel.Font = new Font("Segoe UI", 12.5F, FontStyle.Bold);
            titleLabel.ForeColor = Color.FromArgb(26, 26, 26);
            titleLabel.TextAlign = ContentAlignment.MiddleLeft;
            headerPanel.Controls.Add(titleLabel);

            subtitleLabel = new Label();
            subtitleLabel.Location = new Point(94, 40);
            subtitleLabel.Size = new Size(520, 40);
            subtitleLabel.ForeColor = Color.FromArgb(68, 68, 68);
            subtitleLabel.TextAlign = ContentAlignment.TopLeft;
            headerPanel.Controls.Add(subtitleLabel);

            Panel headerLine = new Panel();
            headerLine.Dock = DockStyle.Bottom;
            headerLine.Height = 1;
            headerLine.BackColor = Color.FromArgb(208, 208, 208);
            headerPanel.Controls.Add(headerLine);

            footerPanel = new Panel();
            footerPanel.Dock = DockStyle.Bottom;
            footerPanel.Height = 58;
            footerPanel.BackColor = Color.FromArgb(240, 240, 240);
            Controls.Add(footerPanel);

            Panel footerLine = new Panel();
            footerLine.Dock = DockStyle.Top;
            footerLine.Height = 1;
            footerLine.BackColor = Color.FromArgb(208, 208, 208);
            footerPanel.Controls.Add(footerLine);

            backButton = new Button();
            backButton.Text = "Back";
            backButton.Location = new Point(300, 14);
            backButton.Size = new Size(96, 30);
            backButton.Click += delegate { GoBack(); };
            footerPanel.Controls.Add(backButton);

            nextButton = new Button();
            nextButton.Text = "Next";
            nextButton.Location = new Point(404, 14);
            nextButton.Size = new Size(96, 30);
            nextButton.Click += delegate { GoNext(); };
            footerPanel.Controls.Add(nextButton);

            cancelButton = new Button();
            cancelButton.Text = "Cancel";
            cancelButton.Location = new Point(508, 14);
            cancelButton.Size = new Size(96, 30);
            cancelButton.Click += delegate { Close(); };
            footerPanel.Controls.Add(cancelButton);

            bodyPanel = new Panel();
            bodyPanel.Dock = DockStyle.Fill;
            bodyPanel.BackColor = Color.White;
            Controls.Add(bodyPanel);
            bodyPanel.BringToFront();

            // --- Welcome page ---------------------------------------------------
            welcomePage = NewPage();

            Button installNowLink = MakeLinkButton("Install Now");
            installNowLink.Location = new Point(30, 18);
            installNowLink.Size = new Size(250, 28);
            installNowLink.Click += delegate { InstallNow(); };
            welcomePage.Controls.Add(installNowLink);

            Label installNowText = new Label();
            installNowText.Text = "Default install folder:\n" + Options.DefaultInstallDir() +
                "\n\nIncludes the Bibo language, standard library, examples and documentation.\n" +
                "Creates the bibo command and Start Menu shortcut.";
            installNowText.Location = new Point(32, 50);
            installNowText.Size = new Size(262, 94);
            installNowText.ForeColor = Color.FromArgb(80, 80, 80);
            welcomePage.Controls.Add(installNowText);

            Button customizeLink = MakeLinkButton("Customize installation");
            customizeLink.Location = new Point(330, 18);
            customizeLink.Size = new Size(270, 28);
            customizeLink.Click += delegate { OpenCustomize(); };
            welcomePage.Controls.Add(customizeLink);

            Label customizeText = new Label();
            customizeText.Text = "Choose features to install and the installation location.";
            customizeText.Location = new Point(332, 50);
            customizeText.Size = new Size(260, 48);
            customizeText.ForeColor = Color.FromArgb(80, 80, 80);
            welcomePage.Controls.Add(customizeText);

            Panel welcomeLine = new Panel();
            welcomeLine.Location = new Point(30, 148);
            welcomeLine.Size = new Size(580, 1);
            welcomeLine.BackColor = Color.FromArgb(224, 224, 224);
            welcomePage.Controls.Add(welcomeLine);

            welcomePathBox = new CheckBox();
            welcomePathBox.Text = "Add bibo to PATH (so 'bibo' works in any terminal)";
            welcomePathBox.Location = new Point(32, 162);
            welcomePathBox.Size = new Size(550, 24);
            welcomePathBox.Checked = true;
            welcomePage.Controls.Add(welcomePathBox);

            welcomeStartBox = new CheckBox();
            welcomeStartBox.Text = "Create a Start Menu shortcut";
            welcomeStartBox.Location = new Point(32, 188);
            welcomeStartBox.Size = new Size(550, 24);
            welcomeStartBox.Checked = true;
            welcomePage.Controls.Add(welcomeStartBox);

            pythonLabel = new Label();
            pythonLabel.Location = new Point(32, 228);
            pythonLabel.Size = new Size(350, 24);
            pythonLabel.TextAlign = ContentAlignment.MiddleLeft;
            welcomePage.Controls.Add(pythonLabel);

            getPythonButton = new Button();
            getPythonButton.Text = "Get Python";
            getPythonButton.Location = new Point(398, 222);
            getPythonButton.Size = new Size(110, 28);
            getPythonButton.FlatStyle = FlatStyle.Flat;
            getPythonButton.FlatAppearance.BorderColor = Color.FromArgb(190, 190, 190);
            getPythonButton.BackColor = Color.FromArgb(250, 250, 250);
            getPythonButton.Click += delegate { OpenPythonPage(); };
            welcomePage.Controls.Add(getPythonButton);

            infoLabel = new Label();
            infoLabel.Text = "Bibo needs Python 3.10 or newer. If Python is missing, install it from python.org " +
                "first and tick 'Add python.exe to PATH'. Bibo will use it once it is installed.";
            infoLabel.Location = new Point(32, 258);
            infoLabel.Size = new Size(574, 42);
            infoLabel.ForeColor = Color.FromArgb(100, 100, 100);
            welcomePage.Controls.Add(infoLabel);

            // --- Optional Features page ----------------------------------------
            optionalPage = NewPage();

            vscodeBox = new CheckBox();
            vscodeBox.Location = new Point(36, 20);
            vscodeBox.Size = new Size(560, 24);
            if (vsCodeFound)
            {
                vscodeBox.Text = "Bibo extension for VS Code (syntax highlighting, Run button and REPL command)";
                vscodeBox.Checked = true;
            }
            else
            {
                vscodeBox.Text = "Bibo extension for VS Code (VS Code was not found)";
                vscodeBox.Checked = false;
                vscodeBox.Enabled = false;
            }
            optionalPage.Controls.Add(vscodeBox);

            optionalRegistryBox = new CheckBox();
            optionalRegistryBox.Text = "Register Bibo in Apps and Features (adds an uninstall entry)";
            optionalRegistryBox.Location = new Point(36, 48);
            optionalRegistryBox.Size = new Size(560, 24);
            optionalRegistryBox.Checked = true;
            optionalPage.Controls.Add(optionalRegistryBox);

            Panel optionalLine = new Panel();
            optionalLine.Location = new Point(32, 84);
            optionalLine.Size = new Size(576, 1);
            optionalLine.BackColor = Color.FromArgb(224, 224, 224);
            optionalPage.Controls.Add(optionalLine);

            Label alwaysLabel = new Label();
            alwaysLabel.Text = "The following items are always installed:";
            alwaysLabel.Location = new Point(32, 96);
            alwaysLabel.Size = new Size(560, 22);
            alwaysLabel.ForeColor = Color.FromArgb(80, 80, 80);
            optionalPage.Controls.Add(alwaysLabel);

            optionalPage.Controls.Add(FixedFeature("Bibo language, standard library and REPL", 126));
            optionalPage.Controls.Add(FixedFeature("Examples, documentation and Turkish guides", 152));
            optionalPage.Controls.Add(FixedFeature("Windows launcher (bibo.cmd) and fast launcher (bibo/launcher.py)", 178));
            optionalPage.Controls.Add(FixedFeature("Website sources and benchmark tools", 204));

            // --- Advanced Options page -----------------------------------------
            advancedPage = NewPage();

            advancedPathBox = new CheckBox();
            advancedPathBox.Text = "Add Bibo to PATH (environment variables)";
            advancedPathBox.Location = new Point(36, 18);
            advancedPathBox.Size = new Size(560, 24);
            advancedPathBox.Checked = true;
            advancedPage.Controls.Add(advancedPathBox);

            advancedStartBox = new CheckBox();
            advancedStartBox.Text = "Create a Start Menu shortcut";
            advancedStartBox.Location = new Point(36, 44);
            advancedStartBox.Size = new Size(560, 24);
            advancedStartBox.Checked = true;
            advancedPage.Controls.Add(advancedStartBox);

            advancedRegistryBox = new CheckBox();
            advancedRegistryBox.Text = "Register Bibo in Apps and Features (adds an uninstall entry)";
            advancedRegistryBox.Location = new Point(36, 70);
            advancedRegistryBox.Size = new Size(560, 24);
            advancedRegistryBox.Checked = true;
            advancedPage.Controls.Add(advancedRegistryBox);

            CheckBox allUsersBox = new CheckBox();
            allUsersBox.Text = "Install for all users (per-user install is used; no administrator rights needed)";
            allUsersBox.Location = new Point(36, 96);
            allUsersBox.Size = new Size(570, 24);
            allUsersBox.Enabled = false;
            advancedPage.Controls.Add(allUsersBox);

            Panel advancedLine = new Panel();
            advancedLine.Location = new Point(32, 130);
            advancedLine.Size = new Size(576, 1);
            advancedLine.BackColor = Color.FromArgb(224, 224, 224);
            advancedPage.Controls.Add(advancedLine);

            Label locationLabel = new Label();
            locationLabel.Text = "Customize install location";
            locationLabel.Location = new Point(32, 144);
            locationLabel.Size = new Size(300, 22);
            locationLabel.Font = new Font("Segoe UI", 9.5F, FontStyle.Bold);
            advancedPage.Controls.Add(locationLabel);

            dirBox = new TextBox();
            dirBox.Text = Options.DefaultInstallDir();
            dirBox.Location = new Point(36, 174);
            dirBox.Size = new Size(420, 24);
            advancedPage.Controls.Add(dirBox);

            browseButton = new Button();
            browseButton.Text = "Browse...";
            browseButton.Location = new Point(468, 170);
            browseButton.Size = new Size(110, 29);
            browseButton.Click += delegate { BrowseFolder(); };
            advancedPage.Controls.Add(browseButton);

            Label locationNote = new Label();
            locationNote.Text = "Bibo installs for the current user, so no administrator rights are needed. " +
                "You can change the folder above or keep the default.";
            locationNote.Location = new Point(32, 212);
            locationNote.Size = new Size(580, 40);
            locationNote.ForeColor = Color.FromArgb(100, 100, 100);
            advancedPage.Controls.Add(locationNote);

            // --- Progress page -------------------------------------------------
            progressPage = NewPage();

            progressBar = new ProgressBar();
            progressBar.Location = new Point(32, 30);
            progressBar.Size = new Size(576, 22);
            progressBar.Style = ProgressBarStyle.Continuous;
            progressBar.Minimum = 0;
            progressBar.Maximum = 100;
            progressPage.Controls.Add(progressBar);

            progressLabel = new Label();
            progressLabel.Text = "Preparing to install...";
            progressLabel.Location = new Point(32, 64);
            progressLabel.Size = new Size(576, 24);
            progressLabel.ForeColor = Color.FromArgb(50, 50, 50);
            progressPage.Controls.Add(progressLabel);

            progressLog = new TextBox();
            progressLog.Location = new Point(32, 98);
            progressLog.Size = new Size(576, 190);
            progressLog.Multiline = true;
            progressLog.ReadOnly = true;
            progressLog.ScrollBars = ScrollBars.Vertical;
            progressLog.BackColor = Color.White;
            progressLog.ForeColor = Color.FromArgb(70, 70, 70);
            progressPage.Controls.Add(progressLog);

            // --- Finish page ---------------------------------------------------
            finishPage = NewPage();

            finishLabel = new Label();
            finishLabel.Text = "Setup was successful";
            finishLabel.Location = new Point(32, 26);
            finishLabel.Size = new Size(576, 30);
            finishLabel.Font = new Font("Segoe UI", 13F, FontStyle.Bold);
            finishLabel.ForeColor = Color.FromArgb(16, 124, 16);
            finishPage.Controls.Add(finishLabel);

            finishDetails = new Label();
            finishDetails.Location = new Point(32, 70);
            finishDetails.Size = new Size(576, 150);
            finishDetails.ForeColor = Color.FromArgb(60, 60, 60);
            finishPage.Controls.Add(finishDetails);

            openButton = new Button();
            openButton.Text = "Open install folder";
            openButton.Location = new Point(32, 238);
            openButton.Size = new Size(150, 30);
            openButton.Click += delegate { OpenInstallFolder(); };
            finishPage.Controls.Add(openButton);

            pages = new Panel[] { welcomePage, optionalPage, advancedPage, progressPage, finishPage };

            AcceptButton = null;
            CancelButton = cancelButton;
            Shown += delegate { CheckPython(); };
            Activated += delegate { CheckPython(); };
            ShowPage(SetupPage.Welcome);
        }

        private Panel NewPage()
        {
            Panel panel = new Panel();
            panel.Dock = DockStyle.Fill;
            panel.BackColor = Color.White;
            panel.Visible = false;
            bodyPanel.Controls.Add(panel);
            return panel;
        }

        private static Label SectionLabel(string text)
        {
            Label label = new Label();
            label.Text = text;
            label.Size = new Size(570, 22);
            label.ForeColor = Color.FromArgb(70, 70, 70);
            return label;
        }

        private static CheckBox FixedFeature(string text, int y)
        {
            CheckBox box = new CheckBox();
            box.Text = text;
            box.Location = new Point(52, y);
            box.Size = new Size(550, 24);
            box.Checked = true;
            box.Enabled = false;
            return box;
        }

        private static Button MakeLinkButton(string text)
        {
            Button button = new Button();
            button.Text = text;
            button.FlatStyle = FlatStyle.Flat;
            button.FlatAppearance.BorderSize = 0;
            button.FlatAppearance.MouseOverBackColor = Color.FromArgb(229, 241, 251);
            button.BackColor = Color.White;
            button.ForeColor = Color.FromArgb(0, 103, 184);
            button.Font = new Font("Segoe UI", 11F, FontStyle.Bold | FontStyle.Underline);
            button.TextAlign = ContentAlignment.MiddleLeft;
            button.Cursor = Cursors.Hand;
            button.Padding = new Padding(0);
            return button;
        }

        private void CheckPython()
        {
            if (installed)
                return;
            string info;
            pythonFound = PythonInfo.TryFind(out info);
            pythonLabel.Text = info;
            pythonLabel.ForeColor = pythonFound ? Color.FromArgb(0, 110, 50) : Color.FromArgb(180, 30, 30);
        }

        private void OpenPythonPage()
        {
            try
            {
                Process.Start(new ProcessStartInfo("https://www.python.org/downloads/windows/") { UseShellExecute = true });
            }
            catch (Exception error)
            {
                MessageBox.Show(this, "Could not open the browser:\n" + error.Message,
                                "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }

        private void BrowseFolder()
        {
            using (FolderBrowserDialog dialog = new FolderBrowserDialog())
            {
                dialog.Description = "Choose the folder where Bibo should be installed.";
                dialog.ShowNewFolderButton = true;
                string current = dirBox.Text.Trim();
                if (Directory.Exists(current))
                    dialog.SelectedPath = current;
                if (dialog.ShowDialog(this) == DialogResult.OK)
                    dirBox.Text = dialog.SelectedPath;
            }
        }

        private void OpenInstallFolder()
        {
            if (string.IsNullOrEmpty(installedDir) || !Directory.Exists(installedDir))
                return;
            try
            {
                Process.Start("explorer.exe", "\"" + installedDir + "\"");
            }
            catch
            {
            }
        }

        private void SavePageOptions()
        {
            if (page == SetupPage.Welcome)
            {
                pathChecked = welcomePathBox.Checked;
                startChecked = welcomeStartBox.Checked;
            }
            else if (page == SetupPage.Optional)
            {
                vsCodeChecked = vsCodeFound && vscodeBox.Checked;
                registryChecked = optionalRegistryBox.Checked;
            }
            else if (page == SetupPage.Advanced)
            {
                pathChecked = advancedPathBox.Checked;
                startChecked = advancedStartBox.Checked;
                registryChecked = advancedRegistryBox.Checked;
                installDir = dirBox.Text.Trim();
            }
        }

        private void LoadPageOptions(SetupPage target)
        {
            if (target == SetupPage.Welcome)
            {
                welcomePathBox.Checked = pathChecked;
                welcomeStartBox.Checked = startChecked;
            }
            else if (target == SetupPage.Optional)
            {
                vscodeBox.Checked = vsCodeFound && vsCodeChecked;
                vscodeBox.Enabled = vsCodeFound;
                optionalRegistryBox.Checked = registryChecked;
            }
            else if (target == SetupPage.Advanced)
            {
                advancedPathBox.Checked = pathChecked;
                advancedStartBox.Checked = startChecked;
                advancedRegistryBox.Checked = registryChecked;
                dirBox.Text = installDir;
            }
        }

        private void ShowPage(SetupPage target)
        {
            page = target;
            for (int index = 0; index < pages.Length; index++)
                pages[index].Visible = index == (int)target;

            string title;
            string subtitle;
            if (target == SetupPage.Welcome)
            {
                title = "Install Bibo " + Program.Version + " (64-bit)";
                subtitle = "Select Install Now to install Bibo with default settings, or choose Customize installation to enable or disable features.";
            }
            else if (target == SetupPage.Optional)
            {
                title = "Optional Features";
                subtitle = "Select the features you want to install, then click Next.";
            }
            else if (target == SetupPage.Advanced)
            {
                title = "Advanced Options";
                subtitle = "Select advanced options, then click Install.";
            }
            else if (target == SetupPage.Progress)
            {
                title = "Installing Bibo " + Program.Version;
                subtitle = "Please wait while Bibo is being installed.";
            }
            else
            {
                title = "Setup was successful";
                subtitle = "Bibo " + Program.Version + " was installed successfully.";
            }
            titleLabel.Text = title;
            subtitleLabel.Text = subtitle;
            logoBox.Success = target == SetupPage.Finish;
            logoBox.Invalidate();

            backButton.Visible = target == SetupPage.Optional || target == SetupPage.Advanced;
            nextButton.Visible = target == SetupPage.Optional || target == SetupPage.Advanced;
            nextButton.Text = target == SetupPage.Advanced ? "Install" : "Next";
            nextButton.Enabled = target != SetupPage.Progress;
            cancelButton.Visible = true;
            cancelButton.Text = target == SetupPage.Finish ? "Close" : "Cancel";
            cancelButton.Enabled = target != SetupPage.Progress;
            if (target == SetupPage.Optional || target == SetupPage.Advanced)
            {
                AcceptButton = nextButton;
                nextButton.Focus();
            }
            else if (target == SetupPage.Finish)
            {
                AcceptButton = cancelButton;
                cancelButton.Focus();
            }
            else
            {
                AcceptButton = null;
            }
            if (target == SetupPage.Progress)
                cancelButton.Enabled = false;
        }

        private void OpenCustomize()
        {
            SavePageOptions();
            LoadPageOptions(SetupPage.Optional);
            ShowPage(SetupPage.Optional);
        }

        private void GoBack()
        {
            SavePageOptions();
            if (page == SetupPage.Optional)
            {
                LoadPageOptions(SetupPage.Welcome);
                ShowPage(SetupPage.Welcome);
            }
            else if (page == SetupPage.Advanced)
            {
                LoadPageOptions(SetupPage.Optional);
                ShowPage(SetupPage.Optional);
            }
        }

        private void GoNext()
        {
            if (page == SetupPage.Optional)
            {
                SavePageOptions();
                LoadPageOptions(SetupPage.Advanced);
                ShowPage(SetupPage.Advanced);
            }
            else if (page == SetupPage.Advanced)
            {
                SavePageOptions();
                InstallWithUi(installDir, true);
            }
        }

        private void InstallNow()
        {
            SavePageOptions();
            InstallWithUi(Options.DefaultInstallDir(), false);
        }

        private void InstallWithUi(string dir, bool customized)
        {
            try
            {
                dir = Paths.NormalizeDir(dir);
            }
            catch (Exception error)
            {
                MessageBox.Show(this, error.Message, "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            CheckPython();
            if (!pythonFound)
            {
                DialogResult answer = MessageBox.Show(
                    this,
                    "Python 3.10 or newer was not found.\n\n" +
                    "Bibo needs Python to run. You can install Bibo now and install Python later, " +
                    "or cancel and install Python first.\n\nInstall Bibo anyway?",
                    "Bibo Setup",
                    MessageBoxButtons.YesNo,
                    MessageBoxIcon.Question);
                if (answer != DialogResult.Yes)
                    return;
            }

            Options options = new Options();
            options.Dir = dir;
            options.NoPath = !pathChecked;
            options.NoStartMenu = !startChecked;
            options.NoRegistry = !registryChecked;
            options.NoVsCode = !vsCodeChecked;

            progressBar.Value = 0;
            progressLabel.Text = "Preparing to install...";
            progressLog.Text = "";
            AppendLog("Starting the Bibo " + Program.Version + " installation...");
            if (customized)
                AppendLog("Install location: " + dir);
            ShowPage(SetupPage.Progress);
            Application.DoEvents();

            try
            {
                installedDir = Installer.Install(options, delegate(string message)
                {
                    progressLabel.Text = message;
                    AppendLog(message);
                    int next = progressBar.Value + 11;
                    if (next > 95)
                        next = 95;
                    progressBar.Value = next;
                    Application.DoEvents();
                });
                progressBar.Value = 100;
                progressLabel.Text = "Finished.";
                AppendLog("Finished.");
                installed = true;

                string extra = "";
                if (!string.IsNullOrEmpty(Installer.LastVsCodeResult))
                    extra = "\n\n" + Installer.LastVsCodeResult;
                finishDetails.Text =
                    "Bibo " + Program.Version + " was installed in:\n" + installedDir + "\n\n" +
                    "Open a new terminal and type:\n" +
                    "    bibo\n" +
                    "to start the interactive shell, or:\n" +
                    "    bibo examples\\hello.bibo\n" +
                    "to run a program.\n\n" +
                    "Already open terminals need to be closed and opened again to see the new command." + extra;
                ShowPage(SetupPage.Finish);
            }
            catch (Exception error)
            {
                progressLabel.Text = "Installation failed.";
                AppendLog("ERROR: " + error.Message);
                MessageBox.Show(this, "The installation failed:\n" + error.Message,
                                "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                if (customized)
                {
                    LoadPageOptions(SetupPage.Advanced);
                    ShowPage(SetupPage.Advanced);
                }
                else
                {
                    LoadPageOptions(SetupPage.Welcome);
                    ShowPage(SetupPage.Welcome);
                }
            }
        }

        private void AppendLog(string message)
        {
            if (progressLog.Text.Length > 0)
                progressLog.AppendText("\r\n");
            progressLog.AppendText(message);
        }
    }

    internal static class PythonInfo
    {
        public static bool TryFind(out string message)
        {
            string[] programs = new string[] { "py", "python" };
            foreach (string program in programs)
            {
                string output = RunVersion(program, program == "py" ? "-3 --version" : "--version");
                if (output == null)
                    continue;
                string version = ExtractVersion(output);
                if (version == null)
                    continue;
                Version parsed;
                if (!Version.TryParse(version, out parsed))
                    continue;
                if (parsed.Major > 3 || (parsed.Major == 3 && parsed.Minor >= 10))
                {
                    message = "Python " + version + " found.";
                    return true;
                }
            }

            // Look once more for an old Python so the message can say what was found.
            foreach (string program in programs)
            {
                string output = RunVersion(program, program == "py" ? "-3 --version" : "--version");
                if (output == null)
                    continue;
                string version = ExtractVersion(output);
                if (version != null)
                {
                    message = "Python " + version + " found, but 3.10 or newer is needed.";
                    return false;
                }
            }
            message = "Python 3.10 or newer was not found.";
            return false;
        }

        private static string RunVersion(string program, string arguments)
        {
            try
            {
                ProcessStartInfo info = new ProcessStartInfo(program, arguments);
                info.UseShellExecute = false;
                info.CreateNoWindow = true;
                info.RedirectStandardOutput = true;
                info.RedirectStandardError = true;
                using (Process process = Process.Start(info))
                {
                    if (process == null)
                        return null;
                    string stdout = process.StandardOutput.ReadToEnd();
                    string stderr = process.StandardError.ReadToEnd();
                    if (!process.WaitForExit(5000))
                    {
                        try { process.Kill(); }
                        catch { }
                        return null;
                    }
                    return stdout + "\n" + stderr;
                }
            }
            catch
            {
                return null;
            }
        }

        private static string ExtractVersion(string text)
        {
            int index = text.IndexOf("Python ", StringComparison.OrdinalIgnoreCase);
            if (index < 0)
                return null;
            string rest = text.Substring(index + 7).Trim();
            int end = 0;
            while (end < rest.Length && (char.IsDigit(rest[end]) || rest[end] == '.'))
                end++;
            if (end == 0)
                return null;
            return rest.Substring(0, end).TrimEnd('.');
        }
    }
}

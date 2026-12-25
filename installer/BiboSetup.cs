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
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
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
            Report(progress, "Creating the install folder...");
            Directory.CreateDirectory(dir);

            Report(progress, "Copying Bibo files...");
            ExtractPayload(dir);

            Report(progress, "Adding the uninstaller...");
            string self = Assembly.GetExecutingAssembly().Location;
            string uninstaller = Path.Combine(dir, "uninstall.exe");
            if (!string.Equals(Path.GetFullPath(self), Path.GetFullPath(uninstaller),
                               StringComparison.OrdinalIgnoreCase))
                File.Copy(self, uninstaller, true);

            if (!options.NoPath)
            {
                Report(progress, "Adding Bibo to PATH...");
                UserEnvironment.AddToPath(dir);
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
            Report(progress, "Finished.");
            return dir;
        }

        private static void Report(Action<string> progress, string message)
        {
            if (progress != null)
                progress(message);
        }

        private static void ExtractPayload(string dir)
        {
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
                    }
                }
            }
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
                    string stdout = process.StandardOutput.ReadToEnd();
                    string stderr = process.StandardError.ReadToEnd();
                    output = stdout + "\n" + stderr;
                    if (!process.WaitForExit(60000))
                    {
                        try { process.Kill(); }
                        catch { }
                        return -1;
                    }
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
                if (Directory.Exists(dir))
                {
                    foreach (string file in Directory.GetFiles(dir, "*", SearchOption.AllDirectories))
                    {
                        if (string.Equals(Path.GetFullPath(file), self, StringComparison.OrdinalIgnoreCase))
                            continue;
                        try { File.SetAttributes(file, FileAttributes.Normal); }
                        catch { }
                        try { File.Delete(file); }
                        catch { }
                    }
                    string[] folders = Directory.GetDirectories(dir, "*", SearchOption.AllDirectories);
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
                    if (!selfInside)
                    {
                        try
                        {
                            if (Directory.Exists(dir))
                                Directory.Delete(dir, true);
                        }
                        catch { }
                    }
                }
                if (selfInside)
                    ScheduleSelfDelete(self, dir);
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
        public static string ShortcutPath()
        {
            return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Bibo.lnk");
        }

        public static void Create(string installDir)
        {
            Type shellType = Type.GetTypeFromProgID("WScript.Shell");
            if (shellType == null)
                throw new InvalidOperationException("Windows Script Host is not available.");
            string lnk = ShortcutPath();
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
                                              new object[] { Path.Combine(installDir, "bibo.cmd") });
                    shortcutType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, shortcut,
                                              new object[] { Environment.GetFolderPath(Environment.SpecialFolder.UserProfile) });
                    shortcutType.InvokeMember("Description", BindingFlags.SetProperty, null, shortcut,
                                              new object[] { "Bibo interactive shell" });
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

        public static void Remove()
        {
            string lnk = ShortcutPath();
            if (File.Exists(lnk))
                File.Delete(lnk);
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
                key.SetValue("DisplayName", "Bibo " + Program.Version);
                key.SetValue("DisplayVersion", Program.Version);
                key.SetValue("Publisher", "Axdesh");
                key.SetValue("InstallLocation", installDir);
                key.SetValue("DisplayIcon", uninstaller + ",0");
                key.SetValue("UninstallString", "\"" + uninstaller + "\" /UNINSTALL");
                key.SetValue("QuietUninstallString", "\"" + uninstaller + "\" /UNINSTALL /S");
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

    internal sealed class SetupForm : Form
    {
        private readonly TextBox dirBox;
        private readonly CheckBox pathBox;
        private readonly CheckBox startBox;
        private readonly CheckBox vscodeBox;
        private readonly bool vsCodeFound;
        private readonly Label pythonLabel;
        private readonly Label statusLabel;
        private readonly Button installButton;
        private readonly Button closeButton;
        private readonly Button pythonButton;
        private readonly Button browseButton;
        private readonly Button openButton;
        private bool pythonFound;
        private bool installed;
        private string installedDir;

        public SetupForm()
        {
            Text = "Bibo Setup";
            ClientSize = new Size(600, 456);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            Font = new Font("Segoe UI", 9F);
            AutoScaleMode = AutoScaleMode.Font;

            Label title = new Label();
            title.Text = "Bibo " + Program.Version + " Setup";
            title.Font = new Font("Segoe UI", 16F, FontStyle.Bold);
            title.Location = new Point(24, 18);
            title.Size = new Size(550, 32);
            Controls.Add(title);

            Label description = new Label();
            description.Text = "Bibo is a small programming language written from scratch in Python.\n" +
                               "This installs Bibo on your computer and adds the 'bibo' command.";
            description.Location = new Point(24, 58);
            description.Size = new Size(552, 42);
            Controls.Add(description);

            pythonLabel = new Label();
            pythonLabel.Location = new Point(24, 114);
            pythonLabel.Size = new Size(430, 24);
            pythonLabel.TextAlign = ContentAlignment.MiddleLeft;
            Controls.Add(pythonLabel);

            pythonButton = new Button();
            pythonButton.Text = "Get Python";
            pythonButton.Location = new Point(462, 110);
            pythonButton.Size = new Size(114, 30);
            pythonButton.Click += delegate { OpenPythonPage(); };
            Controls.Add(pythonButton);

            Label folderLabel = new Label();
            folderLabel.Text = "Install folder:";
            folderLabel.Location = new Point(24, 154);
            folderLabel.Size = new Size(200, 20);
            Controls.Add(folderLabel);

            dirBox = new TextBox();
            dirBox.Text = Options.DefaultInstallDir();
            dirBox.Location = new Point(24, 176);
            dirBox.Size = new Size(430, 24);
            Controls.Add(dirBox);

            browseButton = new Button();
            browseButton.Text = "Browse...";
            browseButton.Location = new Point(462, 173);
            browseButton.Size = new Size(114, 30);
            browseButton.Click += delegate { BrowseFolder(); };
            Controls.Add(browseButton);

            pathBox = new CheckBox();
            pathBox.Text = "Add 'bibo' to PATH (so 'bibo' works in any terminal)";
            pathBox.Location = new Point(24, 214);
            pathBox.Size = new Size(552, 24);
            pathBox.Checked = true;
            Controls.Add(pathBox);

            startBox = new CheckBox();
            startBox.Text = "Create a Start Menu shortcut";
            startBox.Location = new Point(24, 242);
            startBox.Size = new Size(552, 24);
            startBox.Checked = true;
            Controls.Add(startBox);

            vsCodeFound = VsCodeExtension.IsAvailable();
            vscodeBox = new CheckBox();
            vscodeBox.Text = vsCodeFound
                ? "Install the Bibo extension for VS Code (highlighting and a Run button)"
                : "Install the Bibo extension for VS Code (VS Code was not found)";
            vscodeBox.Location = new Point(24, 270);
            vscodeBox.Size = new Size(552, 24);
            vscodeBox.Checked = vsCodeFound;
            vscodeBox.Enabled = vsCodeFound;
            Controls.Add(vscodeBox);

            Label info = new Label();
            info.Text = "Bibo needs Python 3.10 or newer. If Python is missing, install it from python.org\n" +
                        "first and tick 'Add python.exe to PATH'. Bibo will use it once it is installed.";
            info.ForeColor = Color.DimGray;
            info.Location = new Point(24, 308);
            info.Size = new Size(552, 38);
            Controls.Add(info);

            statusLabel = new Label();
            statusLabel.Text = "Ready to install.";
            statusLabel.Location = new Point(24, 360);
            statusLabel.Size = new Size(552, 22);
            statusLabel.TextAlign = ContentAlignment.MiddleLeft;
            Controls.Add(statusLabel);

            openButton = new Button();
            openButton.Text = "Open folder";
            openButton.Location = new Point(198, 396);
            openButton.Size = new Size(126, 32);
            openButton.Enabled = false;
            openButton.Click += delegate { OpenInstallFolder(); };
            Controls.Add(openButton);

            installButton = new Button();
            installButton.Text = "Install";
            installButton.Location = new Point(330, 396);
            installButton.Size = new Size(126, 32);
            installButton.Click += delegate { DoInstall(); };
            Controls.Add(installButton);

            closeButton = new Button();
            closeButton.Text = "Close";
            closeButton.Location = new Point(462, 396);
            closeButton.Size = new Size(114, 32);
            closeButton.DialogResult = DialogResult.Cancel;
            closeButton.Click += delegate { Close(); };
            Controls.Add(closeButton);

            AcceptButton = installButton;
            CancelButton = closeButton;

            Activated += delegate { CheckPython(); };
            Shown += delegate { CheckPython(); };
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

        private void DoInstall()
        {
            string dir;
            try
            {
                dir = Paths.NormalizeDir(dirBox.Text);
            }
            catch (Exception error)
            {
                MessageBox.Show(this, error.Message, "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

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
            options.NoPath = !pathBox.Checked;
            options.NoStartMenu = !startBox.Checked;
            options.NoVsCode = !vscodeBox.Checked;
            options.NoRegistry = false;

            SetBusy(true);
            statusLabel.Text = "Installing...";
            Application.DoEvents();
            try
            {
                installedDir = Installer.Install(options, delegate(string message)
                {
                    statusLabel.Text = message;
                    statusLabel.Refresh();
                    Application.DoEvents();
                });
                installed = true;
                statusLabel.Text = "Bibo " + Program.Version + " is installed.";
                installButton.Text = "Installed";
                closeButton.Text = "Finish";
                openButton.Enabled = true;
                string extra = "";
                if (!string.IsNullOrEmpty(Installer.LastVsCodeResult))
                    extra = "\n\n" + Installer.LastVsCodeResult;
                MessageBox.Show(
                    this,
                    "Bibo " + Program.Version + " is installed in:\n" + installedDir + "\n\n" +
                    "Open a new terminal and type:\n" +
                    "    bibo\n" +
                    "to start the interactive shell, or:\n" +
                    "    bibo examples\\hello.bibo\n" +
                    "to run a program.\n\n" +
                    "Already open terminals need to be closed and opened again to see the new command." + extra,
                    "Bibo Setup",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Information);
            }
            catch (Exception error)
            {
                statusLabel.Text = "Installation failed.";
                SetBusy(false);
                MessageBox.Show(this, "The installation failed:\n" + error.Message,
                                "Bibo Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void SetBusy(bool busy)
        {
            dirBox.Enabled = !busy;
            pathBox.Enabled = !busy;
            startBox.Enabled = !busy;
            vscodeBox.Enabled = !busy && vsCodeFound;
            browseButton.Enabled = !busy;
            installButton.Enabled = !busy;
            closeButton.Enabled = !busy;
            pythonButton.Enabled = !busy;
            if (busy)
                openButton.Enabled = false;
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

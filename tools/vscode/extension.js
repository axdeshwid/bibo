"use strict";

// Bibo extension for VS Code.
//
// Two commands:
//   bibo.runFile   runs the current .bibo file in a terminal (play button in the editor title)
//   bibo.openRepl  opens the Bibo interactive shell in a terminal
//
// On Windows the program is started in a PowerShell terminal that stays open,
// so programs using input() keep working. The launcher is chosen in this order:
//   1. the "bibo.executable" setting, if set
//   2. bibo.cmd in the Bibo project that contains the file
//   3. bibo.cmd in the BiboSetup.exe install folder (%LOCALAPPDATA%\Programs\Bibo)
//   4. "bibo" from PATH
//
// If Code Runner is installed, the extension also adds a .bibo executor to
// Code Runner's executorMapByFileExtension setting (only when the user has not
// set a .bibo entry yet). It uses the same resolved launcher as the Run button
// (or "bibo" when using PATH), so Code Runner's own Run Code button works even
// when Bibo is only in the project folder or the installer folder.
//
// The helper functions are exported so tools/test_vscode_extension.js can test
// them with plain Node.js.

const fs = require("fs");
const path = require("path");

const RELEASES_URL = "https://github.com/axdeshwid/bibo/releases/latest";
const CODE_RUNNER_ID = "formulahendry.code-runner";

let vscode = null;
try {
    vscode = require("vscode");
} catch (error) {
    // We are outside VS Code (plain Node.js test).
}

function fileExists(filePath) {
    try {
        return fs.statSync(filePath).isFile();
    } catch (error) {
        return false;
    }
}

function isWindows(platform) {
    return (platform || process.platform) === "win32";
}

// Pick the executable and working folder for a .bibo file.
// options is for tests: { platform, env, exists }.
function resolveLauncher(filePath, configured, options) {
    options = options || {};
    const platform = options.platform || process.platform;
    const env = options.env || process.env;
    const exists = options.exists || fileExists;
    const cwd = path.dirname(filePath);
    const configuredValue = (configured || "").trim();

    if (configuredValue) {
        return { command: configuredValue, cwd: cwd, source: "setting" };
    }

    if (isWindows(platform)) {
        let dir = cwd;
        for (let depth = 0; depth < 6; depth++) {
            const launcher = path.join(dir, "bibo.cmd");
            const entry = path.join(dir, "bibo", "__main__.py");
            if (exists(launcher) && exists(entry)) {
                return { command: launcher, cwd: cwd, source: "project" };
            }
            const parent = path.dirname(dir);
            if (parent === dir) {
                break;
            }
            dir = parent;
        }

        const local = env.LOCALAPPDATA || "";
        if (local) {
            const installDir = path.join(local, "Programs", "Bibo");
            const launcher = path.join(installDir, "bibo.cmd");
            if (exists(launcher) && exists(path.join(installDir, "bibo", "__main__.py"))) {
                return { command: launcher, cwd: cwd, source: "installed" };
            }
        }
    }

    return { command: "bibo", cwd: cwd, source: "path" };
}

// Look for the launcher on PATH. Used to show a download hint when Bibo has
// not been installed yet (for example when only the VS Code extension is
// installed).
function findOnPath(command, options) {
    options = options || {};
    const platform = options.platform || process.platform;
    const env = options.env || process.env;
    const exists = options.exists || fileExists;
    const pathValue = env.PATH || env.Path || env.path || "";
    const separator = platform === "win32" ? ";" : ":";
    const names = platform === "win32"
        ? [command + ".cmd", command + ".exe", command + ".bat", command]
        : [command];

    for (const rawDir of pathValue.split(separator)) {
        const dir = rawDir.trim().replace(/^"(.*)"$/, "$1");
        if (!dir) {
            continue;
        }
        for (const name of names) {
            if (exists(path.join(dir, name))) {
                return true;
            }
        }
    }
    return false;
}

async function showNotInstalledMessage() {
    const choice = await vscode.window.showWarningMessage(
        "Bibo is not installed. Download BiboSetup.exe from " + RELEASES_URL + ", run it, then try again.",
        "Open download page"
    );
    if (choice === "Open download page") {
        await vscode.env.openExternal(vscode.Uri.parse(RELEASES_URL));
    }
}

function hasBiboExecutor(value) {
    return !!value && typeof value === "object" && Object.prototype.hasOwnProperty.call(value, ".bibo");
}

// Turn a resolved launcher into a Code Runner executor command. Code Runner
// runs its executor through the user's shell, so wrap paths with spaces in
// double quotes. Paths on Windows cannot contain a double quote.
function codeRunnerEntry(resolved) {
    if (!resolved || resolved.source === "path") {
        return "bibo";
    }
    const command = String(resolved.command || "bibo");
    if (!/\s/.test(command)) {
        return command;
    }
    return '"' + command.replace(/"/g, '\\"') + '"';
}

// Give Code Runner an executor for .bibo files. Code Runner's own defaults are
// kept: the entry is added to the user's setting, which VS Code merges with
// Code Runner's defaults. If the user already configured .bibo (in user,
// workspace or folder settings), nothing is changed.
async function configureCodeRunner() {
    if (!vscode.extensions.getExtension(CODE_RUNNER_ID)) {
        return false;
    }
    const config = vscode.workspace.getConfiguration("code-runner");
    const inspected = config.inspect("executorMapByFileExtension");
    if (!inspected) {
        return false;
    }
    if (hasBiboExecutor(inspected.globalValue) ||
        hasBiboExecutor(inspected.workspaceValue) ||
        hasBiboExecutor(inspected.workspaceFolderValue)) {
        return false;
    }
    const folders = (vscode.workspace.workspaceFolders || []).filter(function (folder) {
        return folder.uri && folder.uri.scheme === "file";
    });
    const anchorDir = folders.length > 0
        ? folders[0].uri.fsPath
        : (process.env.USERPROFILE || process.env.HOME || process.cwd());
    const configured = vscode.workspace.getConfiguration("bibo").get("executable", "");
    const resolved = resolveLauncher(path.join(anchorDir, "bibo-code-runner.bibo"), configured, { env: process.env });
    const globalValue = inspected.globalValue && typeof inspected.globalValue === "object"
        ? inspected.globalValue
        : {};
    const updated = Object.assign({}, globalValue, { ".bibo": codeRunnerEntry(resolved) });
    try {
        await config.update("executorMapByFileExtension", updated, vscode.ConfigurationTarget.Global);
    } catch (error) {
        return false;
    }
    return true;
}

async function announceCodeRunnerSetup() {
    let added = false;
    try {
        added = await configureCodeRunner();
    } catch (error) {
        added = false;
    }
    if (added) {
        vscode.window.showInformationMessage(
            "Bibo added Code Runner support for .bibo files. For programs that read input, use the Bibo play button."
        );
    }
}

function quotePowerShell(value) {
    return "'" + String(value).replace(/'/g, "''") + "'";
}

function quotePosix(value) {
    return "'" + String(value).replace(/'/g, "'\\''") + "'";
}

function buildPowerShellLine(command, args) {
    const parts = ["&", quotePowerShell(command)];
    for (const arg of args || []) {
        parts.push(quotePowerShell(arg));
    }
    return parts.join(" ");
}

function buildPosixLine(command, args) {
    const parts = [quotePosix(command)];
    for (const arg of args || []) {
        parts.push(quotePosix(arg));
    }
    return parts.join(" ");
}

function launch(resolved, args, name) {
    if (isWindows()) {
        const systemRoot = process.env.SystemRoot || process.env.windir || "C:\\Windows";
        const bundled = path.join(systemRoot, "System32", "WindowsPowerShell", "v1.0", "powershell.exe");
        const shellPath = fileExists(bundled) ? bundled : "powershell.exe";
        const line = buildPowerShellLine(resolved.command, args);
        const terminal = vscode.window.createTerminal({
            name: name,
            shellPath: shellPath,
            shellArgs: ["-NoLogo", "-NoExit", "-Command", line],
            cwd: resolved.cwd
        });
        terminal.show();
        return terminal;
    }

    const terminal = vscode.window.createTerminal({ name: name, cwd: resolved.cwd });
    terminal.show();
    terminal.sendText(buildPosixLine(resolved.command, args), true);
    return terminal;
}

async function runFile(uri) {
    let filePath = "";
    let document = null;

    if (uri && uri.fsPath) {
        filePath = uri.fsPath;
        document = vscode.workspace.textDocuments.find(function (doc) {
            return doc.uri && doc.uri.fsPath === filePath;
        }) || null;
    } else {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage("Open a .bibo file before running it.");
            return;
        }
        document = editor.document;
        if (document.isUntitled) {
            vscode.window.showWarningMessage("Save the file as a .bibo file before running it.");
            return;
        }
        filePath = document.uri.fsPath;
    }

    if (!filePath.toLowerCase().endsWith(".bibo")) {
        vscode.window.showWarningMessage("Bibo can only run .bibo files.");
        return;
    }

    if (document && document.isDirty) {
        const saved = await document.save();
        if (!saved) {
            return;
        }
    }

    if (!fileExists(filePath)) {
        vscode.window.showErrorMessage("Bibo could not find this file: " + filePath);
        return;
    }

    const configured = vscode.workspace.getConfiguration("bibo").get("executable", "");
    const resolved = resolveLauncher(filePath, configured);
    if (resolved.source === "path" && !findOnPath("bibo")) {
        await showNotInstalledMessage();
        return;
    }
    launch(resolved, [filePath], "Bibo: " + path.basename(filePath));
}

async function openRepl() {
    const folders = (vscode.workspace.workspaceFolders || []).filter(function (folder) {
        return folder.uri && folder.uri.scheme === "file";
    });
    const cwd = folders.length > 0
        ? folders[0].uri.fsPath
        : (process.env.USERPROFILE || process.env.HOME || process.cwd());
    const anchor = path.join(cwd, "repl.bibo");
    const configured = vscode.workspace.getConfiguration("bibo").get("executable", "");
    const resolved = resolveLauncher(anchor, configured, { env: process.env });
    resolved.cwd = cwd;
    if (resolved.source === "path" && !findOnPath("bibo")) {
        await showNotInstalledMessage();
        return;
    }
    launch(resolved, [], "Bibo REPL");
}

function activate(context) {
    context.subscriptions.push(
        vscode.commands.registerCommand("bibo.runFile", async function (uri) {
            try {
                await runFile(uri);
            } catch (error) {
                vscode.window.showErrorMessage("Could not run the Bibo file: " + error.message);
            }
        }),
        vscode.commands.registerCommand("bibo.openRepl", async function () {
            try {
                await openRepl();
            } catch (error) {
                vscode.window.showErrorMessage("Could not open the Bibo REPL: " + error.message);
            }
        })
    );
    if (vscode.extensions && typeof vscode.extensions.onDidChange === "function") {
        context.subscriptions.push(vscode.extensions.onDidChange(function () {
            announceCodeRunnerSetup();
        }));
    }
    return announceCodeRunnerSetup();
}

function deactivate() {
}

module.exports = {
    activate: activate,
    deactivate: deactivate,
    resolveLauncher: resolveLauncher,
    findOnPath: findOnPath,
    hasBiboExecutor: hasBiboExecutor,
    codeRunnerEntry: codeRunnerEntry,
    quotePowerShell: quotePowerShell,
    quotePosix: quotePosix,
    buildPowerShellLine: buildPowerShellLine,
    buildPosixLine: buildPosixLine
};

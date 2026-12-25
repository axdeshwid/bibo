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
// The helper functions are exported so tools/test_vscode_extension.js can test
// them with plain Node.js.

const fs = require("fs");
const path = require("path");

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
    launch(resolved, [filePath], "Bibo: " + path.basename(filePath));
}

function openRepl() {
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
        vscode.commands.registerCommand("bibo.openRepl", function () {
            try {
                openRepl();
            } catch (error) {
                vscode.window.showErrorMessage("Could not open the Bibo REPL: " + error.message);
            }
        })
    );
}

function deactivate() {
}

module.exports = {
    activate: activate,
    deactivate: deactivate,
    resolveLauncher: resolveLauncher,
    quotePowerShell: quotePowerShell,
    quotePosix: quotePosix,
    buildPowerShellLine: buildPowerShellLine,
    buildPosixLine: buildPosixLine
};

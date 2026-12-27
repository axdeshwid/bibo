"use strict";

// Runs inside the real VS Code Extension Host. The test runner calls run()
// and treats a rejected promise as a failure.

const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const vscode = require("vscode");

function waitFor(predicate, timeoutMs, message) {
    return new Promise(function (resolve, reject) {
        const started = Date.now();
        const timer = setInterval(function () {
            let value = false;
            try {
                value = predicate();
            } catch (error) {
                clearInterval(timer);
                reject(error);
                return;
            }
            if (value) {
                clearInterval(timer);
                resolve(value);
            } else if (Date.now() - started > timeoutMs) {
                clearInterval(timer);
                reject(new Error(message));
            }
        }, 100);
    });
}

function makeLauncher(repoRoot) {
    if (process.platform === "win32") {
        const launcher = path.join(repoRoot, "bibo.cmd");
        if (!fs.existsSync(launcher)) {
            throw new Error("Missing launcher for the Extension Host test: " + launcher);
        }
        return { command: launcher, cleanup: [] };
    }
    // On Linux/macOS the extension falls back to PATH unless bibo.executable
    // is set. Use a tiny executable script so the test works on clean CI
    // machines where Bibo is not installed globally.
    const folder = fs.mkdtempSync(path.join(os.tmpdir(), "bibo-ext-host-"));
    const launcher = path.join(folder, "bibo-launcher.sh");
    fs.writeFileSync(
        launcher,
        "#!/bin/sh\nprintf 'Bibo extension host test launcher\\n'\nexit 0\n",
        { mode: 0o755 }
    );
    fs.chmodSync(launcher, 0o755);
    return { command: launcher, cleanup: [folder] };
}

exports.run = async function () {
    const repoRoot = path.resolve(__dirname, "..", "..", "..");
    const extension = vscode.extensions.getExtension("axdeshwid.bibo");
    assert.ok(extension, "The Bibo extension axdeshwid.bibo was not found in the Extension Host.");

    await extension.activate();
    assert.strictEqual(extension.isActive, true, "The Bibo extension did not activate.");

    const commands = await vscode.commands.getCommands(true);
    assert.ok(commands.indexOf("bibo.runFile") >= 0, "bibo.runFile command is not registered.");
    assert.ok(commands.indexOf("bibo.openRepl") >= 0, "bibo.openRepl command is not registered.");

    const launcher = makeLauncher(repoRoot);
    const config = vscode.workspace.getConfiguration("bibo");
    const inspected = config.inspect("executable");
    const previous = inspected ? inspected.globalValue : undefined;
    await config.update("executable", launcher.command, vscode.ConfigurationTarget.Global);

    try {
        const fixture = vscode.Uri.file(path.join(__dirname, "..", "fixture", "hello.bibo"));
        const document = await vscode.workspace.openTextDocument(fixture);
        assert.strictEqual(document.languageId, "bibo", ".bibo files must use the bibo language.");
        await vscode.window.showTextDocument(document);

        // Real command execution: runFile should create and show a terminal.
        await vscode.commands.executeCommand("bibo.runFile", fixture);
        await waitFor(
            function () {
                return vscode.window.terminals.some(function (terminal) {
                    return terminal.name.indexOf("hello.bibo") >= 0;
                });
            },
            10000,
            "bibo.runFile did not open the Bibo: hello.bibo terminal."
        );

        // Real command execution: openRepl should create the REPL terminal.
        await vscode.commands.executeCommand("bibo.openRepl");
        await waitFor(
            function () {
                return vscode.window.terminals.some(function (terminal) {
                    return terminal.name === "Bibo REPL";
                });
            },
            10000,
            "bibo.openRepl did not open the Bibo REPL terminal."
        );

        // Language contributions are live in the host.
        const languages = await vscode.languages.getLanguages();
        assert.ok(languages.indexOf("bibo") >= 0, "The bibo language is not registered.");

        assert.ok(
            fs.existsSync(path.join(repoRoot, "tools", "vscode", "icon.png")),
            "Extension icon is missing from the source folder."
        );
    } finally {
        for (const terminal of vscode.window.terminals) {
            try {
                terminal.dispose();
            } catch (error) {
                // Terminal may already be closed.
            }
        }
        await config.update("executable", previous, vscode.ConfigurationTarget.Global);
        for (const folder of launcher.cleanup) {
            try {
                fs.rmSync(folder, { recursive: true, force: true });
            } catch (error) {
                // Best-effort cleanup of the temporary launcher.
            }
        }
    }

    console.log("VS Code Extension Host checks passed.");
};

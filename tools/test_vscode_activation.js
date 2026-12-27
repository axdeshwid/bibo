"use strict";

// Activation checks for tools/vscode/extension.js without a VS Code install.
// A small fake "vscode" module records commands, settings, messages and
// terminals. Run from the project root with:
//
//   node tools/test_vscode_activation.js

const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const Module = require("module");

const ROOT = path.resolve(__dirname, "..");
let passed = 0;

async function scenario(name, fn) {
    await fn();
    passed++;
    console.log("  ok  " + name);
}

function makeFakeVscode(options) {
    options = options || {};
    const state = {
        commands: {},
        terminals: [],
        messages: [],
        updates: [],
        codeRunnerEntry: options.codeRunnerEntry,
        onDidChangeHandlers: [],
        opened: [],
    };
    const config = {
        get: function (key, fallback) {
            if (key === "executable") {
                return "";
            }
            return fallback;
        },
        inspect: function (key) {
            if (key !== "executorMapByFileExtension") {
                return undefined;
            }
            return {
                globalValue: options.globalMap,
                workspaceValue: undefined,
                workspaceFolderValue: undefined,
            };
        },
        update: async function (key, value, target) {
            state.updates.push({ key: key, value: value, target: target });
        },
    };
    const fake = {
        ConfigurationTarget: { Global: 1 },
        Uri: { parse: function (value) { return { toString: function () { return value; } }; } },
        env: {
            openExternal: async function (target) {
                state.opened.push(String(target));
                return true;
            },
        },
        extensions: {
            getExtension: function (id) {
                return id === "formulahendry.code-runner" && options.codeRunner ? { id: id } : undefined;
            },
            onDidChange: function (handler) {
                state.onDidChangeHandlers.push(handler);
                return { dispose: function () {} };
            },
        },
        commands: {
            registerCommand: function (name, handler) {
                state.commands[name] = handler;
                return { dispose: function () {} };
            },
        },
        window: {
            activeTextEditor: options.activeTextEditor,
            createTerminal: function (terminalOptions) {
                const terminal = {
                    options: terminalOptions,
                    shown: false,
                    sent: [],
                    show: function () { this.shown = true; },
                    sendText: function (text, addNewLine) { this.sent.push([text, addNewLine]); },
                };
                state.terminals.push(terminal);
                return terminal;
            },
            showWarningMessage: async function (message, ...items) {
                state.messages.push({ type: "warning", message: message, items: items });
                return options.warningChoice;
            },
            showInformationMessage: async function (message) {
                state.messages.push({ type: "info", message: message });
                return undefined;
            },
            showErrorMessage: async function (message) {
                state.messages.push({ type: "error", message: message });
                return undefined;
            },
        },
        workspace: {
            workspaceFolders: options.workspaceFolders || [{ uri: { scheme: "file", fsPath: ROOT } }],
            textDocuments: options.textDocuments || [],
            getConfiguration: function (section) {
                if (section === "code-runner") {
                    return config;
                }
                return {
                    get: function (key, fallback) { return key === "executable" ? "" : fallback; },
                };
            },
        },
    };
    return { fake: fake, state: state };
}

async function loadExtension(fake) {
    const originalLoad = Module._load;
    Module._load = function (request, parent, isMain) {
        if (request === "vscode") {
            return fake;
        }
        return originalLoad.apply(this, arguments);
    };
    const extensionPath = require.resolve("./vscode/extension.js");
    delete require.cache[extensionPath];
    try {
        return require(extensionPath);
    } finally {
        Module._load = originalLoad;
    }
}

(async function main() {
    await scenario("activates commands, keeps Code Runner defaults and uses the resolved launcher", async function () {
        const setup = makeFakeVscode({ codeRunner: true, globalMap: { ".vb": "cscript" } });
        const ext = await loadExtension(setup.fake);
        assert.strictEqual(typeof ext.activate, "function");
        const context = { subscriptions: [] };
        await ext.activate(context);
        assert.ok(setup.state.commands["bibo.runFile"]);
        assert.ok(setup.state.commands["bibo.openRepl"]);
        assert.ok(context.subscriptions.length >= 3);
        assert.strictEqual(setup.state.updates.length, 1);
        const value = setup.state.updates[0].value;
        assert.strictEqual(value[".vb"], "cscript");
        assert.ok(value[".bibo"]);
        assert.notStrictEqual(value[".bibo"], "");
    });

    await scenario("does not overwrite an existing .bibo Code Runner entry", async function () {
        const setup = makeFakeVscode({ codeRunner: true, globalMap: { ".bibo": "custom-bibo", ".vb": "cscript" } });
        const ext = await loadExtension(setup.fake);
        await ext.activate({ subscriptions: [] });
        assert.strictEqual(setup.state.updates.length, 0);
    });

    await scenario("runFile saves the document and opens a Bibo terminal", async function () {
        const filePath = path.join(ROOT, "tools", "benchmarks", "fib.bibo");
        assert.ok(fs.existsSync(filePath));
        const document = {
            uri: { fsPath: filePath },
            isUntitled: false,
            isDirty: false,
            save: async function () { return true; },
        };
        const setup = makeFakeVscode({
            activeTextEditor: { document: document },
            textDocuments: [document],
        });
        const ext = await loadExtension(setup.fake);
        await ext.activate({ subscriptions: [] });
        await setup.state.commands["bibo.runFile"]();
        assert.strictEqual(setup.state.terminals.length, 1);
        const terminal = setup.state.terminals[0];
        assert.ok(terminal.shown);
        assert.ok(terminal.options.name.indexOf("fib.bibo") >= 0);
        assert.ok(terminal.options.cwd);
    });

    await scenario("openRepl opens a terminal in the workspace folder", async function () {
        // Keep the temporary folder inside the repository so resolveLauncher
        // finds the project's bibo.cmd while cwd is still the chosen folder.
        const buildDir = path.join(ROOT, "build");
        fs.mkdirSync(buildDir, { recursive: true });
        const folder = fs.mkdtempSync(path.join(buildDir, "bibo-repl-"));
        try {
            const setup = makeFakeVscode({ workspaceFolders: [{ uri: { scheme: "file", fsPath: folder } }] });
            const ext = await loadExtension(setup.fake);
            await ext.activate({ subscriptions: [] });
            await setup.state.commands["bibo.openRepl"]();
            assert.strictEqual(setup.state.terminals.length, 1);
            assert.strictEqual(setup.state.terminals[0].options.cwd, folder);
            assert.strictEqual(setup.state.terminals[0].options.name, "Bibo REPL");
        } finally {
            fs.rmSync(folder, { recursive: true, force: true });
        }
    });

    console.log("All " + passed + " extension activation checks passed.");
})().catch(function (error) {
    console.error(error);
    process.exit(1);
});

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
const childProcess = require("child_process");

const RELEASES_URL = "https://github.com/axdeshwid/bibo/releases/latest";
const CODE_RUNNER_ID = "formulahendry.code-runner";
let activeClient = null;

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

function encodeLspMessage(message) {
    const body = Buffer.from(JSON.stringify(message), "utf8");
    const header = Buffer.from("Content-Length: " + body.length + "\r\n\r\n", "ascii");
    return Buffer.concat([header, body]);
}

function extractLspMessages(buffer) {
    const messages = [];
    let rest = buffer;
    while (true) {
        const separator = rest.indexOf("\r\n\r\n");
        if (separator < 0) {
            break;
        }
        const header = rest.slice(0, separator).toString("ascii");
        const match = /content-length:\s*(\d+)/i.exec(header);
        if (!match) {
            rest = rest.slice(separator + 4);
            continue;
        }
        const length = parseInt(match[1], 10);
        const start = separator + 4;
        if (rest.length < start + length) {
            break;
        }
        const body = rest.slice(start, start + length).toString("utf8");
        rest = rest.slice(start + length);
        try {
            messages.push(JSON.parse(body));
        } catch (error) {
            // Ignore malformed messages from the server.
        }
    }
    return { messages: messages, rest: rest };
}

function lspSpawnSpec(resolved, platform) {
    const command = String((resolved && resolved.command) || "bibo");
    if ((platform || process.platform) === "win32") {
        const quoted = /\s/.test(command) ? '"' + command + '"' : command;
        return { command: quoted + " lsp", args: [], shell: true };
    }
    return { command: command, args: ["lsp"], shell: false };
}

function startLanguageClient(context) {
    if (!vscode || !vscode.languages ||
        typeof vscode.languages.registerCompletionItemProvider !== "function" ||
        typeof vscode.languages.registerHoverProvider !== "function") {
        return null;
    }
    const config = vscode.workspace.getConfiguration("bibo");
    if (config.get("lsp", true) === false) {
        return null;
    }
    const folders = (vscode.workspace.workspaceFolders || []).filter(function (folder) {
        return folder.uri && folder.uri.scheme === "file";
    });
    const anchorDir = folders.length > 0
        ? folders[0].uri.fsPath
        : (process.env.USERPROFILE || process.env.HOME || process.cwd());
    const configured = config.get("executable", "");
    const resolved = resolveLauncher(path.join(anchorDir, "lsp-anchor.bibo"), configured, { env: process.env });
    if (resolved.source === "path" && !findOnPath("bibo")) {
        return null;
    }
    const spec = lspSpawnSpec(resolved, process.platform);
    let child = null;
    try {
        child = childProcess.spawn(spec.command, spec.args, {
            cwd: resolved.cwd,
            env: process.env,
            shell: spec.shell,
            windowsHide: true,
            stdio: ["pipe", "pipe", "pipe"]
        });
    } catch (error) {
        return null;
    }
    if (!child || !child.stdout || !child.stdin) {
        return null;
    }
    child.on("error", function () {});
    if (child.stderr) {
        child.stderr.on("data", function () {});
    }

    let nextId = 1;
    let incoming = Buffer.alloc(0);
    let ready = false;
    const pending = new Map();
    const opened = {};
    const diagnostics = typeof vscode.languages.createDiagnosticCollection === "function"
        ? vscode.languages.createDiagnosticCollection("bibo")
        : null;

    function send(message) {
        try {
            if (child && child.stdin && !child.stdin.destroyed) {
                child.stdin.write(encodeLspMessage(message));
            }
        } catch (error) {
            // The server may have exited.
        }
    }

    function notify(method, params) {
        send({ jsonrpc: "2.0", method: method, params: params });
    }

    function request(method, params) {
        return new Promise(function (resolve) {
            if (!child || child.exitCode !== null) {
                resolve(null);
                return;
            }
            const id = nextId++;
            const timer = setTimeout(function () {
                if (pending.has(id)) {
                    pending.delete(id);
                    resolve(null);
                }
            }, 5000);
            pending.set(id, {
                resolve: function (value) {
                    clearTimeout(timer);
                    resolve(value);
                }
            });
            send({ jsonrpc: "2.0", id: id, method: method, params: params });
        });
    }

    function toRange(range) {
        return new vscode.Range(
            range.start.line, range.start.character,
            range.end.line, range.end.character
        );
    }

    function documentUri(document) {
        return document.uri.toString();
    }

    function openDocument(document) {
        if (!document || document.languageId !== "bibo") {
            return;
        }
        const uri = documentUri(document);
        if (opened[uri]) {
            return;
        }
        opened[uri] = true;
        notify("textDocument/didOpen", {
            textDocument: {
                uri: uri,
                languageId: "bibo",
                version: document.version || 0,
                text: document.getText()
            }
        });
    }

    function handleMessage(message) {
        if (message.id !== undefined && (Object.prototype.hasOwnProperty.call(message, "result") ||
            Object.prototype.hasOwnProperty.call(message, "error"))) {
            const waiter = pending.get(message.id);
            if (waiter) {
                pending.delete(message.id);
                waiter.resolve(message.error ? null : message.result);
            }
            return;
        }
        if (message.method === "textDocument/publishDiagnostics" && diagnostics) {
            const params = message.params || {};
            const uri = vscode.Uri.parse(params.uri || "");
            const items = (params.diagnostics || []).map(function (item) {
                const diagnostic = new vscode.Diagnostic(
                    toRange(item.range),
                    item.message || "",
                    typeof item.severity === "number" ? item.severity : vscode.DiagnosticSeverity.Error
                );
                diagnostic.source = item.source || "bibo";
                if (item.code !== undefined) {
                    diagnostic.code = item.code;
                }
                return diagnostic;
            });
            diagnostics.set(uri, items);
        }
    }

    child.stdout.on("data", function (chunk) {
        incoming = Buffer.concat([incoming, chunk]);
        const parsed = extractLspMessages(incoming);
        incoming = parsed.rest;
        parsed.messages.forEach(handleMessage);
    });
    child.on("exit", function () {
        pending.forEach(function (waiter) {
            waiter.resolve(null);
        });
        pending.clear();
    });

    function registerProviders() {
        const disposables = [];
        if (typeof vscode.languages.registerCompletionItemProvider === "function") {
            disposables.push(vscode.languages.registerCompletionItemProvider("bibo", {
                provideCompletionItems: function (document, position) {
                    return request("textDocument/completion", {
                        textDocument: { uri: documentUri(document) },
                        position: { line: position.line, character: position.character }
                    }).then(function (result) {
                        const items = (result && result.items) || result || [];
                        return items.map(function (item) {
                            const completion = new vscode.CompletionItem(
                                item.label,
                                typeof item.kind === "number" ? item.kind : 1
                            );
                            if (item.detail) {
                                completion.detail = item.detail;
                            }
                            if (item.documentation) {
                                completion.documentation = typeof item.documentation === "string"
                                    ? item.documentation
                                    : (item.documentation.value || "");
                            }
                            if (item.sortText) {
                                completion.sortText = item.sortText;
                            }
                            return completion;
                        });
                    }).catch(function () { return []; });
                }
            }, ".", "\""));
        }
        if (typeof vscode.languages.registerHoverProvider === "function") {
            disposables.push(vscode.languages.registerHoverProvider("bibo", {
                provideHover: function (document, position) {
                    return request("textDocument/hover", {
                        textDocument: { uri: documentUri(document) },
                        position: { line: position.line, character: position.character }
                    }).then(function (result) {
                        if (!result) {
                            return undefined;
                        }
                        const contents = result.contents;
                        const text = typeof contents === "string"
                            ? contents
                            : ((contents && contents.value) || "");
                        if (!text) {
                            return undefined;
                        }
                        const hover = new vscode.Hover(new vscode.MarkdownString(text));
                        if (result.range) {
                            hover.range = toRange(result.range);
                        }
                        return hover;
                    }).catch(function () { return undefined; });
                }
            }));
        }
        if (typeof vscode.languages.registerDocumentSymbolProvider === "function") {
            disposables.push(vscode.languages.registerDocumentSymbolProvider("bibo", {
                provideDocumentSymbols: function (document) {
                    return request("textDocument/documentSymbol", {
                        textDocument: { uri: documentUri(document) }
                    }).then(function (result) {
                        return (result || []).map(function (symbol) {
                            const kind = typeof symbol.kind === "number" ? symbol.kind : 13;
                            if (typeof vscode.DocumentSymbol === "function") {
                                return new vscode.DocumentSymbol(
                                    symbol.name,
                                    symbol.detail || "",
                                    kind,
                                    toRange(symbol.range),
                                    toRange(symbol.selectionRange)
                                );
                            }
                            return new vscode.SymbolInformation(
                                symbol.name,
                                kind,
                                "",
                                new vscode.Location(document.uri, toRange(symbol.selectionRange))
                            );
                        });
                    }).catch(function () { return []; });
                }
            }));
        }
        if (typeof vscode.languages.registerDefinitionProvider === "function") {
            disposables.push(vscode.languages.registerDefinitionProvider("bibo", {
                provideDefinition: function (document, position) {
                    return request("textDocument/definition", {
                        textDocument: { uri: documentUri(document) },
                        position: { line: position.line, character: position.character }
                    }).then(function (result) {
                        return (result || []).map(function (location) {
                            return new vscode.Location(
                                vscode.Uri.parse(location.uri),
                                toRange(location.range)
                            );
                        });
                    }).catch(function () { return []; });
                }
            }));
        }
        if (typeof vscode.languages.registerDocumentFormattingEditProvider === "function") {
            disposables.push(vscode.languages.registerDocumentFormattingEditProvider("bibo", {
                provideDocumentFormattingEdits: function (document) {
                    return request("textDocument/formatting", {
                        textDocument: { uri: documentUri(document) }
                    }).then(function (result) {
                        return (result || []).map(function (edit) {
                            return new vscode.TextEdit(toRange(edit.range), edit.newText);
                        });
                    }).catch(function () { return []; });
                }
            }));
        }
        if (context && context.subscriptions) {
            context.subscriptions.push.apply(context.subscriptions, disposables);
        }
        if (diagnostics) {
            context.subscriptions.push(diagnostics);
        }
    }

    registerProviders();

    const rootFolders = (vscode.workspace.workspaceFolders || [])
        .filter(function (folder) { return folder.uri && folder.uri.scheme === "file"; })
        .map(function (folder) { return { uri: folder.uri.toString(), name: folder.name }; });
    request("initialize", {
        processId: process.pid,
        rootUri: rootFolders.length > 0 ? rootFolders[0].uri : null,
        capabilities: {
            textDocument: {
                completion: { completionItem: { snippetSupport: false } },
                hover: { contentFormat: ["markdown", "plaintext"] },
                documentSymbol: {},
                formatting: {}
            },
            workspace: {}
        },
        workspaceFolders: rootFolders
    }).then(function () {
        ready = true;
        notify("initialized", {});
        (vscode.workspace.textDocuments || []).forEach(openDocument);
    });

    if (vscode.workspace.onDidOpenTextDocument) {
        context.subscriptions.push(vscode.workspace.onDidOpenTextDocument(function (document) {
            if (ready) {
                openDocument(document);
            }
        }));
    }
    if (vscode.workspace.onDidChangeTextDocument) {
        context.subscriptions.push(vscode.workspace.onDidChangeTextDocument(function (event) {
            const document = event.document;
            if (!ready || !document || document.languageId !== "bibo") {
                return;
            }
            const uri = documentUri(document);
            if (!opened[uri]) {
                openDocument(document);
                return;
            }
            notify("textDocument/didChange", {
                textDocument: { uri: uri, version: document.version || 0 },
                contentChanges: [{ text: document.getText() }]
            });
        }));
    }
    if (vscode.workspace.onDidSaveTextDocument) {
        context.subscriptions.push(vscode.workspace.onDidSaveTextDocument(function (document) {
            if (ready && document && document.languageId === "bibo" && opened[documentUri(document)]) {
                notify("textDocument/didSave", {
                    textDocument: { uri: documentUri(document) },
                    text: document.getText()
                });
            }
        }));
    }
    if (vscode.workspace.onDidCloseTextDocument) {
        context.subscriptions.push(vscode.workspace.onDidCloseTextDocument(function (document) {
            if (!document) {
                return;
            }
            const uri = documentUri(document);
            if (opened[uri]) {
                delete opened[uri];
                notify("textDocument/didClose", { textDocument: { uri: uri } });
                if (diagnostics) {
                    diagnostics.delete(document.uri);
                }
            }
        }));
    }

    return {
        dispose: function () {
            try {
                notify("shutdown", null);
                notify("exit", null);
            } catch (error) {
                // Ignore shutdown errors.
            }
            try {
                child.kill();
            } catch (error) {
                // Process may have exited already.
            }
            pending.forEach(function (waiter) { waiter.resolve(null); });
            pending.clear();
        }
    };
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
    try {
        activeClient = startLanguageClient(context);
    } catch (error) {
        activeClient = null;
    }
    return announceCodeRunnerSetup();
}

function deactivate() {
    if (activeClient) {
        activeClient.dispose();
        activeClient = null;
    }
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
    buildPosixLine: buildPosixLine,
    encodeLspMessage: encodeLspMessage,
    extractLspMessages: extractLspMessages,
    lspSpawnSpec: lspSpawnSpec
};

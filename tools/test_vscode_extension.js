"use strict";

// Tests for the pure helper functions in tools/vscode/extension.js.
// Run from the project root with:
//
//   node tools/test_vscode_extension.js
//
// Only Node.js is needed; VS Code does not have to be installed.

const assert = require("assert");
const path = require("path");
const ext = require("./vscode/extension.js");
const pkg = require("./vscode/package.json");

function fakeExists(files) {
    const wanted = new Set(files.map(function (file) { return path.normalize(file).toLowerCase(); }));
    return function (filePath) {
        return wanted.has(path.normalize(filePath).toLowerCase());
    };
}

let passed = 0;
function test(name, fn) {
    fn();
    passed++;
    console.log("  ok  " + name);
}

const winOptions = { platform: "win32", env: { LOCALAPPDATA: "C:\\Users\\me\\AppData\\Local" } };

test("uses the bibo.executable setting first", function () {
    const resolved = ext.resolveLauncher("C:\\work\\demo.bibo", "C:\\tools\\bibo.cmd", winOptions);
    assert.strictEqual(resolved.command, "C:\\tools\\bibo.cmd");
    assert.strictEqual(resolved.source, "setting");
    assert.strictEqual(resolved.cwd, "C:\\work");
});

test("finds bibo.cmd in the project that contains the file", function () {
    const exists = fakeExists([
        "C:\\proj\\bibo.cmd",
        "C:\\proj\\bibo\\__main__.py",
        "C:\\Users\\me\\AppData\\Local\\Programs\\Bibo\\bibo.cmd",
        "C:\\Users\\me\\AppData\\Local\\Programs\\Bibo\\bibo\\__main__.py"
    ]);
    const resolved = ext.resolveLauncher("C:\\proj\\examples\\hello.bibo", "", Object.assign({}, winOptions, { exists: exists }));
    assert.strictEqual(resolved.command, "C:\\proj\\bibo.cmd");
    assert.strictEqual(resolved.source, "project");
    assert.strictEqual(resolved.cwd, "C:\\proj\\examples");
});

test("uses bibo.cmd from the BiboSetup.exe install folder", function () {
    const exists = fakeExists([
        "C:\\Users\\me\\AppData\\Local\\Programs\\Bibo\\bibo.cmd",
        "C:\\Users\\me\\AppData\\Local\\Programs\\Bibo\\bibo\\__main__.py"
    ]);
    const resolved = ext.resolveLauncher("C:\\Users\\me\\Documents\\hello.bibo", "", Object.assign({}, winOptions, { exists: exists }));
    assert.strictEqual(resolved.command, "C:\\Users\\me\\AppData\\Local\\Programs\\Bibo\\bibo.cmd");
    assert.strictEqual(resolved.source, "installed");
});

test("falls back to bibo from PATH", function () {
    const resolved = ext.resolveLauncher("C:\\Users\\me\\Documents\\hello.bibo", "", Object.assign({}, winOptions, { exists: fakeExists([]) }));
    assert.strictEqual(resolved.command, "bibo");
    assert.strictEqual(resolved.source, "path");
});

test("does not look for bibo.cmd on other systems", function () {
    const resolved = ext.resolveLauncher("/home/me/demo.bibo", "", {
        platform: "linux",
        env: {},
        exists: fakeExists(["/home/me/bibo.cmd", "/home/me/bibo/__main__.py"])
    });
    assert.strictEqual(resolved.command, "bibo");
    assert.strictEqual(resolved.source, "path");
});

test("quotes PowerShell paths, spaces and apostrophes", function () {
    assert.strictEqual(ext.quotePowerShell("C:\\O'Brien\\my file.bibo"), "'C:\\O''Brien\\my file.bibo'");
    assert.strictEqual(
        ext.buildPowerShellLine("C:\\Program Files\\Bibo\\bibo.cmd", ["C:\\Users\\me\\my file.bibo"]),
        "& 'C:\\Program Files\\Bibo\\bibo.cmd' 'C:\\Users\\me\\my file.bibo'"
    );
});

test("quotes POSIX paths, spaces and apostrophes", function () {
    assert.strictEqual(ext.quotePosix("it's here"), "'it'\\''s here'");
    assert.strictEqual(ext.buildPosixLine("bibo", ["/home/me/my file.bibo"]), "'bibo' '/home/me/my file.bibo'");
});

test("finds bibo on PATH", function () {
    const exists = fakeExists([
        "C:\\Windows\\System32\\bibo.exe",
        "C:\\Tools\\bibo\\bibo.cmd"
    ]);
    const options = {
        platform: "win32",
        env: { PATH: "\"C:\\Windows\\System32\";C:\\Tools\\bibo" },
        exists: exists
    };
    assert.strictEqual(ext.findOnPath("bibo", options), true);
});

test("reports that bibo is missing from PATH", function () {
    const exists = fakeExists(["C:\\Tools\\other\\other.cmd"]);
    const options = { platform: "win32", env: { PATH: "C:\\Windows\\System32;C:\\Tools\\other" }, exists: exists };
    assert.strictEqual(ext.findOnPath("bibo", options), false);
});

test("detects an existing .bibo Code Runner entry", function () {
    assert.strictEqual(ext.hasBiboExecutor({ ".vb": "cscript", ".bibo": "bibo" }), true);
    assert.strictEqual(ext.hasBiboExecutor({ ".vb": "cscript" }), false);
    assert.strictEqual(ext.hasBiboExecutor({}), false);
    assert.strictEqual(ext.hasBiboExecutor(null), false);
});

test("Code Runner executor uses the resolved launcher and quotes spaces", function () {
    assert.strictEqual(ext.codeRunnerEntry({ command: "bibo", source: "path" }), "bibo");
    assert.strictEqual(ext.codeRunnerEntry({ command: "C:\\proj\\bibo.cmd", source: "project" }), "C:\\proj\\bibo.cmd");
    assert.strictEqual(
        ext.codeRunnerEntry({ command: "C:\\Program Files\\Bibo\\bibo.cmd", source: "installed" }),
        '"C:\\Program Files\\Bibo\\bibo.cmd"'
    );
    assert.strictEqual(
        ext.codeRunnerEntry({ command: "/home/me/My Tools/bibo", source: "setting" }),
        '"/home/me/My Tools/bibo"'
    );
});

test("activates on .bibo files and does not override Code Runner defaults", function () {
    assert.ok(pkg.activationEvents.indexOf("onLanguage:bibo") >= 0);
    assert.strictEqual(pkg.contributes.configurationDefaults, undefined);
});

test("LSP messages are framed and parsed across chunks", function () {
    const first = ext.encodeLspMessage({ jsonrpc: "2.0", id: 1, result: { capabilities: {} } });
    const second = ext.encodeLspMessage({ jsonrpc: "2.0", method: "textDocument/publishDiagnostics", params: { uri: "file:///a.bibo", diagnostics: [] } });
    const all = Buffer.concat([first, second]);
    const cut = first.length - 3;
    const partial = ext.extractLspMessages(all.slice(0, cut));
    assert.strictEqual(partial.messages.length, 0);
    const parsed = ext.extractLspMessages(Buffer.concat([partial.rest, all.slice(cut)]));
    assert.strictEqual(parsed.messages.length, 2);
    assert.strictEqual(parsed.messages[0].id, 1);
    assert.strictEqual(parsed.messages[1].method, "textDocument/publishDiagnostics");
    assert.strictEqual(parsed.rest.length, 0);
});

test("LSP spawn spec runs the language server on every platform", function () {
    const win = ext.lspSpawnSpec({ command: "C:\\Program Files\\Bibo\\bibo.cmd" }, "win32");
    assert.strictEqual(win.shell, true);
    assert.strictEqual(win.command, "\"C:\\Program Files\\Bibo\\bibo.cmd\" lsp");
    assert.deepStrictEqual(win.args, []);
    const posix = ext.lspSpawnSpec({ command: "/usr/local/bin/bibo" }, "linux");
    assert.strictEqual(posix.shell, false);
    assert.strictEqual(posix.command, "/usr/local/bin/bibo");
    assert.deepStrictEqual(posix.args, ["lsp"]);
});

test("package metadata and marketplace icon are present", function () {
    const fs = require("fs");
    assert.strictEqual(pkg.repository.url, "https://github.com/axdeshwid/bibo.git");
    assert.strictEqual(pkg.bugs.url, "https://github.com/axdeshwid/bibo/issues");
    assert.strictEqual(pkg.homepage, "https://axdeshwid.github.io/bibo/");
    assert.strictEqual(pkg.icon, "icon.png");
    assert.strictEqual(pkg.version, "0.8.0");
    assert.ok(pkg.contributes.configuration.properties["bibo.lsp"]);
    assert.strictEqual(pkg.contributes.configuration.properties["bibo.lsp"].default, true);
    const icon = fs.readFileSync(path.join(__dirname, "vscode", pkg.icon));
    assert.deepStrictEqual(Array.from(icon.subarray(0, 8)), [137, 80, 78, 71, 13, 10, 26, 10]);
    assert.strictEqual(icon.readUInt32BE(16), 128);
    assert.strictEqual(icon.readUInt32BE(20), 128);
});

test("contributes Bibo file icons for .bibo files in light and dark themes", function () {
    const fs = require("fs");
    const language = pkg.contributes.languages[0];
    assert.strictEqual(language.id, "bibo");
    assert.ok(language.extensions.indexOf(".bibo") >= 0);
    assert.ok(language.icon && language.icon.light && language.icon.dark);
    ["light", "dark"].forEach(function (theme) {
        const relative = language.icon[theme].replace(/^\.\//, "");
        const file = path.join(__dirname, "vscode", relative);
        const svg = fs.readFileSync(file, "utf8");
        assert.ok(svg.indexOf("<svg") >= 0);
        assert.ok(svg.indexOf(">B</text>") >= 0);
        assert.ok(svg.indexOf("#0f766e") >= 0 || svg.indexOf("#14a399") >= 0);
    });
});

console.log("All " + passed + " extension checks passed.");

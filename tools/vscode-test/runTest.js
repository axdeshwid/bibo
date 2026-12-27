"use strict";

// Download a real VS Code build and run the Bibo extension inside its
// Extension Host. Run from this folder:
//
//   npm ci
//   npm test                 (Windows/macOS)
//   xvfb-run -a npm test     (Linux CI)
//
// Set VSCODE_TEST_VERSION to override the pinned VS Code version.

const path = require("path");
const { runTests } = require("@vscode/test-electron");

async function main() {
    const extensionDevelopmentPath = path.resolve(__dirname, "..", "vscode");
    const extensionTestsPath = path.resolve(__dirname, "suite", "index.js");
    const workspacePath = path.resolve(__dirname, "fixture");
    const version = process.env.VSCODE_TEST_VERSION || "1.96.0";
    const launchArgs = [
        workspacePath,
        "--disable-gpu",
        "--disable-workspace-trust",
        "--skip-welcome",
        "--skip-release-notes",
        "--disable-updates",
        "--disable-telemetry",
    ];
    if (process.platform === "linux") {
        launchArgs.push("--no-sandbox");
    }
    console.log("Running the Bibo extension in VS Code " + version + " Extension Host...");
    await runTests({
        version: version,
        extensionDevelopmentPath: extensionDevelopmentPath,
        extensionTestsPath: extensionTestsPath,
        launchArgs: launchArgs,
    });
}

main().catch(function (error) {
    console.error(error);
    process.exit(1);
});

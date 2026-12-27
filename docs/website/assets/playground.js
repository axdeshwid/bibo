// Browser playground: runs Bibo with Pyodide. No data leaves the page.

(function () {
    "use strict";

    var root = document.querySelector("[data-playground]");
    if (!root) {
        return;
    }
    var codeArea = document.getElementById("playground-code");
    var output = root.querySelector("[data-playground-output]");
    var status = root.querySelector("[data-playground-status]");
    var runButton = root.querySelector("[data-playground-run]");
    var resetButton = root.querySelector("[data-playground-reset]");
    if (!codeArea || !output || !status || !runButton) {
        return;
    }
    var example = codeArea.value;
    var pyodide = null;
    var loading = null;
    var PYODIDE_VERSION = "0.27.7";
    var PYODIDE_BASE = "https://cdn.jsdelivr.net/pyodide/v" + PYODIDE_VERSION + "/full/";

    var SETUP_SCRIPT = [
        "import io, sys",
        "sys.path.insert(0, '/bibo_src')",
        "from bibo import run as bibo_run, BiboError as BiboError, format_error as format_error",
        "def run_bibo(code):",
        "    out = io.StringIO()",
        "    try:",
        "        bibo_run(code, stdout=out, stdin=io.StringIO(''), base_dir='/bibo_src')",
        "        return out.getvalue()",
        "    except BiboError as error:",
        "        text = out.getvalue()",
        "        if text and not text.endswith('\\n'):",
        "            text += '\\n'",
        "        return text + format_error(error, code, '<playground>')",
        "    except Exception as error:",
        "        return out.getvalue() + type(error).__name__ + ': ' + str(error)",
        ""
    ].join("\n");

    function setStatus(text) {
        status.textContent = text;
    }

    function setReady() {
        runButton.disabled = false;
        setStatus(root.dataset.ready || "Ready");
    }

    function loadRuntime() {
        if (loading) {
            return loading;
        }
        setStatus(root.dataset.loading || "Loading Python...");
        loading = new Promise(function (resolve, reject) {
            var script = document.createElement("script");
            script.src = PYODIDE_BASE + "pyodide.js";
            script.async = true;
            script.onload = function () {
                if (typeof window.loadPyodide !== "function") {
                    reject(new Error("Pyodide loader was not found."));
                    return;
                }
                window.loadPyodide({ indexURL: PYODIDE_BASE }).then(function (runtime) {
                    return fetch(root.dataset.bundle, { cache: "force-cache" })
                        .then(function (response) {
                            if (!response.ok) {
                                throw new Error("Could not load the Bibo sources (" + response.status + ").");
                            }
                            return response.json();
                        })
                        .then(function (bundle) {
                            Object.keys(bundle).forEach(function (path) {
                                var fullPath = "/bibo_src/" + path;
                                var parent = fullPath.slice(0, fullPath.lastIndexOf("/"));
                                runtime.FS.mkdirTree(parent);
                                runtime.FS.writeFile(fullPath, bundle[path], { encoding: "utf8" });
                            });
                            runtime.runPython(SETUP_SCRIPT);
                            pyodide = runtime;
                            return runtime;
                        });
                }).then(resolve, reject);
            };
            script.onerror = function () {
                reject(new Error("Could not load Python from the CDN. Check your connection and try again."));
            };
            document.head.appendChild(script);
        });
        loading.catch(function (error) {
            loading = null;
            setStatus("Could not start the playground");
            output.textContent = error.message || String(error);
        });
        return loading;
    }

    function runCode() {
        if (!pyodide) {
            return;
        }
        setStatus(root.dataset.running || "Running...");
        runButton.disabled = true;
        output.textContent = "";
        window.setTimeout(function () {
            try {
                pyodide.globals.set("bibo_user_code", codeArea.value);
                var result = pyodide.runPython("run_bibo(bibo_user_code)");
                output.textContent = String(result == null ? "" : result);
            } catch (error) {
                output.textContent = String(error && error.message ? error.message : error);
            } finally {
                runButton.disabled = false;
                setStatus(root.dataset.ready || "Ready");
            }
        }, 10);
    }

    if (resetButton) {
        resetButton.addEventListener("click", function () {
            codeArea.value = example;
            output.textContent = "";
            codeArea.focus();
        });
    }
    runButton.addEventListener("click", function () {
        if (pyodide) {
            runCode();
        } else {
            loadRuntime().then(function () {
                if (pyodide) {
                    runCode();
                }
            }).catch(function () {});
        }
    });
    codeArea.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
            event.preventDefault();
            if (pyodide) {
                runCode();
            } else {
                loadRuntime().then(function () {
                    if (pyodide) {
                        runCode();
                    }
                }).catch(function () {});
            }
        }
    });

    loadRuntime().then(setReady, function () {});
})();

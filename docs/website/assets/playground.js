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
    var tr = document.documentElement.lang === "tr";
    var original = codeArea.value;
    var hello = [
        'name = "Ada"',
        tr ? 'print("Bibo\'dan merhaba!")' : 'print("Hello from Bibo!")',
        tr ? 'print("Tanıştığımıza sevindim, " + name + "!")' : 'print("Nice to meet you, " + name + "!")'
    ].join("\n");
    var example = location.hash === "#hello" ? hello : original;
    codeArea.value = example;

    // Keep the native text selection, IME, undo and keyboard behaviour.
    // The paint layer is text-only, even when the program contains HTML.
    var editor = codeArea.closest(".editor");
    var paint = editor.querySelector(".paint");
    var gutter = document.createElement("pre");
    gutter.className = "lines";
    gutter.setAttribute("aria-hidden", "true");
    editor.prepend(gutter);

    function syncScroll() {
        paint.scrollTop = gutter.scrollTop = codeArea.scrollTop;
        paint.scrollLeft = codeArea.scrollLeft;
    }

    function highlight() {
        var value = codeArea.value;
        if (value.length > 50000) {
            editor.classList.remove("highlight");
            return;
        }
        var tokens = /"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|(?:#|\/\/)[^\n]*|\b(?:fn|return|if|else|elif|for|in|while|print|import|as|true|false|break|continue|and|or|not|try|catch|finally|raise|from)\b/g;
        var parts = document.createDocumentFragment();
        var offset = 0;
        for (var match of value.matchAll(tokens)) {
            parts.append(value.slice(offset, match.index));
            var token = match[0];
            var tag = /^["']/.test(token) ? "b" : /^[#/]/.test(token) ? "i" : "em";
            var node = document.createElement(tag);
            node.textContent = token;
            parts.append(node);
            offset = match.index + token.length;
        }
        parts.append(value.slice(offset) + "\n");
        paint.replaceChildren(parts);
        gutter.textContent = value.split("\n").map(function (_, i) { return i + 1; }).join("\n") + "\n";
        editor.classList.add("highlight");
        syncScroll();
    }

    codeArea.addEventListener("input", highlight);
    codeArea.addEventListener("scroll", syncScroll);
    new ResizeObserver(syncScroll).observe(codeArea);
    highlight();

    var runLabel = runButton.innerHTML;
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
        runButton.disabled = true;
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
                return window.loadPyodide({ indexURL: PYODIDE_BASE }).then(function (runtime) {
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
            runButton.disabled = false;
            runButton.textContent = tr ? "Yeniden dene" : "Retry";
            setStatus(tr ? "Yüklenemedi" : "Load failed");
            output.textContent = tr
                ? "Python veya Bibo kaynakları yüklenemedi. Bağlantını kontrol edip yeniden dene."
                : "Could not load Python or Bibo. Check your connection and retry.";
        });
        return loading;
    }

    function runCode() {
        if (!pyodide || runButton.disabled) {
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
            highlight();
            output.textContent = "";
            codeArea.focus();
        });
    }
    function execute() {
        if (runButton.disabled) return;
        if (pyodide) {
            runCode();
        } else {
            loadRuntime().then(function () {
                runButton.innerHTML = runLabel;
                setReady();
                runCode();
            }, function () {});
        }
    }
    runButton.addEventListener("click", execute);
    codeArea.addEventListener("keydown", function (event) {
        if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
            event.preventDefault();
            execute();
        }
    });

    loadRuntime().then(setReady, function () {});
})();

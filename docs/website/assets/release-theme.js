(function () {
    "use strict";

    var STORAGE_KEY = "bibo-release-theme";
    var root = document.documentElement;
    var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

    function storedChoice() {
        try {
            var value = window.localStorage.getItem(STORAGE_KEY);
            if (value === "light" || value === "dark" || value === "system") {
                return value;
            }
        } catch (error) {
            // Storage can be disabled; fall back to the system theme.
        }
        return "system";
    }

    function applyTheme(choice) {
        if (choice === "light" || choice === "dark") {
            root.setAttribute("data-theme", choice);
        } else {
            root.removeAttribute("data-theme");
        }
    }

    function saveChoice(choice) {
        try {
            window.localStorage.setItem(STORAGE_KEY, choice);
        } catch (error) {
            // Ignore storage failures; the theme still changes for this page.
        }
    }

    applyTheme(storedChoice());
    root.classList.add("js");
    document.addEventListener("DOMContentLoaded", function () {
        var toggle = document.querySelector(".nav-toggle");
        var menu = document.getElementById("primary");
        if (!toggle || !menu) return;
        function closeMenu() {
            toggle.setAttribute("aria-expanded", "false");
        }
        toggle.addEventListener("click", function () {
            toggle.setAttribute("aria-expanded", toggle.getAttribute("aria-expanded") !== "true");
        });
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
                closeMenu();
                toggle.focus();
            }
        });
        document.addEventListener("click", function (event) {
            if (!toggle.contains(event.target)) closeMenu();
        });
        document.addEventListener("focusin", function (event) {
            if (!menu.contains(event.target) && event.target !== toggle) closeMenu();
        });
    });

    document.addEventListener("DOMContentLoaded", function () {
        var button = document.querySelector("[data-theme-button]");
        var menu = document.querySelector("[data-theme-menu]");
        if (!button || !menu) {
            return;
        }
        var choices = Array.prototype.slice.call(menu.querySelectorAll("[data-theme-choice]"));
        if (!choices.length) {
            return;
        }

        function markChoice(choice) {
            for (var index = 0; index < choices.length; index++) {
                choices[index].setAttribute(
                    "aria-checked",
                    choices[index].getAttribute("data-theme-choice") === choice ? "true" : "false"
                );
            }
        }

        function setOpen(open, moveFocus) {
            menu.classList.toggle("show", open);
            button.setAttribute("aria-expanded", open ? "true" : "false");
            if (open) {
                markChoice(storedChoice());
                if (moveFocus) {
                    var selected = choices.filter(function (choice) {
                        return choice.getAttribute("aria-checked") === "true";
                    })[0] || choices[0];
                    selected.focus();
                }
            }
        }

        button.addEventListener("click", function (event) {
            event.stopPropagation();
            setOpen(!menu.classList.contains("show"), false);
        });

        button.addEventListener("keydown", function (event) {
            if (event.key === "ArrowDown" || event.key === "ArrowUp") {
                event.preventDefault();
                setOpen(true, true);
            } else if (event.key === "Escape" && menu.classList.contains("show")) {
                event.stopPropagation();
                setOpen(false, false);
            }
        });

        menu.addEventListener("keydown", function (event) {
            var current = choices.indexOf(document.activeElement);
            var target = -1;
            if (event.key === "ArrowDown") {
                target = (current + 1 + choices.length) % choices.length;
            } else if (event.key === "ArrowUp") {
                target = (current - 1 + choices.length) % choices.length;
            } else if (event.key === "Home") {
                target = 0;
            } else if (event.key === "End") {
                target = choices.length - 1;
            } else if (event.key === "Escape") {
                event.stopPropagation();
                setOpen(false, false);
                button.focus();
                return;
            } else if (event.key === "Tab") {
                setOpen(false, false);
                return;
            } else {
                return;
            }
            event.preventDefault();
            choices[target].focus();
        });

        for (var index = 0; index < choices.length; index++) {
            choices[index].addEventListener("click", function (event) {
                event.stopPropagation();
                var choice = this.getAttribute("data-theme-choice");
                saveChoice(choice);
                applyTheme(choice);
                markChoice(choice);
                setOpen(false, false);
                button.focus();
            });
        }

        markChoice(storedChoice());
        document.addEventListener("click", function () {
            setOpen(false, false);
        });
        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape") {
                setOpen(false, false);
            }
        });
    });

    if (media && media.addEventListener) {
        media.addEventListener("change", function () {
            if (storedChoice() === "system") {
                applyTheme("system");
            }
        });
    }
})();

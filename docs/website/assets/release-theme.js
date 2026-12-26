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

    document.addEventListener("DOMContentLoaded", function () {
        var button = document.querySelector("[data-theme-button]");
        var menu = document.querySelector("[data-theme-menu]");
        if (!button || !menu) {
            return;
        }

        function setOpen(open) {
            menu.classList.toggle("show", open);
            button.setAttribute("aria-expanded", open ? "true" : "false");
        }

        button.addEventListener("click", function (event) {
            event.stopPropagation();
            setOpen(!menu.classList.contains("show"));
        });

        var choices = menu.querySelectorAll("[data-theme-choice]");
        for (var index = 0; index < choices.length; index++) {
            choices[index].addEventListener("click", function (event) {
                event.stopPropagation();
                var choice = this.getAttribute("data-theme-choice");
                saveChoice(choice);
                applyTheme(choice);
                setOpen(false);
            });
        }

        document.addEventListener("click", function () {
            setOpen(false);
        });

        document.addEventListener("keydown", function (event) {
            if (event.key === "Escape") {
                setOpen(false);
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

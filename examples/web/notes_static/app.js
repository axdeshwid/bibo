// Small front-end touches for the Bibo Notes demo.

document.querySelectorAll("form.js-delete").forEach((form) => {
    form.addEventListener("submit", (event) => {
        if (!window.confirm("Delete this note?")) {
            event.preventDefault();
        }
    });
});

const textarea = document.querySelector("textarea");
if (textarea) {
    const grow = () => {
        textarea.style.height = "auto";
        textarea.style.height = Math.max(textarea.scrollHeight, 192) + "px";
    };
    textarea.addEventListener("input", grow);
    grow();
}

window.addEventListener("keydown", (event) => {
    if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
        const search = document.getElementById("search");
        if (search) {
            event.preventDefault();
            search.focus();
        }
    }
});

// Static browser preview of the Bibo Notes website.
// The real app (examples/web/notes_site.bibo) uses templates, SQLite, sessions
// and server-side routing. This preview mirrors the UI in the browser with
// localStorage so visitors can click through it on GitHub Pages.

(function () {
    "use strict";

    const STORAGE_KEY = "bibo-notes-preview-v2";
    const app = document.getElementById("app");
    let flashMessage = "";
    let searchText = "";

    const seedNotes = [
        {
            id: 1,
            title: "Welcome to Bibo Notes",
            body: "This little website is written in Bibo. It uses templates, static CSS and JavaScript, SQLite for storage, sessions for flash messages and a small JSON API.\n\nCreate a note, search your notes or open a note to edit it.\n\nThis page is a static browser preview; the real version keeps your notes in a SQLite database.",
            created: "just now",
        },
        {
            id: 2,
            title: "Try the search",
            body: 'Search looks in both the title and the body. Type / anywhere on the page to jump to the search box.\n\nIn the real app the JSON API lives at /api/notes. Try GET /api/notes or POST /api/notes with JSON {"title": "API note", "body": "Hello"}.',
            created: "just now",
        },
    ];

    function loadNotes() {
        try {
            const raw = window.localStorage.getItem(STORAGE_KEY);
            if (raw) {
                const parsed = JSON.parse(raw);
                if (Array.isArray(parsed)) {
                    return parsed;
                }
            }
        } catch (error) {
            // localStorage may be unavailable; fall back to memory.
        }
        return seedNotes.map((note) => Object.assign({}, note));
    }

    let notes = loadNotes();

    function saveNotes() {
        try {
            window.localStorage.setItem(STORAGE_KEY, JSON.stringify(notes));
        } catch (error) {
            // Ignore storage errors in the preview.
        }
    }

    function escapeHtml(value) {
        return String(value)
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#x27;");
    }

    function nextId() {
        return notes.reduce((highest, note) => Math.max(highest, Number(note.id) || 0), 0) + 1;
    }

    function findNote(id) {
        return notes.find((note) => String(note.id) === String(id)) || null;
    }

    function route() {
        const raw = (window.location.hash || "#/").slice(1);
        const path = raw.split("?")[0] || "/";
        const match = path.match(/^\/notes\/([^/]+)(\/edit)?$/);
        if (match) {
            return { name: match[2] ? "edit" : "note", id: decodeURIComponent(match[1]) };
        }
        if (path === "/new") {
            return { name: "new" };
        }
        if (path === "/" || path === "") {
            return { name: "list" };
        }
        return { name: "missing", path };
    }

    function flashHtml() {
        if (!flashMessage) {
            return "";
        }
        const message = flashMessage;
        flashMessage = "";
        return '<div class="flash">' + escapeHtml(message) + "</div>";
    }

    function heroHtml() {
        return (
            '<section class="hero">' +
            "<div>" +
            '<p class="eyebrow">Bibo web demo</p>' +
            "<h1>Your notes, kept simple.</h1>" +
            '<p class="lead">A complete little notebook: SQLite storage, HTML templates, static files, sessions and flash messages, all written in Bibo.</p>' +
            "</div>" +
            "</section>"
        );
    }

    function renderList() {
        const query = searchText.trim().toLowerCase();
        const visible = notes
            .filter((note) => !query || note.title.toLowerCase().includes(query) || note.body.toLowerCase().includes(query))
            .sort((a, b) => Number(b.id) - Number(a.id));
        const total = visible.length;
        let cards = "";
        if (total > 0) {
            cards =
                '<div class="grid">' +
                visible
                    .map(
                        (note) =>
                            '<article class="card">' +
                            '<div class="card-top"><span class="badge">#' +
                            escapeHtml(note.id) +
                            "</span><time>" +
                            escapeHtml(note.created) +
                            "</time></div>" +
                            '<h2><a href="#/notes/' +
                            encodeURIComponent(note.id) +
                            '">' +
                            escapeHtml(note.title) +
                            "</a></h2>" +
                            '<p class="excerpt">' +
                            escapeHtml(note.body) +
                            "</p>" +
                            '<div class="card-actions"><a class="link" href="#/notes/' +
                            encodeURIComponent(note.id) +
                            '">Open note</a><a class="link muted" href="#/notes/' +
                            encodeURIComponent(note.id) +
                            '/edit">Edit</a></div>' +
                            "</article>"
                    )
                    .join("") +
                "</div>";
        } else {
            const message = query
                ? 'Nothing matched "' + escapeHtml(searchText) + '". Try another search or create a new note.'
                : "Create your first note to see it here.";
            cards =
                '<div class="empty">' +
                '<p class="eyebrow">Nothing here yet</p>' +
                "<h2>No notes found</h2>" +
                "<p>" +
                message +
                "</p>" +
                '<a class="button" href="#/new">New note</a>' +
                "</div>";
        }
        const clear = query ? '<a class="button ghost" href="#/" id="clear-search">Clear</a>' : "";
        app.innerHTML =
            flashHtml() +
            heroHtml() +
            '<form class="search" id="search-form">' +
            '<input id="search" name="q" value="' +
            escapeHtml(searchText) +
            '" placeholder="Search title or text..." aria-label="Search notes">' +
            '<button class="button" type="submit">Search</button>' +
            clear +
            "</form>" +
            cards +
            '<div class="stats" style="margin-top:1.2rem;min-width:0;display:inline-grid"><strong>' +
            total +
            "</strong><span>note" +
            (total === 1 ? "" : "s") +
            "</span></div>";

        const form = document.getElementById("search-form");
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            searchText = document.getElementById("search").value;
            render();
        });
        const clearButton = document.getElementById("clear-search");
        if (clearButton) {
            clearButton.addEventListener("click", (event) => {
                event.preventDefault();
                searchText = "";
                render();
            });
        }
    }

    function renderNote(id) {
        const note = findNote(id);
        if (!note) {
            renderMissing("#/notes/" + id);
            return;
        }
        app.innerHTML =
            flashHtml() +
            '<article class="panel note-view">' +
            '<p class="eyebrow">Note #' +
            escapeHtml(note.id) +
            ' <span class="dot">·</span> ' +
            escapeHtml(note.created) +
            "</p>" +
            "<h1>" +
            escapeHtml(note.title) +
            "</h1>" +
            '<div class="prose">' +
            escapeHtml(note.body) +
            "</div>" +
            '<div class="form-actions">' +
            '<a class="button" href="#/notes/' +
            encodeURIComponent(note.id) +
            '/edit">Edit note</a>' +
            '<form class="inline js-delete" method="post" action="/notes/' +
            encodeURIComponent(note.id) +
            '/delete">' +
            '<button class="button danger" type="submit">Delete</button>' +
            "</form>" +
            '<a class="button ghost" href="#/">Back to notes</a>' +
            "</div>" +
            "</article>";

        const deleteForm = app.querySelector("form.js-delete");
        deleteForm.addEventListener("submit", (event) => {
            event.preventDefault();
            if (!window.confirm("Delete this note?")) {
                return;
            }
            notes = notes.filter((item) => String(item.id) !== String(note.id));
            saveNotes();
            flashMessage = "Note deleted.";
            window.location.hash = "#/";
        });
    }

    function renderForm(note, heading, eyebrow, action, isNew) {
        app.innerHTML =
            flashHtml() +
            '<section class="panel">' +
            '<p class="eyebrow">' +
            escapeHtml(eyebrow) +
            "</p>" +
            "<h1>" +
            escapeHtml(heading) +
            "</h1>" +
            '<form method="post" action="' +
            escapeHtml(action) +
            '" class="note-form" id="note-form">' +
            "<label>Title" +
            '<input name="title" value="' +
            escapeHtml(note.title) +
            '" placeholder="A short title" maxlength="120" required>' +
            "</label>" +
            "<label>Body" +
            '<textarea name="body" rows="10" placeholder="Write your note...">' +
            escapeHtml(note.body) +
            "</textarea>" +
            "</label>" +
            '<div class="form-actions">' +
            '<button class="button" type="submit">Save note</button>' +
            '<a class="button ghost" href="#/">Cancel</a>' +
            "</div>" +
            "</form>" +
            "</section>";

        const form = document.getElementById("note-form");
        form.addEventListener("submit", (event) => {
            event.preventDefault();
            const title = form.elements.title.value.trim();
            const body = form.elements.body.value.trim();
            if (!title) {
                flashMessage = "Please add a title.";
                render();
                return;
            }
            if (isNew) {
                const newNote = {
                    id: nextId(),
                    title,
                    body,
                    created: new Date().toLocaleString(),
                };
                notes.push(newNote);
                saveNotes();
                flashMessage = "Note saved.";
                window.location.hash = "#/notes/" + encodeURIComponent(newNote.id);
            } else {
                note.title = title;
                note.body = body;
                saveNotes();
                flashMessage = "Note updated.";
                window.location.hash = "#/notes/" + encodeURIComponent(note.id);
            }
        });

        const textarea = form.querySelector("textarea");
        const grow = () => {
            textarea.style.height = "auto";
            textarea.style.height = Math.max(textarea.scrollHeight, 192) + "px";
        };
        textarea.addEventListener("input", grow);
        grow();
    }

    function renderMissing(path) {
        app.innerHTML =
            '<section class="empty">' +
            '<p class="eyebrow">404</p>' +
            "<h1>We could not find that page.</h1>" +
            "<p><code>" +
            escapeHtml(path) +
            "</code> does not exist in this notebook.</p>" +
            '<a class="button" href="#/">Back to notes</a>' +
            "</section>";
    }

    function render() {
        const current = route();
        if (current.name === "list") {
            renderList();
        } else if (current.name === "note") {
            renderNote(current.id);
        } else if (current.name === "new") {
            renderForm(
                { id: null, title: "", body: "" },
                "New note",
                "Create",
                "/notes",
                true
            );
        } else if (current.name === "edit") {
            const note = findNote(current.id);
            if (!note) {
                renderMissing("#/notes/" + current.id + "/edit");
            } else {
                renderForm(
                    note,
                    "Edit note",
                    "Update #" + note.id,
                    "/notes/" + note.id + "/edit",
                    false
                );
            }
        } else {
            renderMissing("#" + current.path);
        }
        window.scrollTo(0, 0);
    }

    window.addEventListener("hashchange", render);
    window.addEventListener("keydown", (event) => {
        if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
            const search = document.getElementById("search");
            if (search) {
                event.preventDefault();
                search.focus();
            }
        }
    });
    render();
})();

// Small interactions for the Bibo website: code tabs and copy buttons.

const turkishPage = (document.documentElement.lang || "en").toLowerCase().startsWith("tr");

document.querySelectorAll("[data-code-browser]").forEach((browser) => {
    const tabs = Array.from(browser.querySelectorAll(".code-tab"));
    const panes = Array.from(browser.querySelectorAll(".code-pane"));
    browser.querySelector(".code-tabs").setAttribute("role", "tablist");
    panes.forEach((pane) => {
        pane.setAttribute("role", "tabpanel");
        pane.setAttribute("aria-labelledby", "tab-" + pane.id);
        pane.querySelector("pre").tabIndex = 0;
    });
    tabs.forEach((tab, index) => {
        tab.id = "tab-" + tab.dataset.tab;
        tab.setAttribute("role", "tab");
        tab.setAttribute("aria-controls", tab.dataset.tab);
        tab.setAttribute("aria-selected", index === 0);
        tab.tabIndex = index === 0 ? 0 : -1;
        tab.addEventListener("keydown", (event) => {
            const next = {ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: tabs.length - 1}[event.key];
            if (typeof next !== "number") return;
            event.preventDefault();
            const selected = tabs[(next + tabs.length) % tabs.length];
            selected.focus();
            selected.click();
        });
        tab.addEventListener("click", () => {
            tabs.forEach((item) => {
                item.classList.toggle("active", item === tab);
                item.tabIndex = item === tab ? 0 : -1;
                item.setAttribute("aria-selected", item === tab);
            });
            panes.forEach((pane) => pane.classList.remove("active"));
            const target = browser.querySelector("#" + tab.dataset.tab);
            if (target) {
                target.classList.add("active");
            }
        });
    });
});

document.querySelectorAll("[data-copy]").forEach((button) => {
    const original = button.textContent;
    let restore;
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", async () => {
        const pane = button.closest(".code-pane") || button.closest(".snippet");
        const code = pane ? pane.querySelector("pre") : null;
        if (!code) {
            return;
        }
        const text = code.innerText;
        clearTimeout(restore);
        try {
            if (navigator.clipboard && window.isSecureContext) {
                await navigator.clipboard.writeText(text);
            } else {
                const area = document.createElement("textarea");
                area.value = text;
                area.style.position = "fixed";
                area.style.opacity = "0";
                document.body.appendChild(area);
                area.select();
                try {
                    if (!document.execCommand("copy")) throw new Error("Copy failed");
                } finally {
                    area.remove();
                    button.focus();
                }
            }
            button.textContent = turkishPage ? "Kopyalandı" : "Copied";
        } catch (error) {
            button.textContent = turkishPage ? "Kopyalanamadı" : "Copy failed";
        }
        restore = window.setTimeout(() => {
            button.textContent = original;
        }, 1400);
    });
});

document.querySelectorAll(".table-wrap").forEach((region) => {
    region.tabIndex = 0;
    region.setAttribute("role", "region");
    region.setAttribute("aria-label", turkishPage ? "Karşılaştırma tablosu" : "Comparison table");
});

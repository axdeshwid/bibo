// Small interactions for the Bibo website: code tabs and copy buttons.

const turkishPage = (document.documentElement.lang || "en").toLowerCase().startsWith("tr");

document.querySelectorAll("[data-code-browser]").forEach((browser) => {
    const tabs = Array.from(browser.querySelectorAll(".code-tab"));
    const panes = Array.from(browser.querySelectorAll(".code-pane"));
    tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
            tabs.forEach((item) => item.classList.remove("active"));
            panes.forEach((pane) => pane.classList.remove("active"));
            tab.classList.add("active");
            const target = browser.querySelector("#" + tab.dataset.tab);
            if (target) {
                target.classList.add("active");
            }
        });
    });
});

document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", async () => {
        const pane = button.closest(".code-pane") || button.closest(".snippet");
        const code = pane ? pane.querySelector("pre") : null;
        if (!code) {
            return;
        }
        const text = code.innerText;
        const original = button.textContent;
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
                document.execCommand("copy");
                area.remove();
            }
            button.textContent = turkishPage ? "Kopyalandı" : "Copied";
        } catch (error) {
            button.textContent = turkishPage ? "Kopyalanamadı" : "Copy failed";
        }
        window.setTimeout(() => {
            button.textContent = original;
        }, 1400);
    });
});

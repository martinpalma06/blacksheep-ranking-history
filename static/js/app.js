document.addEventListener("DOMContentLoaded", () => {
    const search = document.getElementById("search");
    const ladder = document.getElementById("ladder");
    const cards = [...document.querySelectorAll(".ranking-card")];

    document.querySelectorAll(".toggle-ranking").forEach((button) => {
        button.addEventListener("click", () => {
            const card = button.closest(".ranking-card");
            const panel = card.querySelector(".full-ranking");
            const opening = panel.hidden;

            panel.hidden = !opening;
            button.setAttribute("aria-expanded", String(opening));
            button.querySelector("span:first-child").textContent =
                opening ? "Ocultar ranking" : "Ver ranking completo";
            button.querySelector(".toggle-icon").textContent = opening ? "−" : "＋";
        });
    });

    function applyFilters() {
        const query = (search?.value || "").trim().toLowerCase();
        const selectedMode = ladder?.value || "";

        cards.forEach((card) => {
            const modeMatches = !selectedMode || card.dataset.ranking === selectedMode;
            card.hidden = !modeMatches;

            card.querySelectorAll(".preview-row").forEach((row) => {
                row.hidden = !row.dataset.name.includes(query);
            });

            const rows = [...card.querySelectorAll("tbody tr[data-name]")];
            let found = 0;
            rows.forEach((row) => {
                const visible = row.dataset.name.includes(query);
                row.hidden = !visible;
                if (visible) found++;
            });

            const panel = card.querySelector(".full-ranking");
            const button = card.querySelector(".toggle-ranking");

            if (query && modeMatches && found > 0) {
                panel.hidden = false;
                button.setAttribute("aria-expanded", "true");
                button.querySelector("span:first-child").textContent = "Ocultar ranking";
                button.querySelector(".toggle-icon").textContent = "−";
            } else if (!query) {
                panel.hidden = true;
                button.setAttribute("aria-expanded", "false");
                button.querySelector("span:first-child").textContent = "Ver ranking completo";
                button.querySelector(".toggle-icon").textContent = "＋";
            }
        });
    }

    search?.addEventListener("input", applyFilters);
    ladder?.addEventListener("change", applyFilters);
    applyFilters();
});
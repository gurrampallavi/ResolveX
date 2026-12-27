const modes = ["light", "dark", "auto"];
const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");

const icons = {
    light: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l2 2 M17 17l2 2 M5 19l2-2 M17 7l2-2"/>',

    dark: '<path d="M20.9 13.35A9 9 0 0 1 10.65 3.1 9 9 0 1 0 20.9 13.35Z"/>',

    auto: '<circle cx="12" cy="12" r="9"/><path d="M12 3v18" /><path d="M12 3a9 9 0 0 1 0 18Z" fill="currentColor"/>'
};

function applyTheme(mode) {
    const dark = mode === "dark" ||
        (mode === "auto" && systemTheme.matches);

    document.body.classList.toggle("dark-mode", dark);

    const btn = document.getElementById("themeToggle");

    if (btn) {
        btn.innerHTML = `<svg width="22" height="22"
            viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2"
            stroke-linecap="round">
            ${icons[mode]}
        </svg>`;

        btn.title = mode === "auto"
            ? "Automatic Mode"
            : mode === "dark"
            ? "Dark Mode"
            : "Light Mode";

        btn.setAttribute("aria-label", btn.title);
    }
}

function getTheme() {
    const saved = localStorage.getItem("theme");
    return modes.includes(saved) ? saved : "auto";
}

function toggleTheme() {
    const next = modes[
        (modes.indexOf(getTheme()) + 1) % modes.length
    ];

    localStorage.setItem("theme", next);
    applyTheme(next);
}

document.addEventListener("DOMContentLoaded", function () {
    applyTheme(getTheme());
});

systemTheme.addEventListener("change", function () {
    if (getTheme() === "auto") {
        applyTheme("auto");
    }
});
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const menus = document.querySelectorAll("[data-menu]");

    const closeMenu = (menu, restoreFocus = false) => {
        if (!menu) return;

        const button = menu.querySelector("[data-menu-button]");
        const panel = menu.querySelector("[data-menu-panel]");

        if (button) {
            button.setAttribute("aria-expanded", "false");
            if (button.classList.contains("hamburger-button")) {
                button.setAttribute("aria-label", "Open navigation menu");
            }
            if (restoreFocus) button.focus();
        }
        if (panel) panel.hidden = true;
    };

    const closeOtherMenus = (currentMenu) => {
        menus.forEach((menu) => {
            if (menu !== currentMenu) closeMenu(menu);
        });
    };

    menus.forEach((menu) => {
        const button = menu.querySelector("[data-menu-button]");
        const panel = menu.querySelector("[data-menu-panel]");

        if (!button || !panel) return;

        button.addEventListener("click", () => {
            const willOpen = button.getAttribute("aria-expanded") === "false";
            closeOtherMenus(menu);
            button.setAttribute("aria-expanded", String(willOpen));
            panel.hidden = !willOpen;
            if (button.classList.contains("hamburger-button")) {
                button.setAttribute("aria-label", willOpen ? "Close navigation menu" : "Open navigation menu");
            }
        });

        panel.querySelectorAll("a").forEach((link) => {
            link.addEventListener("click", () => closeMenu(menu));
        });

        menu.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && !panel.hidden) {
                event.preventDefault();
                closeMenu(menu, true);
            }
        });
    });

    document.addEventListener("click", (event) => {
        menus.forEach((menu) => {
            if (!menu.contains(event.target)) closeMenu(menu);
        });
    });
});

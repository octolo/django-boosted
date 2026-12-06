"use strict";

if (typeof JSContextMenu === "undefined") {
  console.error("django-boosted: js-contextmenu could not be loaded.");
} else {
  document.querySelectorAll(".object-tools").forEach((tools, index) => {
    const holder = tools.querySelector("[data-boost-dropdown-trigger]");
    const entries = Array.from(tools.querySelectorAll("[data-boost-dropdown-item]"));
    if (!holder || entries.length === 0) return;

    const trigger = holder.querySelector("button");
    const items = entries.map((entry) => {
      const link = entry.querySelector("a");
      if (!link) throw new Error("django-boosted: dropdown item has no link.");
      return { label: link.textContent.trim(), href: link.getAttribute("href") };
    });
    const menu = JSContextMenu.createContextMenu({ closeOnMouseLeave: false });
    menu.element.classList.add("boost-admin-actions-menu");
    menu.element.id = `boost-actions-menu-${index}`;
    trigger.setAttribute("aria-controls", menu.element.id);
    new MutationObserver(() => {
      trigger.setAttribute("aria-expanded", String(!menu.element.hidden));
    }).observe(menu.element, { attributes: true, attributeFilter: ["hidden"] });
    menu.attach(trigger, () => items, {
      openEvents: ["click"],
      position: "anchor",
      offset: 4,
      longPressMs: false
    });

    entries.forEach((entry) => { entry.hidden = true; });
    holder.hidden = false;
  });
}

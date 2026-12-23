"use strict";

if (typeof JSOverlay === "undefined") {
  console.error("django-boosted: js-overlay could not be loaded.");
} else {
  document.querySelectorAll(".object-tools").forEach((tools, toolsIndex) => {
    const holders = Array.from(tools.querySelectorAll("[data-boost-dropdown-trigger]"));
    const menus = [];
    holders.forEach((holder, groupIndex) => {
      const group = holder.getAttribute("data-boost-dropdown-group");
      const entries = Array.from(
        tools.querySelectorAll(
          `[data-boost-dropdown-item][data-boost-dropdown-group="${group}"]`
        )
      );
      if (entries.length === 0) return;

      const trigger = holder.querySelector("button");
      if (!trigger) return;
      const items = entries.map((entry) => {
        const link = entry.querySelector("a");
        if (!link) throw new Error("django-boosted: dropdown item has no link.");
        return { label: link.textContent.trim(), href: link.getAttribute("href") };
      });
      const menu = JSOverlay.createContextMenu({ closeOnMouseLeave: false });
      menu.element.classList.add("boost-admin-actions-menu");
      menu.element.id = `boost-actions-menu-${toolsIndex}-${groupIndex}`;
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
      trigger.addEventListener("click", () => {
        menus.forEach((otherMenu) => {
          if (otherMenu !== menu) otherMenu.close();
        });
      });
      menus.push(menu);

      entries.forEach((entry) => { entry.hidden = true; });
      holder.hidden = false;
    });
  });
}

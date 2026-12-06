document.addEventListener("DOMContentLoaded", async () => {
  const { apiFetch, loadSettings, renderMenuCard, el } = window.CornerCup;
  const grid = document.getElementById("featured-menu-grid");
  if (!grid) return;

  try {
    const [settings, items] = await Promise.all([
      loadSettings(),
      apiFetch("/api/v1/menu?featured=true"),
    ]);

    grid.replaceChildren();
    const visibleItems = (items || []).slice(0, 6);
    if (visibleItems.length === 0) {
      grid.appendChild(
        el("div", {
          className: "empty-state",
          style: "grid-column: 1 / -1;",
          textContent: "Featured dishes will appear here once enabled in the menu.",
        })
      );
      return;
    }

    visibleItems.forEach((item) => {
      grid.appendChild(renderMenuCard(item, settings.currency_symbol));
    });
  } catch (_err) {
    grid.replaceChildren(
      el("div", {
        className: "empty-state",
        style: "grid-column: 1 / -1;",
        textContent: "Unable to load featured menu items right now.",
      })
    );
  }
});

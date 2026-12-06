document.addEventListener("DOMContentLoaded", async () => {
  const { apiFetch, loadSettings, renderMenuCard, el } = window.CornerCup;

  const categoryBar = document.getElementById("category-filters");
  const menuGrid = document.getElementById("menu-grid");
  const searchInput = document.getElementById("menu-search");
  const vegCheckbox = document.getElementById("veg-only-toggle");
  const countLabel = document.getElementById("menu-results-count");

  let activeCategoryId = null;
  let searchTimer = null;
  let currencySymbol = "₹";

  async function fetchAndRenderMenu() {
    const params = new URLSearchParams();
    if (activeCategoryId !== null) params.set("category_id", String(activeCategoryId));
    if (vegCheckbox && vegCheckbox.checked) params.set("vegetarian", "true");
    if (searchInput && searchInput.value.trim()) params.set("search", searchInput.value.trim());

    const query = params.toString() ? `?${params.toString()}` : "";
    try {
      const items = await apiFetch(`/api/v1/menu${query}`);
      menuGrid.replaceChildren();

      if (countLabel) {
        countLabel.textContent = `${items.length} ${items.length === 1 ? "item" : "items"} shown`;
      }

      if (items.length === 0) {
        const resetBtn = el("button", {
          type: "button",
          className: "btn btn-soft btn-sm",
          textContent: "Reset filters",
        });
        resetBtn.addEventListener("click", () => {
          activeCategoryId = null;
          if (searchInput) searchInput.value = "";
          if (vegCheckbox) vegCheckbox.checked = false;
          updateCategoryPillStates();
          fetchAndRenderMenu();
        });

        const emptyBox = el("div", { className: "empty-state", style: "grid-column: 1 / -1;" }, [
          el("p", { textContent: "No dishes match your current filters." }),
          resetBtn,
        ]);
        menuGrid.appendChild(emptyBox);
        return;
      }

      items.forEach((item) => {
        menuGrid.appendChild(renderMenuCard(item, currencySymbol));
      });
    } catch (_err) {
      if (countLabel) countLabel.textContent = "";
      menuGrid.replaceChildren(
        el("div", {
          className: "empty-state",
          style: "grid-column: 1 / -1;",
          textContent: "Could not load the menu. Please refresh or try again shortly.",
        })
      );
    }
  }

  function updateCategoryPillStates() {
    if (!categoryBar) return;
    categoryBar.querySelectorAll("button").forEach((btn) => {
      const btnCat = btn.getAttribute("data-category-id");
      const isSelected = (activeCategoryId === null && btnCat === "all") || String(activeCategoryId) === btnCat;
      btn.classList.toggle("active", isSelected);
      btn.setAttribute("aria-pressed", isSelected ? "true" : "false");
    });
  }

  function renderCategoryPills(categories) {
    if (!categoryBar) return;
    categoryBar.replaceChildren();

    const makePill = (label, catId) => {
      const btn = el("button", {
        type: "button",
        className: "pill-btn",
        "data-category-id": catId === null ? "all" : String(catId),
        "aria-pressed": "false",
        textContent: label,
      });
      btn.addEventListener("click", () => {
        activeCategoryId = catId;
        updateCategoryPillStates();
        fetchAndRenderMenu();
      });
      return btn;
    };

    categoryBar.appendChild(makePill("All", null));
    categories.forEach((cat) => {
      categoryBar.appendChild(makePill(`${cat.name} (${cat.item_count})`, cat.id));
    });
    updateCategoryPillStates();
  }

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(fetchAndRenderMenu, 220);
    });
  }

  if (vegCheckbox) {
    vegCheckbox.addEventListener("change", fetchAndRenderMenu);
  }

  const settings = await loadSettings();
  currencySymbol = settings.currency_symbol || "₹";

  try {
    const categories = await apiFetch("/api/v1/menu/categories");
    renderCategoryPills(categories);
  } catch (_err) {
    renderCategoryPills([]);
  }

  await fetchAndRenderMenu();
});

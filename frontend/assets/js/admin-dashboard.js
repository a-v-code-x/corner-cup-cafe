document.addEventListener("DOMContentLoaded", async () => {
  const {
    apiFetch,
    el,
    formatPrice,
    buildWhatsAppUrl,
    loadSettings,
    hydrateSettingsIntoDom,
    resolveAssetUrl,
    getPageUrl,
  } = window.CornerCup;

  const toast = document.getElementById("admin-toast");
  const userChip = document.getElementById("admin-user-email");
  const logoutBtn = document.getElementById("logout-btn");

  let categoriesCache = [];
  let menuItemsCache = [];
  let currentSettings = null;
  let currentResFilter = "";
  let currentMenuCatFilter = "";

  function showToast(type, message) {
    if (!toast) return;
    toast.className = `alert ${type === "error" ? "alert-error" : "alert-success"}`;
    toast.textContent = message;
    toast.hidden = false;
    window.setTimeout(() => {
      toast.hidden = true;
    }, 4000);
  }

  // Verify admin session first
  try {
    const profile = await apiFetch("/api/v1/admin/me");
    if (userChip) userChip.textContent = profile.email;
  } catch (_err) {
    window.location.href = getPageUrl("/admin/login");
    return;
  }

  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      try {
        await apiFetch("/api/v1/auth/logout", { method: "POST" });
      } finally {
        window.location.href = getPageUrl("/admin/login");
      }
    });
  }

  // Tab switching
  const tabBtns = document.querySelectorAll(".tab-btn");
  const tabPanels = document.querySelectorAll(".tab-panel");
  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.getAttribute("data-tab");
      tabBtns.forEach((b) => b.classList.toggle("active", b === btn));
      tabPanels.forEach((panel) => {
        panel.hidden = panel.id !== `tab-${target}`;
      });
    });
  });

  async function refreshSummary() {
    const summary = await apiFetch("/api/v1/admin/dashboard");
    document.getElementById("stat-menu-items").textContent = String(summary.menu_items_count);
    document.getElementById("stat-pending-res").textContent = String(summary.pending_reservations_count);
    document.getElementById("stat-confirmed-res").textContent = String(summary.confirmed_reservations_count);
    document.getElementById("stat-unread-msg").textContent = String(summary.unread_messages_count);
  }

  // --- Reservations ---
  async function loadReservations() {
    const query = currentResFilter ? `?status=${encodeURIComponent(currentResFilter)}` : "";
    const rows = await apiFetch(`/api/v1/admin/reservations${query}`);
    const tbody = document.getElementById("reservations-tbody");
    tbody.replaceChildren();

    if (rows.length === 0) {
      tbody.appendChild(
        el("tr", {}, [el("td", { colspan: 6, textContent: "No reservations matching this filter." })])
      );
      return;
    }

    rows.forEach((res) => {
      const statusPill = el("span", {
        className: `status-pill status-${res.status}`,
        textContent: res.status,
      });

      const makeStatusBtn = (label, nextStatus, cls = "") => {
        const b = el("button", {
          type: "button",
          className: `btn-xs ${cls}`,
          textContent: label,
        });
        b.addEventListener("click", async () => {
          try {
            await apiFetch(`/api/v1/admin/reservations/${res.id}`, {
              method: "PATCH",
              body: JSON.stringify({ status: nextStatus }),
            });
            showToast("success", `Reservation #${res.id} marked ${nextStatus}.`);
            await Promise.all([loadReservations(), refreshSummary()]);
          } catch (err) {
            showToast("error", err.message);
          }
        });
        return b;
      };

      const actions = [];
      if (res.status !== "confirmed") actions.push(makeStatusBtn("Confirm", "confirmed", "success"));
      if (res.status !== "rejected") actions.push(makeStatusBtn("Reject", "rejected", "danger"));
      if (res.status !== "completed") actions.push(makeStatusBtn("Complete", "completed"));

      const waLink = el("a", {
        className: "btn-xs",
        href: buildWhatsAppUrl(
          res.phone,
          `Hello ${res.customer_name}, regarding your table request for ${res.reservation_date} at ${res.reservation_time}...`
        ),
        target: "_blank",
        rel: "noopener noreferrer",
        textContent: "WhatsApp",
      });
      actions.push(waLink);

      const tr = el("tr", {}, [
        el("td", {}, [
          el("strong", { textContent: res.customer_name }),
          el("div", { className: "field-hint", textContent: `${res.phone}${res.email ? ` · ${res.email}` : ""}` }),
        ]),
        el("td", { textContent: `${res.reservation_date} · ${String(res.reservation_time).slice(0, 5)}` }),
        el("td", { textContent: `${res.guest_count} guests` }),
        el("td", { textContent: res.special_request || "—" }),
        el("td", {}, [statusPill]),
        el("td", {}, [el("div", { className: "action-group" }, actions)]),
      ]);
      tbody.appendChild(tr);
    });
  }

  document.getElementById("res-status-filters").querySelectorAll("button").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentResFilter = btn.getAttribute("data-res-status") || "";
      document.getElementById("res-status-filters").querySelectorAll("button").forEach((b) => {
        b.classList.toggle("active", b === btn);
      });
      loadReservations();
    });
  });

  // --- Categories ---
  async function loadCategories() {
    categoriesCache = await apiFetch("/api/v1/admin/categories");
    const tbody = document.getElementById("categories-tbody");
    const menuCatSelect = document.getElementById("admin-menu-cat-filter");
    const modalCatSelect = document.getElementById("item-category");

    tbody.replaceChildren();
    if (menuCatSelect) {
      const prev = menuCatSelect.value;
      menuCatSelect.replaceChildren(el("option", { value: "", textContent: "All Categories" }));
      categoriesCache.forEach((cat) => {
        menuCatSelect.appendChild(el("option", { value: String(cat.id), textContent: cat.name }));
      });
      menuCatSelect.value = prev;
    }

    if (modalCatSelect) {
      modalCatSelect.replaceChildren();
      categoriesCache.forEach((cat) => {
        modalCatSelect.appendChild(el("option", { value: String(cat.id), textContent: cat.name }));
      });
    }

    categoriesCache.forEach((cat) => {
      const toggleBtn = el("button", {
        type: "button",
        className: "btn-xs",
        textContent: cat.is_active ? "Hide" : "Activate",
      });
      toggleBtn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/v1/admin/categories/${cat.id}`, {
            method: "PATCH",
            body: JSON.stringify({ is_active: !cat.is_active }),
          });
          await Promise.all([loadCategories(), loadMenuItems(), refreshSummary()]);
          showToast("success", `Category "${cat.name}" updated.`);
        } catch (err) {
          showToast("error", err.message);
        }
      });

      const delBtn = el("button", {
        type: "button",
        className: "btn-xs danger",
        textContent: "Delete",
      });
      delBtn.addEventListener("click", async () => {
        if (!window.confirm(`Delete category "${cat.name}"?`)) return;
        try {
          await apiFetch(`/api/v1/admin/categories/${cat.id}`, { method: "DELETE" });
          await Promise.all([loadCategories(), refreshSummary()]);
          showToast("success", `Category "${cat.name}" deleted.`);
        } catch (err) {
          showToast("error", err.message);
        }
      });

      tbody.appendChild(
        el("tr", {}, [
          el("td", {}, [el("strong", { textContent: cat.name })]),
          el("td", { textContent: String(cat.display_order) }),
          el("td", { textContent: String(cat.item_count) }),
          el("td", {}, [
            el("span", {
              className: `status-pill ${cat.is_active ? "status-available" : "status-hidden"}`,
              textContent: cat.is_active ? "Active" : "Hidden",
            }),
          ]),
          el("td", {}, [el("div", { className: "action-group" }, [toggleBtn, delBtn])]),
        ])
      );
    });
  }

  document.getElementById("add-category-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const nameInput = document.getElementById("new-cat-name");
    const orderInput = document.getElementById("new-cat-order");
    try {
      await apiFetch("/api/v1/admin/categories", {
        method: "POST",
        body: JSON.stringify({
          name: nameInput.value.trim(),
          display_order: Number(orderInput.value || 0),
          is_active: true,
        }),
      });
      nameInput.value = "";
      await Promise.all([loadCategories(), refreshSummary()]);
      showToast("success", "Category created.");
    } catch (err) {
      showToast("error", err.message);
    }
  });

  // --- Menu Items ---
  const itemModal = document.getElementById("item-modal");
  const itemForm = document.getElementById("item-form");

  function openItemModal(item = null) {
    document.getElementById("item-modal-title").textContent = item ? "Edit Menu Item" : "Add Menu Item";
    document.getElementById("item-id").value = item ? String(item.id) : "";
    document.getElementById("item-name").value = item ? item.name : "";
    document.getElementById("item-category").value = item
      ? String(item.category_id)
      : (categoriesCache[0] ? String(categoriesCache[0].id) : "");
    document.getElementById("item-price").value = item ? String(item.price) : "";
    document.getElementById("item-order").value = item ? String(item.display_order) : "1";
    document.getElementById("item-desc").value = item ? item.description : "";
    document.getElementById("item-image-url").value = item ? (item.image_url || "") : "";
    document.getElementById("item-image-file").value = "";
    document.getElementById("item-veg").checked = item ? item.is_vegetarian : true;
    document.getElementById("item-featured").checked = item ? item.is_featured : false;
    document.getElementById("item-available").checked = item ? item.is_available : true;

    if (typeof itemModal.showModal === "function") itemModal.showModal();
  }

  document.getElementById("add-item-btn").addEventListener("click", () => openItemModal(null));
  document.getElementById("item-modal-close").addEventListener("click", () => itemModal.close());
  document.getElementById("item-cancel-btn").addEventListener("click", () => itemModal.close());

  document.getElementById("admin-menu-cat-filter").addEventListener("change", (e) => {
    currentMenuCatFilter = e.target.value;
    loadMenuItems();
  });

  itemForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const idVal = document.getElementById("item-id").value;
    const fileInput = document.getElementById("item-image-file");
    let imageUrl = document.getElementById("item-image-url").value.trim() || null;

    try {
      if (fileInput.files && fileInput.files[0]) {
        const fd = new FormData();
        fd.append("file", fileInput.files[0]);
        const uploaded = await apiFetch("/api/v1/admin/upload-image", {
          method: "POST",
          body: fd,
        });
        imageUrl = uploaded.image_url;
      }

      const payload = {
        name: document.getElementById("item-name").value.trim(),
        category_id: Number(document.getElementById("item-category").value),
        price: Number(document.getElementById("item-price").value),
        display_order: Number(document.getElementById("item-order").value || 0),
        description: document.getElementById("item-desc").value.trim(),
        image_url: imageUrl,
        is_vegetarian: document.getElementById("item-veg").checked,
        is_featured: document.getElementById("item-featured").checked,
        is_available: document.getElementById("item-available").checked,
      };

      if (idVal) {
        await apiFetch(`/api/v1/admin/menu/${idVal}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        showToast("success", "Menu item updated.");
      } else {
        await apiFetch("/api/v1/admin/menu", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        showToast("success", "Menu item added.");
      }
      itemModal.close();
      await Promise.all([loadMenuItems(), loadCategories(), refreshSummary()]);
    } catch (err) {
      showToast("error", err.message);
    }
  });

  async function loadMenuItems() {
    const query = currentMenuCatFilter ? `?category_id=${encodeURIComponent(currentMenuCatFilter)}` : "";
    menuItemsCache = await apiFetch(`/api/v1/admin/menu${query}`);
    const tbody = document.getElementById("menu-tbody");
    tbody.replaceChildren();

    const symbol = currentSettings?.currency_symbol || "₹";

    if (menuItemsCache.length === 0) {
      tbody.appendChild(
        el("tr", {}, [el("td", { colspan: 5, textContent: "No menu items found." })])
      );
      return;
    }

    menuItemsCache.forEach((item) => {
      const thumb = el("img", {
        className: "item-thumb",
        src: resolveAssetUrl(item.image_url || "/assets/images/coffee-latte.svg"),
        alt: item.name,
      });

      const toggleAvailBtn = el("button", {
        type: "button",
        className: "btn-xs",
        textContent: item.is_available ? "Hide" : "Show",
      });
      toggleAvailBtn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/v1/admin/menu/${item.id}`, {
            method: "PATCH",
            body: JSON.stringify({ is_available: !item.is_available }),
          });
          await Promise.all([loadMenuItems(), refreshSummary()]);
          showToast("success", `"${item.name}" is now ${item.is_available ? "hidden" : "visible"}.`);
        } catch (err) {
          showToast("error", err.message);
        }
      });

      const editBtn = el("button", { type: "button", className: "btn-xs primary", textContent: "Edit" });
      editBtn.addEventListener("click", () => openItemModal(item));

      const deleteBtn = el("button", { type: "button", className: "btn-xs danger", textContent: "Delete" });
      deleteBtn.addEventListener("click", async () => {
        if (!window.confirm(`Permanently delete "${item.name}"?`)) return;
        try {
          await apiFetch(`/api/v1/admin/menu/${item.id}`, { method: "DELETE" });
          await Promise.all([loadMenuItems(), loadCategories(), refreshSummary()]);
          showToast("success", `"${item.name}" deleted.`);
        } catch (err) {
          showToast("error", err.message);
        }
      });

      const tags = [
        el("span", {
          className: `status-pill ${item.is_available ? "status-available" : "status-hidden"}`,
          textContent: item.is_available ? "Visible" : "Hidden",
        }),
      ];
      if (item.is_featured) {
        tags.push(el("span", { className: "status-pill status-pending", textContent: "Featured" }));
      }

      tbody.appendChild(
        el("tr", {}, [
          el("td", {}, [
            el("div", { style: "display:flex; align-items:center; gap:0.75rem;" }, [
              thumb,
              el("div", {}, [
                el("strong", { textContent: item.name }),
                el("div", { className: "field-hint", textContent: (item.description || "").slice(0, 68) }),
              ]),
            ]),
          ]),
          el("td", { textContent: item.category_name || "—" }),
          el("td", { textContent: formatPrice(item.price, symbol) }),
          el("td", {}, [el("div", { className: "action-group" }, tags)]),
          el("td", {}, [el("div", { className: "action-group" }, [editBtn, toggleAvailBtn, deleteBtn])]),
        ])
      );
    });
  }

  // --- Messages ---
  async function loadMessages() {
    const msgs = await apiFetch("/api/v1/admin/messages");
    const container = document.getElementById("messages-list");
    container.replaceChildren();

    if (msgs.length === 0) {
      container.appendChild(el("div", { className: "empty-state", textContent: "No customer messages yet." }));
      return;
    }

    msgs.forEach((msg) => {
      const toggleReadBtn = el("button", {
        type: "button",
        className: "btn-xs",
        textContent: msg.is_read ? "Mark Unread" : "Mark Read",
      });
      toggleReadBtn.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/v1/admin/messages/${msg.id}`, {
            method: "PATCH",
            body: JSON.stringify({ is_read: !msg.is_read }),
          });
          await Promise.all([loadMessages(), refreshSummary()]);
        } catch (err) {
          showToast("error", err.message);
        }
      });

      const contactInfo = [msg.email, msg.phone].filter(Boolean).join(" · ") || "No contact info";
      const card = el("article", { className: `message-card ${msg.is_read ? "" : "unread"}` }, [
        el("div", { style: "display:flex; justify-content:space-between; gap:1rem; flex-wrap:wrap; margin-bottom:0.6rem;" }, [
          el("div", {}, [
            el("strong", { textContent: msg.name }),
            el("div", { className: "field-hint", textContent: contactInfo }),
          ]),
          el("div", { style: "display:flex; align-items:center; gap:0.5rem;" }, [
            el("span", {
              className: `status-pill ${msg.is_read ? "status-completed" : "status-pending"}`,
              textContent: msg.is_read ? "Read" : "Unread",
            }),
            toggleReadBtn,
          ]),
        ]),
        el("p", { style: "margin:0;", textContent: msg.message }),
      ]);
      container.appendChild(card);
    });
  }

  // --- Settings ---
  function hydrateSettingsForm(s) {
    document.getElementById("set-name").value = s.business_name;
    document.getElementById("set-currency").value = s.currency_symbol;
    document.getElementById("set-tagline").value = s.tagline;
    document.getElementById("set-address").value = s.address;
    document.getElementById("set-phone").value = s.phone;
    document.getElementById("set-whatsapp").value = s.whatsapp_number;
    document.getElementById("set-email").value = s.email;
    document.getElementById("set-map-url").value = s.map_url;
    document.getElementById("set-weekday-hours").value = s.opening_hours?.[0]?.hours || "8:00 AM – 10:00 PM";
    document.getElementById("set-weekend-hours").value = s.opening_hours?.[1]?.hours || "7:30 AM – 11:00 PM";
    document.getElementById("set-accent").value = s.theme_colors?.accent || "#B8502A";
    document.getElementById("set-bg").value = s.theme_colors?.background || "#FAF7F2";
    document.getElementById("set-is-demo").checked = Boolean(s.is_demo);
  }

  let selectedAccentHover = null;
  let selectedSecondary = null;

  document.querySelectorAll(".preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.getElementById("set-accent").value = btn.getAttribute("data-preset-accent");
      document.getElementById("set-bg").value = btn.getAttribute("data-preset-bg");
      selectedAccentHover = btn.getAttribute("data-preset-hover") || null;
      selectedSecondary = btn.getAttribute("data-preset-sec") || null;
    });
  });

  document.getElementById("settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const accent = document.getElementById("set-accent").value;
    const bg = document.getElementById("set-bg").value;
    const weekdayLabel = currentSettings?.opening_hours?.[0]?.days || "Monday – Friday";
    const weekendLabel = currentSettings?.opening_hours?.[1]?.days || "Saturday – Sunday";
    const payload = {
      business_name: document.getElementById("set-name").value.trim(),
      currency_symbol: document.getElementById("set-currency").value.trim(),
      tagline: document.getElementById("set-tagline").value.trim(),
      address: document.getElementById("set-address").value.trim(),
      phone: document.getElementById("set-phone").value.trim(),
      whatsapp_number: document.getElementById("set-whatsapp").value.trim(),
      email: document.getElementById("set-email").value.trim(),
      map_url: document.getElementById("set-map-url").value.trim(),
      opening_hours: [
        { days: weekdayLabel, hours: document.getElementById("set-weekday-hours").value.trim() },
        { days: weekendLabel, hours: document.getElementById("set-weekend-hours").value.trim() },
      ],
      theme_colors: {
        accent,
        accent_hover: selectedAccentHover || currentSettings?.theme_colors?.accent_hover || accent,
        background: bg,
        surface: currentSettings?.theme_colors?.surface || "#FFFFFF",
        text: currentSettings?.theme_colors?.text || "#231F1D",
        secondary: selectedSecondary || currentSettings?.theme_colors?.secondary || "#4E6B52",
      },
      is_demo: document.getElementById("set-is-demo").checked,
    };

    try {
      currentSettings = await apiFetch("/api/v1/admin/settings", {
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      hydrateSettingsIntoDom(currentSettings);
      await loadMenuItems();
      showToast("success", "Brand & site settings saved. Public pages now reflect your updates.");
    } catch (err) {
      showToast("error", err.message);
    }
  });

  currentSettings = await loadSettings();
  hydrateSettingsForm(currentSettings);
  await Promise.all([
    refreshSummary(),
    loadReservations(),
    loadCategories(),
    loadMenuItems(),
    loadMessages(),
  ]);
});

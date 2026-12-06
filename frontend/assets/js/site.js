/**
 * Shared site utilities: dynamic white-label settings hydration, safe DOM rendering,
 * WhatsApp link builder, navigation drawer, and reusable menu card builder.
 */

window.CornerCup = (() => {
  const DEFAULT_WA_TEXT = "Hello, I would like to know about your menu and seating.";

  const API_BASE = (() => {
    if (typeof window.CORNER_CUP_API_BASE === "string") {
      return window.CORNER_CUP_API_BASE.replace(/\/+$/, "");
    }
    const { protocol, hostname, port } = window.location;
    if ((hostname === "localhost" || hostname === "127.0.0.1") && port === "8001") {
      return `${protocol}//${hostname}:8000`;
    }
    return "";
  })();

  let cachedSettings = null;
  let settingsPromise = null;

  function resolveApiUrl(url) {
    if (API_BASE && typeof url === "string" && url.startsWith("/api/")) {
      return `${API_BASE}${url}`;
    }
    return url;
  }

  function resolveAssetUrl(url) {
    if (API_BASE && typeof url === "string" && url.startsWith("/uploads/")) {
      return `${API_BASE}${url}`;
    }
    return url;
  }

  function getPageUrl(path) {
    if (window.location.port === "8001" && typeof path === "string" && path !== "/") {
      if (!path.endsWith(".html") && !path.includes("?")) {
        return `${path}.html`;
      }
    }
    return path;
  }

  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [key, val] of Object.entries(attrs)) {
      if (val === undefined || val === null) continue;
      if (key === "className") {
        node.className = val;
      } else if (key === "textContent") {
        node.textContent = val;
      } else if (key.startsWith("data-")) {
        node.setAttribute(key, val);
      } else if (key === "hidden") {
        node.hidden = Boolean(val);
      } else {
        node.setAttribute(key, String(val));
      }
    }
    for (const child of children) {
      if (child === null || child === undefined) continue;
      node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    }
    return node;
  }

  async function apiFetch(url, options = {}) {
    const { headers: customHeaders = {}, ...restOptions } = options;
    const isFormData = restOptions.body instanceof FormData;
    const config = {
      credentials: "include",
      ...restOptions,
      headers: {
        ...(isFormData ? {} : { "Content-Type": "application/json" }),
        ...customHeaders,
      },
    };

    const response = await fetch(resolveApiUrl(url), config);
    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      data = await response.json();
    }

    if (!response.ok) {
      let message = "Something went wrong. Please try again.";
      if (data && typeof data.detail === "string") {
        message = data.detail;
      } else if (data && Array.isArray(data.detail) && data.detail.length > 0) {
        message = data.detail.map((err) => err.msg || err.message).join("; ");
      }
      const error = new Error(message);
      error.status = response.status;
      error.payload = data;
      throw error;
    }

    return data;
  }

  function formatPrice(amount, currencySymbol = "₹") {
    const num = Number(amount);
    if (Number.isNaN(num)) return `${currencySymbol}0`;
    const formatted = Number.isInteger(num) ? num.toFixed(0) : num.toFixed(2);
    return `${currencySymbol}${formatted}`;
  }

  function buildWhatsAppUrl(rawNumber, message = DEFAULT_WA_TEXT) {
    const digits = String(rawNumber || "919876543210").replace(/\D/g, "");
    const encoded = encodeURIComponent(message);
    return `https://wa.me/${digits}?text=${encoded}`;
  }

  function applyThemeColors(colors) {
    if (!colors) return;
    const isPlace = document.documentElement.dataset.type === "place";
    const isLegacyDefault =
      (colors.accent || "").toUpperCase() === "#B8502A" &&
      (colors.background || "").toUpperCase() === "#FAF7F2";
    if (isPlace && isLegacyDefault) {
      return;
    }
    const root = document.documentElement.style;
    if (colors.accent) {
      root.setProperty("--color-accent", colors.accent);
      if (isPlace) {
        root.setProperty("--p-accent", colors.accent);
        root.setProperty("--p-action", colors.accent);
      }
    }
    if (colors.accent_hover) root.setProperty("--color-accent-hover", colors.accent_hover);
    if (colors.background) {
      root.setProperty("--color-bg", colors.background);
      if (isPlace) root.setProperty("--p-bg", colors.background);
    }
    if (colors.surface) root.setProperty("--color-surface", colors.surface);
    if (colors.text) root.setProperty("--color-text", colors.text);
    if (colors.secondary) root.setProperty("--color-secondary", colors.secondary);
  }

  function hydrateSettingsIntoDom(settings) {
    applyThemeColors(settings.theme_colors);

    document.querySelectorAll("[data-business-name]").forEach((node) => {
      node.textContent = settings.business_name;
    });
    document.querySelectorAll("[data-tagline]").forEach((node) => {
      node.textContent = settings.tagline;
    });
    document.querySelectorAll("[data-address]").forEach((node) => {
      node.textContent = settings.address;
    });
    document.querySelectorAll("[data-phone]").forEach((node) => {
      node.textContent = settings.phone;
      if (node.tagName === "A") {
        node.href = `tel:${settings.phone.replace(/[^\d+]/g, "")}`;
      }
    });
    document.querySelectorAll("[data-email]").forEach((node) => {
      node.textContent = settings.email;
      if (node.tagName === "A") {
        node.href = `mailto:${settings.email}`;
      }
    });
    document.querySelectorAll("[data-map-link]").forEach((node) => {
      node.href = settings.map_url || "#";
    });
    document.querySelectorAll("[data-whatsapp-link]").forEach((node) => {
      const msg = node.getAttribute("data-whatsapp-text") || DEFAULT_WA_TEXT;
      node.href = buildWhatsAppUrl(settings.whatsapp_number, msg);
    });
    document.querySelectorAll("[data-logo-img]").forEach((img) => {
      if (settings.logo_url) {
        img.src = resolveAssetUrl(settings.logo_url);
      }
    });

    const hoursContainers = document.querySelectorAll("[data-hours-list]");
    hoursContainers.forEach((list) => {
      list.replaceChildren();
      (settings.opening_hours || []).forEach((row) => {
        if (list.tagName === "DL") {
          list.appendChild(el("dt", { textContent: row.days }));
          list.appendChild(el("dd", { textContent: row.hours }));
        } else {
          const li = el("li", { className: "hours-row" }, [
            el("span", { textContent: row.days }),
            el("strong", { textContent: row.hours }),
          ]);
          list.appendChild(li);
        }
      });
    });

    const igLink = document.querySelector("[data-social-instagram]");
    if (igLink && settings.social_links?.instagram) {
      igLink.href = settings.social_links.instagram;
    }
    const fbLink = document.querySelector("[data-social-facebook]");
    if (fbLink && settings.social_links?.facebook) {
      fbLink.href = settings.social_links.facebook;
    }

    const demoRibbon = document.getElementById("demo-ribbon");
    if (demoRibbon) {
      demoRibbon.hidden = !settings.is_demo;
    }

    const pagePrefix = document.body.getAttribute("data-page-title");
    if (pagePrefix && settings.business_name && settings.business_name !== "The Corner Cup Café") {
      document.title = `${pagePrefix}: ${settings.business_name}`;
    }
  }

  async function loadSettings() {
    if (cachedSettings) {
      hydrateSettingsIntoDom(cachedSettings);
      return cachedSettings;
    }
    if (!settingsPromise) {
      settingsPromise = apiFetch("/api/v1/settings")
        .then((settings) => {
          cachedSettings = settings;
          hydrateSettingsIntoDom(settings);
          return settings;
        })
        .catch(() => ({
          business_name: "The Corner Cup Café",
          currency_symbol: "₹",
          whatsapp_number: "919876543210",
        }))
        .finally(() => {
          settingsPromise = null;
        });
    }
    return settingsPromise;
  }

  function renderMenuCard(item, currencySymbol = "₹") {
    const tags = [];
    if (item.is_featured) {
      tags.push(el("span", { textContent: "House pick" }));
    }
    if (item.is_vegetarian) {
      tags.push(el("span", { textContent: "Vegetarian" }));
    }

    const imageSrc = resolveAssetUrl(item.image_url || "/assets/images/coffee-latte.svg");
    const imgEl = el("img", {
      src: imageSrc,
      alt: `${item.name} — ${item.category_name || "Menu item"}`,
      loading: "lazy",
      decoding: "async",
    });

    const media = el("div", { className: "menu-card-media" }, [imgEl]);

    return el("article", { className: "menu-card" }, [
      media,
      item.category_name
        ? el("div", { className: "menu-card-cat", textContent: item.category_name })
        : null,
      el("div", { className: "menu-card-top" }, [
        el("h3", { className: "menu-card-title", textContent: item.name }),
        el("span", { className: "menu-card-price", textContent: formatPrice(item.price, currencySymbol) }),
      ]),
      el("p", {
        className: "menu-card-desc",
        textContent: item.description || "Prepared to order.",
      }),
      tags.length ? el("div", { className: "menu-card-tags" }, tags) : null,
    ]);
  }

  function initNavigation() {
    const toggle = document.getElementById("mobile-nav-toggle");
    const navList = document.getElementById("primary-nav-list");
    if (!toggle || !navList) return;

    const closeNav = () => {
      navList.classList.remove("open");
      toggle.setAttribute("aria-expanded", "false");
    };

    toggle.addEventListener("click", () => {
      const isOpen = navList.classList.toggle("open");
      toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && navList.classList.contains("open")) {
        closeNav();
        toggle.focus();
      }
    });
  }

  return {
    el,
    apiFetch,
    formatPrice,
    buildWhatsAppUrl,
    loadSettings,
    hydrateSettingsIntoDom,
    resolveAssetUrl,
    getPageUrl,
    renderMenuCard,
    initNavigation,
  };
})();

document.addEventListener("DOMContentLoaded", () => {
  window.CornerCup.initNavigation();
  window.CornerCup.loadSettings();
});

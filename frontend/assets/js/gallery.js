document.addEventListener("DOMContentLoaded", () => {
  const { el } = window.CornerCup;

  const GALLERY_ITEMS = [
    {
      src: "/assets/images/hero-cafe.svg",
      category: "ambience",
      caption: "Morning Sunlight Across Our Corner Window Seating",
      alt: "Sunlit café interior with tall arched windows, wooden tables, olive tree, and pour-over bar",
    },
    {
      src: "/assets/images/coffee-latte.svg",
      category: "coffee",
      caption: "House Velvety Flat White — Single-Origin Arabica",
      alt: "Ceramic cup of flat white coffee with rosetta latte art on saucer with brass spoon",
    },
    {
      src: "/assets/images/about-barista-craft.svg",
      category: "coffee",
      caption: "Hand-Poured V60 Filter Service at the Timber Counter",
      alt: "Gooseneck copper kettle pouring hot water into ceramic V60 dripper over glass carafe",
    },
    {
      src: "/assets/images/tea-spiced-chai.svg",
      category: "coffee",
      caption: "Small-Batch Cardamom & Ginger Masala Chai",
      alt: "Stoneware mug of steaming spiced masala chai beside cinnamon stick and star anise",
    },
    {
      src: "/assets/images/starter-sourdough-toast.svg",
      category: "kitchen",
      caption: "48-Hour Country Sourdough & Avocado Tartine",
      alt: "Grilled sourdough toast with smashed avocado, poached egg, ricotta, and microgreens",
    },
    {
      src: "/assets/images/main-mushroom-pasta.svg",
      category: "kitchen",
      caption: "Wild Mushroom & Fresh Thyme Tagliatelle",
      alt: "Shallow stoneware bowl of creamy mushroom tagliatelle pasta garnished with fresh thyme",
    },
    {
      src: "/assets/images/dessert-croissant-tart.svg",
      category: "kitchen",
      caption: "Cultured Butter Croissants & Almond Fig Tart",
      alt: "Flaky butter croissant and caramelized fig almond tart arranged on marble pastry board",
    },
    {
      src: "/assets/images/beverage-iced-tonic.svg",
      category: "coffee",
      caption: "Valencia Orange Espresso Tonic with Rosemary",
      alt: "Tall ribbed glass of iced orange espresso tonic garnished with citrus wheel and rosemary",
    },
  ];

  const grid = document.getElementById("gallery-grid");
  const filterBar = document.getElementById("gallery-filters");
  const dialog = document.getElementById("gallery-lightbox");
  const lightboxImg = document.getElementById("lightbox-img");
  const lightboxCaption = document.getElementById("lightbox-caption");
  const closeBtn = document.getElementById("lightbox-close");

  let activeFilter = "all";

  function openLightbox(item) {
    if (!dialog || !lightboxImg || !lightboxCaption) return;
    lightboxImg.src = item.src;
    lightboxImg.alt = item.alt;
    lightboxCaption.textContent = item.caption;
    if (typeof dialog.showModal === "function") {
      dialog.showModal();
    } else {
      dialog.setAttribute("open", "true");
    }
  }

  function renderGallery() {
    if (!grid) return;
    grid.replaceChildren();
    const filtered = activeFilter === "all"
      ? GALLERY_ITEMS
      : GALLERY_ITEMS.filter((item) => item.category === activeFilter);

    filtered.forEach((item) => {
      const tile = el("button", {
        type: "button",
        className: "gallery-tile",
        "aria-label": `Enlarge image: ${item.caption}`,
      }, [
        el("img", { src: item.src, alt: item.alt, loading: "lazy" }),
        el("div", { className: "gallery-tile-caption", textContent: item.caption }),
      ]);
      tile.addEventListener("click", () => openLightbox(item));
      grid.appendChild(tile);
    });
  }

  if (filterBar) {
    filterBar.querySelectorAll("button").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeFilter = btn.getAttribute("data-filter") || "all";
        filterBar.querySelectorAll("button").forEach((b) => {
          const active = b === btn;
          b.classList.toggle("active", active);
          b.setAttribute("aria-pressed", active ? "true" : "false");
        });
        renderGallery();
      });
    });
  }

  if (closeBtn && dialog) {
    closeBtn.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (e) => {
      if (e.target === dialog) dialog.close();
    });
  }

  renderGallery();
});

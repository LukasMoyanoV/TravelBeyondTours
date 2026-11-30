
(() => {
  "use strict";

  const grid = document.getElementById("api-tour-grid");
  const status = document.getElementById("catalog-status");
  const retry = document.getElementById("catalog-retry");
  const languagePicker = document.getElementById("language-picker");

  if (!grid || !status || !retry) return;

  let tours = [];
  let catalogState = "loading";

  function translate(key) {
    const language = document.documentElement.lang || "en";
    const translations = window.travelTranslations;

    return (
      translations[language]?.[key] ||
      translations.en[key] ||
      key
    );
  }

  function createElement(tag, className, content) {
    const element = document.createElement(tag);

    if (className) {
      element.className = className;
    }

    if (content !== undefined && content !== null) {
      element.textContent = content;
    }

    return element;
  }

  const destinationImages = {
    "patagonia": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/ac/Perito_Moreno_Argentina.jpg/1280px-Perito_Moreno_Argentina.jpg",
      author: "Sionvalais",
      license: "CC BY-SA 3.0",
      source: "Perito_Moreno_Argentina.jpg"
    },

    "atacama": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/1a/Valle_de_la_Luna,_San_Pedro_de_Atacama,_Chile,_2016-02-01,_DD_182-184_HDR.JPG/1280px-Valle_de_la_Luna,_San_Pedro_de_Atacama,_Chile,_2016-02-01,_DD_182-184_HDR.JPG",
      author: "Diego Delso (delso.photo)",
      license: "CC BY-SA 4.0",
      source: "Valle_de_la_Luna,_San_Pedro_de_Atacama,_Chile,_2016-02-01,_DD_182-184_HDR.JPG"
    },

    "chiloe": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/a/aa/Palafitos_Chiloe.jpg/1280px-Palafitos_Chiloe.jpg",
      author: "Cplandco",
      license: "CC BY-SA 4.0",
      source: "Palafitos_Chiloe.jpg"
    },

    "uyuni": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/45/Bolivia_-_Salar_de_Uyuni_01.jpg/1280px-Bolivia_-_Salar_de_Uyuni_01.jpg",
      author: "P. Hughes",
      license: "CC BY 4.0",
      source: "Bolivia_-_Salar_de_Uyuni_01.jpg"
    },

    "cusco": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c2/Cusco_Plaza_de_Armas.jpg/1280px-Cusco_Plaza_de_Armas.jpg",
      author: "Sucram Yef",
      license: "CC BY 2.0",
      source: "Cusco_Plaza_de_Armas.jpg"
    },

    "iguazu": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/79/Cataratas_do_Iguaçu,_Iguazu_Falls.jpg/1280px-Cataratas_do_Iguaçu,_Iguazu_Falls.jpg",
      author: "Gruhh",
      license: "CC BY-SA 4.0",
      source: "Cataratas_do_Iguaçu,_Iguazu_Falls.jpg"
    },

    "torres del paine": {
      url: "https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0d/Torres_del_Paine_and_glacier_lake.jpg/1280px-Torres_del_Paine_and_glacier_lake.jpg",
      author: "ThartmannWiki",
      license: "CC BY-SA 4.0",
      source: "Torres_del_Paine_and_glacier_lake.jpg"
    }
  };

  function normalizeDestination(destination) {
    return String(destination || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .trim()
      .toLowerCase();
  }

  function createTourImage(tour) {
    const figure = createElement(
      "figure",
      "catalog-media"
    );

    const key = normalizeDestination(tour.destination);

    const photo = Object.hasOwn(destinationImages, key)
      ? destinationImages[key]
      : null;

    const placeholder = createElement(
      "div",
      "catalog-image-placeholder",
      translate("catalogImageUnavailable")
    );

    if (!photo) {
      figure.append(placeholder);
      return figure;
    }

    const image = document.createElement("img");

    image.className = "catalog-image";
    image.alt = tour.destination;
    image.loading = "lazy";
    image.decoding = "async";
    image.referrerPolicy = "no-referrer";
    image.width = 1280;
    image.height = 720;

    const credit = createElement(
      "figcaption",
      "catalog-image-credit"
    );

    const source = document.createElement("a");

    source.href =
      "https://commons.wikimedia.org/wiki/File:" +
      encodeURIComponent(photo.source);

    source.target = "_blank";
    source.rel = "noopener noreferrer";
    source.textContent = photo.author;

    const license = document.createElement("a");

    const licensePaths = {
      "CC BY 2.0": "by/2.0/",
      "CC BY 4.0": "by/4.0/",
      "CC BY-SA 2.0": "by-sa/2.0/",
      "CC BY-SA 3.0": "by-sa/3.0/",
      "CC BY-SA 4.0": "by-sa/4.0/"
    };

    license.href =
      "https://creativecommons.org/licenses/" +
      licensePaths[photo.license];

    license.target = "_blank";
    license.rel = "noopener noreferrer";
    license.textContent = photo.license;

    credit.append(
      source,
      " · ",
      license,
      " · ",
      translate("catalogReferencePhoto")
    );

    image.addEventListener("error", () => {
      figure.replaceChildren(placeholder);
    }, { once: true });

    // Load photograph directly from its URL
    image.src = photo.url;

    figure.append(image, credit);

    return figure;
  }

  function createTourCard(tour) {
    const language = document.documentElement.lang || "en";
    const copy = tour.translations?.[language];
    const displayName = copy?.name || tour.name;
    const displayDescription = copy?.description || tour.description;
    const categoryKey = {Nature: "catalogNature", Adventure: "catalogAdventure", Culture: "catalogCulture"}[tour.category];
    const card = createElement("article", "catalog-card");

    // Card heading
    const header = createElement("div", "catalog-card-header");

    const destination = createElement(
      "span",
      "catalog-destination",
      tour.destination
    );

    const category = createElement(
      "span",
      "catalog-category",
      categoryKey ? translate(categoryKey) : (tour.category || translate("catalogExperience"))
    );

    header.append(destination, category);

    // Card content
    const body = createElement("div", "catalog-card-body");

    const title = createElement(
      "h3",
      "catalog-card-title",
      displayName
    );

    const description = createElement(
      "p",
      "catalog-card-description",
      displayDescription || translate("catalogNoDescription")
    );

    body.append(title, description);

    // Tour information
    const information = createElement(
      "div",
      "catalog-information"
    );

    if (Number.isInteger(tour.duration_days) &&
        tour.duration_days > 0) {

      const duration = createElement(
        "span",
        "catalog-duration",
        `${tour.duration_days} ${
          translate(tour.duration_days === 1
            ? "catalogDay"
            : "days")
        }`
      );

      information.append(duration);
    }

    const price = createElement(
      "span",
      "catalog-price",
      translate("priceOnRequest")
    );

    information.append(price);

    // Demo tariff warning
    if (tour.price_is_demo === true) {
      const demo = createElement(
        "span",
        "catalog-demo",
        translate("catalogDemoTariff")
      );

      information.append(demo);
    }

    // Inquiry button
    const button = createElement(
      "button",
      "button button-teal catalog-button",
      translate("catalogInquire")
    );

    button.type = "button";
    button.dataset.inquireTour = tour.name;
    button.dataset.inquireLabel = displayName;
    button.dataset.tourId = String(tour.id);

    const detailLink = createElement("a", "button catalog-detail-link", translate("tourDetail"));
    detailLink.href = `/tour.html?id=${encodeURIComponent(tour.id)}&lang=${encodeURIComponent(language)}`;
    body.append(information, detailLink, button);
    card.append(
      createTourImage(tour),
      header,
      body
    );

    return card;
  }

  function renderCatalog() {
    grid.replaceChildren();

    grid.setAttribute(
      "aria-busy",
      String(catalogState === "loading")
    );

    retry.hidden = catalogState !== "error";
    retry.disabled = catalogState === "loading";

    if (catalogState === "loading") {
      status.textContent = translate("catalogLoading");
      return;
    }

    if (catalogState === "error") {
      status.textContent = translate("catalogError");
      return;
    }

    if (tours.length === 0) {
      status.textContent = translate("catalogEmpty");
      return;
    }

    status.textContent = translate(
      tours.length === 1
        ? "catalogCountSingle"
        : "catalogCount"
    ).replace("{count}", String(tours.length));

    const fragment = document.createDocumentFragment();

    tours.forEach((tour) => {
      fragment.append(createTourCard(tour));
    });

    grid.append(fragment);
  }

  async function loadCatalog() {
    catalogState = "loading";
    renderCatalog();

    const controller = new AbortController();

    const timeout = setTimeout(() => {
      controller.abort();
    }, 10000);

    try {
      const response = await fetch("/api/tours", {
        method: "GET",
        headers: {
          Accept: "application/json"
        },
        cache: "no-store",
        signal: controller.signal
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const payload = await response.json();

      if (!Array.isArray(payload)) {
        throw new Error("Invalid catalog response");
      }

      if (!payload.every((tour) =>
        tour &&
        Number.isInteger(tour.id) &&
        typeof tour.name === "string" &&
        typeof tour.destination === "string"
      )) {
        throw new Error("Invalid tour data");
      }

      tours = payload;

      catalogState = "ready";

    } catch (error) {
      tours = [];
      catalogState = "error";

      console.warn(
        "Could not load the tour catalog:",
        error
      );

    } finally {
      clearTimeout(timeout);

      renderCatalog();

      const url = new URL(window.location.href);
      const requested = url.searchParams.get("inquireTour");
      if (requested && catalogState === "ready") {
        const button = [...grid.querySelectorAll("[data-tour-id]")].find(el => el.dataset.tourId === requested);
        url.searchParams.delete("inquireTour");
        history.replaceState(null, "", url);
        button?.click();
      }

      document.dispatchEvent(
        new CustomEvent("travel:catalog-updated", {
          detail: {
            tours: [...tours],
            state: catalogState
          }
        })
      );
    }
  }

  // Retry after a failed request
  retry.addEventListener("click", loadCatalog);

  // Update interface when changing language
  languagePicker?.addEventListener("change", () => {
    renderCatalog();
  });

  // Initial catalog loading
  loadCatalog();

})();

(() => {
  "use strict";

  const mapElement = document.getElementById(
    "destinations-map"
  );

  const select = document.getElementById(
    "map-destination-select"
  );

  const reset = document.getElementById("map-reset");

  const details = document.getElementById(
    "map-destination-details"
  );

  const status = document.getElementById("map-status");

  const languagePicker = document.getElementById(
    "language-picker"
  );

  if (!mapElement || !select || !reset ||
      !details || !status) return;

  let tours = [];
  let map = null;
  let markerLayer = null;
  let mapError = "";

  const markers = new Map();

  // Representative destination coordinates

  const locations = [
    {
      destination: "Santiago",
      key: "destinationSantiago",
      coordinates: [-33.4489, -70.6693],
      planner: true
    },
    {
      destination: "Valparaíso",
      key: "destinationValparaiso",
      coordinates: [-33.0472, -71.6127],
      planner: true
    },
    {
      destination: "Wine Country",
      key: "destinationWine",
      coordinates: [-34.6388, -71.3650],
      planner: true
    },
    {
      destination: "Andes Mountains",
      key: "destinationAndes",
      coordinates: [-33.3527, -70.2480],
      planner: true
    },
    {
      destination: "Patagonia",
      key: "destinationPatagonia",
      coordinates: [-48.0000, -72.5000],
      planner: true
    },
    {
      destination: "Argentina",
      key: "destinationArgentina",
      coordinates: [-34.6037, -58.3816],
      planner: true
    },
    {
      destination: "Rio de Janeiro",
      key: "destinationRio",
      coordinates: [-22.9068, -43.1729],
      planner: true
    },
    {
      destination: "Atacama",
      key: "mapAtacama",
      coordinates: [-22.9111, -68.2011],
      planner: true
    },
    {
      destination: "Torres del Paine",
      key: "mapTorres",
      coordinates: [-50.9423, -73.4068],
      planner: true
    },
    {
      destination: "Chiloé",
      key: "mapChiloe",
      coordinates: [-42.4800, -73.7620],
      planner: true
    },
    {
      destination: "Uyuni",
      key: "mapUyuni",
      coordinates: [-20.1338, -67.4891],
      planner: true
    },
    {
      destination: "Cusco",
      key: "mapCusco",
      coordinates: [-13.5319, -71.9675],
      planner: true
    },
    {
      destination: "Iguazú",
      key: "mapIguazu",
      coordinates: [-25.6953, -54.4367],
      planner: true
    }
  ];

  function language() {
    return document.documentElement.lang || "en";
  }

  function translate(key) {
    const translations = window.travelTranslations;

    return (
      translations[language()]?.[key] ||
      translations.en[key] ||
      key
    );
  }

  function normalize(value) {
    return String(value || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .trim()
      .toLowerCase();
  }

  function createElement(tag, className, content) {
    const element = document.createElement(tag);

    if (className) {
      element.className = className;
    }

    if (content !== undefined) {
      element.textContent = content;
    }

    return element;
  }

  function destinationTours(destination) {
    return tours.filter((tour) =>
      normalize(tour.destination) ===
      normalize(destination)
    );
  }

  function visibleLocations() {
    return locations.filter((location) =>
      location.planner ||
      destinationTours(location.destination).length > 0
    );
  }

  function createInquiryButton(tour) {
    const button = createElement(
      "button",
      "button button-teal map-action",
      translate("catalogInquire") + ": " + (tour.translations?.[language()]?.name || tour.name)
    );

    button.type = "button";

    // Reuse the existing inquiry dialog in app.js
    button.dataset.inquireTour = tour.name;

    button.addEventListener("click", (event) => {
      const catalogButton = [
        ...document.querySelectorAll(
          "#api-tour-grid [data-inquire-tour]"
        )
      ].find((item) =>
        item.dataset.inquireTour === tour.name
      );

      if (catalogButton) {
        event.stopPropagation();
        catalogButton.click();
      }
    });

    return button;
  }

  function createDestinationContent(location) {
    const container = createElement(
      "div",
      "map-location-content"
    );

    const title = createElement(
      "h3",
      "map-location-title",
      translate(location.key)
    );

    const availableTours = destinationTours(
      location.destination
    );

    container.append(title);

    if (availableTours.length > 0) {
      const caption = createElement(
        "p",
        "map-location-caption",
        translate("mapAvailableTours")
      );

      container.append(caption);

      availableTours.forEach((tour) => {
        container.append(createInquiryButton(tour));
      });
    }

    if (location.planner) {
      const link = createElement(
        "a",
        "button button-gold map-action",
        translate("mapPlanJourney")
      );

      const params = new URLSearchParams({
        destination: location.destination,
        lang: language()
      });

      link.href = `/design.html?${params.toString()}`;

      container.append(link);
    }

    return container;
  }

  function renderDetails() {
    details.replaceChildren();

    const location = visibleLocations().find(
      (item) => item.destination === select.value
    );

    if (!location) {
      details.append(
        createElement(
          "p",
          "map-location-caption",
          translate("mapSelectHint")
        )
      );

      return;
    }

    details.append(
      createDestinationContent(location)
    );
  }

  function renderStatus() {
    status.hidden = !mapError;

    status.textContent = mapError
      ? translate(mapError)
      : "";

    reset.disabled = false;
  }

  function fitAllDestinations() {
    if (!map) return;

    const points = visibleLocations().map(
      (location) => location.coordinates
    );

    if (points.length > 0) {
      map.fitBounds(points, {
        padding: [35, 35],
        maxZoom: 7,
        animate: false
      });
    }
  }

  function renderDestinations() {
    const previousSelection = select.value;

    const popupWasOpen =
      markers.get(previousSelection)?.isPopupOpen();

    select.replaceChildren();

    const placeholder = createElement(
      "option",
      "",
      translate("mapChooseDestination")
    );

    placeholder.value = "";

    select.append(placeholder);

    visibleLocations().forEach((location) => {
      const option = createElement(
        "option",
        "",
        translate(location.key)
      );

      option.value = location.destination;

      select.append(option);
    });

    if (visibleLocations().some(
      (item) => item.destination === previousSelection
    )) {
      select.value = previousSelection;
    }

    if (map && markerLayer) {
      markerLayer.clearLayers();
      markers.clear();

      visibleLocations().forEach((location) => {
        const label = translate(location.key);

        const marker = L.marker(location.coordinates, {
          title: label,
          alt: label,
          keyboard: true
        }).addTo(markerLayer);

        marker.bindPopup(
          () => createDestinationContent(location),
          {
            maxWidth: 300,
            minWidth: 190
          }
        );

        marker.on("click", () => {
          select.value = location.destination;
          renderDetails();
        });

        markers.set(location.destination, marker);
      });

      if (popupWasOpen && markers.has(select.value)) {
        markers.get(select.value).openPopup();
      }
    }

    renderDetails();
    renderStatus();
  }

  // Destination selector

  select.addEventListener("change", () => {
    renderDetails();

    if (!map) return;

    const marker = markers.get(select.value);

    if (!marker) {
      map.closePopup();
      fitAllDestinations();
      return;
    }

    map.setView(marker.getLatLng(), 7, {
      animate: false
    });

    marker.openPopup();
  });

  // Reset map

  reset.addEventListener("click", () => {
    select.value = "";

    if (map) {
      map.closePopup();
    }

    renderDetails();
    fitAllDestinations();
  });

  // Receive catalog data without an additional API request

  document.addEventListener(
    "travel:catalog-updated",
    (event) => {
      tours = Array.isArray(event.detail?.tours)
        ? event.detail.tours
        : [];

      renderDestinations();

      if (!select.value) {
        fitAllDestinations();
      }
    }
  );

  // Update map language

  languagePicker?.addEventListener("change", () => {
    renderDestinations();
  });

  // Lazy initialization of Leaflet

  let mapInitialized = false;

  function initializeMap() {
    if (mapInitialized) return;

    mapInitialized = true;

    if (typeof L === "undefined") {
      mapError = "mapUnavailable";
      mapElement.hidden = true;

      renderDestinations();
      return;
    }

    try {
      map = L.map(mapElement, {
        scrollWheelZoom: false
      }).setView([-25, -60], 3);

      markerLayer = L.layerGroup().addTo(map);

      const tiles = L.tileLayer(
        "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
          attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
          maxZoom: 19,
          updateWhenIdle: true,
          updateWhenZooming: false,
          keepBuffer: 2
        }
      );

      let tileFailed = false;

      tiles.on("loading", () => {
        tileFailed = false;
      });

      tiles.on("tileerror", () => {
        tileFailed = true;
        mapError = "mapTilesUnavailable";
        renderStatus();
      });

      tiles.on("load", () => {
        mapError = tileFailed
          ? "mapTilesUnavailable"
          : "";

        renderStatus();
      });

      tiles.addTo(map);

      renderDestinations();

      fitAllDestinations();

      if (select.value) {
        select.dispatchEvent(new Event("change"));
      }

    } catch (error) {
      console.warn(
        "Map initialization failed:",
        error
      );

      if (map) {
        map.remove();
      }

      map = null;
      markerLayer = null;
      markers.clear();

      mapError = "mapUnavailable";
      mapElement.hidden = true;

      renderDestinations();
    }
  }

  // Prepare the destination selector immediately

  renderDestinations();

  // Load the map when approaching its section

  if (
    typeof L !== "undefined" &&
    "IntersectionObserver" in window
  ) {
    const mapObserver = new IntersectionObserver(
      (entries, observer) => {
        if (entries.some(entry => entry.isIntersecting)) {
          observer.disconnect();
          initializeMap();
        }
      },
      {
        rootMargin: "300px",
        threshold: 0
      }
    );

    mapObserver.observe(mapElement);

  } else {
    initializeMap();
  }

})();

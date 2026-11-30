const steps = [...document.querySelectorAll(".step")];
const form = document.getElementById("journey-form");
const next = document.getElementById("next");
const back = document.getElementById("back");
const send = document.getElementById("send");
const progress = document.getElementById("progress");
const progressBar = document.querySelector(".progress");
const result = document.getElementById("result");
const languagePicker = document.getElementById("language-picker");
const languageField = form?.elements.language;
const tourInquiryDialog = document.getElementById("tour-inquiry-dialog");
const tourInquiryForm = document.getElementById("tour-inquiry-form");
const tourInquirySuccess = document.getElementById("tour-inquiry-success");
const tourInquiryError = document.getElementById("tour-inquiry-error");
const tourInquirySubmit = document.getElementById("tour-inquiry-submit");
const accommodationOptions = document.getElementById("accommodation-options");
const travelStartDate = document.getElementById("travel-start-date");
const travelEndDate = document.getElementById("travel-end-date");
const translations = window.travelTranslations;
const destinations = [
  { value: "Santiago", key: "destinationSantiago", image: "assets/santiago.jpg" },
  { value: "Valparaíso", key: "destinationValparaiso", image: "assets/valparaiso.jpg" },
  { value: "Wine Country", key: "destinationWine", image: "assets/wine-country.jpg" },
  { value: "Andes Mountains", key: "destinationAndes", image: "assets/andes.jpg" },
  { value: "Patagonia", key: "destinationPatagonia", image: "assets/patagonia.jpg" },
  { value: "Argentina", key: "destinationArgentina", image: "assets/argentina.jpg" },
  { value: "Rio de Janeiro", key: "destinationRio", image: "assets/rio-de-janeiro.jpg" },
  { value: "I'm not sure yet", key: "destinationFlexible", image: "" }
];
const signatureExperiences = [
  {
    destination: "Santiago",
    titleKey: "signatureSantiagoTitle",
    descriptionKey: "signatureSantiagoDescription",
    detailsKey: "signatureSantiagoDetails",
    image: "assets/santiago.jpg"
  },
  {
    destination: "Patagonia",
    titleKey: "signaturePatagoniaTitle",
    descriptionKey: "signaturePatagoniaDescription",
    detailsKey: "signaturePatagoniaDetails",
    image: "assets/patagonia.jpg"
  },
  {
    destination: "Wine Country",
    titleKey: "signatureWineTitle",
    descriptionKey: "signatureWineDescription",
    detailsKey: "signatureWineDetails",
    image: "assets/wine-country.jpg"
  },
  {
    destination: "Andes Mountains",
    titleKey: "signatureAndesTitle",
    descriptionKey: "signatureAndesDescription",
    detailsKey: "signatureAndesDetails",
    image: "assets/andes.jpg"
  }
];

let current = 0;
let currentLanguage = "en";
let whatsappNumber = "";

function localDateValue(date = new Date()) {
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return localDate.toISOString().slice(0, 10);
}

function text(key) {
  return translations[currentLanguage]?.[key] || translations.en[key] || key;
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);
}

function applyLanguage(language) {
  currentLanguage = translations[language] ? language : "en";
  languagePicker.value = currentLanguage;
  languagePicker.setAttribute("aria-label", text("languageLabel"));
  if (languageField) languageField.value = currentLanguage;
  if (tourInquiryForm) tourInquiryForm.elements.language.value = currentLanguage;
  document.documentElement.lang = currentLanguage;
  if (form) document.title = `${text("designPageTitle")} — Travel Beyond Tours`;

  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const translated = text(element.dataset.i18n);
    if (translated) element.textContent = translated;
  });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((element) => {
    const translated = text(element.dataset.i18nAriaLabel);
    if (translated) element.setAttribute("aria-label", translated);
  });
  document.querySelectorAll("[data-i18n-alt]").forEach((element) => {
    const translated = text(element.dataset.i18nAlt);
    if (translated) element.setAttribute("alt", translated);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.placeholder = text(element.dataset.i18nPlaceholder);
  });
  const designNavLink = document.getElementById("design-nav-link");
  if (designNavLink) {
    designNavLink.href = `/design.html?lang=${encodeURIComponent(currentLanguage)}`;
  }
  document.querySelectorAll("[data-design-link]").forEach((link) => {
    link.href = `/design.html?lang=${encodeURIComponent(currentLanguage)}`;
  });
  const designHomeLink = document.getElementById("design-home-link");
  if (designHomeLink) {
    designHomeLink.href = `/?lang=${encodeURIComponent(currentLanguage)}#destinations`;
  }
  document.querySelectorAll("[data-language-link]").forEach((link) => {
    const url = new URL(link.href, location.origin);
    url.searchParams.set("lang", currentLanguage);
    link.href = url.toString();
  });
  renderDestinations();
  renderSignatureTours();
  if (form) updateStep();
  updateWhatsApp();
}

function renderDestinations() {
  const tourList = document.getElementById("tour-list");
  if (!tourList) return;
  tourList.innerHTML = destinations.map((destination) => {
    const isFlexible = destination.value === "I'm not sure yet";
    const imageStyle = destination.image
      ? ` style="background-image:linear-gradient(0deg,rgba(10,35,25,.72),rgba(10,35,25,.04)),url('/${escapeHtml(destination.image)}')"`
      : "";
    const description = isFlexible
      ? text("destinationFlexibleDescription")
      : text("destinationDescriptions")[destination.value];
    const whatsappText = text("whatsappMessage").replace("{destination}", destination.value);
    const whatsappAction = whatsappNumber
      ? `<a class="button destination-whatsapp" href="https://wa.me/${encodeURIComponent(whatsappNumber)}?text=${encodeURIComponent(whatsappText)}" target="_blank" rel="noopener">${escapeHtml(text("whatsappTour"))}</a>`
      : "";
    const designUrl = new URLSearchParams({
      destination: destination.value,
      lang: currentLanguage
    });
    return `
      <article class="destination-card${isFlexible ? " flexible-card" : ""}"${imageStyle}>
        <div class="destination-card-content">
          <h3>${escapeHtml(text(destination.key))}</h3>
          <p>${escapeHtml(description)}</p>
          <a class="button plan-destination" href="/design.html?${escapeHtml(designUrl.toString())}">
            ${escapeHtml(isFlexible ? text("destinationFlexibleCard") : text("selectDestination"))}
          </a>
          ${whatsappAction}
        </div>
      </article>`;
  }).join("");
}

function renderSignatureTours() {
  const tourGrid = document.getElementById("signature-tour-grid");
  if (!tourGrid) return;
  tourGrid.innerHTML = signatureExperiences.map((experience) => {
    const imageStyle = ` style="background-image:linear-gradient(0deg,rgba(8,35,26,.86),rgba(8,35,26,.03)),url('/${escapeHtml(experience.image)}')"`
    return `
      <article class="signature-card"${imageStyle}>
        <div class="signature-card-content">
          <span class="signature-tag">${escapeHtml(text("signatureTag"))}</span>
          <h3>${escapeHtml(text(experience.titleKey))}</h3>
          <p>${escapeHtml(text(experience.descriptionKey))}</p>
          <div class="signature-meta">
            <span>${escapeHtml(text(experience.detailsKey))}</span>
            <span>${escapeHtml(text("priceOnRequest"))}</span>
          </div>
          <button class="signature-link" type="button" data-inquire-tour="${escapeHtml(text(experience.titleKey))}">
            ${escapeHtml(text("signatureExplore"))} <span aria-hidden="true">→</span>
          </button>
        </div>
      </article>`;
  }).join("");
}

function selectedDestinations() {
  return [...form.querySelectorAll('input[name="destinations"]:checked')];
}

function syncDestinationChoices() {
  form.querySelectorAll(".choice").forEach((choice) => {
    const input = choice.querySelector('input[type="checkbox"], input[type="radio"]');
    choice.classList.toggle("selected", Boolean(input?.checked));
  });
}

function syncAccommodationChoices() {
  const selectedOption = form.querySelector('input[name="include_accommodation"]:checked');
  const includeAccommodation = selectedOption?.value === "true";
  accommodationOptions.hidden = !includeAccommodation;
  if (!includeAccommodation) {
    form.querySelectorAll('input[name="hotel_options"]').forEach((input) => {
      input.checked = false;
    });
    form.elements.accommodation_preferences.value = "";
  }
  form.querySelectorAll(".hotel-choice").forEach((choice) => {
    choice.classList.toggle("is-selected", Boolean(choice.querySelector("input")?.checked));
  });
}

function updateStep() {
  if (!form) return;
  steps.forEach((step, index) => step.classList.toggle("active", index === current));
  document.querySelectorAll(".journey-stepper [data-step]").forEach((step) => {
    const stepNumber = Number(step.dataset.step);
    step.classList.toggle("is-current", stepNumber === current);
    step.classList.toggle("is-complete", stepNumber < current);
    if (stepNumber === current) step.setAttribute("aria-current", "step");
    else step.removeAttribute("aria-current");
  });
  back.style.visibility = current === 0 ? "hidden" : "visible";
  next.hidden = current === steps.length - 1;
  send.hidden = current !== steps.length - 1;
  progress.style.width = `${((current + 1) / steps.length) * 100}%`;
  progressBar.setAttribute("aria-valuenow", String(current + 1));
  if (!send.disabled) send.textContent = text("submitJourney");
}

function showValidationMessage(message) {
  result.innerHTML = `<div class="error" role="alert">${escapeHtml(message)}</div>`;
}

function validateCurrentStep() {
  if (current === 0 && selectedDestinations().length === 0) {
    showValidationMessage(text("destinationRequired"));
    return false;
  }
  if (current === 2 && !form.querySelector('input[name="travel_motives"]:checked')) {
    showValidationMessage(text("motiveRequired"));
    return false;
  }

  for (const input of steps[current].querySelectorAll("input, select, textarea")) {
    if (!input.checkValidity()) {
      input.reportValidity();
      return false;
    }
  }
  result.replaceChildren();
  return true;
}

async function requestJson(url, options = {}) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error(text("requestError"));
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(text("requestError"));
  }

  if (!response.ok) {
    const detail = Array.isArray(payload.detail)
      ? payload.detail.map((item) => item.msg).join(" ")
      : payload.detail;
    if (response.status === 422 && Array.isArray(payload.detail)) {
      throw new Error(text("validationError"));
    }
    if (typeof detail === "string") {
      const lower = detail.toLocaleLowerCase();
      if (lower.includes("no hay una tarifa activa")) {
        throw new Error(text("rateUnavailable"));
      }
      if (lower.includes("no hay una tarifa vigente")) {
        throw new Error(text("rateUnavailablePeriod"));
      }
      if (lower.includes("monedas incompatibles")) {
        throw new Error(text("currencyMismatch"));
      }
    }
    throw new Error(detail || text("requestError"));
  }
  return payload;
}

function updateWhatsApp() {
  renderDestinations();
  renderSignatureTours();
  const whatsappLink = document.getElementById("whatsapp-link");
  const transferCta = document.getElementById("transfer-cta");
  if (!whatsappNumber) {
    whatsappLink.hidden = true;
    if (transferCta) {
      transferCta.href = `/design.html?lang=${encodeURIComponent(currentLanguage)}`;
      transferCta.removeAttribute("target");
    }
    return;
  }
  whatsappLink.href = `https://wa.me/${encodeURIComponent(whatsappNumber)}?text=${encodeURIComponent(
    text("whatsappDefaultMessage")
  )}`;
  whatsappLink.textContent = text("whatsappGeneral");
  whatsappLink.hidden = false;
  if (transferCta) {
    transferCta.href = `https://wa.me/${encodeURIComponent(whatsappNumber)}?text=${encodeURIComponent(
      text("transferWhatsappMessage")
    )}`;
    transferCta.target = "_blank";
    transferCta.rel = "noopener";
  }
}

async function loadPublicConfig() {
  try {
    const config = await requestJson("/api/public-config");
    whatsappNumber = config.whatsapp_phone_number || "";
    updateWhatsApp();
  } catch (error) {
    whatsappNumber = "";
    updateWhatsApp();
    console.warn("Could not load the public WhatsApp configuration.", error);
  }
}

languagePicker.addEventListener("change", () => applyLanguage(languagePicker.value));

if (form) {
  const earliestTravelDate = localDateValue();
  travelStartDate.min = earliestTravelDate;
  travelEndDate.min = earliestTravelDate;
  travelStartDate.addEventListener("change", () => {
    travelEndDate.min = travelStartDate.value || earliestTravelDate;
  });
  form.addEventListener("reset", () => {
    travelEndDate.min = earliestTravelDate;
  });

  form.addEventListener("change", (event) => {
    if (event.target.name === "destinations" && event.target.checked) {
      const flexible = event.target.value === "I'm not sure yet";
      form.querySelectorAll('input[name="destinations"]').forEach((input) => {
        if (input !== event.target && (flexible || input.value === "I'm not sure yet")) {
          input.checked = false;
        }
      });
    }
    if (event.target.name === "destinations" || event.target.name === "include_accommodation") {
      syncDestinationChoices();
    }
    if (event.target.name === "include_accommodation" || event.target.name === "hotel_options") {
      syncAccommodationChoices();
    }
  });

  next.addEventListener("click", () => {
    if (!validateCurrentStep()) return;
    current = Math.min(current + 1, steps.length - 1);
    updateStep();
  });

  back.addEventListener("click", () => {
    current = Math.max(current - 1, 0);
    updateStep();
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!validateCurrentStep()) return;

    const formData = new FormData(form);
    const data = Object.fromEntries(formData.entries());
    data.destinations = formData.getAll("destinations");
    data.travel_motives = formData.getAll("travel_motives");
    data.travel_period = `${travelStartDate.value} to ${travelEndDate.value}`;
    data.travelers = Number(data.travelers);
    data.duration_days = Number(data.duration_days);
    data.include_accommodation = data.include_accommodation === "true";
    data.accommodation_preferences = data.include_accommodation
      ? [...formData.getAll("hotel_options"), formData.get("accommodation_preferences")]
        .filter(Boolean)
        .join("; ")
        .slice(0, 500)
      : "";
    delete data.hotel_options;
    data.consent = data.consent === "true";

    send.disabled = true;
    send.textContent = text("sending");
    result.replaceChildren();

    try {
      const payload = await requestJson("/api/journey", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
      });

      result.innerHTML = `
        <div class="success" role="status">
          <h3>${escapeHtml(text("requestSuccess"))}</h3>
          <p>${escapeHtml(text("requestReceivedDetail"))}</p>
          <p>${escapeHtml(text("responseDeadline"))}</p>
          <p>${escapeHtml(text("quotePending"))}</p>
          <p>
            ${escapeHtml(text("requestId"))}:
            ${escapeHtml(payload.request_id || "")}
          </p>
        </div>`;

      form.reset();
      languageField.value = currentLanguage;
      current = 0;
      syncDestinationChoices();
      syncAccommodationChoices();
      updateStep();
    } catch (error) {
      showValidationMessage(error.message || text("requestError"));
    } finally {
      send.disabled = false;
      updateStep();
    }
  });
  syncAccommodationChoices();
}


// ========================================
// TOUR INQUIRIES
// ========================================

if (tourInquiryDialog && tourInquiryForm) {
  const closeButton = document.getElementById(
    "tour-inquiry-close"
  );

  const selectedTour = document.getElementById(
    "tour-inquiry-selected"
  );

  // Open inquiry dialog from any tour card

  document.addEventListener("click", (event) => {
    const button = event.target.closest(
      "[data-inquire-tour]"
    );

    if (!button) return;

    const tourName = button.dataset.inquireTour;

    if (!tourName) return;

    tourInquiryForm.reset();

    tourInquiryForm.elements.tour_name.value = tourName;

    tourInquiryForm.elements.language.value =
      currentLanguage;

    selectedTour.textContent = tourName;

    tourInquirySuccess.hidden = true;
    tourInquiryForm.hidden = false;
    tourInquiryError.hidden = true;
    tourInquiryError.textContent = "";

    tourInquirySubmit.disabled = false;

    tourInquirySubmit.textContent =
      text("tourInquirySend");

    if (!tourInquiryDialog.open) {
      tourInquiryDialog.showModal();
    }

    document.getElementById(
      "tour-inquiry-first-name"
    )?.focus();
  });

  // Close dialog

  closeButton?.addEventListener("click", () => {
    tourInquiryDialog.close();
  });

  // Close when clicking outside

  tourInquiryDialog.addEventListener("click", (event) => {
    if (event.target === tourInquiryDialog) {
      tourInquiryDialog.close();
    }
  });

  // Reset dialog after closing

  tourInquiryDialog.addEventListener("close", () => {
    tourInquiryForm.reset();

    tourInquiryForm.elements.language.value =
      currentLanguage;

    tourInquiryForm.hidden = false;
    tourInquirySuccess.hidden = true;
    tourInquiryError.hidden = true;
    tourInquiryError.textContent = "";

    tourInquirySubmit.disabled = false;

    tourInquirySubmit.textContent =
      text("tourInquirySend");
  });

  // Submit tour inquiry

  tourInquiryForm.addEventListener(
    "submit",
    async (event) => {
      event.preventDefault();

      if (tourInquirySubmit.disabled) return;

      if (!tourInquiryForm.checkValidity()) {
        tourInquiryForm.reportValidity();
        return;
      }

      const formData = new FormData(tourInquiryForm);
      const data = Object.fromEntries(formData.entries());

      data.consent = formData.get("consent") === "true";
      data.language = currentLanguage;

      tourInquirySubmit.disabled = true;

      tourInquirySubmit.textContent =
        text("tourInquirySending");

      tourInquiryError.hidden = true;

      try {
        const payload = await requestJson(
          "/api/tour-inquiries",
          {
            method: "POST",
            headers: {
              "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
          }
        );

        tourInquiryForm.hidden = true;

        tourInquirySuccess.textContent =
          `${text("tourInquirySent")} ` +
          `${text("requestId")}: ${payload.inquiry_id}`;

        tourInquirySuccess.hidden = false;

      } catch (error) {
        tourInquiryError.textContent =
          error.message || text("requestError");

        tourInquiryError.hidden = false;

      } finally {
        tourInquirySubmit.disabled = false;

        tourInquirySubmit.textContent =
          text("tourInquirySend");
      }
    }
  );
}

// INICIALIZAR MAPA DE DESTINOS

function initDestinationsMap() {

    const mapElement = document.getElementById("destinations-map");

    // Evitar errores si la página no tiene mapa
    if (!mapElement || typeof L === "undefined") {
        return;
    }

    // Crear mapa centrado en Sudamérica
    const map = L.map("destinations-map").setView(
        [-25, -60],
        3
    );

    // Cargar mapa de OpenStreetMap
    L.tileLayer(
        "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            attribution: '&copy; OpenStreetMap contributors',
            maxZoom: 19
        }
    ).addTo(map);

    // Ubicaciones turísticas
    const locations = [
        {
            name: "Santiago",
            lat: -33.4489,
            lng: -70.6693,
            destination: "Santiago"
        },
        {
            name: "Valparaíso",
            lat: -33.0472,
            lng: -71.6127,
            destination: "Valparaíso"
        },
        {
            name: "Wine Country",
            lat: -34.6388,
            lng: -71.365,
            destination: "Wine Country"
        },
        {
            name: "Andes Mountains",
            lat: -33.3527,
            lng: -70.248,
            destination: "Andes Mountains"
        },
        {
            name: "Patagonia",
            lat: -50.9423,
            lng: -73.4068,
            destination: "Patagonia"
        },
        {
            name: "Argentina",
            lat: -34.6037,
            lng: -58.3816,
            destination: "Argentina"
        },
        {
            name: "Rio de Janeiro",
            lat: -22.9068,
            lng: -43.1729,
            destination: "Rio de Janeiro"
        }
    ];

    // Crear marcadores
    locations.forEach(location => {

        const marker = L.marker([
            location.lat,
            location.lng
        ]).addTo(map);

        // Ventana emergente
        marker.bindPopup(`
            <div>
                <h3>${location.name}</h3>

                <a href="/design.html?destination=${encodeURIComponent(location.destination)}">
                    Plan your trip here
                </a>
            </div>
        `);

    });

}

const query = new URLSearchParams(window.location.search);
const languageInUrl = query.get("lang") || "en";
applyLanguage(languageInUrl);

if (form) {
  const requestedDestination = query.get("destination");
  const destinationInput = [...form.querySelectorAll('input[name="destinations"]')]
    .find((input) => input.value === requestedDestination);
  if (destinationInput) {
    destinationInput.checked = true;
    current = 1;
    updateStep();
  }
  syncDestinationChoices();
}

loadPublicConfig();
initDestinationsMap();
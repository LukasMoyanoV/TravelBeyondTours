
(() => {
  "use strict";

  const dictionaries = {
    en: {
      stepTiming: "When would you like to travel?",
      plannerTimingHint:
        "Choose your dates. We calculate the duration for you.",
      plannerCalculatedDuration: "Calculated duration",
      plannerSelectDates: "Select your travel dates.",
      plannerInvalidDates: "Choose a valid date range.",
      plannerDurationLimit: "Your journey must be between 1 and 90 days.",
      plannerTravelersHint: "Include everyone joining the journey.",
      plannerRemoveTraveler: "Remove traveler",
      plannerAddTraveler: "Add traveler",
      plannerSummaryTitle: "Your journey",
      plannerSummaryHint: "Every great journey begins with an idea.",
      plannerDates: "Travel dates",
      plannerTravelers: "Travelers",
      plannerDay: "day",
      plannerDays: "days",
      plannerNight: "night",
      plannerNights: "nights"
    },

    es: {
      stepTiming: "¿Cuándo nos vamos?",
      plannerTimingHint:
        "Selecciona tus fechas. Calcularemos la duración por ti.",
      plannerCalculatedDuration: "Duración calculada",
      plannerSelectDates: "Selecciona las fechas de tu viaje.",
      plannerInvalidDates: "Selecciona un rango de fechas válido.",
      plannerDurationLimit: "El viaje debe durar entre 1 y 90 días.",
      plannerTravelersHint: "Incluye a todas las personas que viajarán.",
      plannerRemoveTraveler: "Quitar viajero",
      plannerAddTraveler: "Agregar viajero",
      plannerSummaryTitle: "Tu viaje",
      plannerSummaryHint: "Toda gran aventura comienza con una idea.",
      plannerDates: "Fechas del viaje",
      plannerTravelers: "Viajeros",
      plannerDay: "día",
      plannerDays: "días",
      plannerNight: "noche",
      plannerNights: "noches"
    },

    pt: {
      stepTiming: "Quando vamos viajar?",
      plannerTimingHint:
        "Escolha suas datas. Calcularemos a duração para você.",
      plannerCalculatedDuration: "Duração calculada",
      plannerSelectDates: "Selecione as datas da viagem.",
      plannerInvalidDates: "Selecione um intervalo de datas válido.",
      plannerDurationLimit: "A viagem deve durar entre 1 e 90 dias.",
      plannerTravelersHint: "Inclua todas as pessoas que vão viajar.",
      plannerRemoveTraveler: "Remover viajante",
      plannerAddTraveler: "Adicionar viajante",
      plannerSummaryTitle: "Sua viagem",
      plannerSummaryHint: "Toda grande aventura começa com uma ideia.",
      plannerDates: "Datas da viagem",
      plannerTravelers: "Viajantes",
      plannerDay: "dia",
      plannerDays: "dias",
      plannerNight: "noite",
      plannerNights: "noites"
    }
  };

Object.assign(dictionaries.en, {
  stepAccommodation: "Would you like us to arrange accommodation?",
  stayDescription: "Tell us if you would like us to arrange your stay.",
  stayYesTitle: "Yes, include accommodation",
  stayYesDescription: "I would like personalized accommodation proposals.",
  stayNoTitle: "No, I will arrange my accommodation",
  stayNoDescription: "I prefer to organize my own stay.",
  stayPlaceholder: "Boutique hotel, double room, breakfast included...",
  stayReviewNote: "Our team will review your preferences and confirm accommodation availability and prices."
});

Object.assign(dictionaries.es, {
  stepAccommodation: "¿Deseas incluir alojamiento?",
  stayDescription: "Indícanos si quieres que nuestro equipo gestione tu estadía.",
  stayYesTitle: "Sí, incluir alojamiento",
  stayYesDescription: "Quiero recibir propuestas de alojamiento personalizadas.",
  stayNoTitle: "No, gestionaré mi alojamiento",
  stayNoDescription: "Prefiero organizar mi estadía por mi cuenta.",
  stayPlaceholder: "Hotel boutique, habitación doble, desayuno incluido...",
  stayReviewNote: "Nuestro equipo revisará tus preferencias y confirmará la disponibilidad y los precios."
});

Object.assign(dictionaries.pt, {
  stepAccommodation: "Deseja incluir hospedagem?",
  stayDescription: "Informe se deseja que nossa equipe organize sua estadia.",
  stayYesTitle: "Sim, incluir hospedagem",
  stayYesDescription: "Gostaria de receber propostas personalizadas de hospedagem.",
  stayNoTitle: "Não, organizarei minha hospedagem",
  stayNoDescription: "Prefiro organizar minha própria estadia.",
  stayPlaceholder: "Hotel boutique, quarto duplo, café da manhã incluso...",
  stayReviewNote: "Nossa equipe analisará suas preferências e confirmará a disponibilidade e os preços."
});

  // Register translations before app.js starts.

  for (const language of ["en", "es", "pt"]) {
    Object.assign(
      window.travelTranslations[language],
      dictionaries[language]
    );
  }

  document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById("journey-form");

    if (!form) return;

    const startDate = document.getElementById("travel-start-date");
    const endDate = document.getElementById("travel-end-date");
    const duration = document.getElementById("duration-days");

    const durationDisplay =
      document.getElementById("duration-display");

    const durationStatus =
      document.getElementById("duration-status");

    const durationCard =
      document.querySelector(".planner-duration");

    const travelers = document.getElementById("travelers");
    const minus = document.getElementById("travelers-minus");
    const plus = document.getElementById("travelers-plus");

    const languagePicker =
      document.getElementById("language-picker");

    function translate(key) {

      const language = document.documentElement.lang || "en";

      return window.travelTranslations[language]?.[key]
        || window.travelTranslations.en[key]
        || key;

    }

    function setText(id, value) {

      const element = document.getElementById(id);

      if (element && element.textContent !== String(value)) {
        element.textContent = String(value);
      }

    }

    function durationLabel(days) {

      return `${days} ${
        translate(days === 1 ? "plannerDay" : "plannerDays")
      }`;

    }

    function calculateDuration() {

      endDate.setCustomValidity("");

      

      duration.value = "";

      durationCard.classList.remove("is-invalid");

      if (!startDate.value || !endDate.value) {

        setText("duration-display", "—");

        setText(
          "duration-status",
          translate("plannerSelectDates")
        );

        return 0;
      }

      // Date input values are UTC-based.
      // This avoids daylight saving time differences.

      const start = startDate.valueAsNumber;
      const end = endDate.valueAsNumber;

      const days = Math.round(
        (end - start) / 86400000
      ) + 1;

      if (
        !Number.isFinite(days) ||
        days < 1 ||
        !startDate.checkValidity() ||
        !endDate.checkValidity()
      ) {

        const message = translate("plannerInvalidDates");

        endDate.setCustomValidity(message);

        durationCard.classList.add("is-invalid");

        setText("duration-display", "—");
        setText("duration-status", message);

        return 0;
      }

      if (days > 90) {

        const message = translate("plannerDurationLimit");

        endDate.setCustomValidity(message);

        durationCard.classList.add("is-invalid");

        setText("duration-display", "—");
        setText("duration-status", message);

        return 0;
      }

      duration.value = String(days);

      const nights = days - 1;

      setText("duration-display", durationLabel(days));

      setText(
        "duration-status",
        `${nights} ${
          translate(nights === 1 ? "plannerNight" : "plannerNights")
        }`
      );

      return days;

    }

    function formatDate(value) {

      if (!value) return "—";

      const date = new Date(`${value}T00:00:00Z`);

      if (Number.isNaN(date.getTime())) return "—";

      const language = document.documentElement.lang;

      const locale = {
        en: "en-US",
        es: "es-CL",
        pt: "pt-BR"
      }[language] || "en-US";

      return new Intl.DateTimeFormat(locale, {
        day: "numeric",
        month: "short",
        year: "numeric",
        timeZone: "UTC"
      }).format(date);

    }

    function selectedLabels(name) {

      return [...form.querySelectorAll(
        `input[name="${name}"]:checked`
      )].map(input => {

        const label = input.closest("label");

        return label?.querySelector("span")?.textContent.trim()
          || input.value;

      });

    }

    function updateCounter() {

      const count = travelers.valueAsNumber;

      minus.disabled = Number.isFinite(count) && count <= 1;
      plus.disabled = Number.isFinite(count) && count >= 30;

    }

    function updateSummary() {

      const days = calculateDuration();

      const destinations = selectedLabels("destinations");
      const interests = selectedLabels("travel_motives");

      setText(
        "summary-destinations",
        destinations.length ? destinations.join(", ") : "—"
      );

      setText(
        "summary-interests",
        interests.length ? interests.join(", ") : "—"
      );

      setText(
        "summary-duration",
        days > 0 ? durationLabel(days) : "—"
      );

      setText(
        "summary-dates",
        days > 0
          ? `${formatDate(startDate.value)} – ${formatDate(endDate.value)}`
          : "—"
      );

      setText(
        "summary-travelers",
        travelers.checkValidity() ? travelers.value : "—"
      );

      const accommodation = form.querySelector(
        'input[name="include_accommodation"]:checked'
      );

      setText(
        "summary-accommodation",
        accommodation
          ? translate(accommodation.value === "true" ? "yes" : "no")
          : "—"
      );

      updateCounter();

      return days;

    }

    function changeTravelers(amount) {

      const count = Number.isFinite(travelers.valueAsNumber)
        ? travelers.valueAsNumber
        : 1;

      travelers.value = String(
        Math.max(1, Math.min(30, Math.round(count + amount)))
      );

      travelers.dispatchEvent(
        new Event("input", { bubbles: true })
      );

    }

    minus.addEventListener("click", () => {
      changeTravelers(-1);
    });

    plus.addEventListener("click", () => {
      changeTravelers(1);
    });

startDate.addEventListener("change", () => {

  if (
    startDate.value &&
    endDate.value &&
    endDate.value < startDate.value
  ) {
    endDate.value = "";
  }

  updateSummary();

});

    // Refresh before the original validation runs.

    document.getElementById("next").addEventListener(
      "click",
      updateSummary,
      true
    );

    form.addEventListener("input", updateSummary);
    form.addEventListener("change", updateSummary);

    languagePicker.addEventListener("change", updateSummary);

    // Ensure duration is correct before creating the API payload.

    form.addEventListener("submit", event => {

      const days = updateSummary();

      if (!document.getElementById("send").hidden && !days) {

        event.preventDefault();
        event.stopImmediatePropagation();

        const error = document.createElement("div");

        error.className = "error";
        error.setAttribute("role", "alert");
        error.textContent = translate("plannerInvalidDates");

        document.getElementById("result").replaceChildren(error);

      }

    }, true);

    form.addEventListener("reset", () => {

      queueMicrotask(updateSummary);

    });

    // Initial display, including preselected destinations.

    updateSummary();

  });

})();

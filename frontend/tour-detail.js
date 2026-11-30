(() => {
  "use strict";
  const params = new URLSearchParams(location.search);
  const rawId = params.get("id") || "";
  const id = /^[1-9]\d*$/.test(rawId) && Number.isSafeInteger(Number(rawId)) ? rawId : null;
  const picker = document.getElementById("language-picker");
  const translations = window.travelTranslations;
  let language = translations[params.get("lang")] ? params.get("lang") : "en";
  let tour = null;
  let state = id ? "loading" : "error";
  const byId = id => document.getElementById(id);
  const t = key => translations[language]?.[key] || translations.en[key] || key;
  function render() {
    document.documentElement.lang = language;
    picker.value = language;
    document.querySelectorAll("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
    document.querySelectorAll("[data-i18n-aria-label]").forEach(el => el.setAttribute("aria-label", t(el.dataset.i18nAriaLabel)));
    byId("catalog-back").href = `/?lang=${encodeURIComponent(language)}#catalog`;
    byId("tour-content").hidden = !tour;
    byId("tour-status").textContent = state === "loading" ? t("catalogLoading") : state === "error" ? t("tourDetailError") : "";
    if (!tour) return;
    const copy = tour.translations?.[language];
    const name = copy?.name || tour.name;
    document.title = `${name} | Travel Beyond Tours`;
    byId("tour-destination").textContent = tour.destination;
    byId("tour-name").textContent = name;
    byId("tour-description").textContent = copy?.description || tour.description || t("catalogNoDescription");
    byId("tour-duration").textContent = `${tour.duration_days} ${t(tour.duration_days === 1 ? "catalogDay" : "days")}`;
    byId("tour-demo").hidden = tour.price_is_demo !== true;
    const list = byId("tour-itinerary");
    list.replaceChildren();
    const days = Array.isArray(tour.itinerary) ? tour.itinerary : [];
    byId("tour-empty").hidden = days.length > 0;
    days.forEach(day => {
      const li = document.createElement("li");
      const title = document.createElement("h3");
      title.textContent = `${t("tourDayLabel")} ${day.day}: ${day.title}`;
      const description = document.createElement("p");
      description.textContent = day.description || "";
      li.append(title, description);
      list.append(li);
    });
    byId("tour-inquire").href = `/?lang=${encodeURIComponent(language)}&inquireTour=${encodeURIComponent(id)}#catalog`;
  }
  picker.addEventListener("change", () => {
    language = picker.value;
    params.set("lang", language);
    history.replaceState(null, "", `?${params.toString()}`);
    render();
  });
  render();
  if (!id) return;
  (async () => {
    try {
      const response = await fetch(`/api/tours/${encodeURIComponent(id)}`, {cache: "no-store", signal: AbortSignal.timeout(10000)});
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const payload = await response.json();
      if (!payload || Number(payload.id) !== Number(id) || typeof payload.name !== "string") throw new Error("Invalid tour");
      tour = payload;
      state = "ready";
    } catch (error) { state = "error"; console.warn("Tour unavailable", error); }
    render();
  })();
})();

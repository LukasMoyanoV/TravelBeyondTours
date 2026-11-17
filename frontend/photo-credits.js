const translations = window.travelTranslations;
const languagePicker = document.getElementById("language-picker");
const languageParams = new URLSearchParams(window.location.search);

function applyCreditsLanguage(language) {
  const selectedLanguage = translations[language] ? language : "en";
  document.documentElement.lang = selectedLanguage;
  document.title = `${translations[selectedLanguage].photoCreditsTitle} — Travel Beyond Tours`;
  languagePicker.value = selectedLanguage;
  languagePicker.setAttribute("aria-label", translations[selectedLanguage].languageLabel);

  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const translated = translations[selectedLanguage][element.dataset.i18n];
    if (translated) element.textContent = translated;
  });

  languageParams.set("lang", selectedLanguage);
  window.history.replaceState(null, "", `${window.location.pathname}?${languageParams.toString()}`);
  document.getElementById("photo-credits-back").href = `/?lang=${selectedLanguage}`;
}

languagePicker.addEventListener("change", () => applyCreditsLanguage(languagePicker.value));
applyCreditsLanguage(languageParams.get("lang") || "en");

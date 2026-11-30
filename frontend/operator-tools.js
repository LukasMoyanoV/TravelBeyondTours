(() => {
  "use strict";
  const section = document.getElementById("catalog-admin");
  if (!section) return;
  const form = document.getElementById("catalog-admin-form");
  const select = document.getElementById("catalog-admin-select");
  const message = document.getElementById("catalog-admin-message");
  let catalog = [];
  let catalogBusy = false;
  let sessionGeneration = 0;
  const amount = (name, label) => `<label>${label}<input name="${name}" type="number" min="0" max="999999999999.99" step="0.01" required></label>`;
  window.manualQuoteControls = (request) => `
    <details class="quote-breakdown"><summary>Crear cotización DEMO</summary>
    <p>Importes de todo el viaje, sin alojamiento. No es un precio comercial.</p>
    <form class="manual-quote-form operator-form" data-request-id="${escapeHtml(request.request_id)}">
      ${amount("net_amount", "Costo neto")}${amount("margin", "Margen")}${amount("taxes", "Impuestos")}
      <label>Moneda<select name="currency"><option>USD</option><option>CLP</option><option>EUR</option><option>BRL</option></select></label>
      <label>Justificación<input name="reason" minlength="3" maxlength="1000" required></label>
      <button type="submit">Crear pendiente de aprobación</button>
    </form></details>`;
  window.paymentControls = (quote) => {
    if (quote.status !== "APPROVED") return "";
    const payment = (dashboardState.payments || []).find(p => p.quote_id === quote.quote_id);
    if (payment) return `<p>Pago ${escapeHtml(payment.provider)} #${escapeHtml(payment.payment_id)}: ${formatAmount(payment.amount, quote.breakdown?.currency)} · ${escapeHtml(payment.status)}. Sin cobro real.</p>`;
    return `<form class="demo-payment-form operator-form" data-quote-id="${escapeHtml(quote.quote_id)}">
      <label>Monto DEMO (${escapeHtml(quote.breakdown?.currency || "USD")})<input name="amount" type="number" min="0.01" max="${escapeHtml(quote.total)}" step="0.01" value="${escapeHtml(quote.total)}" required></label>
      <button type="submit">Preparar pago DEMO</button><p>No realiza ningún cobro.</p></form>`;
  };
  function readEditor() {
    const data = new FormData(form);
    const translations = {};
    for (const lang of ["en", "pt"]) {
      const name = data.get(`name_${lang}`).trim();
      const description = data.get(`description_${lang}`).trim();
      if (name || description) translations[lang] = {name, description};
    }
    return {name: data.get("name"), destination: data.get("destination"), category: data.get("category"),
      description: data.get("description"), duration_days: Number(data.get("duration_days")),
      is_active: form.elements.is_active.checked, translations,
      itinerary: JSON.parse(data.get("itinerary") || "[]")};
  }
  function populate(tour) {
    form.reset();
    form.elements.is_active.checked = tour?.is_active ?? true;
    for (const key of ["name", "destination", "category", "description", "duration_days"]) {
      if (tour) form.elements[key].value = tour[key];
    }
    for (const lang of ["en", "pt"]) {
      form.elements[`name_${lang}`].value = tour?.translations?.[lang]?.name || "";
      form.elements[`description_${lang}`].value = tour?.translations?.[lang]?.description || "";
    }
    form.elements.itinerary.value = JSON.stringify(tour?.itinerary || [], null, 2);
  }
  async function loadCatalog(preferred = "") {
    const gen = sessionGeneration;
    const rows = await api("/api/operator/catalog");
    if (gen !== sessionGeneration || operatorDashboard.hidden) return;
    catalog = rows;
    select.replaceChildren(new Option("Nuevo tour", ""));
    catalog.forEach(t => select.add(new Option(`${t.name}${t.is_active ? "" : " (archivado)"}`, String(t.id))));
    select.value = preferred;
    populate(catalog.find(t => String(t.id) === select.value));
  }
  select.addEventListener("change", () => populate(catalog.find(t => String(t.id) === select.value)));
  document.getElementById("catalog-admin-refresh").addEventListener("click", async () => {
    try { await loadCatalog(select.value); setMessage(message, "Catálogo actualizado."); }
    catch (error) { setMessage(message, error.message, true); }
  });
  operatorDashboard.addEventListener("click", async event => {
    if (!event.target.closest('[data-view="catalog"]')) return;
    try { await loadCatalog(); } catch (error) { setMessage(message, error.message, true); }
  });
  const resetSession = () => { sessionGeneration++; catalog = []; select.replaceChildren(new Option("Nuevo tour", "")); populate(); message.textContent = ""; message.hidden = true; };
  document.addEventListener("travel:operator-logout", resetSession);
  operatorDashboard.addEventListener("submit", async event => {
    const target = event.target;
    if (!target.matches(".manual-quote-form, .demo-payment-form, #catalog-admin-form")) return;
    event.preventDefault();
    if (target.dataset.busy === "true" || (target === form && catalogBusy)) return;
    if (!target.reportValidity()) return;
    const submit = target.querySelector('button[type="submit"]');
    target.dataset.busy = "true";
    submit.disabled = true;
    if (target === form) { catalogBusy = true; select.disabled = true; document.getElementById("catalog-admin-refresh").disabled = true; }
    try {
      let url, body, method = "POST";
      if (target === form) {
        body = readEditor();
        url = "/api/operator/catalog" + (select.value ? `/${encodeURIComponent(select.value)}` : "");
        method = select.value ? "PATCH" : "POST";
      } else if (target.matches(".manual-quote-form")) {
        url = `/api/operator/requests/${encodeURIComponent(target.dataset.requestId)}/manual-quote`;
        body = Object.fromEntries(new FormData(target));
      } else {
        url = "/api/operator/payments";
        body = {quote_id: Number(target.dataset.quoteId), amount: new FormData(target).get("amount")};
      }
      const result = await api(url, {method, headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
      if (target === form) {
        await loadCatalog(String(result.id)); setMessage(message, "Tour guardado.");
      } else {
        await loadDashboard();
        setMessage(operatorMessage, target.matches(".manual-quote-form") ? "Cotización DEMO creada, pendiente de aprobación." : "Pago DEMO preparado. Sin cobro real.");
      }
    } catch (error) {
      if (error.status === 401) showLogin();
      setMessage(target === form ? message : operatorMessage, error.message, true);
    } finally { target.dataset.busy = "false"; submit.disabled = false; if (target === form) { catalogBusy = false; select.disabled = false; document.getElementById("catalog-admin-refresh").disabled = false; } }
  });
  document.getElementById("pending-kind").addEventListener("change", renderPending);
  document.getElementById("pending-order").addEventListener("change", renderPending);
  document.getElementById("history-kind").addEventListener("change", renderHistory);
  if (!operatorDashboard.hidden) renderDashboard();
})();

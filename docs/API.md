# API

Documentación interactiva: `/docs`.

## Públicos

- `GET /api/health`
- `GET /api/integrations`
- `GET /api/public-config` — devuelve solo la configuración pública de WhatsApp.
- `GET /api/tours`
- `GET /api/tours/{tour_id}`
- `POST /api/journey`

### Crear una solicitud

`POST /api/journey`

```json
{
  "first_name": "Ada",
  "last_name": "Ejemplo",
  "email": "cliente@example.com",
  "origin": "Chile",
  "language": "en",
  "destinations": ["Patagonia", "Santiago"],
  "travel_motives": ["Photography", "Nature"],
  "travel_period": "January 2027",
  "duration_days": 7,
  "travelers": 2,
  "include_accommodation": true,
  "accommodation_preferences": "Boutique hotel",
  "message": "Vegetarian meals, please",
  "consent": true
}
```

`destinations` acepta una o más opciones: Santiago, Valparaíso, Wine Country,
Andes Mountains, Patagonia, Argentina, Rio de Janeiro o `I'm not sure yet`
(esta última es exclusiva). `travel_motives` también admite varias opciones.
`travel_period` acepta una fecha, un rango o una temporada; las fechas ISO
(`YYYY-MM-DD`) y `DD/MM/YYYY` detectadas no pueden estar en el pasado.
`duration_days` debe estar entre 1 y 90; viajeros entre 1 y 30. El idioma puede
ser `en`, `es` o `pt`. Las solicitudes antiguas con `name`, `destination` y
`travel_style` siguen siendo aceptadas.

La estimación multiplica las tarifas diarias por viajeros y duración, y guarda
las fichas tarifarias y versiones usadas en el desglose. La duración se reparte
por igual entre destinos seleccionados. Si se solicita alojamiento, el operador
lo cotiza por separado; no está incluido en la estimación DEMO.

## Operador

Todos los endpoints `/api/operator/*`, excepto el propio login, requieren una
sesión de operador en cookie HttpOnly.

- `POST /api/operator/auth/login`
- `POST /api/operator/auth/logout`
- `GET /api/operator/auth/me`
- `GET /api/operator/quotes` — pendientes.
- `GET /api/operator/quotes/history` — aprobadas o rechazadas.
- `PATCH /api/operator/quotes/{quote_id}/price` — modifica el total y registra
  usuario, valores anterior/nuevo y motivo.
- `POST /api/operator/quotes/{quote_id}/approval` — aprueba o rechaza; el rechazo
  exige `rejection_reason`.
- `POST /api/operator/requests/{request_id}/pipedrive-retry`
- `GET /api/operator/integration-events?limit=100`

Login:

```json
{
  "username": "operador",
  "password": "configurada-localmente"
}
```

Aprobar:

```json
{"approved": true}
```

Rechazar:

```json
{"approved": false, "rejection_reason": "No hay disponibilidad en esa temporada"}
```

Ajustar precio:

```json
{"total": "2500.00", "reason": "Ajuste autorizado por temporada"}
```

## Pagos

Requiere autenticación del operador.
`POST /api/operator/payments`

```json
{"quote_id": 1, "amount": "500.00"}
```

Devuelve conflicto si la cotización no está aprobada o ya tiene un pago, y
rechaza montos mayores al total. El proveedor actual es DEMO; no se realiza un
cobro real. Los importes monetarios se reciben y devuelven como cadenas
decimales para evitar perder precisión en el transporte JSON.

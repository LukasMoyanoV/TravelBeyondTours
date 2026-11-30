# API

API FastAPI 2.0.0 (versión de la aplicación), documentación interactiva `/docs`. Los cuatro routers declaran 19 operaciones HTTP.

## Públicos (7 operaciones)

| Método | Ruta | Función |
|---|---|---|
| GET | `/api/health` | Estado del servicio. |
| GET | `/api/integrations` | Presencia de configuración externa, no prueba de conectividad. |
| GET | `/api/public-config` | Número público de WhatsApp o null. |
| GET | `/api/tours` | Catálogo y tarifa pública de referencia. |
| GET | `/api/tours/{tour_id}` | Detalle e itinerario; 404 si no existe. |
| POST | `/api/journey` | Crear solicitud de viaje (201). |
| POST | `/api/tour-inquiries` | Guardar consulta de tour (201). |

### Crear solicitud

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

`destinations` admite varias opciones y `I'm not sure yet` es exclusiva. `travel_motives` admite varias opciones. `travel_period` puede ser fecha, rango o temporada; las fechas ISO y DD/MM/YYYY detectadas no pueden estar en el pasado. Duración de 1 a 90 días; viajeros de 1 a 30; idiomas en/es/pt. Las solicitudes antiguas con `name`, `destination` y `travel_style` siguen siendo aceptadas. Consulta el esquema vivo de `/docs` para límites y campos completos.

La duración se reparte por igual entre destinos. La estimación usa tarifas y versiones guardadas en el desglose, y no incluye alojamiento. La respuesta pública contiene `message`, `response_time`, `request_id` y `status` (`QUOTE_PENDING_HITL` o `PENDING_MANUAL_QUOTE`). No contiene precios internos.

### Consulta sobre tour

`POST /api/tour-inquiries` recibe nombre, apellido, correo, nombre del tour, mensaje, idioma y consentimiento. Persiste el registro y devuelve `message` e `inquiry_id`. La lista de consultas es exclusiva del operador.

### Catálogo y detalle

Se selecciona la tarifa activa de estilo `*` con menor `public_rate`, desempate por id. `base_price` es una cadena decimal cuando hay tarifa, y `null` cuando no hay. `price_is_demo` indica su carácter de demostración; `currency` se incluye cuando hay tarifa. No se confirma disponibilidad ni una reserva mediante estos endpoints.

## Operador (11 operaciones)

Excepto login, requieren sesión en cookie HttpOnly; las escrituras con Origin ajeno se rechazan.

| Método | Ruta | Función |
|---|---|---|
| POST | `/api/operator/auth/login` | Iniciar sesión. |
| POST | `/api/operator/auth/logout` | Eliminar cookie. |
| GET | `/api/operator/auth/me` | Identificar sesión. |
| GET | `/api/operator/requests/manual` | Solicitudes sin tarifa. |
| GET | `/api/operator/quotes` | Cotizaciones pendientes. |
| GET | `/api/operator/quotes/history` | Aprobadas y rechazadas. |
| GET | `/api/operator/tour-inquiries` | Consultas de tour guardadas. |
| PATCH | `/api/operator/quotes/{quote_id}/price` | Ajuste auditado. |
| POST | `/api/operator/quotes/{quote_id}/approval` | Aprobar o rechazar. |
| POST | `/api/operator/requests/{request_id}/pipedrive-retry` | Reintentar sincronización con cotización existente. |
| GET | `/api/operator/integration-events?limit=100` | Consultar eventos; límite 1–500. |

Ejemplos de cuerpos JSON:

**Login**

```json
{"username":"operador","password":"configurada-localmente"}
```

**Ajuste de precio**

```json
{"total":"2500.00","reason":"Ajuste autorizado por temporada"}
```

**Aprobación**

```json
{"approved":true}
```

**Rechazo**

```json
{"approved":false,"rejection_reason":"No hay disponibilidad en esa temporada"}
```

No existe todavía una operación para crear una cotización manual desde una solicitud sin tarifa.

## Pagos (1 operación)

`POST /api/operator/payments` requiere sesión de operador y devuelve 201 si prepara el registro DEMO.

```json
{"quote_id":1,"amount":"500.00"}
```

Requiere cotización aprobada y monto positivo que no supere el total. Rechaza pagos duplicados. La respuesta identifica el registro, estado, proveedor, identificador externo (si existe) y mensaje; no confirma una transacción real. Los importes de las solicitudes y respuestas que incluyen montos usan cadenas decimales como representación recomendada.

## Errores

| HTTP | Significado |
|---|---|
| 401 | Sesión ausente/inválida o credenciales incorrectas. |
| 403 | Origen no permitido por middleware. |
| 404 | Recurso inexistente. |
| 409 | Conflicto de estado, pago duplicado o solicitud sin cotización para reintento. |
| 422 | Validación de entrada o regla de negocio. |
| 503 | Credenciales de operador no configuradas. |

Los errores de dominio se devuelven como `{"detail":"mensaje"}`. Los errores automáticos de validación de FastAPI pueden contener una lista de detalles. El rechazo de origen devuelve texto plano. Consultar `/docs` y el código para el contrato efectivo; no todos los errores de dominio están declarados explícitamente en OpenAPI.

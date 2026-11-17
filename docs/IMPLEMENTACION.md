# Correspondencia requisitos → proyecto

| Requisito | Implementación |
|---|---|
| RF-01 Design My Journey | `POST /api/journey`, validación y asistente público en cinco pasos (EN/ES/PT) |
| RF-02 Catálogo y reserva | `GET /api/tours` y catálogo frontend |
| RF-03 Google Maps | Integración aún pendiente; solo estado de configuración |
| RF-04 WhatsApp | Enlace configurable con número público y mensaje de origen |
| RF-05 Stripe | Aún pendiente; pagos registrados solo en modo DEMO |
| RF-06 Pipedrive | Personas, tratos, etiqueta de origen, sincronización y reintento |
| RF-07 LEGOVIC Photography | Galería pendiente |
| RF-09 Motor de cotización | Fichas tarifarias, impuestos, margen, temporada y versión auditable |
| RF-10 Estado de viaje | Endpoint público con token seguro pendiente |
| RF-11 Fichas de producto | Modelo y catálogo; endpoints de administración pendientes |
| HITL | Cookie de operador, precio editable con auditoría y aprobación/rechazo |
| Privacidad | Consentimiento y fecha guardados; aviso provisional requiere revisión legal |
| CORS | Orígenes enumerados en `CORS_ORIGINS`; sin comodín |
| Registro | Eventos de sincronización CRM y pagos DEMO en `integration_events` |
| Persistencia | Migración aditiva SQLite; `.env` y base local excluidos de Git |

## Flujo de solicitud

Cliente → formulario y consentimiento → validación → ficha tarifaria → snapshot de
cotización → solicitud y cotización guardadas → intento de sincronización CRM.

El fallo de Pipedrive no revierte la solicitud: registra el evento y deja la
sincronización pendiente de reintento.

## Flujo HITL y pago

Operador inicia sesión → revisa desglose → registra ajustes si corresponde →
aprueba o rechaza con identidad y fecha → sincronización de estado del trato →
pago DEMO permitido solo una vez y después de aprobación.

## Datos de precios

`tariff_cards` contiene destino, estilo, temporada, vigencia, tarifa neta,
tarifa pública, impuestos, moneda, versión y bandera DEMO. Cada `quotes` guarda
un desglose propio para conservar el cálculo que se usó, aunque las tarifas
cambien más adelante.

El catálogo y los precios de ejemplo se cargan manualmente con
`python -m backend.seed_demo_data`; el arranque normal no inserta datos.

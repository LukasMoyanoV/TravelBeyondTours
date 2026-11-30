# Correspondencia requisitos → proyecto

Estado de implementación de la rama `mejora/estabilizacion`, revisión estática del 29 de noviembre de 2026. Los identificadores provienen de la matriz anterior; esta revisión no reemplaza la auditoría final de todos los requisitos originales.

| Requisito | Implementación y alcance |
|---|---|
| RF-01 Design My Journey | `POST /api/journey`, validación y asistente público EN/ES/PT; guarda solicitudes sin tarifa. |
| RF-02 Catálogo y reserva | API de catálogo y detalle, frontend de destinos y consulta de tour. No se acredita una reserva comercial confirmada. |
| RF-03 Google Maps | Mapa visible implementado con Leaflet/OpenStreetMap; integración específica Google Maps pendiente, solo estado de configuración. |
| RF-04 WhatsApp | Enlace configurable con número público y mensaje de origen. |
| RF-05 Stripe | Pendiente el cobro real; endpoint protegido de pago DEMO. |
| RF-06 Pipedrive | Creación de persona/trato, etiqueta, sincronización de estado y total, registro y reintento. Conectividad real pendiente de evidencia. |
| RF-07 LEGOVIC Photography | Galería pendiente. |
| RF-09 Motor de cotización | Fichas tarifarias, impuestos, margen, temporada, moneda y versión auditable; Decimal. |
| RF-10 Estado de viaje | Endpoint público con token seguro pendiente. |
| RF-11 Fichas de producto | Modelo y catálogo; endpoints de administración pendientes. |
| HITL | Autenticación del operador, ajuste auditado, aprobación y rechazo con motivo, historial. Creación manual de cotización pendiente. |
| Privacidad | Consentimiento con fecha y versión; aviso provisional requiere revisión legal. |
| CORS | Orígenes explícitos sin comodín y control de Origin en escrituras de operador. |
| Registro | Eventos de sincronización CRM y pagos DEMO en `integration_events`. |
| Persistencia | PostgreSQL principal y revisiones Alembic; SQLite explícito para desarrollo/pruebas y archivo histórico. |

## Flujo de solicitud

Cliente → validación de formulario y consentimiento → búsqueda de fichas tarifarias → persistencia de cliente y solicitud. Si existe tarifa aplicable, se guarda la cotización con snapshot y estado `PENDING_HITL` y se intenta la sincronización CRM después del commit. La respuesta pública indica identificador y estado de solicitud, sin importes internos. Si no existe tarifa, se conserva `PENDING_MANUAL_QUOTE` para consulta del operador. El fallo CRM registra un evento y deja la sincronización pendiente de reintento.

## Flujo HITL y pago

Operador autenticado → revisa desglose → ajusta precio con motivo y auditoría → aprueba o rechaza con identidad y fecha → sincroniza estado y total con Pipedrive. El pago DEMO solo puede prepararse tras aprobación, con monto válido y no superior al total. La unicidad por cotización se aplica también a nivel de base de datos. No se realiza un cobro.

## Precios y precisión

`tariff_cards` contiene destino, estilo, temporada, vigencia, unidad, tarifas neta y pública, impuestos, moneda, versión y bandera DEMO. `quotes.breakdown` conserva el cálculo y fichas utilizadas. Los montos usan `NUMERIC(14,2)` y las tasas `NUMERIC(9,6)`; el servicio calcula con Decimal y redondea importes a dos decimales. El catálogo selecciona la tarifa activa de estilo `*` de menor precio (desempate por id). La cotización personalizada usa las reglas de `pricing.py`; el alojamiento solicitado no está incluido en la estimación. SQLite no garantiza precisión fija en almacenamiento como PostgreSQL; `create_all` no altera los tipos físicos de columnas existentes.

## Transición de SQLite a PostgreSQL

La auditoría histórica documentada previamente registró 26 identificadores con contenido idéntico, 36 con diferencias y 15 exclusivos de PostgreSQL. Estos son resultados de la comparación de ese momento, no conteos actuales ni prueba de identidad de negocio. Dado que los datos históricos de SQLite eran de demostración, se decidió no transferirlos. PostgreSQL es la fuente principal; SQLite se conserva como alternativa y archivo histórico.

Las revisiones disponibles son `b634e5169822`, `91f26a0c4d7b` y `c4f81a2d0b93` (head en la revisión). El arranque PostgreSQL comprueba la revisión aplicada; la actualización se ejecuta explícitamente con `alembic upgrade head` tras validar destino y respaldo. `.env` es privado y `DATABASE_URL` es obligatoria.

## Arquitectura y optimización

La aplicación es un monolito modular, con cuatro routers, cuatro servicios principales y un paquete de integraciones. El manejo de configuración y errores de dominio se centraliza. El catálogo no vacío usa dos consultas de lectura y las listas de solicitudes/cotizaciones precargan relaciones. No se han registrado métricas de latencia o capacidad. Consulta [Arquitectura 4+1](ARQUITECTURA.md).

## Evidencias y limitaciones

La suite contiene 18 métodos de prueba, incluido el conteo de consultas del catálogo y la consistencia de precios del detalle. Está adaptada a SQLite temporal y PostgreSQL local aislado. La revisión del código no prueba su ejecución: registrar resultados de ambas suites, `alembic current`, `alembic check`, validación de respaldos y pruebas reales de integración antes del cierre formal. El catálogo DEMO se carga explícitamente mediante `python -m backend.seed_demo_data`; no se carga al arrancar normalmente.

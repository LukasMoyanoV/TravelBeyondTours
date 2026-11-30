# Matriz de verificación final — Travel Beyond Tours

Completar con evidencia real antes de declarar la entrega cerrada. Estado inicial: **pendiente de prueba final**. No equivale a aprobado. Los módulos señalados como DEMO no son servicios comerciales.

| ID | Requerimiento | Implementación prevista / referencia | Criterio de aceptación | Estado / evidencia |
|---|---|---|---|---|
| R01 | Catálogo público | GET /api/tours, catálogo dinámico | Solo tours publicados, estado de carga/error, sin precio comercial engañoso | Pendiente |
| R02 | Detalle e itinerario | GET /api/tours/{id}, tour.html | Días ordenados, 404 para archivados, consulta conserva ID seleccionado y nombre original | Pendiente |
| R03 | Idiomas | translations.js y Tour.translations | EN/ES/PT en navegación y textos de tours configurados; advertir idioma original de itinerarios | Pendiente |
| R04 | Mapa | destinations-map.js, Leaflet/OSM | Marcadores, selección, idioma, carga diferida, recuperación sin Leaflet | Pendiente |
| R05 | Diseño de viajes | design.html, JourneyRequest | Cinco pasos; destinos, fechas, motivos, alojamiento, contacto y consentimiento | Pendiente |
| R06 | Persistencia | PostgreSQL, SQLAlchemy | Solicitud y cliente registrados; no exponer desglose interno públicamente | Pendiente |
| R07 | Motor de tarifas | services/pricing.py | Decimal, tarifas activas, temporadas, viajero/día, manejo de moneda incompatible | Pendiente |
| R08 | Sin tarifa | journey_service.py, operator_tools.py | Solicitud conservada; operador genera cotización DEMO sin tarifa y con justificación | Pendiente |
| R09 | HITL | quote_service.py | Aprobar/rechazar solo pendientes; motivo de rechazo, responsable y fecha registrados | Pendiente |
| R10 | Auditoría de precio | QuoteAdjustment | Ajuste de total auditado; valores decimales coherentes con snapshot | Pendiente |
| R11 | Pipedrive | integrations/pipedrive.py | Sincronización y reintento; verificar en entorno autorizado si se dispone de credenciales | Pendiente; mock no prueba servicio real |
| R12 | Pago | payment_service.py | Preparación DEMO solo aprobados; monto válido; uno por cotización; ningún cobro | Pendiente / DEMO |
| R13 | Acceso operador | auth.py, router protegido | 401 sin sesión, cookie segura en producción, origen no permitido rechazado | Pendiente |
| R14 | Gestión catálogo | operator_tools.py, operator-tools.js | Crear, editar, archivar y republicar; traducciones persistentes; itinerario válido | Pendiente |
| R15 | UI operador | operator.html | Buscar, filtrar, ordenar; ver cotizaciones y pagos DEMO | Pendiente |
| R16 | Seguridad de datos | schemas.py, salida escapada | Datos inválidos rechazados; sin credenciales en Git; protección de operaciones administrativas | Pendiente |
| R17 | Responsive y accesibilidad | responsive.css, accessibility.css | Sin desborde; foco visible; teclado; revisión manual de contraste y lector de pantalla | Pendiente |
| R18 | Rendimiento | defer, lazy loading, optimización de consultas | Lighthouse medido; 2 SELECTs en catálogo con datos; revisar disponibilidad de fotografías | Pendiente |
| R19 | Base y migraciones | Alembic, scripts de validación | Head aplicado, alembic check OK; respaldo y restauración aislada verificada | Pendiente |
| R20 | Pruebas y documentación | unittest, Playwright, README, docs | Registrar comando, fecha, commit, resultado y limitaciones | Pendiente |

## Registro de evidencia

| Evidencia | Comando o captura | Fecha/commit | Resultado | Observaciones |
|---|---|---|---|---|
| E01 | unittest SQLite | — | — | — |
| E02 | unittest PostgreSQL de pruebas | — | — | — |
| E03 | Chromium/Playwright | — | — | — |
| E04 | alembic current/check | — | — | — |
| E05 | validate_postgresql / validate_finances | — | — | — |
| E06 | Respaldo y restauración aislada | — | — | — |
| E07 | Flujo manual cliente-operador | — | — | Datos de prueba exclusivamente |
| E08 | Lighthouse, dispositivos y accesibilidad | — | — | Registrar condiciones de medición |
| E09 | Pipedrive | — | — | Distinguir mock y servicio autorizado |

**Clasificación:** Implementado y verificado, implementado pendiente de prueba, simulado/DEMO, parcial, fuera de alcance. No declarar cumplimiento WCAG, PCI DSS ni seguridad productiva sin evaluación formal. Comparar además cada requisito de la pauta original del curso; esta matriz deriva del código y del plan, no sustituye una pauta académica que no se haya revisado.

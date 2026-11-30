# Travel Beyond Tours — Informe técnico consolidado (borrador de cierre)

**Versión:** completar con commit y fecha de entrega. **Estado:** borrador, resultados por completar. Integrar con el formato y los informes académicos existentes; no sustituir dedicatorias, agradecimientos, rúbrica ni evidencias aprobadas.

## 1. Resumen ejecutivo

Travel Beyond Tours es un prototipo académico para la recepción y gestión de solicitudes de viajes privados en Chile y Sudamérica. El sistema separa el sitio público, el diseño de viajes y las herramientas de administración. Las cotizaciones pueden generarse mediante reglas tarifarias o, cuando no existe una tarifa aplicable, mediante revisión del operador. La aprobación humana precede a la preparación de pagos DEMO. No se realizan cobros reales.

## 2. Problema, objetivos y alcance

El problema abordado es la gestión manual y dispersa de preferencias de viaje, tarifas y solicitudes. El objetivo técnico es centralizar la información, preservar solicitudes sin tarifa, registrar decisiones y ofrecer interfaces diferenciadas. El alcance es local/académico. La integración con Pipedrive debe distinguirse entre pruebas simuladas y pruebas autorizadas reales. Las fotos y mapas dependen de servicios externos; se dispone de manejo de fallos. No se contempla un sistema bancario, un marketplace ni una plataforma comercial certificada.

## 3. Arquitectura y tecnologías

- Frontend: HTML, CSS y JavaScript nativo, Leaflet/OpenStreetMap, traducciones EN/ES/PT, diseño adaptable.
- Backend: FastAPI, Pydantic, SQLAlchemy, psycopg y Alembic. Separación de routers, servicios, modelos, esquemas, autenticación, configuración e integraciones.
- Datos: PostgreSQL como fuente principal; SQLite temporal para pruebas y compatibilidad histórica, no como una segunda fuente sincronizada.
- Integraciones: Pipedrive con eventos y reintentos; WhatsApp mediante enlace configurado; pagos DEMO. No afirmar ejecución de Stripe real.

### 3.1 Vista lógica y componentes

```mermaid
flowchart LR
    Cliente[Cliente] --> Web[Frontend público]
    Operador[Operador] --> Admin[Panel operador]
    Web --> API[FastAPI: routers públicos y journeys]
    Admin --> Auth[Autenticación de operador]
    Auth --> API2[Routers de operador y pagos]
    API --> Services[Servicios de negocio]
    API2 --> Services
    Services --> DB[(PostgreSQL)]
    Services --> CRM[Pipedrive]
    Web --> Map[Leaflet / OpenStreetMap]
```

### 3.2 Vistas 4+1

- Lógica: entidades de cliente, solicitud, tarifa, cotización, producto, itinerario, pago y eventos.
- Desarrollo: módulos backend, routers, servicios, integraciones, frontend y pruebas.
- Procesos: recepción de solicitud, cálculo, revisión manual, aprobación/rechazo y sincronización.
- Física: navegador, servidor Uvicorn/FastAPI local, PostgreSQL; servicios externos por HTTPS.
- Escenarios: flujo cliente-operador, ausencia de tarifas, error de integración y pago DEMO. Integrar los diagramas existentes de docs/ARQUITECTURA.md, actualizándolos con las rutas nuevas.

## 4. Modelo de datos

| Entidad | Función |
|---|---|
| Customer | Identidad y contacto del cliente |
| TravelRequest | Preferencias, fechas, viajeros, consentimiento y estado |
| TariffCard | Tarifas, vigencia, moneda, impuestos y versión de regla |
| Quote | Valores decimales, desglose JSON y decisión HITL; tariff_id nullable |
| QuoteAdjustment | Historial de modificaciones de precio |
| Tour / Itinerary | Catálogo e itinerario por día; publicación y traducciones comerciales |
| TourInquiry | Consulta independiente que conserva el nombre original del tour |
| Payment | Preparación DEMO, un registro por cotización aprobada |
| IntegrationEvent | Registro de eventos de integración y cotización manual |

No afirmar unicidad general de Quote.request_id como restricción de base; la creación manual bloquea la fila de solicitud en PostgreSQL y verifica la existencia previa. La migración e27c69c5a410 incorpora is_active y translations en tours; verificar que realmente se aplicó. El archivo SQLite histórico no debe importarse ni sobrescribirse sin una decisión explícita y respaldo.

## 5. Flujos de negocio

Solicitud con tarifa: QUOTE_PENDING_HITL → cotización PENDING_HITL → APPROVED o REJECTED. Sin tarifa compatible: PENDING_MANUAL_QUOTE → cotización DEMO justificada → mismo proceso HITL. El total manual se calcula como costo neto más margen más impuestos, para todo el viaje y sin alojamiento. Las cotizaciones automáticas conservan su desglose de tarifas. La edición de total deja auditoría; Pipedrive puede quedar pendiente para reintento. Después de la aprobación puede prepararse un pago DEMO, sin cargo real. El catálogo permite archivar sin eliminar físicamente el tour.

## 6. API (resumen para actualizar docs/API.md)

| Método y ruta | Acceso / propósito |
|---|---|
| GET /api/health | Público, estado del servicio |
| GET /api/tours | Público, tours publicados y traducciones |
| GET /api/tours/{tour_id} | Público, detalle e itinerario |
| POST /api/journey | Público, crear solicitud con consentimiento |
| POST /api/tour-inquiries | Público, consulta de tour |
| POST /api/operator/auth/login | Autenticación |
| GET /api/operator/auth/me | Sesión operador |
| POST /api/operator/auth/logout | Cerrar sesión |
| GET /api/operator/requests/manual | Operador, pendientes sin tarifa |
| POST /api/operator/requests/{request_id}/manual-quote | Operador, cotización DEMO manual |
| GET /api/operator/quotes / quotes/history | Operador, pendientes/historial |
| PATCH /api/operator/quotes/{quote_id}/price | Operador, ajuste auditado |
| POST /api/operator/quotes/{quote_id}/approval | Operador, decisión HITL |
| POST /api/operator/requests/{request_id}/pipedrive-retry | Operador, reintento de CRM |
| GET /api/operator/tour-inquiries / integration-events | Operador, consultas/eventos |
| GET /api/operator/payments | Operador, pagos registrados |
| POST /api/operator/payments | Operador, preparar pago DEMO |
| GET /api/operator/catalog | Operador, catálogo completo |
| POST /api/operator/catalog | Operador, crear tour |
| PATCH /api/operator/catalog/{tour_id} | Operador, editar/publicar/archivar |

Consultar OpenAPI real en /docs para completar los esquemas, códigos y parámetros. No incluir valores privados ni credenciales.

## 7. Seguridad y privacidad

Validación Pydantic, consentimiento obligatorio, salida escapada, cookies HttpOnly/SameSite, control de origen de operaciones del operador y separación de secretos en .env. Montos con Decimal. El proyecto no sustituye una auditoría de seguridad ni cumple automáticamente una norma. El bloqueo de envíos repetidos en la interfaz no garantiza idempotencia ante reintentos de red. El acceso administrativo se basa en la cuenta configurada y no en un sistema RBAC multiusuario.

## 8. Pruebas y resultados

Completar después de ejecutar realmente las pruebas. Incluir el commit probado y las condiciones.

| Prueba | Resultado real | Evidencia |
|---|---|---|
| Backend SQLite temporal | Pendiente | — |
| Backend PostgreSQL aislado | Pendiente | — |
| Chromium con API simulada | Pendiente | — |
| Migraciones y validadores de integridad | Pendiente | — |
| Flujo real local cliente-operador con datos ficticios | Pendiente | — |
| Rendimiento y accesibilidad manual | Pendiente | — |
| Pipedrive real autorizado (si aplica) | Pendiente | — |

## 9. Instalación y operación

Windows, Python 3.11, entorno virtual, dependencias requirements.txt, PostgreSQL local, configuración .env desde .env.example, respaldo previo y migración con Alembic. Ejecutar `python -m uvicorn backend.main:app --reload` para desarrollo. Sitio en `/`, diseñador en `/design.html`, operador en `/operator.html` y documentación OpenAPI en `/docs`. Playwright/Chromium solo para pruebas. No ejecutar seed_demo_data sobre una base con cambios comerciales que deban conservarse.

## 10. Limitaciones y mejoras futuras

Pagos reales fuera de alcance; verificar Pipedrive en ambiente autorizado. Los itinerarios conservan su idioma original; las traducciones de nombre/descripción se editan por tour y recurren al original si faltan. Destinos admitidos tienen coordenadas configuradas; las fotos son referenciales. No hay idempotencia persistente para solicitudes públicas, ni auditoría formal de seguridad/accesibilidad. La gestión tarifaria se mantiene en la estructura existente; el editor de itinerarios usa JSON. No se han acreditado resultados de pruebas hasta completar el apartado 8.

## 11. Conclusiones

Redactar la conclusión definitiva únicamente a partir de los resultados reales, alcance cubierto y limitaciones. Indicar qué requisitos quedan implementados, simulados o pendientes y explicar las decisiones de arquitectura. Adjuntar la matriz de requerimientos y las evidencias; actualizar README.md y docs/API.md, ARQUITECTURA.md, IMPLEMENTACION.md y GUIA_PARA_COLABORADORES.md sin eliminar la documentación anterior necesaria para la entrega.

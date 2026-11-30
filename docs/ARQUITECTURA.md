# Arquitectura de Travel Beyond Tours — modelo 4+1

## 1. Alcance y decisiones

Descripción de la implementación de la rama `mejora/estabilizacion` revisada el 29 de noviembre de 2026. El sistema es un monolito modular: una aplicación FastAPI sirve el frontend estático y la API REST; los módulos separan responsabilidades sin desplegar microservicios independientes. PostgreSQL es el motor principal, con SQLite como alternativa explícita. La revisión es estática y no certifica pruebas, rendimiento, conectividad de terceros ni preparación para producción.

## 2. Vista lógica (diagrama de clases de persistencia)

Los siguientes son los diez modelos SQLAlchemy, con atributos representativos, no un listado exhaustivo. Las multiplicidades reflejan las restricciones del esquema, no solamente el comportamiento previsto del servicio.

```mermaid
classDiagram
    class Customer {
        +int id
        +string name
        +string email
        +string country
    }
    class TravelRequest {
        +int id
        +int customer_id
        +JSON destinations
        +int duration_days
        +int travelers
        +bool consent
        +string status
        +string integration_sync_status
    }
    class TariffCard {
        +int id
        +string destination
        +string travel_style
        +string rate_unit
        +Decimal net_rate
        +Decimal public_rate
        +Decimal tax_rate
        +string rule_version
    }
    class Quote {
        +int id
        +int request_id
        +int tariff_id
        +Decimal total
        +JSON breakdown
        +string status
        +int pipedrive_deal_id
    }
    class QuoteAdjustment {
        +int id
        +int quote_id
        +Decimal previous_total
        +Decimal new_total
        +string changed_by
        +string reason
    }
    class Payment {
        +int id
        +int quote_id
        +Decimal amount
        +string status
        +string provider
    }
    class IntegrationEvent {
        +int id
        +int request_id
        +int quote_id
        +string provider
        +string status
    }
    class Tour {
        +int id
        +string name
        +string destination
        +Decimal base_price
    }
    class Itinerary {
        +int id
        +int tour_id
        +int day_number
        +string title
    }
    class TourInquiry {
        +int id
        +string tour_name
        +string email
        +bool consent
        +string message
    }
    Customer "1" -- "0..*" TravelRequest : solicita
    TravelRequest "1" -- "0..*" Quote : cotiza
    TariffCard "0..1" -- "0..*" Quote : tarifa de referencia
    Quote "1" -- "0..*" QuoteAdjustment : audita
    Quote "1" -- "0..1" Payment : prepara
    TravelRequest "0..1" -- "0..*" IntegrationEvent : registra
    Quote "0..1" -- "0..*" IntegrationEvent : registra
    Tour "1" -- "0..*" Itinerary : contiene
```

Una solicitud se crea con cero o una cotización en el flujo actual, aunque `quotes.request_id` no es único en el esquema. Un pago por cotización está respaldado por `uq_payments_quote_id`. Una cotización puede guardar varias tarifas en `breakdown.destination_tariffs`; `tariff_id` referencia solo la primera. `TourInquiry` almacena el nombre del tour, sin clave foránea hacia `Tour`. La autenticación se configura por entorno, sin entidad de usuario operador en la base.

Los montos se modelan con `Numeric(14,2)` y las tasas con `Numeric(9,6)`. El cálculo usa Decimal y el transporte de importes usa cadenas decimales donde corresponde; Pipedrive recibe una conversión a float en su límite HTTP.

## 3. Vista de desarrollo (componentes y paquetes)

```mermaid
flowchart TB
    UI[frontend: HTML CSS JS]
    Main[main.py: FastAPI y middleware]
    subgraph Routers[routers]
      Public[public.py]
      Journeys[journeys.py]
      Operator[operator.py]
      Payments[payments.py]
    end
    subgraph Services[services]
      Journey[journey_service.py]
      Pricing[pricing.py]
      QuoteSvc[quote_service.py]
      PaySvc[payment_service.py]
    end
    subgraph Shared[Infraestructura compartida]
      Config[config.py]
      Auth[auth.py]
      Errors[exceptions.py]
      Schemas[schemas.py]
      Models[models.py]
      Money[money.py]
      DB[database.py]
      Migration[migrations.py y Alembic]
    end
    subgraph External[integrations]
      PD[pipedrive.py]
      Status[status.py]
    end
    UI --> Main
    Main --> Public & Journeys & Operator & Payments
    Main --> Auth & Errors & Migration
    Public --> Models & Status & DB & Money
    Journeys --> Journey & Schemas & DB
    Operator --> QuoteSvc & Auth & Schemas & DB & Models
    Payments --> PaySvc & Auth & Schemas & DB
    Journey --> Pricing & Models & PD & Config
    QuoteSvc --> Models & PD & Errors & Money
    PaySvc --> Models & Errors & Money
    Pricing --> Models & Money
    PD --> Models & Config
    Status --> Config
    Auth --> Config
    Models --> DB
    Migration --> DB
    DB --> Config
```

Los routers gestionan transporte HTTP y dependencias; los servicios concentran las reglas de los principales flujos. El router público aún consulta modelos directamente y el operador mantiene algunas consultas de lectura. No se presenta una capa de repositorios independiente porque no existe. `config.py` carga `.env` desde la raíz sin sobreescribir variables del proceso. `main.py` registra los cuatro routers antes de montar el frontend.

## 4. Vista de procesos (secuencia de solicitud y revisión)

```mermaid
sequenceDiagram
    actor C as Cliente
    participant API as FastAPI / journeys
    participant J as Journey Service
    participant P as Pricing Service
    participant DB as PostgreSQL
    participant CRM as Pipedrive
    actor O as Operador
    participant Q as Quote Service
    C->>API: POST /api/journey
    API->>API: Validar esquema y consentimiento
    API->>J: submit_journey
    J->>P: calculate_quote
    P->>DB: Consultar fichas tarifarias
    alt Tarifa aplicable
        P-->>J: Cálculo y desglose Decimal
        J->>DB: Guardar cliente, solicitud y cotización PENDING_HITL
        J->>CRM: Crear persona y trato
        alt Sincronización correcta
            CRM-->>J: Identificadores externos
            J->>DB: Registrar éxito
        else Fallo de integración
            J->>DB: Registrar error y sincronización pendiente
        end
    else Sin tarifa aplicable
        P-->>J: NoTariffAvailable
        J->>DB: Guardar cliente y solicitud PENDING_MANUAL_QUOTE
    end
    J-->>API: Identificador y estado de solicitud
    API-->>C: 201, confirmación sin precios internos
    O->>API: Inicio de sesión y consulta de pendientes
    opt Existe cotización automática pendiente
        O->>API: Ajustar total o decidir aprobación
        API->>Q: Operación autorizada
        Q->>DB: Guardar cambio y trazabilidad
        Q->>CRM: Sincronizar estado y total
        Q-->>API: Resultado y estado de sincronización
        API-->>O: Respuesta
    end
```

La sincronización CRM se intenta de forma síncrona tras guardar los datos locales. No existe una cola de trabajos ni un worker separado. El fallo CRM no revierte la solicitud y puede reintentarse manualmente cuando hay cotización.

```mermaid
stateDiagram-v2
    state "Solicitud recibida" as Received
    state "PENDING_MANUAL_QUOTE (solicitud)" as Manual
    state "QUOTE_PENDING_HITL (solicitud) / PENDING_HITL (cotización)" as Pending
    state "APPROVED" as Approved
    state "REJECTED" as Rejected
    state "Pago DEMO PENDING (registro separado)" as Demo
    [*] --> Received
    Received --> Manual: Sin tarifa
    Received --> Pending: Con tarifa
    Pending --> Pending: Ajuste auditado
    Pending --> Approved: Aprobar
    Pending --> Rejected: Rechazar con motivo
    Approved --> Demo: Preparar pago válido y único
```

El estado Manual no tiene todavía transición implementada para crear una cotización manual. El estado de pago es independiente del estado de la cotización; preparar pago no modifica la aprobación ni realiza un cobro. Los estados iniciales del dibujo son conceptuales.

### Concurrencia y rendimiento

FastAPI atiende solicitudes HTTP con sesiones SQLAlchemy por petición. El catálogo no vacío carga tours y tarifas en dos consultas; la suite cuenta SELECT mediante eventos del motor. Las listas de cotizaciones y solicitudes manuales precargan relaciones con `joinedload`. La unicidad del pago protege frente a duplicación en la base; no se ha demostrado un mecanismo general de bloqueo para decisiones HITL concurrentes. No se dispone de mediciones de latencia ni de carga.

## 5. Vista física (despliegue local)

```mermaid
flowchart LR
    subgraph Client[Equipo del usuario]
        Browser[Navegador web]
    end
    subgraph Local[Equipo de desarrollo]
        Server[Uvicorn / FastAPI - puerto 8000]
        Files[frontend estático]
        PG[(PostgreSQL local - puerto 5432)]
        Env[.env privado]
        Alembic[Alembic CLI]
        Server --> Files
        Server --> PG
        Env --> Server
        Alembic --> PG
        Env --> Alembic
    end
    Browser -->|HTTP local| Server
    Server -->|HTTPS API v2| CRM[Pipedrive]
    Browser -->|HTTPS| CDN[CDN Leaflet]
    Browser -->|HTTPS teselas| OSM[OpenStreetMap]
    Browser -.->|Enlace de contacto| WA[WhatsApp]
```

Es un despliegue local de referencia; navegador y servidor pueden estar en el mismo equipo. `APP_ENV=production` exige cookie Secure, pero no existe evidencia de infraestructura productiva configurada, TLS en el servidor local ni despliegue remoto. SQLite y la base PostgreSQL de pruebas son alternativas aisladas, no réplicas en ejecución simultánea. Stripe y Google Maps se omiten como dependencias operativas porque no se han implementado sus flujos reales; el mapa actual usa Leaflet/OpenStreetMap.

## 6. Vista +1: escenarios (casos de uso)

```mermaid
flowchart LR
    C([Cliente])
    O([Operador])
    CRM([Pipedrive])
    subgraph System[Travel Beyond Tours]
        UC1([Consultar catálogo y detalle])
        UC2([Enviar Design My Journey])
        UC3([Enviar consulta sobre tour])
        UC4([Iniciar sesión])
        UC5([Consultar solicitudes sin tarifa])
        UC6([Consultar cotizaciones e historial])
        UC7([Ajustar total con motivo])
        UC8([Aprobar o rechazar])
        UC9([Reintentar CRM y consultar eventos])
        UC10([Preparar pago DEMO por API])
        UC11([Sincronizar persona y trato])
    end
    C --- UC1 & UC2 & UC3
    O --- UC4 & UC5 & UC6 & UC7 & UC8 & UC9 & UC10
    UC11 --- CRM
    UC2 -.-> UC11
    UC7 -.-> UC11
    UC8 -.-> UC11
    UC9 -.-> UC11
```

| Escenario | Resultado implementado |
|---|---|
| Solicitud válida con tarifa | Persiste solicitud y cotización; revisión HITL pendiente. |
| Solicitud sin tarifa | Persiste la solicitud y la muestra en la lista manual. |
| Rechazo HITL | Exige motivo y registra identidad y fecha. |
| Fallo CRM | Conserva datos, registra evento y permite reintento. |
| Pago antes de aprobación | Rechazado; una cotización aprobada permite un registro DEMO único. |
| Consulta de tour | Persiste formulario y queda disponible para operador autenticado. |
| Catálogo/detalle | Ambos seleccionan tarifa pública activa comodín de menor precio, con desempate por id; no equivale a una cotización personalizada. |

## 7. Seguridad y restricciones del alcance

Cookie firmada, HttpOnly, SameSite Strict, máximo 8 horas; Secure en producción. Credenciales y secretos en variables de entorno. Rutas de operador protegidas salvo login. Orígenes CORS explícitos; el middleware rechaza orígenes ajenos cuando se presenta Origin en operaciones de escritura del operador. Pydantic valida entradas; errores de dominio se traducen a HTTP 404/409/422. No se promete una auditoría de seguridad integral. El consentimiento se registra con fecha y versión provisional.

## 8. Trazabilidad y cierre de etapa

Fuentes: `backend/main.py`, `backend/config.py`, `backend/auth.py`, `backend/models.py`, `backend/schemas.py`, `backend/routers/`, `backend/services/`, `backend/integrations/`, `backend/migrations.py`, `migrations/versions/`, `frontend/` y `tests/test_workflows.py` de la rama revisada. Los diagramas describen el estado actual y no sustituyen el modelo detallado de datos ni pruebas en ejecución.

Pendientes de evidencia: 18 pruebas en SQLite y PostgreSQL aislado; revisión Alembic `c4f81a2d0b93` aplicada en la base principal; respaldo verificable; conectividad real con Pipedrive de pruebas. Pendientes funcionales: creación de cotización manual, pagos reales, Google Maps como proveedor específico, estado público seguro del viaje, galería LEGOVIC y administración de fichas. Las mejoras de frontend y auditoría final continúan en etapas posteriores.

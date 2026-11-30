# Travel Beyond Tours

Prototipo académico web para catálogo de tours, solicitudes de viaje personalizadas (Design My Journey) y revisión humana (Human-in-the-Loop, HITL) de cotizaciones. El alcance actual es una ejecución local; los precios y pagos de demostración no corresponden a operaciones comerciales reales.

- [Guía para colaboradores](docs/GUIA_PARA_COLABORADORES.md)
- [Arquitectura y vistas 4+1](docs/ARQUITECTURA.md)
- [Correspondencia con requisitos](docs/IMPLEMENTACION.md)
- [Contrato de API](docs/API.md)

## Tecnologías y estructura

- Python 3.11, FastAPI, Pydantic, SQLAlchemy y Uvicorn.
- PostgreSQL como motor principal; Alembic para versionar el esquema. SQLite como alternativa explícita de desarrollo y pruebas.
- HTML, CSS y JavaScript, con experiencia pública en inglés, español y portugués. Mapa con Leaflet y OpenStreetMap.
- Pipedrive mediante HTTP desde el backend; WhatsApp mediante enlace configurable. Stripe no procesa cobros: el pago actual es DEMO.

```text
backend/
  main.py           # Inicialización, middleware y routers
  config.py         # Configuración explícita y variables de entorno
  auth.py           # Autenticación y sesiones de operador
  exceptions.py     # Errores de dominio
  database.py       # Motor y sesiones SQLAlchemy
  models.py         # Entidades persistentes
  schemas.py        # Validación Pydantic
  money.py          # Precisión monetaria
  migrations.py     # Comprobación de esquema y compatibilidad SQLite
  routers/          # API pública, solicitudes, operador y pagos
  services/         # Cotización, solicitudes, HITL y pagos DEMO
  integrations/     # Pipedrive y estado de configuración
frontend/           # Sitio, asistente y panel operador
migrations/         # Revisiones Alembic
scripts/            # Auditorías y validaciones
tests/              # Pruebas de flujos
docs/               # Documentación técnica
```

## Instalación en Windows

Desde la raíz del repositorio, en PowerShell:

```powershell
uv python install 3.11
uv venv --python 3.11 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Instala e inicia PostgreSQL y crea una base local `travel_beyond` cuyo propietario sea el usuario de aplicación `travel_app`, o configura una base local equivalente. No utilices una base de producción. Edita `.env` con tus credenciales reales; la contraseña de ejemplo debe reemplazarse y los caracteres especiales de la URL deben codificarse. Configura el operador y un secreto de sesión aleatorio de al menos 32 caracteres. No publiques `.env`.

```dotenv
APP_ENV=development
DATABASE_URL=postgresql+psycopg://travel_app:CHANGE_ME@localhost:5432/travel_beyond
```

Las variables del proceso tienen prioridad sobre `.env`. `DATABASE_URL` es obligatoria: no hay fallback automático a SQLite.

Comprueba el destino sin mostrar credenciales y aplica las migraciones solo después de confirmar que es tu base local prevista (respalda primero si contiene datos):

```powershell
.\.venv\Scripts\python.exe -c "from backend.database import engine; print(engine.dialect.name, engine.url.database)"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

Para SQLite, selecciona explícitamente `DATABASE_URL=sqlite:///./travel_beyond.db` en `.env` y elimina cualquier variable de proceso que lo sobreescriba. El arranque aplica la lógica de creación y actualización aditiva SQLite; no ejecutes las revisiones PostgreSQL sobre SQLite.

Carga datos de ejemplo únicamente en una base de desarrollo dedicada. El comando puede actualizar registros DEMO existentes:

```powershell
.\.venv\Scripts\python.exe -m backend.seed_demo_data
```

Inicia el servidor:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- Sitio: <http://127.0.0.1:8000>
- Asistente: <http://127.0.0.1:8000/design.html>
- Operador: <http://127.0.0.1:8000/operator.html>
- API interactiva: <http://127.0.0.1:8000/docs>

La configuración de VS Code Travel Beyond Tours permite iniciar el backend y el navegador con F5 una vez configurado el entorno.

## Configuración y seguridad

`OPERATOR_USERNAME`, `OPERATOR_PASSWORD` y `OPERATOR_SESSION_SECRET` habilitan la autenticación. La cookie de sesión es HttpOnly y SameSite Strict; en `APP_ENV=production` requiere HTTPS. `CORS_ORIGINS` enumera orígenes permitidos sin comodines.

Pipedrive requiere `PIPEDRIVE_API_TOKEN`, `PIPEDRIVE_API_BASE_URL` (API v2 de la cuenta de pruebas) y `PIPEDRIVE_SOURCE_LABEL_ID`. Opcionalmente, `PIPEDRIVE_NEW_STAGE_ID` y `PIPEDRIVE_APPROVED_STAGE_ID`. Usa una cuenta de pruebas. Si falla la sincronización, se conserva la solicitud y el operador puede reintentarla.

`WHATSAPP_PHONE_NUMBER` configura enlaces de contacto. `GOOGLE_MAPS_API_KEY` y `STRIPE_SECRET_KEY` se consultan como estado de configuración; su presencia no demuestra conectividad ni procesamiento real. `PRIVACY_NOTICE_VERSION` identifica el consentimiento provisional, pendiente de revisión legal antes de recopilar datos reales.

## Flujos de negocio

- Las solicitudes requieren datos válidos y consentimiento explícito. Si no hay tarifa aplicable, se guardan como `PENDING_MANUAL_QUOTE` para revisión del operador.
- Las cotizaciones calculadas permanecen en `PENDING_HITL`; los importes internos no se exponen en la respuesta pública de solicitud.
- El operador puede ajustar el total con auditoría, aprobar o rechazar con motivo, revisar historial y reintentar Pipedrive. No existe todavía un endpoint para crear una cotización manual.
- El pago DEMO se prepara únicamente para una cotización aprobada, con monto válido y una sola vez. No realiza ningún cobro.
- `.env`, `.venv` y la base SQLite local no deben incluirse en Git.

## Pruebas

La suite contiene 18 métodos de prueba en la versión revisada. SQLite usa un archivo temporal y PostgreSQL requiere una base aislada `travel_beyond_test` en localhost. La suite limpia las tablas de esa base de pruebas entre casos; nunca apuntes a datos que debas conservar.

```powershell
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Consulta la guía para colaboradores para ejecutar la suite sobre PostgreSQL. Los resultados de ejecución y la revisión de respaldos deben registrarse por separado; el número de pruebas implementadas no certifica que estén aprobadas.

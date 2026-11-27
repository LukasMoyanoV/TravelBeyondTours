# Travel Beyond Tours

Prototipo web para catálogo de tours, solicitudes de viaje y aprobación humana
(HITL) de cotizaciones.

Para instalar el proyecto desde cero y colaborar en equipo, consulta la
[guía para colaboradores](docs/GUIA_PARA_COLABORADORES.md).

## Stack y estructura

- Backend: Python 3.11, FastAPI y SQLAlchemy.
- Base de datos local: SQLite (`travel_beyond.db`).
- Frontend: HTML, CSS y JavaScript servido por FastAPI; experiencia pública en
  inglés, español y portugués.
- Archivos principales: `backend/main.py`, `backend/models.py`,
  `backend/services.py`, `frontend/index.html` y `frontend/operator.html`.

## Instalación en Windows

Desde PowerShell, en la carpeta del proyecto:

```powershell
uv python install 3.11
uv venv --python 3.11 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
Copy-Item .env.example .env
```

Edita `.env` localmente y cambia las credenciales de operador y el secreto de
sesión por valores propios. No compartas ni subas ese archivo. La migración
aditiva de SQLite se ejecuta al iniciar y conserva los registros existentes.

Carga el catálogo de prueba de Sudamérica y sus tarifas **DEMO** explícitamente:

```powershell
.\.venv\Scripts\python.exe -m backend.seed_demo_data
```

Los precios DEMO son valores ilustrativos, no tarifas comerciales. Reemplázalos
por tarifas netas/públicas reales y sus temporadas antes de cotizar a clientes.

Inicia el servidor:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- Web: <http://127.0.0.1:8000>
- Diseño del viaje: <http://127.0.0.1:8000/design.html>
- Panel operador: <http://127.0.0.1:8000/operator.html>
- API interactiva: <http://127.0.0.1:8000/docs>

La portada muestra los destinos; al elegir “Plan a trip here” se abre el
asistente de diseño en `/design.html` con el destino seleccionado. El asistente
permite seleccionar fechas de inicio y regreso en el calendario, además de la
duración, viajeros, intereses, alojamiento y datos de contacto. El panel del
operador usa una dirección separada y requiere inicio de sesión.

La configuración de VS Code **Travel Beyond Tours** también inicia el backend
antes de abrir Chrome con F5; requiere `.venv` y `.env` configurados.

## Variables locales

`OPERATOR_USERNAME`, `OPERATOR_PASSWORD` y `OPERATOR_SESSION_SECRET` habilitan
el acceso al panel. El secreto de sesión debe tener al menos 32 caracteres.
La sesión se guarda en una cookie HttpOnly y SameSite Strict; en `APP_ENV=production`
la cookie también requiere HTTPS.

`CORS_ORIGINS` contiene únicamente orígenes permitidos, separados por comas. El
valor de desarrollo inicial corresponde a la aplicación local.

Para Pipedrive, usa credenciales de una cuenta de prueba y configura en `.env`:

- `PIPEDRIVE_API_BASE_URL`: URL de API de la cuenta de prueba, terminada en `/api/v2`.
- `PIPEDRIVE_API_TOKEN`: token privado del backend.
- `PIPEDRIVE_SOURCE_LABEL_ID`: ID de la etiqueta creada en Pipedrive como
  **Design My Journey**.
- Opcionalmente, `PIPEDRIVE_NEW_STAGE_ID` y `PIPEDRIVE_APPROVED_STAGE_ID`.

La API nunca devuelve el token. Si Pipedrive falla, la solicitud permanece
guardada, el evento queda registrado y puede reintentarse desde el endpoint
protegido `POST /api/operator/requests/{request_id}/pipedrive-retry`.

Configura `WHATSAPP_PHONE_NUMBER` con el número internacional de la empresa para
mostrar enlaces con mensaje precargado. Si está vacío, el enlace no aparece.

El aviso de privacidad y la versión de consentimiento son provisionales y deben
ser revisados por el responsable legal antes de recopilar datos reales.

## Flujos y protecciones

- Una solicitud requiere correo válido, período de viaje, al menos un viajero y
  consentimiento explícito.
- La cotización usa una ficha tarifaria de la base de datos y guarda desglose,
  temporada, versión de regla y marca DEMO.
- Los endpoints del operador requieren sesión autenticada.
- El operador puede cambiar el precio con motivo auditado, aprobar o rechazar
  (el rechazo exige motivo) y consultar historial.
- No se crea pago si la cotización no está aprobada, el monto supera el total o
  ya existe un pago para esa cotización.
- Los pagos siguen en modo DEMO; no se cobra dinero ni se conecta Stripe todavía.
- `.env`, `.venv` y `travel_beyond.db` están excluidos por `.gitignore`.

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

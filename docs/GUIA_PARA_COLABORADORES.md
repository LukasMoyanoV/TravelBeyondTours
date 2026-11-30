# Guía para colaboradores

Instalación y flujo de trabajo en Windows. El proyecto usa PostgreSQL como base principal; se permite SQLite si se selecciona explícitamente. No se deben compartir datos privados ni credenciales.

## 1. Requisitos

Acceso al [repositorio](https://github.com/Notic-1/TravelBeyondTours), Git, Python 3.11 y PostgreSQL local si se utilizará el motor principal. VS Code es recomendado.

```powershell
git --version
py -3.11 --version
```

Si no existe el lanzador `py`, usa `python` tras comprobar que corresponde a Python 3.11. Instala las herramientas faltantes antes de continuar.

## 2. Descargar el proyecto

```powershell
git clone https://github.com/Notic-1/TravelBeyondTours.git
Set-Location TravelBeyondTours
git fetch origin
```

Para reproducir la arquitectura descrita en esta revisión, utiliza la rama de estabilización:

```powershell
git switch mejora/estabilizacion
git pull --ff-only origin mejora/estabilizacion
```

El flujo ordinario de colaboración sigue usando `develop` y Pull Requests hacia esa rama cuando la estabilización haya sido integrada por el responsable. No presupongas que `main` o `develop` contienen los cambios actuales.

## 3. Entorno y dependencias

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

## 4. Base de datos y configuración

Para PostgreSQL, inicia el servicio local. Con pgAdmin o una cuenta administradora crea un usuario `travel_app` con inicio de sesión y contraseña propia y una base `travel_beyond` de su propiedad. No necesitas convertir al usuario de aplicación en superusuario. Para pruebas crea otra base vacía `travel_beyond_test`, también de su propiedad. Si ya existen, reutilízalas solo después de comprobar sus propósitos.

Edita `.env` localmente:

```dotenv
APP_ENV=development
DATABASE_URL=postgresql+psycopg://travel_app:CHANGE_ME@localhost:5432/travel_beyond
```

Reemplaza el marcador de contraseña; codifica caracteres especiales en la URL. Define `OPERATOR_USERNAME`, `OPERATOR_PASSWORD`, `OPERATOR_SESSION_SECRET` (al menos 32 caracteres) y los orígenes propios en `CORS_ORIGINS`. Para generar un secreto local aleatorio puedes usar `python -c "import secrets; print(secrets.token_urlsafe(32))"` y guardarlo solo en `.env`. Las variables del proceso prevalecen sobre `.env`. Reinicia el servidor tras cambios. No subas `.env`, bases, respaldos ni tokens.

Verifica que el destino sea tu base local prevista, sin imprimir la URL completa. Si contiene datos existentes, realiza un respaldo y verifica su recuperación antes de migrar.

```powershell
.\.venv\Scripts\python.exe -c "from backend.database import engine; assert engine.dialect.name == 'postgresql' and engine.url.database == 'travel_beyond'; print(engine.dialect.name, engine.url.database)"
```

Solo si la comprobación es correcta y corresponde a tu instalación local, ejecuta:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

La revisión esperada al 29 de noviembre de 2026 es `c4f81a2d0b93`. Si el código evoluciona, consulta `alembic heads`. El servidor comprueba que PostgreSQL esté actualizado, no aplica las migraciones automáticamente.

### Alternativa SQLite

Selecciona explícitamente `DATABASE_URL=sqlite:///./travel_beyond.db` en `.env` y verifica que no haya una variable de proceso que seleccione otro motor. El arranque crea tablas y aplica cambios aditivos propios de SQLite. No ejecutes las revisiones PostgreSQL sobre SQLite. Conserva una copia de bases históricas antes de modificarlas.

## 5. Datos DEMO (opcional)

Solo en una base de desarrollo dedicada, tras comprobar el destino y aplicar migraciones si corresponde:

```powershell
.\.venv\Scripts\python.exe -m backend.seed_demo_data
```

Puede actualizar datos DEMO existentes. Las tarifas son ilustrativas; no deben utilizarse comercialmente.

## 6. Iniciar la aplicación

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

- Sitio: <http://127.0.0.1:8000>
- Asistente: <http://127.0.0.1:8000/design.html>
- Operador: <http://127.0.0.1:8000/operator.html>
- API: <http://127.0.0.1:8000/docs>

Inicia sesión con tus credenciales locales. Detén el servidor con Ctrl+C. También puedes usar F5 en VS Code después de configurar `.venv` y `.env`.

## 7. Pruebas aisladas

La suite configura credenciales ficticias, deshabilita la configuración principal de Pipedrive y usa simulaciones en los casos correspondientes. No pruebes con clientes o credenciales reales. La suite contiene 18 métodos de prueba en la versión revisada.

SQLite temporal:

```powershell
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Fallaron las pruebas SQLite." }
```

PostgreSQL local: crea primero `travel_beyond_test`, una base exclusivamente desechable. La suite aplica Alembic y ejecuta `TRUNCATE TABLE ... RESTART IDENTITY` entre pruebas en esa base. No almacenes allí datos que debas conservar. Verifica que tu configuración principal apunte a tu instancia local `travel_beyond`; este comando deriva la URL de pruebas sin imprimir la contraseña en la terminal:

```powershell
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
$testUrl = .\.venv\Scripts\python.exe -c "from backend.database import engine; u=engine.url; assert u.get_backend_name() == 'postgresql' and u.database == 'travel_beyond' and u.host in ('localhost','127.0.0.1','::1') and not u.query; print(u.set(database='travel_beyond_test').render_as_string(hide_password=False))"
if ($LASTEXITCODE -ne 0 -or -not $testUrl) { throw "Configuracion de pruebas no valida." }
$env:TEST_DATABASE_URL = $testUrl
try {
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Fallaron las pruebas PostgreSQL." }
} finally {
    Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
    Remove-Variable testUrl -ErrorAction SilentlyContinue
}
```

Comprueba que la salida indique `Motor de pruebas: postgresql` y `OK` con el número de pruebas correspondiente. La existencia de los casos no acredita su aprobación.

## 8. Colaboración con Git

No trabajes directamente en `main`. Cuando se haya integrado la estabilización en `develop`, crea una rama de tarea desde `develop`. Si colaboras en la estabilización antes de la integración, coordina con el responsable una rama derivada de `mejora/estabilizacion` y el destino del Pull Request.

```powershell
git switch develop
git pull --ff-only origin develop
git switch -c feature/descripcion-del-cambio
```

Ejecuta pruebas y revisa cambios. Agrega solo los archivos previstos, evitando `git add .` si hay archivos temporales o privados.

```powershell
git status --short
git diff --check
# Agrega los archivos concretos de tu tarea con git add.
git diff --cached --check
git commit -m "Describe el cambio"
git push -u origin feature/descripcion-del-cambio
```

En GitHub abre un Pull Request hacia la rama acordada y adjunta resultados de pruebas. El responsable revisa e integra; no publiques en `main` directamente.

## 9. Problemas comunes

- Python o Uvicorn no encontrado: comprueba la versión y las dependencias de `.venv`.
- `DATABASE_URL` ausente: configura `.env` explícitamente; no existe fallback automático.
- Error de conexión PostgreSQL: comprueba servicio, puerto, base, usuario y contraseña sin publicar secretos.
- Esquema desactualizado: verifica destino, respaldo y revisiones Alembic antes de `upgrade head`.
- Puerto 8000 ocupado: detén el servidor anterior.
- Operador no configurado: comprueba credenciales y secreto de sesión; usa HTTP local con `APP_ENV=development`.
- No aparecen tours: carga datos DEMO solo en una base de desarrollo dedicada.
- Mapa sin teselas: comprueba conexión a Internet y acceso a Leaflet CDN/OpenStreetMap.

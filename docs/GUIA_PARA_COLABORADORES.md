# Guía para colaboradores

Esta guía explica cómo descargar, configurar y ejecutar Travel Beyond Tours en
Windows, y cómo enviar cambios para que sean revisados antes de incorporarlos.

## 1. Antes de empezar

Necesitas:

- Invitación aceptada al repositorio de GitHub:
  <https://github.com/Notic-1/TravelBeyondTours>
- Git instalado.
- Python 3.11 instalado.
- Visual Studio Code (recomendado).

Abre PowerShell y comprueba las herramientas:

```powershell
git --version
py -3.11 --version
```

Si `py` no se reconoce, instala Python 3.11 desde <https://www.python.org/downloads/windows/>
y selecciona **Add python.exe to PATH** durante la instalación. Después, reinicia
PowerShell y VS Code. Si el comando `python --version` muestra Python 3.11, puedes
usar `python` en lugar de `py -3.11` en los pasos siguientes.

## 2. Descargar el proyecto

En PowerShell, elige una carpeta donde guardar el proyecto y ejecuta:

```powershell
git clone https://github.com/Notic-1/TravelBeyondTours.git
Set-Location TravelBeyondTours
git switch develop
git pull origin develop
```

Si GitHub pide autenticación, inicia sesión con tu propia cuenta y confirma que
aceptaste la invitación al repositorio.

## 3. Crear el entorno e instalar dependencias

Desde la carpeta del proyecto:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Si no tienes el lanzador `py`, pero `python --version` indica Python 3.11, usa:

```powershell
python -m venv .venv
```

El resto de los comandos puede seguir usando
`.\.venv\Scripts\python.exe`, sin necesidad de activar el entorno.

## 4. Configurar el archivo local `.env`

Crea tu configuración local a partir de la plantilla:

```powershell
Copy-Item .env.example .env
notepad .env
```

En `.env`, cambia `OPERATOR_USERNAME` y `OPERATOR_PASSWORD` por credenciales
propias. Reemplaza también `OPERATOR_SESSION_SECRET` por una cadena aleatoria
de al menos 32 caracteres. No uses las credenciales de ejemplo ni compartas el
archivo `.env`.

El archivo `.env` y la base de datos local están excluidos por `.gitignore`.
No los fuerces a Git ni subas claves de Pipedrive, Stripe u otros servicios.
Después de cambiar `.env`, reinicia el backend.

## 5. Cargar datos de demostración (opcional)

Para tener tours y tarifas de prueba en una base local vacía:

```powershell
.\.venv\Scripts\python.exe -m backend.seed_demo_data
```

Los precios cargados son **DEMO**, solo ilustrativos. No son tarifas comerciales
ni deben usarse para cotizar a clientes.

## 6. Iniciar y abrir la aplicación

Inicia el servidor desde la carpeta del proyecto:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Deja esa ventana de PowerShell abierta mientras trabajas. Abre estas direcciones:

- Sitio público: <http://127.0.0.1:8000>
- Diseñador de viajes: <http://127.0.0.1:8000/design.html>
- Panel del operador: <http://127.0.0.1:8000/operator.html>
- Documentación de la API: <http://127.0.0.1:8000/docs>

El panel del operador usa el usuario y la contraseña definidos en tu `.env`
local. Para detener el servidor, vuelve a PowerShell y presiona **Ctrl+C**.

También puedes abrir la carpeta en VS Code y usar **F5** con la configuración
**Travel Beyond Tours** después de crear `.venv` y `.env`.

## 7. Trabajar en cambios y pedir revisión

No trabajes directamente en `main`. Para cada tarea, crea una rama desde la
versión actual de `develop`:

```powershell
git switch develop
git pull origin develop
git switch -c feature/descripcion-del-cambio
```

Haz los cambios y ejecuta las pruebas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Guarda y sube tu rama:

```powershell
git add .
git commit -m "Describe brevemente el cambio"
git push -u origin feature/descripcion-del-cambio
```

En GitHub, crea un Pull Request con:

- **base:** `develop`
- **compare:** `feature/descripcion-del-cambio`

Incluye una descripción breve y avisa si ejecutaste las pruebas. El responsable
revisará el Pull Request y lo integrará en `develop` si está correcto. La
publicación de `develop` a `main` queda a cargo del responsable del proyecto.

## 8. Problemas comunes

- **`py` no se reconoce:** instala Python 3.11 con la opción **Add python.exe to
  PATH**, reinicia la terminal y prueba `py -3.11 --version`. Si `python` ya
  ejecuta Python 3.11, úsalo para crear `.venv`.
- **`No module named uvicorn`:** instala las dependencias con
  `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
- **Error de Uvicorn al cargar la aplicación:** usa exactamente
  `backend.main:app` en el comando.
- **El puerto 8000 está ocupado:** detén la instancia anterior con **Ctrl+C**
  o cierra la terminal donde sigue ejecutándose.
- **El panel dice que falta configurar autenticación:** revisa las tres variables
  `OPERATOR_USERNAME`, `OPERATOR_PASSWORD` y `OPERATOR_SESSION_SECRET` en tu
  `.env`, y reinicia el servidor.
- **No aparecen tours:** ejecuta una vez el comando de datos DEMO de la sección 5.

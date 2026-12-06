# LibreApp Móvil

Aplicación móvil hecha con **Flet** (Python) para LibreApp, la biblioteca virtual del proyecto web en Laravel.

**Estudiante:** Sneider Isaac Pérez Rodríguez
**Guía de aprendizaje:** Fundamentos de Aplicaciones Móviles
**Docente:** James Mosquera Rentería

La aplicación **no tiene base de datos propia**. Todos los datos se obtienen y se guardan a través de la API v1 en producción (`https://libre.boats/api/v1`). Un registro creado en la app se ve en la web, y uno creado en la web se ve en la app.

## Usuarios de prueba

Este es un proyecto académico, por eso las credenciales de prueba se incluyen aquí.

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@libreapp.com` | `password` |
| Lector | `pepe@gmail.com` | `12345678` |

El administrador gestiona libros, categorías y préstamos. El lector explora el catálogo, solicita préstamos y ve solo los suyos. El menú cambia según el rol.

## Funcionalidades

- **Inicio de sesión** contra `POST /login`. La sesión se mantiene al cerrar y abrir la app mientras el token sea válido, y el cierre de sesión revoca el token en el servidor.
- **Libros:** listado con búsqueda, filtro por categoría y paginación. El administrador crea, edita y elimina; el lector solicita préstamos.
- **Categorías:** gestión por el administrador y gráfico circular de libros por categoría.
- **Préstamos:** historial en tabla con columnas ordenables, paginación y filtros por estado, vencidos y fechas (DatePicker). El administrador aprueba, rechaza y registra devoluciones; el lector cancela sus solicitudes pendientes.
- **Dashboard:** indicadores, gráfico de barras (solicitados y devueltos por mes), gráfico de línea (tendencia) y últimos préstamos.
- **Regla de negocio especial:** préstamos vencidos, con aviso visual en el Inicio y una pantalla con su historial.
- **API pública:** consulta de datos de un libro por ISBN (Open Library), consumida a través del endpoint de la API propia.
- **Tema claro y oscuro**, intercambiables desde la barra superior.

## Manejo de errores de la API

| Respuesta | Comportamiento |
|---|---|
| 401 | Se borra la sesión y se lleva al usuario al inicio de sesión |
| 403 | Aviso de que el rol no tiene permiso; la acción no se ofrece |
| 422 | Mensaje de cada campo bajo el formulario |
| Sin conexión o servidor caído | Aviso con botón para reintentar, sin cerrar la app |

## Estructura del proyecto

```
libreapp_movil/
├── main.py                  # Punto de entrada, menú por rol y temas
├── config.py                # URL base de la API y configuración general
├── models.py                # Clases de datos (Usuario, Libro, Categoria, Prestamo)
├── validators.py            # Validaciones de los formularios
├── requirements.txt
├── services/
│   ├── api_client.py        # Cliente HTTP central (URL, token y errores)
│   ├── auth_service.py      # Sesión: login, logout y token guardado
│   ├── libros_service.py
│   ├── categorias_service.py
│   ├── autores_service.py
│   ├── prestamos_service.py
│   ├── resumen_service.py
│   └── isbn_service.py
└── ui/
    ├── components.py        # Componentes reutilizables
    └── screens/             # Pantallas
```

La interfaz (`ui/`) nunca llama a la API directamente: usa los servicios, y los servicios usan el cliente HTTP. Los modelos definen los datos que circulan entre las tres capas.

## Requisitos

- Python 3.10 o superior (probado con Python 3.14)
- Conexión a internet para consumir la API

## Instalación

```bash
git clone https://github.com/TU_USUARIO/libreapp-movil.git
cd libreapp-movil
python -m venv .venv
.venv\Scripts\Activate.ps1     # En Linux o macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Configuración de la URL de la API

La URL base se define **una sola vez**, en `config.py`:

```python
API_BASE_URL = os.getenv("LIBREAPP_API_URL", "https://libre.boats/api/v1")
```

Por defecto apunta a la API en producción. Para probar contra un servidor local, define la variable de entorno antes de ejecutar:

```powershell
$env:LIBREAPP_API_URL = "http://127.0.0.1:8000/api/v1"
```

## Ejecución

```bash
flet run main.py
```

Se abre una ventana con el inicio de sesión. Usa los usuarios de la sección «Usuarios de prueba».

## Tecnologías

- Flet 1.1.4 y flet-charts (interfaz y gráficos)
- httpx (peticiones HTTP asíncronas)
- API REST propia en Laravel con Sanctum: https://libre.boats
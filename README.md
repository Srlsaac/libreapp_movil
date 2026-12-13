# LibreApp Móvil

Aplicación móvil hecha con **Flet** (Python) para LibreApp, la biblioteca virtual del proyecto web en Laravel.

**Estudiante:** Sneider Isaac Pérez Rodríguez
**Proyecto:** Producto final — Fundamentos de Aplicaciones Móviles
**Docente:** James Mosquera Rentería

La aplicación **no tiene base de datos propia para los datos del negocio**. Todo se obtiene y se guarda a través de la API en producción (`https://libre.boats/api/v1`). Un registro creado en la app se ve en la web, y uno creado en la web se ve en la app. Lo único que se guarda en el dispositivo es una copia de lectura (SQLite) para poder consultar sin conexión.

- **API:** https://libre.boats/api/v1
- **Documentación v1:** https://libre.boats/docs/v1
- **Documentación v2:** https://libre.boats/docs/v2
- **APK:** [Release v1.0.0](https://github.com/Srlsaac/libreapp_movil/releases/tag/v1.0.0)

Los usuarios de prueba (administrador y lector) se entregan en el documento de entrega, no en este repositorio.

## Instalación del APK (Android)

1. Abre el [Release v1.0.0](https://github.com/Srlsaac/libreapp_movil/releases/tag/v1.0.0) desde el celular.
2. Descarga el archivo `libreapp.apk` (unos 140 MB).
3. Ábrelo. Android pedirá permitir la instalación desde esa fuente (navegador o administrador de archivos): acéptalo.
4. Si aparece el aviso de Google Play Protect por ser una app no publicada en Play Store, elige **Instalar de todos modos**.
5. Abre **LibreApp** e inicia sesión. La primera vez hace falta conexión a internet.

## Funcionalidades

- **Inicio de sesión** contra la API con token. El menú cambia según el rol (administrador o lector).
- **Libros:** listado con búsqueda, filtro por categoría y paginación. El administrador crea, edita y elimina; el lector solicita préstamos.
- **Categorías:** gestión por el administrador y gráfico circular de libros por categoría.
- **Préstamos:** historial con columnas ordenables, paginación y filtros por estado, vencidos y fechas. El administrador aprueba, rechaza y registra devoluciones; el lector cancela sus solicitudes pendientes.
- **Dashboard:** indicadores, gráfico de barras, gráfico de línea y últimos préstamos.
- **Regla de negocio:** préstamos vencidos, con aviso visual y una pantalla propia.
- **API pública:** consulta de un libro por ISBN (Open Library) a través de la API propia.
- **Reportes:** exportación del historial de préstamos a **Excel** y **PDF**, con filtros por estado, categoría y rango de fechas.
- **Monitoreo** (solo administrador): provoca un error de prueba en la API para comprobar Sentry y Better Stack.
- **Tema claro y oscuro.**

## Funcionamiento sin conexión

La app guarda en una base de datos **SQLite** del dispositivo una copia de cada consulta (`GET`) que hace a la API correctamente.

- **Sin conexión:** las pantallas que ya se abrieron antes con internet muestran la última copia guardada. Si nunca se abrió una pantalla o un filtro con internet (por ejemplo, la página 2 de Libros), no hay copia y se muestra un aviso con el botón **Reintentar**.
- **Indicador de estado:** en la barra superior aparece **En línea** (con la hora de la última sincronización) o **Sin conexión** (con la fecha y hora de los datos que se están viendo).
- **Al recuperar la conexión:** la app lo detecta en unos 10 segundos, vuelve a consultar la API, actualiza la copia local y refresca la pantalla. También se puede forzar tocando el indicador. Si el usuario está escribiendo en un formulario, no se recarga para no perder lo escrito.
- **Acciones de escritura** (crear, editar, eliminar, solicitar o aprobar préstamos): requieren conexión. Sin ella la app muestra el aviso «No hay conexión con el servidor» y no guarda nada pendiente.
- **Cada usuario tiene su propia copia.** Al cerrar sesión se borran todos los datos locales.
- Los enlaces de reportes no se guardan en la copia, porque vencen a los 5 minutos.

## Manejo de sesión y errores

| Situación | Comportamiento |
|---|---|
| 401 (token vencido o revocado) | Aparece un aviso sobre la pantalla actual para iniciar sesión de nuevo, sin perder lo que había en pantalla. También se puede elegir **Salir**. Si el token ya venció al abrir la app, el login muestra el aviso |
| Cierre de sesión | Revoca el token en el servidor y borra los datos locales |
| 403 | Aviso de que el rol no tiene permiso |
| 422 | Mensaje de cada campo bajo el formulario |
| Sin conexión o servidor caído | Datos de la copia local si existen; si no, aviso con botón para reintentar |

## Diferencias entre la v1 y la v2 de la API

La app usa la **v1**. La v2 existe como segunda versión del contrato de libros y comparte el mismo login y el mismo token.

| | v1 | v2 |
|---|---|---|
| Rutas de libros | `/api/v1/books` y `/api/v1/books/{id}` | `/api/v2/books` y `/api/v2/books/{id}` |
| Copias | `copies_total`, `copies_available` y `available` en el primer nivel | `stock: { total, available }` |
| Autor y categoría | Autor como `{ id, name }`; categoría como recurso completo con `slug`, `description` y `books_count` | Ambos como `{ id, name }` |
| Paginación | `links` y `meta` | Bloque `pagination`: `page`, `per_page`, `total`, `pages`, `has_next` |
| Escritura (crear, editar, eliminar) | Sí | No: la v2 solo lee libros |

La documentación de cada versión está en `/docs/v1` y `/docs/v2`.

## Reportes

La pantalla **Reportes** pide a la API un enlace firmado y temporal (5 minutos) con los filtros elegidos, y lo abre en el navegador del dispositivo, que descarga el archivo. El administrador exporta todos los préstamos y el lector solo los suyos. El Excel trae las hojas «Préstamos» y «Resumen», y el PDF incluye los filtros aplicados y los indicadores.

## Monitoreo

Cada petición de la app envía el encabezado `X-Client: libreapp-movil/1.0.0`. La API lo registra como etiqueta `client` en **Sentry** y como campo `client` en los registros de **Better Stack**, lo que permite distinguir los errores que vienen de la app móvil. La pantalla **Monitoreo** (administrador) genera un error de prueba para comprobarlo.

## Estructura del proyecto

```
libreapp_movil/
├── main.py                  # Punto de entrada, menú por rol, temas y estado de conexión
├── config.py                # URL de la API, identificación de la app y ajustes generales
├── models.py                # Clases de datos (Usuario, Libro, Categoria, Prestamo)
├── validators.py            # Validaciones de los formularios
├── pyproject.toml           # Datos y dependencias para generar el APK
├── requirements.txt         # Dependencias para ejecutar desde el código
├── services/
│   ├── api_client.py        # Cliente HTTP central (URL, token, copia local y errores)
│   ├── cache.py             # Copia local en SQLite
│   ├── auth_service.py      # Sesión: login, logout y token guardado
│   ├── libros_service.py
│   ├── categorias_service.py
│   ├── autores_service.py
│   ├── prestamos_service.py
│   ├── resumen_service.py
│   ├── reportes_service.py
│   ├── monitoreo_service.py
│   └── isbn_service.py
└── ui/
    ├── components.py        # Componentes reutilizables
    └── screens/             # Pantallas
```

La interfaz (`ui/`) nunca llama a la API directamente: usa los servicios, y los servicios usan el cliente HTTP. Los modelos definen los datos que circulan entre las capas.

## Ejecutar desde el código

Requisitos: Python 3.10 o superior y conexión a internet.

```bash
git clone https://github.com/Srlsaac/libreapp_movil.git
cd libreapp_movil
python -m venv .venv
.venv\Scripts\Activate.ps1     # En Linux o macOS: source .venv/bin/activate
pip install -r requirements.txt
flet run main.py
```

La URL de la API se define una sola vez, en `config.py`. Para probar contra un servidor local:

```powershell
$env:LIBREAPP_API_URL = "http://127.0.0.1:8000/api/v1"
```

## Generar el APK

```bash
flet build apk
```

El archivo queda en `build/apk/`. La configuración está en `pyproject.toml`. La primera vez descarga Flutter y el Android SDK, y en Windows requiere activar el Modo de desarrollador.

## Tecnologías

- Flet 1.1.4 y flet-charts (interfaz y gráficos)
- httpx (peticiones HTTP asíncronas)
- SQLite (copia local para el modo sin conexión)
- API REST propia en Laravel con Sanctum: https://libre.boats
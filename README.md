# StreamFlow Web

MVP web en Django para una plataforma musical tipo StreamFlow conectada a SQL Server existente. El proyecto usa los scripts `Script_Creacion.sql` y `Procedure1.sql` como fuente de verdad para tablas, procedimientos, triggers y vistas.

## Stack

- Django
- SQL Server con `mssql-django`
- `pyodbc`
- `python-decouple`
- Bootstrap 5

## Estructura

- `streamflow_web/`: configuración del proyecto Django.
- `core/`: app principal con autenticación personalizada, dashboards, catálogos, playlists, pagos y reportes.
- `templates/`: vistas HTML.
- `static/css/styles.css`: estilos base.

## Configuración

1. Crear un entorno virtual.
2. Instalar dependencias:

```bash
pip install -r requirements.txt
```

3. Copiar `.env.example` a `.env` y completar:

```env
SECRET_KEY=change-me
DEBUG=True
DB_NAME=SpotifyDB
DB_USER=sa
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=1433
DB_DRIVER=ODBC Driver 17 for SQL Server
```

4. Asegurarse de que SQL Server tenga ejecutados los scripts base:
   - `Script_Creacion.sql`
   - `Procedure1.sql`

5. Ejecutar:

```bash
python manage.py check
python manage.py runserver
```

## Importante sobre migraciones

- Las tablas principales ya existen en SQL Server.
- Los modelos de negocio en `core/models.py` usan `managed = False`.
- No se deben correr migraciones para crear las tablas de negocio.
- La sesión usa cookies firmadas para evitar depender de tablas de Django.

## Suposiciones del MVP

- La tabla `usuarios.Usuario` guarda la contraseña en un esquema legado. El login acepta coincidencia directa y también hashes estilo Django si existieran.
- El esquema no trae una relación directa entre `usuarios.Usuario` creador y `catalogo.Artista`. Para el MVP se asocia por nombre del usuario creador y, si no existe, se crea un artista con ese nombre.
- El esquema no incluye una URL o archivo de audio por canción. Por eso el botón de reproducir registra la reproducción en la base de datos y actúa como reproducción simulada web.
- Cuando existe un stored procedure real, la aplicación lo prioriza. Si falla o no existe, usa SQL directo como fallback.

## Funcionalidades incluidas

- Login, registro y logout con sesiones personalizadas.
- Redirección por rol: Usuario, Creador, Administrador.
- Dashboard de usuario con catálogo, reproducción, likes, follow, playlists, historial, recomendaciones, suscripción y pago simulado.
- Dashboard de creador con gestión de álbumes y canciones, activación/inactivación y métricas.
- Dashboard administrativo con gestión básica de usuarios, artistas y reportes.
- Notificaciones internas con mensajes de Django.

## Guion sugerido para video

1. Mostrar el archivo `.env.example` y explicar que `.env` no se sube.
2. Mostrar `settings.py` con la conexión a SQL Server.
3. Ejecutar `python manage.py check`.
4. Iniciar `python manage.py runserver`.
5. Probar registro y login con usuario normal.
6. Mostrar catálogo, reproducir canción, dar like, seguir artista y crear playlist.
7. Mostrar pago simulado y cambio de estado de suscripción.
8. Entrar como creador y gestionar álbum/canción.
9. Entrar como administrador y gestionar usuarios/reportes.

## Próximos pasos recomendados

- Agregar pruebas automatizadas con fixtures contra una base de desarrollo.
- Crear un mapeo explícito `Usuario -> Artista` si el modelo de datos evoluciona.
- Incorporar streaming real cuando el esquema incluya ubicación de archivos o CDN.

# StreamFlow Web

Aplicativo web desarrollado con Django para una plataforma musical tipo streaming conectada a una base de datos existente en SQL Server. El sistema reutiliza tablas, relaciones, vistas, funciones, procedimientos almacenados y triggers definidos principalmente en `Script_Creacion.sql` y `Procedure1.sql`.

El objetivo del proyecto es ofrecer una capa web funcional para tres tipos de usuario:

- `Usuario`
- `Creador`
- `Administrador`

La aplicación prioriza el uso de objetos SQL Server ya definidos. Cuando un procedimiento, vista o función existe en la base de datos, se usa primero. Si falta o falla, la aplicación aplica un fallback controlado con SQL directo para evitar que el sistema quede roto.

## 1. Características principales

- Autenticación personalizada contra la tabla real de usuarios.
- Registro web de usuarios y creadores.
- Redirección automática por rol.
- Catálogo musical con reproducción, likes y seguimiento de artistas.
- Gestión de playlists.
- Gestión de suscripciones y pagos simulados.
- Soporte de usuario `Premium`.
- Panel de creador con gestión de álbumes y canciones.
- Panel administrativo con gestión básica y reportes.
- Reportes para usuario, creador y administrador.
- Notificaciones internas persistentes.
- Procesos programados mediante comandos de Django.

## 2. Stack tecnológico

- `Python 3.14`
- `Django 5.2`
- `SQL Server`
- `mssql-django`
- `pyodbc`
- `python-decouple`
- `Bootstrap 5`

## 3. Requisitos previos

Antes de ejecutar el proyecto debes tener instalado:

- Python 3.12+ o compatible con tu entorno local
- SQL Server con la base `Spotify`
- ODBC Driver 17 for SQL Server
- Git

## 4. Estructura del proyecto

```text
ProyectoStreamflo-web/
├── core/
│   ├── management/
│   │   └── commands/
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── utils.py
│   └── views.py
├── sql/
│   └── streamflow_notificaciones.sql
├── static/
│   └── css/
│       └── styles.css
├── templates/
│   ├── base.html
│   └── core/
├── streamflow_web/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── .env.example
├── .gitignore
├── Procedure1.sql
├── README.md
├── Script_Creacion.sql
└── requirements.txt
```

### Descripción de carpetas clave

- `core/`: app principal del negocio.
- `core/models.py`: modelos mapeados a tablas existentes de SQL Server con `managed = False`.
- `core/views.py`: lógica principal de autenticación, dashboards, catálogo, playlists, pagos, reportes y notificaciones.
- `core/utils.py`: helpers SQL, utilidades para roles, suscripciones y notificaciones.
- `core/management/commands/`: procesos programados ejecutables desde línea de comandos.
- `templates/`: plantillas HTML renderizadas por Django.
- `sql/streamflow_notificaciones.sql`: script adicional para crear la tabla de notificaciones persistentes.

## 5. Configuración inicial

### 5.1 Crear entorno virtual

En PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 5.2 Instalar dependencias

```powershell
pip install -r requirements.txt
```

### 5.3 Configurar variables de entorno

Copia `.env.example` como `.env` y completa los datos reales de tu entorno:

```powershell
Copy-Item .env.example .env
```

Ejemplo de contenido:

```env
SECRET_KEY=tu-clave-secreta
DEBUG=True
DB_NAME=Spotify
DB_USER=tu-usuario-sql
DB_PASSWORD=tu-password-sql
DB_HOST=SERVIDOR\INSTANCIA
DB_PORT=
DB_DRIVER=ODBC Driver 17 for SQL Server
```

### 5.4 Importante sobre `.env`

- El archivo `.env` no debe subirse al repositorio.
- El archivo `.env.example` sirve solo como plantilla de referencia.

## 6. Configuración de la base de datos

La aplicación no crea las tablas de negocio con migraciones. La base debe existir previamente en SQL Server.

### 6.1 Scripts SQL que debes ejecutar

Ejecuta en este orden:

1. `Script_Creacion.sql`
2. `Procedure1.sql`
3. `sql/streamflow_notificaciones.sql`

### 6.2 Qué crea cada script

#### `Script_Creacion.sql`

Contiene la mayor parte del modelo:

- esquemas
- tablas
- claves primarias y foráneas
- índices
- funciones
- stored procedures
- triggers
- vistas e informes
- elementos de seguridad

#### `Procedure1.sql`

Complementa la base con algunos objetos adicionales usados por la app, por ejemplo:

- procedimientos extra para playlists
- vistas adicionales para reportes

#### `sql/streamflow_notificaciones.sql`

Script adicional del proyecto para crear la tabla:

- `usuarios.Notificacion`

Esta tabla permite persistir notificaciones internas dentro de la plataforma.

## 7. Configuración de Django

La conexión principal está en [streamflow_web/settings.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/streamflow_web/settings.py).

Se usan estas variables:

- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `DB_DRIVER`

## 8. Ejecución local

### 8.1 Verificación del proyecto

```powershell
python manage.py check
```

### 8.2 Iniciar servidor

```powershell
python manage.py runserver
```

### 8.3 URL principal

- [http://127.0.0.1:8000/](http://127.0.0.1:8000/)

### 8.4 Acceso inicial

- Login: [http://127.0.0.1:8000/login/](http://127.0.0.1:8000/login/)
- Registro: [http://127.0.0.1:8000/registro/](http://127.0.0.1:8000/registro/)

## 9. Importante sobre migraciones

- Las tablas principales ya existen en SQL Server.
- Los modelos del negocio usan `managed = False`.
- No debes ejecutar migraciones para crear tablas principales del dominio.
- La aplicación está pensada para trabajar sobre una base existente.

## 10. Arquitectura funcional

### 10.1 Roles del sistema

#### Usuario

Puede:

- ver catálogo
- reproducir canciones
- dar like
- seguir artistas
- crear playlists
- gestionar playlists
- revisar historial
- ver recomendaciones
- activar suscripción
- recibir notificaciones
- consultar reportes personales

#### Creador

Puede:

- crear álbumes
- editar álbumes
- inactivar o eliminar álbumes
- crear canciones
- editar canciones
- activar o inactivar canciones
- eliminar canciones de forma lógica
- revisar métricas
- ver regalías
- recibir notificaciones de métricas y regalías

#### Administrador

Puede:

- gestionar usuarios
- inactivar usuarios
- gestionar artistas
- revisar suscripciones
- revisar pagos
- revisar regalías
- consultar reportes administrativos

## 11. Funcionalidades implementadas

### 11.1 Autenticación

- Login personalizado usando la tabla real de usuarios.
- Registro de `Usuario` y `Creador`.
- Creación de `Administrador` restringida al panel admin.
- Sesión personalizada con:
  - `usuarioId`
  - `nombre`
  - `email`
  - `tipoUsuario`

### 11.2 Dashboard de usuario

- Catálogo de canciones activas.
- Reproducción de canciones.
- Registro de reproducciones mediante procedure o fallback.
- Like a canciones.
- Seguimiento de artistas.
- Creación y gestión de playlists.
- Historial de reproducciones.
- Recomendaciones personalizadas.
- Reportes de usuario.

### 11.3 Dashboard de creador

- Creación, edición e inactivación de álbumes.
- Creación, edición e inactivación de canciones.
- Gestión del catálogo musical propio.
- Métricas de popularidad.
- Consulta de regalías.

### 11.4 Dashboard de administrador

- Gestión básica de usuarios.
- Gestión de artistas.
- Consulta de pagos, suscripciones y regalías.
- Reportes administrativos.

### 11.5 Suscripciones y pagos

- Visualización de suscripción actual.
- Pago simulado de plan Premium.
- Precios fijos por tipo de plan.
- Activación automática de suscripción cuando el pago es aprobado.
- Bloqueo de nuevos pagos exitosos si el usuario ya tiene una suscripción activa.
- Cancelación de suscripción.
- Estado visual de `Premium` en interfaz.

### 11.6 Notificaciones

La aplicación soporta:

- confirmación de registro
- activación de suscripción Premium
- fallo en pago de suscripción
- cambio de estado de suscripción
- nuevo lanzamiento de artista seguido
- recomendaciones personalizadas
- disponibilidad de métricas actualizadas
- generación de regalías para creadores

### 11.7 Procesos programados

Se implementaron como comandos ejecutables manualmente o programables desde el sistema operativo:

- `python manage.py generar_recomendaciones_automaticas`
- `python manage.py actualizar_popularidad`
- `python manage.py calcular_regalias_programadas`

## 12. Rutas principales

El archivo principal de rutas de la app está en [core/urls.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/core/urls.py).

Rutas destacadas:

- `/login/`
- `/registro/`
- `/dashboard/usuario/`
- `/dashboard/creador/`
- `/dashboard/admin/`
- `/catalogo/`
- `/playlists/`
- `/suscripcion/`
- `/creador/albumes/`
- `/creador/canciones/`
- `/admin-panel/usuarios/`
- `/reportes/`
- `/notificaciones/`

## 13. Objetos SQL consumidos por la aplicación

### 13.1 Funciones

- `usuarios.fn_TieneSuscripcionActiva`

### 13.2 Stored procedures

- `transacciones.sp_RegistrarReproduccion`
- `usuarios.sp_DarLikeCancion`
- `usuarios.sp_SeguirArtista`
- `usuarios.sp_AgregarCancionPlaylist`
- `usuarios.sp_EliminarCancionPlaylist`
- `usuarios.sp_CambiarCancionPlaylist`
- `transacciones.sp_RegistrarPago`
- `transacciones.sp_CalcularRegaliasMensuales`
- `transacciones.sp_CalcularRegaliasConCursor`
- `reportes.sp_ReporteUsuario`
- `reportes.sp_PlaylistsPorUsuario`
- `reportes.sp_TopCancionesPorArtista`
- `reportes.sp_GenerosMasEscuchados`
- `reportes.sp_UsuariosActivosPorPeriodo`

### 13.3 Vistas

- `usuarios.vw_CancionesPorPlaylist`
- `reportes.vw_TopCanciones`
- `reportes.vw_ArtistasMasEscuchados`
- `reportes.vw_HistorialReproducciones`
- `reportes.vw_IngresosSuscripciones`
- `reportes.vw_ReproduccionesPorPais`
- `reportes.vw_RegaliasPorArtista`

### 13.4 Triggers relevantes

Los triggers no se invocan directamente desde Django, pero sí se activan al escribir sobre las tablas reales:

- `usuarios.trg_ValidarSuscripcionActiva`
- `transacciones.trg_ValidarCancionActiva`
- `transacciones.trg_ValidarDuracionEscuchada`

## 14. Reglas de negocio cubiertas

- Un usuario solo puede tener una suscripción activa a la vez.
- Un usuario Free no puede descargar canciones premium.
- Una canción pertenece a un solo álbum.
- Un álbum pertenece a un solo artista principal.
- Un artista puede tener múltiples álbumes.
- Una canción puede pertenecer a varios géneros.
- Cada reproducción debe registrarse.
- Las regalías se calculan según el número de reproducciones.
- Un usuario puede crear múltiples playlists.
- Una playlist puede contener muchas canciones.
- Un usuario puede seguir a muchos artistas.
- Un pago solo corresponde a una suscripción.
- Una suscripción no se activa si el pago falla.
- Una canción inactiva no puede reproducirse.
- Un artista puede estar asociado a una discográfica.

## 15. Suposiciones y decisiones de implementación

### 15.1 Audio real

La base actual no maneja archivos multimedia asociados a cada canción. Por eso:

- la reproducción funciona como registro real en base de datos
- la descarga es simulada desde la web

### 15.2 Relación usuario creador -> artista

Si no existe una relación directa entre usuario creador y artista, el sistema intenta asociar por nombre y crear el artista si hace falta.

### 15.3 Uso preferente de SQL Server

Cuando la base ya ofrece un procedure, una vista o una función, la app lo prioriza antes de usar SQL directo.

## 16. Pruebas manuales recomendadas

### 16.1 Flujo usuario

1. Registrar usuario.
2. Iniciar sesión.
3. Ver catálogo.
4. Reproducir canción.
5. Dar like.
6. Seguir artista.
7. Crear playlist.
8. Agregar canción a playlist.
9. Quitar canción de playlist.
10. Activar plan Premium.
11. Revisar notificaciones.
12. Revisar reportes.

### 16.2 Flujo creador

1. Iniciar sesión como creador.
2. Crear álbum.
3. Crear canción.
4. Verificar que la canción aparezca al usuario.
5. Revisar métricas.
6. Revisar regalías.
7. Revisar notificaciones.

### 16.3 Flujo administrador

1. Iniciar sesión como admin.
2. Gestionar usuarios.
3. Gestionar artistas.
4. Revisar suscripciones.
5. Revisar pagos.
6. Revisar regalías.
7. Ejecutar cálculo de regalías.
8. Revisar reportes.

## 17. Consultas SQL útiles para validación

```sql
USE Spotify;
GO

SELECT TOP 10 * FROM transacciones.Reproduccion ORDER BY reproduccionId DESC;
SELECT TOP 10 * FROM transacciones.Pago ORDER BY pagoId DESC;
SELECT TOP 10 * FROM transacciones.Regalia ORDER BY regaliaId DESC;
SELECT TOP 10 * FROM usuarios.Notificacion ORDER BY notificacionId DESC;
```

## 18. Procesos programados en producción o laboratorio

Los comandos incluidos pueden ejecutarse manualmente:

```powershell
python manage.py generar_recomendaciones_automaticas
python manage.py actualizar_popularidad
python manage.py calcular_regalias_programadas
```

Para automatizarlos de verdad:

- usa `Task Scheduler` en Windows
- o el programador del servidor donde se despliegue

## 19. Git y control de versiones

La rama final de entrega es `master`.

Comandos típicos:

```powershell
git status
git log --oneline --decorate
git push -u origin master
```

## 20. Problemas comunes

### Error: `Invalid object name 'usuarios.Usuario'`

Posibles causas:

- `DB_NAME` incorrecto
- scripts SQL no ejecutados en la base correcta
- objetos creados en otro esquema o instancia

### Error de conexión con SQL Server

Revisar:

- nombre de servidor e instancia
- usuario y contraseña
- driver ODBC instalado
- acceso a la base `Spotify`

### No aparecen notificaciones persistentes

Verifica que se haya ejecutado:

- `sql/streamflow_notificaciones.sql`

### El usuario no aparece como Premium

Verifica:

- estado del pago
- estado de la suscripción
- fecha de vencimiento

## 21. Archivos importantes

- [streamflow_web/settings.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/streamflow_web/settings.py)
- [core/models.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/core/models.py)
- [core/forms.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/core/forms.py)
- [core/views.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/core/views.py)
- [core/urls.py](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/core/urls.py)
- [templates/base.html](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/templates/base.html)
- [static/css/styles.css](D:/Users/Usuario/Desktop/Universidades/Udla/6to%20Semestre/Base%20de%20datos/ProyectoStreamflo-web/static/css/styles.css)

## 22. Guion sugerido para video

### Orden recomendado

1. Mostrar la base del proyecto y `.env.example`.
2. Mostrar `settings.py` y la conexión.
3. Ejecutar `python manage.py check`.
4. Levantar `python manage.py runserver`.
5. Mostrar registro e inicio de sesión.
6. Mostrar panel de usuario.
7. Reproducir canción, dar like y crear playlist.
8. Mostrar suscripción Premium.
9. Mostrar panel de creador.
10. Mostrar métricas y regalías.
11. Mostrar panel admin y reportes.
12. Mostrar notificaciones.

## 23. Estado del proyecto

El proyecto está preparado para:

- correr con `python manage.py runserver`
- conectarse a la base existente
- respetar la lógica del modelo de datos
- reutilizar objetos SQL Server ya definidos

## 24. Mejoras futuras

- Integrar streaming real de audio.
- Incorporar almacenamiento real para descargas.
- Agregar pruebas automatizadas.
- Registrar auditoría de procesos programados.
- Añadir despliegue en entorno productivo.

## 25. Autoría y contexto académico

Proyecto desarrollado como solución web para una plataforma musical académica basada en SQL Server y Django, orientado a demostrar integración entre aplicación web, base de datos relacional, procedimientos almacenados, vistas, funciones, triggers y reglas de negocio.

use Spotify
go
--Creacion de los Esquemas para la base de datos

CREATE SCHEMA usuarios;
GO

CREATE SCHEMA catalogo;
GO

CREATE SCHEMA transacciones;
GO

CREATE SCHEMA reportes;
GO

CREATE SCHEMA seguridad;
GO

--Creacion de las tablas 
/* ============================================
   CREACIÓN DE BASE DE DATOS
   Proyecto Integrador - Plataforma tipo Spotify
   SQL Server
============================================ */

CREATE DATABASE Spotify;
GO

USE Spotify;
GO

/* ============================================
   CREACIÓN DE ESQUEMAS
============================================ */

CREATE SCHEMA usuarios;
GO

CREATE SCHEMA catalogo;
GO

CREATE SCHEMA transacciones;
GO

CREATE SCHEMA reportes;
GO

CREATE SCHEMA seguridad;
GO

/* ============================================
   TABLAS DEL ESQUEMA usuarios
============================================ */
CREATE TABLE usuarios.Notificacion (
        notificacionId INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        usuarioId INT NOT NULL,
        titulo NVARCHAR(150) NOT NULL,
        mensaje NVARCHAR(500) NOT NULL,
        tipo NVARCHAR(30) NOT NULL DEFAULT 'info',
        leida BIT NOT NULL DEFAULT 0,
        fechaCreacion DATETIME NOT NULL DEFAULT GETDATE(),
        referenciaTipo NVARCHAR(50) NULL,
        referenciaId INT NULL,
        CONSTRAINT FK_Notificacion_Usuario
            FOREIGN KEY (usuarioId) REFERENCES usuarios.Usuario(usuarioId)
    );


CREATE TABLE usuarios.Usuario (
    usuarioId INT IDENTITY(1,1) NOT NULL,
    nombre NVARCHAR(100) NOT NULL,
    email NVARCHAR(150) NOT NULL,
    contrasena NVARCHAR(255) NOT NULL,
    tipoUsuario NVARCHAR(30) NOT NULL,
    pais NVARCHAR(80) NULL,
    fechaRegistro DATETIME NOT NULL DEFAULT GETDATE(),
    estado NVARCHAR(30) NOT NULL DEFAULT 'Activo',

    CONSTRAINT PK_Usuario PRIMARY KEY (usuarioId),
    CONSTRAINT UQ_Usuario_Email UNIQUE (email),
    CONSTRAINT CK_Usuario_Tipo CHECK (tipoUsuario IN ('Usuario', 'Creador', 'Administrador')),
    CONSTRAINT CK_Usuario_Estado CHECK (estado IN ('Activo', 'Inactivo', 'Suspendido'))
);
GO

CREATE TABLE usuarios.Suscripcion (
    suscripcionId INT IDENTITY(1,1) NOT NULL,
    usuarioId INT NOT NULL,
    tipoPlan NVARCHAR(30) NOT NULL,
    estado NVARCHAR(30) NOT NULL,
    fechaInicio DATE NOT NULL,
    fechaFin DATE NOT NULL,
    fechaCreacion DATETIME NOT NULL DEFAULT GETDATE(),

    CONSTRAINT PK_Suscripcion PRIMARY KEY (suscripcionId),
    CONSTRAINT CK_Suscripcion_TipoPlan CHECK (tipoPlan IN ('Mensual', 'Trimestral', 'Anual')),
    CONSTRAINT CK_Suscripcion_Estado CHECK (estado IN ('Activa', 'Pendiente', 'Cancelada', 'Vencida')),
    CONSTRAINT CK_Suscripcion_Fechas CHECK (fechaFin >= fechaInicio)
);
GO

CREATE TABLE usuarios.Playlist (
    playlistId INT IDENTITY(1,1) NOT NULL,
    nombre NVARCHAR(100) NOT NULL,
    usuarioId INT NOT NULL,
    fechaCreacion DATETIME NOT NULL DEFAULT GETDATE(),
    privacidad NVARCHAR(20) NOT NULL DEFAULT 'Privada',
    estado NVARCHAR(30) NOT NULL DEFAULT 'Activa',

    CONSTRAINT PK_Playlist PRIMARY KEY (playlistId),
    CONSTRAINT CK_Playlist_Privacidad CHECK (privacidad IN ('Publica', 'Privada')),
    CONSTRAINT CK_Playlist_Estado CHECK (estado IN ('Activa', 'Eliminada'))
);
GO

CREATE TABLE usuarios.Playlist_Cancion (
    playlistId INT NOT NULL,
    cancionId INT NOT NULL,
    fechaAgregada DATETIME NOT NULL DEFAULT GETDATE(),
    orden INT NULL,

    CONSTRAINT PK_Playlist_Cancion PRIMARY KEY (playlistId, cancionId),
    CONSTRAINT CK_Playlist_Cancion_Orden CHECK (orden IS NULL OR orden > 0)
);
GO

CREATE TABLE usuarios.Like_Cancion (
    usuarioId INT NOT NULL,
    cancionId INT NOT NULL,
    fechaLike DATETIME NOT NULL DEFAULT GETDATE(),

    CONSTRAINT PK_Like_Cancion PRIMARY KEY (usuarioId, cancionId)
);
GO

CREATE TABLE usuarios.Usuario_Artista (
    usuarioId INT NOT NULL,
    artistaId INT NOT NULL,
    fechaSeguimiento DATETIME NOT NULL DEFAULT GETDATE(),

    CONSTRAINT PK_Usuario_Artista PRIMARY KEY (usuarioId, artistaId)
);
GO

CREATE TABLE usuarios.Recomendacion (
    recomendacionId INT IDENTITY(1,1) NOT NULL,
    usuarioId INT NOT NULL,
    cancionId INT NOT NULL,
    fechaGeneracion DATETIME NOT NULL DEFAULT GETDATE(),
    motivo NVARCHAR(200) NULL,

    CONSTRAINT PK_Recomendacion PRIMARY KEY (recomendacionId)
);
GO

/* ============================================
   TABLAS DEL ESQUEMA catalogo
============================================ */

CREATE TABLE catalogo.Disquera (
    disqueraId INT IDENTITY(1,1) NOT NULL,
    nombre NVARCHAR(100) NOT NULL,
    pais NVARCHAR(80) NULL,

    CONSTRAINT PK_Disquera PRIMARY KEY (disqueraId),
    CONSTRAINT UQ_Disquera_Nombre UNIQUE (nombre)
);
GO

CREATE TABLE catalogo.Artista (
    artistaId INT IDENTITY(1,1) NOT NULL,
    nombre NVARCHAR(100) NOT NULL,
    pais NVARCHAR(80) NULL,
    disqueraId INT NULL,
    estado NVARCHAR(30) NOT NULL DEFAULT 'Activo',

    CONSTRAINT PK_Artista PRIMARY KEY (artistaId),
    CONSTRAINT CK_Artista_Estado CHECK (estado IN ('Activo', 'Inactivo'))
);
GO

CREATE TABLE catalogo.Album (
    albumId INT IDENTITY(1,1) NOT NULL,
    nombre NVARCHAR(150) NOT NULL,
    fechaLanzamiento DATE NULL,
    artistaId INT NOT NULL,
    estado NVARCHAR(30) NOT NULL DEFAULT 'Activo',

    CONSTRAINT PK_Album PRIMARY KEY (albumId),
    CONSTRAINT CK_Album_Estado CHECK (estado IN ('Activo', 'Inactivo'))
);
GO

CREATE TABLE catalogo.Cancion (
    cancionId INT IDENTITY(1,1) NOT NULL,
    titulo NVARCHAR(150) NOT NULL,
    duracion INT NOT NULL,
    estado NVARCHAR(30) NOT NULL DEFAULT 'Activa',
    albumId INT NOT NULL,
    fechaLanzamiento DATE NULL,

    CONSTRAINT PK_Cancion PRIMARY KEY (cancionId),
    CONSTRAINT CK_Cancion_Duracion CHECK (duracion > 0),
    CONSTRAINT CK_Cancion_Estado CHECK (estado IN ('Activa', 'Inactiva'))
);
GO

CREATE TABLE catalogo.Genero (
    generoId INT IDENTITY(1,1) NOT NULL,
    nombre NVARCHAR(80) NOT NULL,

    CONSTRAINT PK_Genero PRIMARY KEY (generoId),
    CONSTRAINT UQ_Genero_Nombre UNIQUE (nombre)
);
GO

CREATE TABLE catalogo.Cancion_Genero (
    cancionId INT NOT NULL,
    generoId INT NOT NULL,

    CONSTRAINT PK_Cancion_Genero PRIMARY KEY (cancionId, generoId)
);
GO

/* ============================================
   TABLAS DEL ESQUEMA transacciones
============================================ */

CREATE TABLE transacciones.Pago (
    pagoId INT IDENTITY(1,1) NOT NULL,
    suscripcionId INT NOT NULL,
    monto DECIMAL(10,2) NOT NULL,
    fechaPago DATETIME NOT NULL DEFAULT GETDATE(),
    metodoPago NVARCHAR(50) NOT NULL,
    estadoPago NVARCHAR(30) NOT NULL,

    CONSTRAINT PK_Pago PRIMARY KEY (pagoId),
    CONSTRAINT CK_Pago_Monto CHECK (monto > 0),
    CONSTRAINT CK_Pago_Estado CHECK (estadoPago IN ('Aprobado', 'Pendiente', 'Fallido', 'Reembolsado'))
);
GO

CREATE TABLE transacciones.Reproduccion (
    reproduccionId INT IDENTITY(1,1) NOT NULL,
    usuarioId INT NOT NULL,
    cancionId INT NOT NULL,
    fechaHora DATETIME NOT NULL DEFAULT GETDATE(),
    duracionEscuchada INT NOT NULL,
    paisReproduccion NVARCHAR(80) NULL,
    dispositivo NVARCHAR(30) NULL,

    CONSTRAINT PK_Reproduccion PRIMARY KEY (reproduccionId),
    CONSTRAINT CK_Reproduccion_Duracion CHECK (duracionEscuchada >= 0),
    CONSTRAINT CK_Reproduccion_Dispositivo CHECK (
        dispositivo IS NULL OR dispositivo IN ('Web', 'Movil', 'Tablet', 'Escritorio')
    )
);
GO

CREATE TABLE transacciones.Regalia (
    regaliaId INT IDENTITY(1,1) NOT NULL,
    artistaId INT NOT NULL,
    cancionId INT NOT NULL,
    periodoInicio DATE NOT NULL,
    periodoFin DATE NOT NULL,
    totalReproducciones INT NOT NULL,
    montoPorReproduccion DECIMAL(10,4) NOT NULL,
    montoTotal DECIMAL(10,2) NOT NULL,
    estadoPago NVARCHAR(30) NOT NULL DEFAULT 'Pendiente',

    CONSTRAINT PK_Regalia PRIMARY KEY (regaliaId),
    CONSTRAINT CK_Regalia_Periodo CHECK (periodoFin >= periodoInicio),
    CONSTRAINT CK_Regalia_TotalReproducciones CHECK (totalReproducciones >= 0),
    CONSTRAINT CK_Regalia_MontoPorReproduccion CHECK (montoPorReproduccion >= 0),
    CONSTRAINT CK_Regalia_MontoTotal CHECK (montoTotal >= 0),
    CONSTRAINT CK_Regalia_EstadoPago CHECK (estadoPago IN ('Pendiente', 'Pagada', 'Retenida'))
);
GO

------Creacion de relaciones entre tablas


ALTER TABLE catalogo.Artista
ADD CONSTRAINT FK_Artista_Disquera
FOREIGN KEY (disqueraId)
REFERENCES catalogo.Disquera(disqueraId);
GO

ALTER TABLE catalogo.Album
ADD CONSTRAINT FK_Album_Artista
FOREIGN KEY (artistaId)
REFERENCES catalogo.Artista(artistaId);
GO

ALTER TABLE catalogo.Cancion
ADD CONSTRAINT FK_Cancion_Album
FOREIGN KEY (albumId)
REFERENCES catalogo.Album(albumId);
GO

ALTER TABLE catalogo.Cancion_Genero
ADD CONSTRAINT FK_CancionGenero_Cancion
FOREIGN KEY (cancionId)
REFERENCES catalogo.Cancion(cancionId);
GO

ALTER TABLE catalogo.Cancion_Genero
ADD CONSTRAINT FK_CancionGenero_Genero
FOREIGN KEY (generoId)
REFERENCES catalogo.Genero(generoId);
GO

/* ============================================
   CLAVES FORÁNEAS - ESQUEMA usuarios
============================================ */

ALTER TABLE usuarios.Suscripcion
ADD CONSTRAINT FK_Suscripcion_Usuario
FOREIGN KEY (usuarioId)
REFERENCES usuarios.Usuario(usuarioId);
GO

ALTER TABLE usuarios.Playlist
ADD CONSTRAINT FK_Playlist_Usuario
FOREIGN KEY (usuarioId)
REFERENCES usuarios.Usuario(usuarioId);
GO

ALTER TABLE usuarios.Playlist_Cancion
ADD CONSTRAINT FK_PlaylistCancion_Playlist
FOREIGN KEY (playlistId)
REFERENCES usuarios.Playlist(playlistId);
GO

ALTER TABLE usuarios.Playlist_Cancion
ADD CONSTRAINT FK_PlaylistCancion_Cancion
FOREIGN KEY (cancionId)
REFERENCES catalogo.Cancion(cancionId);
GO

ALTER TABLE usuarios.Like_Cancion
ADD CONSTRAINT FK_LikeCancion_Usuario
FOREIGN KEY (usuarioId)
REFERENCES usuarios.Usuario(usuarioId);
GO

ALTER TABLE usuarios.Like_Cancion
ADD CONSTRAINT FK_LikeCancion_Cancion
FOREIGN KEY (cancionId)
REFERENCES catalogo.Cancion(cancionId);
GO

ALTER TABLE usuarios.Usuario_Artista
ADD CONSTRAINT FK_UsuarioArtista_Usuario
FOREIGN KEY (usuarioId)
REFERENCES usuarios.Usuario(usuarioId);
GO

ALTER TABLE usuarios.Usuario_Artista
ADD CONSTRAINT FK_UsuarioArtista_Artista
FOREIGN KEY (artistaId)
REFERENCES catalogo.Artista(artistaId);
GO

ALTER TABLE usuarios.Recomendacion
ADD CONSTRAINT FK_Recomendacion_Usuario
FOREIGN KEY (usuarioId)
REFERENCES usuarios.Usuario(usuarioId);
GO

ALTER TABLE usuarios.Recomendacion
ADD CONSTRAINT FK_Recomendacion_Cancion
FOREIGN KEY (cancionId)
REFERENCES catalogo.Cancion(cancionId);
GO

/* ============================================
   CLAVES FORÁNEAS - ESQUEMA transacciones
============================================ */

ALTER TABLE transacciones.Pago
ADD CONSTRAINT FK_Pago_Suscripcion
FOREIGN KEY (suscripcionId)
REFERENCES usuarios.Suscripcion(suscripcionId);
GO

ALTER TABLE transacciones.Reproduccion
ADD CONSTRAINT FK_Reproduccion_Usuario
FOREIGN KEY (usuarioId)
REFERENCES usuarios.Usuario(usuarioId);
GO

ALTER TABLE transacciones.Reproduccion
ADD CONSTRAINT FK_Reproduccion_Cancion
FOREIGN KEY (cancionId)
REFERENCES catalogo.Cancion(cancionId);
GO

ALTER TABLE transacciones.Regalia
ADD CONSTRAINT FK_Regalia_Artista
FOREIGN KEY (artistaId)
REFERENCES catalogo.Artista(artistaId);
GO

ALTER TABLE transacciones.Regalia
ADD CONSTRAINT FK_Regalia_Cancion
FOREIGN KEY (cancionId)
REFERENCES catalogo.Cancion(cancionId);
GO

--Creacion de indices
CREATE INDEX IX_Usuario_Pais
ON usuarios.Usuario(pais);
GO

CREATE INDEX IX_Usuario_Estado
ON usuarios.Usuario(estado);
GO

/* SUSCRIPCIONES */
CREATE INDEX IX_Suscripcion_Usuario
ON usuarios.Suscripcion(usuarioId);
GO

CREATE INDEX IX_Suscripcion_Estado
ON usuarios.Suscripcion(estado);
GO

CREATE INDEX IX_Suscripcion_FechaFin
ON usuarios.Suscripcion(fechaFin);
GO

/* PAGOS */
CREATE INDEX IX_Pago_Suscripcion
ON transacciones.Pago(suscripcionId);
GO

CREATE INDEX IX_Pago_EstadoPago
ON transacciones.Pago(estadoPago);
GO

CREATE INDEX IX_Pago_FechaPago
ON transacciones.Pago(fechaPago);
GO

/* CATÁLOGO */
CREATE INDEX IX_Artista_Disquera
ON catalogo.Artista(disqueraId);
GO

CREATE INDEX IX_Album_Artista
ON catalogo.Album(artistaId);
GO

CREATE INDEX IX_Cancion_Album
ON catalogo.Cancion(albumId);
GO

CREATE INDEX IX_Cancion_Estado
ON catalogo.Cancion(estado);
GO

/* GÉNEROS */
CREATE INDEX IX_CancionGenero_Genero
ON catalogo.Cancion_Genero(generoId);
GO

/* PLAYLISTS */
CREATE INDEX IX_Playlist_Usuario
ON usuarios.Playlist(usuarioId);
GO

CREATE INDEX IX_PlaylistCancion_Cancion
ON usuarios.Playlist_Cancion(cancionId);
GO

/* LIKES */
CREATE INDEX IX_LikeCancion_Cancion
ON usuarios.Like_Cancion(cancionId);
GO

/* SEGUIMIENTO DE ARTISTAS */
CREATE INDEX IX_UsuarioArtista_Artista
ON usuarios.Usuario_Artista(artistaId);
GO

/* REPRODUCCIONES */
CREATE INDEX IX_Reproduccion_Usuario
ON transacciones.Reproduccion(usuarioId);
GO

CREATE INDEX IX_Reproduccion_Cancion
ON transacciones.Reproduccion(cancionId);
GO

CREATE INDEX IX_Reproduccion_FechaHora
ON transacciones.Reproduccion(fechaHora);
GO

CREATE INDEX IX_Reproduccion_Pais
ON transacciones.Reproduccion(paisReproduccion);
GO

/* REGALÍAS */
CREATE INDEX IX_Regalia_Artista
ON transacciones.Regalia(artistaId);
GO

CREATE INDEX IX_Regalia_Cancion
ON transacciones.Regalia(cancionId);
GO

CREATE INDEX IX_Regalia_PeriodoInicio
ON transacciones.Regalia(periodoInicio);
GO

CREATE INDEX IX_Regalia_PeriodoFin
ON transacciones.Regalia(periodoFin);
GO

CREATE INDEX IX_Regalia_EstadoPago
ON transacciones.Regalia(estadoPago);
GO

/* RECOMENDACIONES */
CREATE INDEX IX_Recomendacion_Usuario
ON usuarios.Recomendacion(usuarioId);
GO

CREATE INDEX IX_Recomendacion_Fecha
ON usuarios.Recomendacion(fechaGeneracion);
GO


--Creacion de Loggin y roles en la base de datos


/* ============================================
   CREACIÓN DE LOGINS EN SQL SERVER
============================================ */

CREATE LOGIN login_admin_spotify
WITH PASSWORD = 'AdminSpotify2026*';
GO

CREATE LOGIN login_usuario_spotify
WITH PASSWORD = 'UsuarioSpotify2026*';
GO

CREATE LOGIN login_creador_spotify
WITH PASSWORD = 'CreadorSpotify2026*';
GO

CREATE LOGIN login_reportes_spotify
WITH PASSWORD = 'ReportesSpotify2026*';
GO


USE Spotify;
GO

/* ============================================
   CREACIÓN DE USUARIOS EN LA BASE DE DATOS
============================================ */

CREATE USER user_admin_spotify
FOR LOGIN login_admin_spotify;
GO

CREATE USER user_usuario_spotify
FOR LOGIN login_usuario_spotify;
GO

CREATE USER user_creador_spotify
FOR LOGIN login_creador_spotify;
GO

CREATE USER user_reportes_spotify
FOR LOGIN login_reportes_spotify;
GO

/* ============================================
   CREACIÓN DE ROLES
============================================ */

CREATE ROLE rol_administrador;
GO

CREATE ROLE rol_usuario;
GO

CREATE ROLE rol_creador;
GO

CREATE ROLE rol_reportes;
GO

/* ============================================
   ASIGNACIÓN DE USUARIOS A ROLES
============================================ */

ALTER ROLE rol_administrador ADD MEMBER user_admin_spotify;
GO

ALTER ROLE rol_usuario ADD MEMBER user_usuario_spotify;
GO

ALTER ROLE rol_creador ADD MEMBER user_creador_spotify;
GO

ALTER ROLE rol_reportes ADD MEMBER user_reportes_spotify;
GO

/* ============================================
   PERMISOS PARA ADMINISTRADOR
============================================ */

GRANT SELECT, INSERT, UPDATE, DELETE
ON SCHEMA::usuarios
TO rol_administrador;
GO

GRANT SELECT, INSERT, UPDATE, DELETE
ON SCHEMA::catalogo
TO rol_administrador;
GO

GRANT SELECT, INSERT, UPDATE, DELETE
ON SCHEMA::transacciones
TO rol_administrador;
GO

GRANT SELECT
ON SCHEMA::reportes
TO rol_administrador;
GO

/* ============================================
   PERMISOS PARA USUARIO FINAL
============================================ */

GRANT SELECT
ON SCHEMA::catalogo
TO rol_usuario;
GO

GRANT SELECT, INSERT, UPDATE
ON SCHEMA::usuarios
TO rol_usuario;
GO

GRANT SELECT, INSERT
ON SCHEMA::transacciones
TO rol_usuario;
GO

GRANT SELECT
ON SCHEMA::reportes
TO rol_usuario;
GO

/* ============================================
   PERMISOS PARA CREADOR / ARTISTA
============================================ */

GRANT SELECT, INSERT, UPDATE
ON SCHEMA::catalogo
TO rol_creador;
GO

GRANT SELECT
ON SCHEMA::usuarios
TO rol_creador;
GO

GRANT SELECT
ON SCHEMA::transacciones
TO rol_creador;
GO

GRANT SELECT
ON SCHEMA::reportes
TO rol_creador;
GO

/* ============================================
   PERMISOS PARA REPORTES
============================================ */

GRANT SELECT
ON SCHEMA::usuarios
TO rol_reportes;
GO

GRANT SELECT
ON SCHEMA::catalogo
TO rol_reportes;
GO

GRANT SELECT
ON SCHEMA::transacciones
TO rol_reportes;
GO

GRANT SELECT
ON SCHEMA::reportes
TO rol_reportes;
GO

--Carga Masiva de Datos

--Se hace en otro Script

--Creacion de procedimientos, vistas


CREATE OR ALTER FUNCTION usuarios.fn_TieneSuscripcionActiva (@usuarioId INT)
RETURNS BIT
AS
BEGIN
    DECLARE @resultado BIT = 0;

    IF EXISTS (
        SELECT 1
        FROM usuarios.Suscripcion
        WHERE usuarioId = @usuarioId
          AND estado = 'Activa'
          AND fechaFin >= CAST(GETDATE() AS DATE)
    )
        SET @resultado = 1;

    RETURN @resultado;
END;
GO

/* ============================================
   TRIGGER: EVITAR MÁS DE UNA SUSCRIPCIÓN ACTIVA
============================================ */
CREATE OR ALTER TRIGGER usuarios.trg_ValidarSuscripcionActiva
ON usuarios.Suscripcion
AFTER INSERT, UPDATE
AS
BEGIN
    IF EXISTS (
        SELECT usuarioId
        FROM usuarios.Suscripcion
        WHERE estado = 'Activa'
        GROUP BY usuarioId
        HAVING COUNT(*) > 1
    )
    BEGIN
        RAISERROR('Un usuario solo puede tener una suscripción activa.', 16, 1);
        ROLLBACK TRANSACTION;
    END
END;
GO

/* ============================================
   TRIGGER: NO REPRODUCIR CANCIÓN INACTIVA
============================================ */
CREATE OR ALTER TRIGGER transacciones.trg_ValidarCancionActiva
ON transacciones.Reproduccion
AFTER INSERT
AS
BEGIN
    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN catalogo.Cancion c ON i.cancionId = c.cancionId
        WHERE c.estado = 'Inactiva'
    )
    BEGIN
        RAISERROR('No se puede reproducir una canción inactiva.', 16, 1);
        ROLLBACK TRANSACTION;
    END
END;
GO

/* ============================================
   TRIGGER: VALIDAR DURACIÓN ESCUCHADA
============================================ */
CREATE OR ALTER TRIGGER transacciones.trg_ValidarDuracionEscuchada
ON transacciones.Reproduccion
AFTER INSERT
AS
BEGIN
    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN catalogo.Cancion c ON i.cancionId = c.cancionId
        WHERE i.duracionEscuchada > c.duracion
    )
    BEGIN
        RAISERROR('La duración escuchada no puede ser mayor a la duración de la canción.', 16, 1);
        ROLLBACK TRANSACTION;
    END
END;
GO

/* ============================================
   PROCEDIMIENTO: REGISTRAR REPRODUCCIÓN
============================================ */
CREATE OR ALTER PROCEDURE transacciones.sp_RegistrarReproduccion
    @usuarioId INT,
    @cancionId INT,
    @duracionEscuchada INT,
    @paisReproduccion NVARCHAR(80),
    @dispositivo NVARCHAR(30)
AS
BEGIN
    INSERT INTO transacciones.Reproduccion
    (usuarioId, cancionId, fechaHora, duracionEscuchada, paisReproduccion, dispositivo)
    VALUES
    (@usuarioId, @cancionId, GETDATE(), @duracionEscuchada, @paisReproduccion, @dispositivo);
END;
GO

/* ============================================
   PROCEDIMIENTO: DAR LIKE A CANCIÓN
============================================ */
CREATE OR ALTER PROCEDURE usuarios.sp_DarLikeCancion
    @usuarioId INT,
    @cancionId INT
AS
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM usuarios.Like_Cancion
        WHERE usuarioId = @usuarioId AND cancionId = @cancionId
    )
    BEGIN
        INSERT INTO usuarios.Like_Cancion
        (usuarioId, cancionId, fechaLike)
        VALUES
        (@usuarioId, @cancionId, GETDATE());
    END
END;
GO

/* ============================================
   PROCEDIMIENTO: SEGUIR ARTISTA
============================================ */
CREATE OR ALTER PROCEDURE usuarios.sp_SeguirArtista
    @usuarioId INT,
    @artistaId INT
AS
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM usuarios.Usuario_Artista
        WHERE usuarioId = @usuarioId AND artistaId = @artistaId
    )
    BEGIN
        INSERT INTO usuarios.Usuario_Artista
        (usuarioId, artistaId, fechaSeguimiento)
        VALUES
        (@usuarioId, @artistaId, GETDATE());
    END
END;
GO

/* ============================================
   PROCEDIMIENTO: AGREGAR CANCIÓN A PLAYLIST
============================================ */
CREATE OR ALTER PROCEDURE usuarios.sp_AgregarCancionPlaylist
    @playlistId INT,
    @cancionId INT,
    @orden INT
AS
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM usuarios.Playlist_Cancion
        WHERE playlistId = @playlistId AND cancionId = @cancionId
    )
    BEGIN
        INSERT INTO usuarios.Playlist_Cancion
        (playlistId, cancionId, fechaAgregada, orden)
        VALUES
        (@playlistId, @cancionId, GETDATE(), @orden);
    END
END;
GO

/* ============================================
   PROCEDIMIENTO: REGISTRAR PAGO
============================================ */
CREATE OR ALTER PROCEDURE transacciones.sp_RegistrarPago
    @suscripcionId INT,
    @monto DECIMAL(10,2),
    @metodoPago NVARCHAR(50),
    @estadoPago NVARCHAR(30)
AS
BEGIN
    INSERT INTO transacciones.Pago
    (suscripcionId, monto, fechaPago, metodoPago, estadoPago)
    VALUES
    (@suscripcionId, @monto, GETDATE(), @metodoPago, @estadoPago);

    IF @estadoPago = 'Aprobado'
    BEGIN
        UPDATE usuarios.Suscripcion
        SET estado = 'Activa'
        WHERE suscripcionId = @suscripcionId;
    END
    ELSE IF @estadoPago = 'Fallido'
    BEGIN
        UPDATE usuarios.Suscripcion
        SET estado = 'Pendiente'
        WHERE suscripcionId = @suscripcionId;
    END
END;
GO

/* ============================================
   PROCEDIMIENTO CON CURSOR: CALCULAR REGALÍAS
============================================ */
CREATE OR ALTER PROCEDURE transacciones.sp_CalcularRegaliasMensuales
    @periodoInicio DATE,
    @periodoFin DATE,
    @montoPorReproduccion DECIMAL(10,4)
AS
BEGIN
    DECLARE @artistaId INT;
    DECLARE @cancionId INT;
    DECLARE @totalReproducciones INT;
    DECLARE @montoTotal DECIMAL(10,2);

    DECLARE cursorRegalias CURSOR FOR
    SELECT 
        al.artistaId,
        c.cancionId,
        COUNT(r.reproduccionId) AS totalReproducciones
    FROM transacciones.Reproduccion r
    INNER JOIN catalogo.Cancion c ON r.cancionId = c.cancionId
    INNER JOIN catalogo.Album al ON c.albumId = al.albumId
    WHERE CAST(r.fechaHora AS DATE) BETWEEN @periodoInicio AND @periodoFin
    GROUP BY al.artistaId, c.cancionId;

    OPEN cursorRegalias;

    FETCH NEXT FROM cursorRegalias 
    INTO @artistaId, @cancionId, @totalReproducciones;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        SET @montoTotal = @totalReproducciones * @montoPorReproduccion;

        INSERT INTO transacciones.Regalia
        (artistaId, cancionId, periodoInicio, periodoFin, totalReproducciones, montoPorReproduccion, montoTotal, estadoPago)
        VALUES
        (@artistaId, @cancionId, @periodoInicio, @periodoFin, @totalReproducciones, @montoPorReproduccion, @montoTotal, 'Pendiente');

        FETCH NEXT FROM cursorRegalias 
        INTO @artistaId, @cancionId, @totalReproducciones;
    END;

    CLOSE cursorRegalias;
    DEALLOCATE cursorRegalias;
END;
GO

/* ============================================
   VISTA: TOP CANCIONES MÁS ESCUCHADAS
============================================ */
CREATE OR ALTER VIEW reportes.vw_TopCanciones
AS
SELECT 
    c.cancionId,
    c.titulo,
    ar.nombre AS artista,
    COUNT(r.reproduccionId) AS totalReproducciones
FROM transacciones.Reproduccion r
INNER JOIN catalogo.Cancion c ON r.cancionId = c.cancionId
INNER JOIN catalogo.Album al ON c.albumId = al.albumId
INNER JOIN catalogo.Artista ar ON al.artistaId = ar.artistaId
GROUP BY c.cancionId, c.titulo, ar.nombre;
GO

/* ============================================
   VISTA: ARTISTAS MÁS ESCUCHADOS
============================================ */
CREATE OR ALTER VIEW reportes.vw_ArtistasMasEscuchados
AS
SELECT 
    ar.artistaId,
    ar.nombre AS artista,
    COUNT(r.reproduccionId) AS totalReproducciones
FROM transacciones.Reproduccion r
INNER JOIN catalogo.Cancion c ON r.cancionId = c.cancionId
INNER JOIN catalogo.Album al ON c.albumId = al.albumId
INNER JOIN catalogo.Artista ar ON al.artistaId = ar.artistaId
GROUP BY ar.artistaId, ar.nombre;
GO

/* ============================================
   VISTA: HISTORIAL DE REPRODUCCIONES
============================================ */
CREATE OR ALTER VIEW reportes.vw_HistorialReproducciones
AS
SELECT 
    u.usuarioId,
    u.nombre AS usuario,
    c.titulo AS cancion,
    r.fechaHora,
    r.duracionEscuchada,
    r.paisReproduccion,
    r.dispositivo
FROM transacciones.Reproduccion r
INNER JOIN usuarios.Usuario u ON r.usuarioId = u.usuarioId
INNER JOIN catalogo.Cancion c ON r.cancionId = c.cancionId;
GO

/* ============================================
   VISTA: INGRESOS POR SUSCRIPCIONES
============================================ */
CREATE OR ALTER VIEW reportes.vw_IngresosSuscripciones
AS
SELECT 
    s.tipoPlan,
    COUNT(p.pagoId) AS totalPagos,
    SUM(p.monto) AS totalIngresos
FROM transacciones.Pago p
INNER JOIN usuarios.Suscripcion s ON p.suscripcionId = s.suscripcionId
WHERE p.estadoPago = 'Aprobado'
GROUP BY s.tipoPlan;
GO

/* ============================================
   VISTA: REPRODUCCIONES POR PAÍS
============================================ */
CREATE OR ALTER VIEW reportes.vw_ReproduccionesPorPais
AS
SELECT 
    paisReproduccion,
    COUNT(reproduccionId) AS totalReproducciones
FROM transacciones.Reproduccion
GROUP BY paisReproduccion;
GO

/* ============================================
   VISTA: REGALÍAS POR ARTISTA
============================================ */
CREATE OR ALTER VIEW reportes.vw_RegaliasPorArtista
AS
SELECT 
    ar.artistaId,
    ar.nombre AS artista,
    SUM(rg.totalReproducciones) AS totalReproducciones,
    SUM(rg.montoTotal) AS totalRegalias,
    rg.estadoPago
FROM transacciones.Regalia rg
INNER JOIN catalogo.Artista ar ON rg.artistaId = ar.artistaId
GROUP BY ar.artistaId, ar.nombre, rg.estadoPago;
GO

/* ============================================
   PROCEDIMIENTO: REPORTE DE USUARIO
============================================ */
CREATE OR ALTER PROCEDURE reportes.sp_ReporteUsuario
    @usuarioId INT
AS
BEGIN
    SELECT 
        u.nombre AS usuario,
        c.titulo AS cancion,
        r.fechaHora,
        r.duracionEscuchada,
        r.dispositivo
    FROM transacciones.Reproduccion r
    INNER JOIN usuarios.Usuario u ON r.usuarioId = u.usuarioId
    INNER JOIN catalogo.Cancion c ON r.cancionId = c.cancionId
    WHERE u.usuarioId = @usuarioId
    ORDER BY r.fechaHora DESC;
END;
GO

/* ============================================
   PROCEDIMIENTO: REPORTE DE PLAYLISTS POR USUARIO
============================================ */
CREATE OR ALTER PROCEDURE reportes.sp_PlaylistsPorUsuario
    @usuarioId INT
AS
BEGIN
    SELECT 
        p.playlistId,
        p.nombre AS playlist,
        p.privacidad,
        COUNT(pc.cancionId) AS totalCanciones
    FROM usuarios.Playlist p
    LEFT JOIN usuarios.Playlist_Cancion pc ON p.playlistId = pc.playlistId
    WHERE p.usuarioId = @usuarioId
    GROUP BY p.playlistId, p.nombre, p.privacidad;
END;
GO

/* ============================================
   PROCEDIMIENTO: REPORTE TOP CANCIONES POR ARTISTA
============================================ */
CREATE OR ALTER PROCEDURE reportes.sp_TopCancionesPorArtista
    @artistaId INT
AS
BEGIN
    SELECT 
        c.titulo,
        COUNT(r.reproduccionId) AS totalReproducciones
    FROM catalogo.Artista ar
    INNER JOIN catalogo.Album al ON ar.artistaId = al.artistaId
    INNER JOIN catalogo.Cancion c ON al.albumId = c.albumId
    LEFT JOIN transacciones.Reproduccion r ON c.cancionId = r.cancionId
    WHERE ar.artistaId = @artistaId
    GROUP BY c.titulo
    ORDER BY totalReproducciones DESC;
END;
GO

/* ============================================
   PROCEDIMIENTO: REPORTE DE GÉNEROS MÁS ESCUCHADOS
============================================ */
CREATE OR ALTER PROCEDURE reportes.sp_GenerosMasEscuchados
AS
BEGIN
    SELECT 
        g.nombre AS genero,
        COUNT(r.reproduccionId) AS totalReproducciones
    FROM transacciones.Reproduccion r
    INNER JOIN catalogo.Cancion_Genero cg ON r.cancionId = cg.cancionId
    INNER JOIN catalogo.Genero g ON cg.generoId = g.generoId
    GROUP BY g.nombre
    ORDER BY totalReproducciones DESC;
END;
GO

/* ============================================
   PROCEDIMIENTO: USUARIOS ACTIVOS POR PERÍODO
============================================ */
CREATE OR ALTER PROCEDURE reportes.sp_UsuariosActivosPorPeriodo
    @fechaInicio DATE,
    @fechaFin DATE
AS
BEGIN
    SELECT 
        COUNT(DISTINCT usuarioId) AS usuariosActivos
    FROM transacciones.Reproduccion
    WHERE CAST(fechaHora AS DATE) BETWEEN @fechaInicio AND @fechaFin;
END;
GO

/*Procedmiento para calcular regalias con cursor */
CREATE OR ALTER PROCEDURE transacciones.sp_CalcularRegaliasConCursor
    @periodoInicio DATE,
    @periodoFin DATE,
    @montoPorReproduccion DECIMAL(10,4)
AS
BEGIN
    DECLARE @artistaId INT;
    DECLARE @cancionId INT;
    DECLARE @totalReproducciones INT;
    DECLARE @montoTotal DECIMAL(10,2);

    DECLARE cursor_regalias CURSOR FOR
    SELECT 
        al.artistaId,
        c.cancionId,
        COUNT(r.reproduccionId) AS totalReproducciones
    FROM transacciones.Reproduccion r
    INNER JOIN catalogo.Cancion c 
        ON r.cancionId = c.cancionId
    INNER JOIN catalogo.Album al 
        ON c.albumId = al.albumId
    WHERE CAST(r.fechaHora AS DATE) BETWEEN @periodoInicio AND @periodoFin
    GROUP BY al.artistaId, c.cancionId;

    OPEN cursor_regalias;

    FETCH NEXT FROM cursor_regalias
    INTO @artistaId, @cancionId, @totalReproducciones;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        SET @montoTotal = @totalReproducciones * @montoPorReproduccion;

        INSERT INTO transacciones.Regalia
        (
            artistaId,
            cancionId,
            periodoInicio,
            periodoFin,
            totalReproducciones,
            montoPorReproduccion,
            montoTotal,
            estadoPago
        )
        VALUES
        (
            @artistaId,
            @cancionId,
            @periodoInicio,
            @periodoFin,
            @totalReproducciones,
            @montoPorReproduccion,
            @montoTotal,
            'Pendiente'
        );

        FETCH NEXT FROM cursor_regalias
        INTO @artistaId, @cancionId, @totalReproducciones;
    END;

    CLOSE cursor_regalias;
    DEALLOCATE cursor_regalias;
END;
GO
-------------------Pruebas 


/* ============================================
   PRUEBA 1: FUNCIÓN DE SUSCRIPCIÓN ACTIVA
   Objetivo:
   Verificar si el usuario 1 tiene una suscripción activa.
   Resultado esperado:
   1 = tiene suscripción activa
   0 = no tiene suscripción activa
============================================ */

SELECT usuarios.fn_TieneSuscripcionActiva(1) AS TieneSuscripcionActiva;
GO


/* ============================================
   PRUEBA 2: PROCEDIMIENTO REGISTRAR REPRODUCCIÓN
   Objetivo:
   Registrar una reproducción válida.
   Resultado esperado:
   Se inserta una nueva fila en transacciones.Reproduccion.
============================================ */

EXEC transacciones.sp_RegistrarReproduccion
    @usuarioId = 1,
    @cancionId = 1,
    @duracionEscuchada = 120,
    @paisReproduccion = 'Ecuador',
    @dispositivo = 'Movil';
GO

SELECT TOP 5 *
FROM transacciones.Reproduccion
ORDER BY reproduccionId DESC;
GO


/* ============================================
   PRUEBA 3: TRIGGER CANCIÓN INACTIVA
   Objetivo:
   Validar que no se pueda reproducir una canción inactiva.
   Resultado esperado:
   Debe salir error:
   "No se puede reproducir una canción inactiva."
============================================ */

UPDATE catalogo.Cancion
SET estado = 'Inactiva'
WHERE cancionId = 2;
GO

EXEC transacciones.sp_RegistrarReproduccion
    @usuarioId = 1,
    @cancionId = 2,
    @duracionEscuchada = 100,
    @paisReproduccion = 'Ecuador',
    @dispositivo = 'Web';
GO

/* Volver a activar la canción para futuras pruebas */
UPDATE catalogo.Cancion
SET estado = 'Activa'
WHERE cancionId = 2;
GO


/* ============================================
   PRUEBA 4: TRIGGER DURACIÓN ESCUCHADA
   Objetivo:
   Validar que no se pueda registrar una duración mayor
   a la duración total de la canción.
   Resultado esperado:
   Debe salir error:
   "La duración escuchada no puede ser mayor..."
============================================ */

EXEC transacciones.sp_RegistrarReproduccion
    @usuarioId = 1,
    @cancionId = 1,
    @duracionEscuchada = 9999,
    @paisReproduccion = 'Ecuador',
    @dispositivo = 'Movil';
GO


/* ============================================
   PRUEBA 5: PROCEDIMIENTO DAR LIKE
   Objetivo:
   Registrar un like de un usuario a una canción.
   Resultado esperado:
   Si no existe, se inserta.
   Si ya existe, no duplica.
============================================ */

EXEC usuarios.sp_DarLikeCancion
    @usuarioId = 1,
    @cancionId = 3;
GO

SELECT *
FROM usuarios.Like_Cancion
WHERE usuarioId = 1 AND cancionId = 3;
GO


/* ============================================
   PRUEBA 6: PROCEDIMIENTO SEGUIR ARTISTA
   Objetivo:
   Registrar que un usuario sigue a un artista.
   Resultado esperado:
   Si no existe, se inserta.
   Si ya existe, no duplica.
============================================ */

EXEC usuarios.sp_SeguirArtista
    @usuarioId = 1,
    @artistaId = 1;
GO

SELECT *
FROM usuarios.Usuario_Artista
WHERE usuarioId = 1 AND artistaId = 1;
GO


/* ============================================
   PRUEBA 7: AGREGAR CANCIÓN A PLAYLIST
   Objetivo:
   Agregar una canción a una playlist.
   Resultado esperado:
   Si no existe la combinación, se inserta.
   Si ya existe, no se duplica.
============================================ */

EXEC usuarios.sp_AgregarCancionPlaylist
    @playlistId = 1,
    @cancionId = 4,
    @orden = 5;
GO

SELECT *
FROM usuarios.Playlist_Cancion
WHERE playlistId = 1 AND cancionId = 4;
GO


/* ============================================
   PRUEBA 8: REGISTRAR PAGO APROBADO
   Objetivo:
   Registrar un pago aprobado.
   Resultado esperado:
   Se inserta el pago y la suscripción queda Activa.
============================================ */

EXEC transacciones.sp_RegistrarPago
    @suscripcionId = 1,
    @monto = 9.99,
    @metodoPago = 'Tarjeta',
    @estadoPago = 'Aprobado';
GO

SELECT *
FROM transacciones.Pago
WHERE suscripcionId = 1;
GO

SELECT *
FROM usuarios.Suscripcion
WHERE suscripcionId = 1;
GO


/* ============================================
   PRUEBA 9: REGISTRAR PAGO FALLIDO
   Objetivo:
   Registrar un pago fallido.
   Resultado esperado:
   Se inserta el pago y la suscripción queda Pendiente.
============================================ */

EXEC transacciones.sp_RegistrarPago
    @suscripcionId = 2,
    @monto = 9.99,
    @metodoPago = 'Tarjeta',
    @estadoPago = 'Fallido';
GO

SELECT *
FROM transacciones.Pago
WHERE suscripcionId = 2;
GO

SELECT *
FROM usuarios.Suscripcion
WHERE suscripcionId = 2;
GO


/* ============================================
   PRUEBA 10: TRIGGER UNA SUSCRIPCIÓN ACTIVA
   Objetivo:
   Intentar crear otra suscripción activa para el mismo usuario.
   Resultado esperado:
   Debe salir error:
   "Un usuario solo puede tener una suscripción activa."
============================================ */

INSERT INTO usuarios.Suscripcion
(usuarioId, tipoPlan, estado, fechaInicio, fechaFin, fechaCreacion)
VALUES
(1, 'Mensual', 'Activa', '2025-06-01', '2025-07-01', GETDATE());
GO


/* ============================================
   PRUEBA 11: CALCULAR REGALÍAS MENSUALES
   Objetivo:
   Calcular regalías según reproducciones registradas.
   Resultado esperado:
   Se insertan registros en transacciones.Regalia.
============================================ */

EXEC transacciones.sp_CalcularRegaliasMensuales
    @periodoInicio = '2025-04-01',
    @periodoFin = '2025-04-30',
    @montoPorReproduccion = 0.0050;
GO

SELECT TOP 10 *
FROM transacciones.Regalia
ORDER BY regaliaId DESC;
GO


/* ============================================
   PRUEBA 12: VISTA TOP CANCIONES
   Objetivo:
   Ver canciones más reproducidas.
============================================ */

SELECT *
FROM reportes.vw_TopCanciones
ORDER BY totalReproducciones DESC;
GO


/* ============================================
   PRUEBA 13: VISTA ARTISTAS MÁS ESCUCHADOS
   Objetivo:
   Ver artistas con mayor cantidad de reproducciones.
============================================ */

SELECT *
FROM reportes.vw_ArtistasMasEscuchados
ORDER BY totalReproducciones DESC;
GO


/* ============================================
   PRUEBA 14: VISTA HISTORIAL DE REPRODUCCIONES
   Objetivo:
   Ver historial general de reproducciones.
============================================ */

SELECT TOP 20 *
FROM reportes.vw_HistorialReproducciones
ORDER BY fechaHora DESC;
GO


/* ============================================
   PRUEBA 15: VISTA INGRESOS POR SUSCRIPCIONES
   Objetivo:
   Ver ingresos por tipo de plan.
============================================ */

SELECT *
FROM reportes.vw_IngresosSuscripciones;
GO


/* ============================================
   PRUEBA 16: VISTA REPRODUCCIONES POR PAÍS
   Objetivo:
   Ver cantidad de reproducciones agrupadas por país.
============================================ */

SELECT *
FROM reportes.vw_ReproduccionesPorPais
ORDER BY totalReproducciones DESC;
GO


/* ============================================
   PRUEBA 17: VISTA REGALÍAS POR ARTISTA
   Objetivo:
   Ver regalías generadas por artista.
============================================ */

SELECT *
FROM reportes.vw_RegaliasPorArtista
ORDER BY totalRegalias DESC;
GO


/* ============================================
   PRUEBA 18: REPORTE DE USUARIO
   Objetivo:
   Ver historial de reproducción del usuario 1.
============================================ */

EXEC reportes.sp_ReporteUsuario
    @usuarioId = 1;
GO


/* ============================================
   PRUEBA 19: PLAYLISTS POR USUARIO
   Objetivo:
   Ver playlists creadas por el usuario 1.
============================================ */

EXEC reportes.sp_PlaylistsPorUsuario
    @usuarioId = 1;
GO


/* ============================================
   PRUEBA 20: TOP CANCIONES POR ARTISTA
   Objetivo:
   Ver canciones más reproducidas del artista 1.
============================================ */

EXEC reportes.sp_TopCancionesPorArtista
    @artistaId = 1;
GO


/* ============================================
   PRUEBA 21: GÉNEROS MÁS ESCUCHADOS
   Objetivo:
   Ver ranking de géneros más escuchados.
============================================ */

EXEC reportes.sp_GenerosMasEscuchados;
GO


/* ============================================
   PRUEBA 22: USUARIOS ACTIVOS POR PERÍODO
   Objetivo:
   Ver cuántos usuarios escucharon música
   dentro de un rango de fechas.
============================================ */

EXEC reportes.sp_UsuariosActivosPorPeriodo
    @fechaInicio = '2025-04-01',
    @fechaFin = '2025-04-30';
GO

------Ver indices
SELECT 
    t.name AS Tabla,
    i.name AS Indice,
    i.type_desc AS TipoIndice,
    c.name AS Columna,
    ic.key_ordinal AS OrdenColumna,
    i.is_primary_key AS EsPK,
    i.is_unique AS EsUnico
FROM sys.indexes i
INNER JOIN sys.tables t ON i.object_id = t.object_id
INNER JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
INNER JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
WHERE t.is_ms_shipped = 0
ORDER BY t.name, i.name, ic.key_ordinal;
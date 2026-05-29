IF NOT EXISTS (
    SELECT 1
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_SCHEMA = 'usuarios' AND TABLE_NAME = 'Notificacion'
)
BEGIN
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
END;

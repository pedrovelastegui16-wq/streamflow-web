use Spotify

select * from usuarios.Playlist_Cancion

Create Procedure usuarios.sp_EliminarCancionPlaylist
	@playlistid int,
	@cancionid int	
 as
 Begin 
	IF EXISTS (
		Select 1 from usuarios.Playlist_Cancion
		where playlistId= @playlistid and cancionId = @cancionid
		)
		Begin 
		Delete from usuarios.Playlist_Cancion
		where playlistId= @playlistid and cancionId =@cancionid 
		end
	end;
go

Exec usuarios.sp_EliminarCancionPlaylist 1, 1


Alter PROCEDURE usuarios.sp_CambiarCancionPlaylist
    @playlistid INT,
    @cancionid INT,
    @playlistnueva INT,
    @orden int
AS
BEGIN
    IF EXISTS (
        SELECT 1
        FROM usuarios.Playlist_Cancion
        WHERE playlistId = @playlistid
          AND cancionId =  @cancionid 
    )
    AND NOT EXISTS (
        SELECT 1
        FROM usuarios.Playlist_Cancion
        WHERE cancionId =  @cancionid 
          AND playlistId = @playlistnueva
    )
    BEGIN
        UPDATE usuarios.Playlist_Cancion
        SET playlistId = @playlistnueva,
            orden=@orden
        WHERE playlistId = @playlistid
          AND cancionId =  @cancionid 
    END
END;
GO

Exec usuarios.sp_CambiarCancionPlaylist 10,91,20

ALTER VIEW usuarios.vw_CancionesPorPlaylist
AS
SELECT 
    UP.nombre AS [Nombre Playlist], UPC.playlistId as [Playlist id],
    CC.titulo AS [Nombre Cancion],UPC.cancionId AS [Cancion Id],
    UPC.orden
FROM usuarios.Playlist_Cancion AS UPC
INNER JOIN usuarios.Playlist AS UP
    ON UP.playlistId = UPC.playlistId
INNER JOIN catalogo.Cancion AS CC
    ON CC.cancionId = UPC.cancionId;
GO


SELECT *
FROM usuarios.vw_CancionesPorPlaylist
ORDER BY [Nombre Playlist], orden;

Exec usuarios.sp_AgregarCancionPlaylist 20,90,1
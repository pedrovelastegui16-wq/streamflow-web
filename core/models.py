from django.db import models


# Estos modelos mapean tablas reales de SQL Server.
# Por eso se usa managed = False en cada entidad del dominio.
class Usuario(models.Model):
    usuarioid = models.AutoField(db_column="usuarioId", primary_key=True)
    nombre = models.CharField(max_length=100)
    email = models.EmailField(max_length=150, unique=True)
    contrasena = models.CharField(max_length=255)
    tipousuario = models.CharField(db_column="tipoUsuario", max_length=30)
    pais = models.CharField(max_length=80, blank=True, null=True)
    fecharegistro = models.DateTimeField(db_column="fechaRegistro")
    estado = models.CharField(max_length=30)

    class Meta:
        managed = False
        db_table = "[usuarios].[Usuario]"
        ordering = ["nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.tipousuario})"


class Suscripcion(models.Model):
    suscripcionid = models.AutoField(db_column="suscripcionId", primary_key=True)
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="suscripciones",
    )
    tipoplan = models.CharField(db_column="tipoPlan", max_length=30)
    estado = models.CharField(max_length=30)
    fechainicio = models.DateField(db_column="fechaInicio")
    fechafin = models.DateField(db_column="fechaFin")
    fechacreacion = models.DateTimeField(db_column="fechaCreacion")

    class Meta:
        managed = False
        db_table = "[usuarios].[Suscripcion]"
        ordering = ["-fechacreacion"]


class Playlist(models.Model):
    playlistid = models.AutoField(db_column="playlistId", primary_key=True)
    nombre = models.CharField(max_length=100)
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="playlists",
    )
    fechacreacion = models.DateTimeField(db_column="fechaCreacion")
    privacidad = models.CharField(max_length=20)
    estado = models.CharField(max_length=30)

    class Meta:
        managed = False
        db_table = "[usuarios].[Playlist]"
        ordering = ["-fechacreacion"]


class PlaylistCancion(models.Model):
    playlist = models.ForeignKey(
        Playlist,
        db_column="playlistId",
        on_delete=models.DO_NOTHING,
        related_name="items",
    )
    cancion = models.ForeignKey(
        "Cancion",
        db_column="cancionId",
        on_delete=models.DO_NOTHING,
        related_name="en_playlists",
    )
    fechaagregada = models.DateTimeField(db_column="fechaAgregada")
    orden = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = "[usuarios].[Playlist_Cancion]"
        unique_together = (("playlist", "cancion"),)


class LikeCancion(models.Model):
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="likes",
    )
    cancion = models.ForeignKey(
        "Cancion",
        db_column="cancionId",
        on_delete=models.DO_NOTHING,
        related_name="likes",
    )
    fechalike = models.DateTimeField(db_column="fechaLike")

    class Meta:
        managed = False
        db_table = "[usuarios].[Like_Cancion]"
        unique_together = (("usuario", "cancion"),)


class UsuarioArtista(models.Model):
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="artistas_seguidos",
    )
    artista = models.ForeignKey(
        "Artista",
        db_column="artistaId",
        on_delete=models.DO_NOTHING,
        related_name="seguidores",
    )
    fechaseguimiento = models.DateTimeField(db_column="fechaSeguimiento")

    class Meta:
        managed = False
        db_table = "[usuarios].[Usuario_Artista]"
        unique_together = (("usuario", "artista"),)


class Recomendacion(models.Model):
    recomendacionid = models.AutoField(db_column="recomendacionId", primary_key=True)
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="recomendaciones",
    )
    cancion = models.ForeignKey(
        "Cancion",
        db_column="cancionId",
        on_delete=models.DO_NOTHING,
        related_name="recomendaciones",
    )
    fechageneracion = models.DateTimeField(db_column="fechaGeneracion")
    motivo = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "[usuarios].[Recomendacion]"
        ordering = ["-fechageneracion"]


class Notificacion(models.Model):
    notificacionid = models.AutoField(db_column="notificacionId", primary_key=True)
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="notificaciones",
    )
    titulo = models.CharField(max_length=150)
    mensaje = models.CharField(max_length=500)
    tipo = models.CharField(max_length=30)
    leida = models.BooleanField()
    fechacreacion = models.DateTimeField(db_column="fechaCreacion")
    referenciatipo = models.CharField(db_column="referenciaTipo", max_length=50, blank=True, null=True)
    referenciaid = models.IntegerField(db_column="referenciaId", blank=True, null=True)

    class Meta:
        managed = False
        db_table = "[usuarios].[Notificacion]"
        ordering = ["-fechacreacion"]


# A partir de aqui se agrupan las entidades del catalogo musical.
class Disquera(models.Model):
    disqueraid = models.AutoField(db_column="disqueraId", primary_key=True)
    nombre = models.CharField(max_length=100)
    pais = models.CharField(max_length=80, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "[catalogo].[Disquera]"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Artista(models.Model):
    artistaid = models.AutoField(db_column="artistaId", primary_key=True)
    nombre = models.CharField(max_length=100)
    pais = models.CharField(max_length=80, blank=True, null=True)
    disquera = models.ForeignKey(
        Disquera,
        db_column="disqueraId",
        on_delete=models.DO_NOTHING,
        blank=True,
        null=True,
        related_name="artistas",
    )
    estado = models.CharField(max_length=30)

    class Meta:
        managed = False
        db_table = "[catalogo].[Artista]"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Album(models.Model):
    albumid = models.AutoField(db_column="albumId", primary_key=True)
    nombre = models.CharField(max_length=150)
    fechalanzamiento = models.DateField(db_column="fechaLanzamiento", blank=True, null=True)
    artista = models.ForeignKey(
        Artista,
        db_column="artistaId",
        on_delete=models.DO_NOTHING,
        related_name="albumes",
    )
    estado = models.CharField(max_length=30)

    class Meta:
        managed = False
        db_table = "[catalogo].[Album]"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Cancion(models.Model):
    cancionid = models.AutoField(db_column="cancionId", primary_key=True)
    titulo = models.CharField(max_length=150)
    duracion = models.IntegerField()
    estado = models.CharField(max_length=30)
    album = models.ForeignKey(
        Album,
        db_column="albumId",
        on_delete=models.DO_NOTHING,
        related_name="canciones",
    )
    fechalanzamiento = models.DateField(db_column="fechaLanzamiento", blank=True, null=True)

    class Meta:
        managed = False
        db_table = "[catalogo].[Cancion]"
        ordering = ["titulo"]

    def __str__(self):
        return self.titulo


class Genero(models.Model):
    generoid = models.AutoField(db_column="generoId", primary_key=True)
    nombre = models.CharField(max_length=80)

    class Meta:
        managed = False
        db_table = "[catalogo].[Genero]"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class CancionGenero(models.Model):
    cancion = models.ForeignKey(
        Cancion,
        db_column="cancionId",
        on_delete=models.DO_NOTHING,
        related_name="generos_rel",
    )
    genero = models.ForeignKey(
        Genero,
        db_column="generoId",
        on_delete=models.DO_NOTHING,
        related_name="canciones_rel",
    )

    class Meta:
        managed = False
        db_table = "[catalogo].[Cancion_Genero]"
        unique_together = (("cancion", "genero"),)


class Pago(models.Model):
    pagoid = models.AutoField(db_column="pagoId", primary_key=True)
    suscripcion = models.ForeignKey(
        Suscripcion,
        db_column="suscripcionId",
        on_delete=models.DO_NOTHING,
        related_name="pagos",
    )
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    fechapago = models.DateTimeField(db_column="fechaPago")
    metodopago = models.CharField(db_column="metodoPago", max_length=50)
    estadopago = models.CharField(db_column="estadoPago", max_length=30)

    class Meta:
        managed = False
        db_table = "[transacciones].[Pago]"
        ordering = ["-fechapago"]


class Reproduccion(models.Model):
    reproduccionid = models.AutoField(db_column="reproduccionId", primary_key=True)
    usuario = models.ForeignKey(
        Usuario,
        db_column="usuarioId",
        on_delete=models.DO_NOTHING,
        related_name="reproducciones",
    )
    cancion = models.ForeignKey(
        Cancion,
        db_column="cancionId",
        on_delete=models.DO_NOTHING,
        related_name="reproducciones",
    )
    fechahora = models.DateTimeField(db_column="fechaHora")
    duracionescuchada = models.IntegerField(db_column="duracionEscuchada")
    paisreproduccion = models.CharField(db_column="paisReproduccion", max_length=80, blank=True, null=True)
    dispositivo = models.CharField(max_length=30, blank=True, null=True)

    class Meta:
        managed = False
        db_table = "[transacciones].[Reproduccion]"
        ordering = ["-fechahora"]


class Regalia(models.Model):
    regaliaid = models.AutoField(db_column="regaliaId", primary_key=True)
    artista = models.ForeignKey(
        Artista,
        db_column="artistaId",
        on_delete=models.DO_NOTHING,
        related_name="regalias",
    )
    cancion = models.ForeignKey(
        Cancion,
        db_column="cancionId",
        on_delete=models.DO_NOTHING,
        related_name="regalias",
    )
    periodoinicio = models.DateField(db_column="periodoInicio")
    periodofin = models.DateField(db_column="periodoFin")
    totalreproducciones = models.IntegerField(db_column="totalReproducciones")
    montoporreproduccion = models.DecimalField(db_column="montoPorReproduccion", max_digits=10, decimal_places=4)
    montototal = models.DecimalField(db_column="montoTotal", max_digits=10, decimal_places=2)
    estadopago = models.CharField(db_column="estadoPago", max_length=30)

    class Meta:
        managed = False
        db_table = "[transacciones].[Regalia]"
        ordering = ["-periodofin"]

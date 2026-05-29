from datetime import date

from django.contrib import messages
from django.db import IntegrityError, connection
from django.db.utils import DatabaseError, OperationalError, ProgrammingError
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .decorators import role_required, session_login_required
from .forms import (
    AdminUserForm,
    AlbumForm,
    CalculoRegaliasForm,
    CambiarCancionPlaylistForm,
    ArtistaForm,
    CancionForm,
    LoginForm,
    PagoSimuladoForm,
    PlaylistForm,
    ReportePeriodoForm,
    RegistroForm,
    SuscripcionForm,
)
from .models import (
    Album,
    Artista,
    Cancion,
    LikeCancion,
    Notificacion,
    Pago,
    Playlist,
    Recomendacion,
    Regalia,
    Reproduccion,
    Suscripcion,
    Usuario,
)
from .utils import (
    calculate_end_date,
    create_notification,
    db_object_exists,
    execute_procedure,
    get_active_subscription,
    get_latest_subscription,
    has_active_subscription,
    list_notifications,
    mark_notifications_as_read,
    plan_price,
    query_rows,
    query_value,
    table_exists,
)


# Recupera el usuario actual a partir del id guardado en sesion.
def current_user(request):
    user_id = request.session.get("usuarioId")
    if not user_id:
        return None
    try:
        return Usuario.objects.get(usuarioid=user_id)
    except Usuario.DoesNotExist:
        return None


# Centraliza la creacion de notificaciones persistentes y mensajes flash.
def notify_user(request, usuario_id, titulo, mensaje, tipo="info", referencia_tipo=None, referencia_id=None):
    try:
        created = create_notification(usuario_id, titulo, mensaje, tipo, referencia_tipo, referencia_id)
        if request and request.session.get("usuarioId") == usuario_id:
            notifier = {
                "success": messages.success,
                "warning": messages.warning,
                "error": messages.error,
            }.get(tipo, messages.info)
            notifier(request, mensaje)
        return created
    except DatabaseError:
        if request and request.session.get("usuarioId") == usuario_id:
            messages.info(request, mensaje)
        return False


# Ajusta el estado de la suscripcion si ya vencio al momento de consultar la web.
def sync_subscription_status(request, user):
    if not user:
        return None
    subscription = Suscripcion.objects.filter(usuario_id=user.usuarioid).order_by("-fechacreacion").first()
    if not subscription:
        return None

    today = date.today()
    if subscription.estado == "Activa" and subscription.fechafin and subscription.fechafin < today:
        subscription.estado = "Vencida"
        subscription.save()
        notify_user(
            request,
            user.usuarioid,
            "Suscripción vencida",
            "Tu suscripción pasó a estado vencida.",
            "warning",
            "suscripcion",
            subscription.suscripcionid,
        )
    return subscription


# La autenticacion se hace contra la tabla real de usuarios en SQL Server.
def authenticate_streamflow(email, password):
    try:
        user = Usuario.objects.get(email=email.strip().lower(), estado="Activo")
    except Usuario.DoesNotExist:
        return None

    stored_password = user.contrasena or ""
    if stored_password == password:
        return user

    try:
        from django.contrib.auth.hashers import check_password

        if check_password(password, stored_password):
            return user
    except Exception:
        return None

    return None


# Guarda en sesion solo los datos minimos que la aplicacion necesita reutilizar.
def store_user_session(request, user):
    request.session["usuarioId"] = user.usuarioid
    request.session["nombre"] = user.nombre
    request.session["email"] = user.email
    request.session["tipoUsuario"] = user.tipousuario


# Devuelve el dashboard destino segun el rol almacenado en sesion.
def dashboard_name_for_role(role):
    if role == "Administrador":
        return "dashboard_admin"
    if role == "Creador":
        return "dashboard_creador"
    return "dashboard_usuario"


# Solo se muestran canciones activas cuyo album y artista tambien esten activos.
def visible_song_queryset():
    return Cancion.objects.select_related("album__artista").filter(
        estado="Activa",
        album__estado="Activo",
        album__artista__estado="Activo",
    ).order_by("-cancionid")


# Resume playlists del usuario para el dashboard y la pantalla de playlists.
def playlist_summary_rows(usuario_id):
    try:
        if db_object_exists("reportes.sp_PlaylistsPorUsuario", ["P"]):
            return execute_procedure("reportes.sp_PlaylistsPorUsuario", [usuario_id], fetch=True)
        return query_rows(
            """
            SELECT
                p.playlistId,
                p.nombre AS playlist,
                p.privacidad,
                COUNT(pc.cancionId) AS totalCanciones
            FROM usuarios.Playlist p
            LEFT JOIN usuarios.Playlist_Cancion pc ON p.playlistId = pc.playlistId
            WHERE p.usuarioId = %s AND p.estado = 'Activa'
            GROUP BY p.playlistId, p.nombre, p.privacidad
            ORDER BY p.playlistId DESC
            """,
            [usuario_id],
        )
    except DatabaseError:
        return []


def safe_count(queryset):
    try:
        return queryset.count()
    except Exception:
        return 0


# Inicio y autenticacion.
def home(request):
    if request.session.get("usuarioId"):
        return redirect("dashboard_router")
    return redirect("login")


def login_view(request):
    if request.session.get("usuarioId"):
        return redirect("dashboard_router")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate_streamflow(
            form.cleaned_data["email"],
            form.cleaned_data["password"],
        )
        if user:
            store_user_session(request, user)
            messages.success(request, f"Bienvenido, {user.nombre}.")
            return redirect(dashboard_name_for_role(user.tipousuario))
        messages.error(request, "Credenciales inválidas o usuario inactivo.")

    return render(request, "core/login.html", {"form": form})


def registro_view(request):
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            usuario = Usuario.objects.create(
                nombre=form.cleaned_data["nombre"],
                email=form.cleaned_data["email"],
                contrasena=form.cleaned_data["contrasena"],
                tipousuario=form.cleaned_data["tipousuario"],
                pais=form.cleaned_data["pais"],
                fecharegistro=timezone.now(),
                estado="Activo",
            )
            create_notification(
                usuario.usuarioid,
                "Registro exitoso",
                "Tu cuenta en StreamFlow fue creada correctamente.",
                "success",
                "usuario",
                usuario.usuarioid,
            )
            messages.success(request, "Registro exitoso. Ya puedes iniciar sesión.")
            return redirect("login")
        except IntegrityError:
            form.add_error("email", "Ya existe un usuario con ese correo.")
        except DatabaseError as exc:
            form.add_error(None, f"No fue posible registrar el usuario: {exc}")

    return render(request, "core/registro.html", {"form": form})


@session_login_required
def logout_view(request):
    request.session.flush()
    messages.info(request, "Tu sesión se cerró correctamente.")
    return redirect("login")


@session_login_required
def dashboard_router(request):
    return redirect(dashboard_name_for_role(request.session.get("tipoUsuario")))


# Si no existe una relacion explicita usuario-creador -> artista,
# el sistema intenta resolverla por nombre para el MVP.
def get_creator_artist(user):
    artist = Artista.objects.filter(nombre=user.nombre).first()
    if artist:
        return artist

    if user.tipousuario != "Creador":
        return None

    try:
        return Artista.objects.create(
            nombre=user.nombre,
            pais=user.pais,
            estado="Activo",
            disquera=None,
        )
    except DatabaseError:
        return Artista.objects.filter(nombre=user.nombre).first()


# Fallback usado cuando no existe o falla un procedure de pagos.
def create_direct_payment(subscription_id, amount, method, status):
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO transacciones.Pago
                (suscripcionId, monto, fechaPago, metodoPago, estadoPago)
            VALUES
                (%s, %s, GETDATE(), %s, %s)
            """,
            [subscription_id, amount, method, status],
        )


# Notifica a los seguidores cuando un creador publica un album o una cancion.
def notify_followers_new_release(artista_id, titulo_lanzamiento, referencia_tipo):
    followers = query_rows(
        """
        SELECT usuarioId
        FROM usuarios.Usuario_Artista
        WHERE artistaId = %s
        """,
        [artista_id],
    )
    for follower in followers:
        create_notification(
            follower["usuarioId"],
            "Nuevo lanzamiento",
            f"Hay un nuevo lanzamiento de un artista que sigues: {titulo_lanzamiento}.",
            "info",
            referencia_tipo,
            artista_id,
        )


@session_login_required
@role_required("Usuario")
def dashboard_usuario(request):
    user = current_user(request)
    sync_subscription_status(request, user)
    canciones = visible_song_queryset()[:8]
    playlists = Playlist.objects.filter(usuario_id=user.usuarioid, estado="Activa")[:5]
    historial = Reproduccion.objects.select_related("cancion").filter(usuario_id=user.usuarioid)[:5]
    recomendaciones = Recomendacion.objects.select_related("cancion__album__artista").filter(usuario_id=user.usuarioid)[:5]

    context = {
        "user_obj": user,
        "canciones": canciones,
        "playlists": playlists,
        "historial": historial,
        "recomendaciones": recomendaciones,
        "subscription_active": has_active_subscription(user.usuarioid),
        "latest_subscription": get_latest_subscription(user.usuarioid),
        "stats": {
            "catalogo": safe_count(visible_song_queryset()),
            "playlists": safe_count(Playlist.objects.filter(usuario_id=user.usuarioid, estado="Activa")),
            "reproducciones": safe_count(Reproduccion.objects.filter(usuario_id=user.usuarioid)),
            "likes": query_value(
                "SELECT COUNT(*) FROM usuarios.Like_Cancion WHERE usuarioId = %s",
                [user.usuarioid],
                default=0,
            ),
        },
    }
    return render(request, "core/dashboard_usuario.html", context)


@session_login_required
@role_required("Usuario")
def catalogo_canciones(request):
    user = current_user(request)
    sync_subscription_status(request, user)
    canciones = visible_song_queryset()
    playlists = Playlist.objects.filter(usuario_id=user.usuarioid, estado="Activa")
    context = {
        "canciones": canciones,
        "playlists": playlists,
        "subscription_active": has_active_subscription(user.usuarioid),
    }
    return render(request, "core/catalogo_canciones.html", context)


@session_login_required
@role_required("Usuario")
def descargar_cancion(request, cancion_id):
    user = current_user(request)
    sync_subscription_status(request, user)
    cancion = get_object_or_404(Cancion.objects.select_related("album__artista"), pk=cancion_id)
    if not has_active_subscription(user.usuarioid):
        messages.error(request, "Los usuarios Free no pueden descargar canciones.")
        return redirect("catalogo_canciones")

    contenido = (
        f"StreamFlow Premium Download\n"
        f"Cancion: {cancion.titulo}\n"
        f"Artista: {cancion.album.artista.nombre}\n"
        f"Album: {cancion.album.nombre}\n"
    )
    response = HttpResponse(contenido, content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{cancion.titulo}.txt"'
    notify_user(
        request,
        user.usuarioid,
        "Descarga iniciada",
        f"Se preparó la descarga simulada de {cancion.titulo}.",
        "success",
        "cancion",
        cancion.cancionid,
    )
    return response


@session_login_required
@role_required("Usuario")
def reproducir_cancion(request, cancion_id):
    if request.method != "POST":
        return HttpResponseForbidden("Método no permitido.")

    user = current_user(request)
    cancion = get_object_or_404(Cancion.objects.select_related("album__artista"), pk=cancion_id)
    if cancion.estado != "Activa":
        messages.error(request, "La canción está inactiva y no puede reproducirse.")
        return redirect("catalogo_canciones")

    duracion_escuchada = min(cancion.duracion, 30)
    params = [user.usuarioid, cancion.cancionid, duracion_escuchada, user.pais or "Desconocido", "Web"]

    try:
        if db_object_exists("transacciones.sp_RegistrarReproduccion", ["P"]):
            # Se prioriza el procedimiento almacenado real definido en SQL Server.
            execute_procedure("transacciones.sp_RegistrarReproduccion", params)
        else:
            Reproduccion.objects.create(
                usuario=user,
                cancion=cancion,
                fechahora=timezone.now(),
                duracionescuchada=duracion_escuchada,
                paisreproduccion=user.pais or "Desconocido",
                dispositivo="Web",
            )
        messages.success(request, f"Canción reproducida: {cancion.titulo}.")
    except DatabaseError as exc:
        try:
            Reproduccion.objects.create(
                usuario=user,
                cancion=cancion,
                fechahora=timezone.now(),
                duracionescuchada=duracion_escuchada,
                paisreproduccion=user.pais or "Desconocido",
                dispositivo="Web",
            )
            messages.success(request, f"Reproducción registrada con fallback directo. {cancion.titulo}")
        except DatabaseError:
            messages.error(request, f"No fue posible registrar la reproducción: {exc}")

    return redirect(request.POST.get("next") or "catalogo_canciones")


@session_login_required
@role_required("Usuario")
def dar_like_cancion(request, cancion_id):
    if request.method != "POST":
        return HttpResponseForbidden("Método no permitido.")

    user = current_user(request)
    cancion = get_object_or_404(Cancion, pk=cancion_id)

    try:
        if db_object_exists("usuarios.sp_DarLikeCancion", ["P"]):
            # Se prioriza el procedimiento almacenado real para evitar duplicados.
            execute_procedure("usuarios.sp_DarLikeCancion", [user.usuarioid, cancion.cancionid])
        else:
            LikeCancion.objects.get_or_create(usuario=user, cancion=cancion, defaults={"fechalike": timezone.now()})
        messages.success(request, "Like registrado correctamente.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo registrar el like: {exc}")

    return redirect(request.POST.get("next") or "catalogo_canciones")


@session_login_required
@role_required("Usuario")
def seguir_artista(request, artista_id):
    if request.method != "POST":
        return HttpResponseForbidden("Método no permitido.")

    user = current_user(request)
    artista = get_object_or_404(Artista, pk=artista_id)

    try:
        if db_object_exists("usuarios.sp_SeguirArtista", ["P"]):
            # Se usa el procedimiento real si existe para respetar reglas del servidor.
            execute_procedure("usuarios.sp_SeguirArtista", [user.usuarioid, artista.artistaid])
        else:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    IF NOT EXISTS (
                        SELECT 1 FROM usuarios.Usuario_Artista
                        WHERE usuarioId = %s AND artistaId = %s
                    )
                    INSERT INTO usuarios.Usuario_Artista (usuarioId, artistaId, fechaSeguimiento)
                    VALUES (%s, %s, GETDATE())
                    """,
                    [user.usuarioid, artista.artistaid, user.usuarioid, artista.artistaid],
                )
        messages.success(request, f"Ahora sigues a {artista.nombre}.")
    except DatabaseError as exc:
        messages.error(request, f"No fue posible seguir al artista: {exc}")

    return redirect(request.POST.get("next") or "catalogo_canciones")


@session_login_required
@role_required("Usuario")
def playlists_view(request):
    user = current_user(request)
    form = PlaylistForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            Playlist.objects.create(
                nombre=form.cleaned_data["nombre"],
                usuario=user,
                fechacreacion=timezone.now(),
                privacidad=form.cleaned_data["privacidad"],
                estado="Activa",
            )
            messages.success(request, "Playlist creada correctamente.")
            return redirect("playlists")
        except DatabaseError as exc:
            messages.error(request, f"No fue posible crear la playlist: {exc}")

    playlists = Playlist.objects.filter(usuario_id=user.usuarioid, estado="Activa")
    playlist_summary = playlist_summary_rows(user.usuarioid)
    return render(
        request,
        "core/playlists.html",
        {"form": form, "playlists": playlists, "playlist_summary": playlist_summary},
    )


@session_login_required
@role_required("Usuario")
def playlist_detalle(request, playlist_id):
    user = current_user(request)
    playlist = get_object_or_404(Playlist, pk=playlist_id, usuario_id=user.usuarioid)
    if db_object_exists("usuarios.vw_CancionesPorPlaylist", ["V"]):
        canciones = query_rows(
            """
            SELECT [Playlist id] AS playlistId, [Cancion Id] AS cancionId,
                   [Nombre Cancion] AS titulo, [Nombre Playlist] AS playlist, orden
            FROM usuarios.vw_CancionesPorPlaylist
            WHERE [Playlist id] = %s
            ORDER BY COALESCE(orden, 9999), [Nombre Cancion]
            """,
            [playlist.playlistid],
        )
        cancion_ids = [row["cancionId"] for row in canciones]
        detalle_map = {}
        if cancion_ids:
            placeholders = ", ".join(["%s"] * len(cancion_ids))
            detail_rows = query_rows(
                f"""
                SELECT c.cancionId, al.nombre AS album, ar.nombre AS artista, c.estado
                FROM catalogo.Cancion c
                INNER JOIN catalogo.Album al ON al.albumId = c.albumId
                INNER JOIN catalogo.Artista ar ON ar.artistaId = al.artistaId
                WHERE c.cancionId IN ({placeholders})
                """,
                cancion_ids,
            )
            detalle_map = {row["cancionId"]: row for row in detail_rows}
        for cancion in canciones:
            detalle = detalle_map.get(cancion["cancionId"], {})
            cancion["album"] = detalle.get("album", "Sin álbum")
            cancion["artista"] = detalle.get("artista", "Sin artista")
            cancion["estado"] = detalle.get("estado", "")
    else:
        canciones = query_rows(
            """
            SELECT
                pc.playlistId,
                pc.cancionId,
                pc.orden,
                c.titulo,
                c.estado,
                al.nombre AS album,
                ar.nombre AS artista
            FROM usuarios.Playlist_Cancion pc
            INNER JOIN catalogo.Cancion c ON c.cancionId = pc.cancionId
            INNER JOIN catalogo.Album al ON al.albumId = c.albumId
            INNER JOIN catalogo.Artista ar ON ar.artistaId = al.artistaId
            WHERE pc.playlistId = %s
            ORDER BY COALESCE(pc.orden, 9999), c.titulo
            """,
            [playlist.playlistid],
        )
    catalogo = visible_song_queryset()
    move_targets = Playlist.objects.filter(usuario_id=user.usuarioid, estado="Activa").exclude(pk=playlist.playlistid)
    return render(
        request,
        "core/playlist_detalle.html",
        {"playlist": playlist, "canciones": canciones, "catalogo": catalogo, "move_targets": move_targets},
    )


@session_login_required
@role_required("Usuario")
def agregar_cancion_playlist(request, playlist_id, cancion_id):
    if request.method != "POST":
        return HttpResponseForbidden("Método no permitido.")

    user = current_user(request)
    playlist = get_object_or_404(Playlist, pk=playlist_id, usuario_id=user.usuarioid)
    cancion = get_object_or_404(Cancion, pk=cancion_id)
    orden = query_value(
        "SELECT COALESCE(MAX(orden), 0) + 1 FROM usuarios.Playlist_Cancion WHERE playlistId = %s",
        [playlist.playlistid],
        default=1,
    )

    try:
        if db_object_exists("usuarios.sp_AgregarCancionPlaylist", ["P"]):
            # El procedimiento almacenado evita duplicados y conserva el comportamiento del servidor.
            execute_procedure(
                "usuarios.sp_AgregarCancionPlaylist",
                [playlist.playlistid, cancion.cancionid, orden],
            )
        else:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    IF NOT EXISTS (
                        SELECT 1 FROM usuarios.Playlist_Cancion
                        WHERE playlistId = %s AND cancionId = %s
                    )
                    INSERT INTO usuarios.Playlist_Cancion (playlistId, cancionId, fechaAgregada, orden)
                    VALUES (%s, %s, GETDATE(), %s)
                    """,
                    [playlist.playlistid, cancion.cancionid, playlist.playlistid, cancion.cancionid, orden],
                )
        messages.success(request, "Canción agregada a la playlist.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo agregar la canción: {exc}")

    return redirect("playlist_detalle", playlist_id=playlist.playlistid)


@session_login_required
@role_required("Usuario")
def eliminar_cancion_playlist(request, playlist_id, cancion_id):
    if request.method != "POST":
        return redirect("playlist_detalle", playlist_id=playlist_id)

    user = current_user(request)
    playlist = get_object_or_404(Playlist, pk=playlist_id, usuario_id=user.usuarioid)

    try:
        if db_object_exists("usuarios.sp_EliminarCancionPlaylist", ["P"]):
            # Se usa el procedimiento real para mantener la lógica definida en SQL Server.
            execute_procedure("usuarios.sp_EliminarCancionPlaylist", [playlist.playlistid, cancion_id])
        else:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM usuarios.Playlist_Cancion
                    WHERE playlistId = %s AND cancionId = %s
                    """,
                    [playlist.playlistid, cancion_id],
                )
        messages.success(request, "Canción eliminada de la playlist.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo eliminar la canción de la playlist: {exc}")

    return redirect("playlist_detalle", playlist_id=playlist.playlistid)


@session_login_required
@role_required("Usuario")
def mover_cancion_playlist(request, playlist_id, cancion_id):
    if request.method != "POST":
        return redirect("playlist_detalle", playlist_id=playlist_id)

    user = current_user(request)
    playlist = get_object_or_404(Playlist, pk=playlist_id, usuario_id=user.usuarioid)
    target_queryset = Playlist.objects.filter(usuario_id=user.usuarioid, estado="Activa").exclude(pk=playlist.playlistid)
    form = CambiarCancionPlaylistForm(request.POST, playlist_queryset=target_queryset)
    if not form.is_valid():
        messages.error(request, "Selecciona una playlist destino y un orden válido.")
        return redirect("playlist_detalle", playlist_id=playlist.playlistid)

    playlist_nueva = form.cleaned_data["playlistnueva"]
    orden = form.cleaned_data["orden"]
    try:
        if db_object_exists("usuarios.sp_CambiarCancionPlaylist", ["P"]):
            execute_procedure(
                "usuarios.sp_CambiarCancionPlaylist",
                [playlist.playlistid, cancion_id, playlist_nueva.playlistid, orden],
            )
        else:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE usuarios.Playlist_Cancion
                    SET playlistId = %s, orden = %s
                    WHERE playlistId = %s AND cancionId = %s
                    """,
                    [playlist_nueva.playlistid, orden, playlist.playlistid, cancion_id],
                )
        messages.success(request, f"Canción movida a {playlist_nueva.nombre}.")
        return redirect("playlist_detalle", playlist_id=playlist_nueva.playlistid)
    except DatabaseError as exc:
        messages.error(request, f"No se pudo mover la canción: {exc}")
        return redirect("playlist_detalle", playlist_id=playlist.playlistid)


@session_login_required
@role_required("Usuario")
def mi_suscripcion(request):
    user = current_user(request)
    suscripcion = sync_subscription_status(request, user)
    pagos = Pago.objects.filter(suscripcion__usuario_id=user.usuarioid)[:10]
    suscripcion_form = SuscripcionForm()
    pago_form = PagoSimuladoForm()
    return render(
        request,
        "core/mi_suscripcion.html",
        {
            "suscripcion": suscripcion,
            "pagos": pagos,
            "suscripcion_form": suscripcion_form,
            "pago_form": pago_form,
            "subscription_active": has_active_subscription(user.usuarioid),
            "plan_prices": {
                "Mensual": plan_price("Mensual"),
                "Trimestral": plan_price("Trimestral"),
                "Anual": plan_price("Anual"),
            },
        },
    )


@session_login_required
@role_required("Usuario")
def simular_pago(request):
    if request.method != "POST":
        return redirect("mi_suscripcion")

    user = current_user(request)
    suscripcion_form = SuscripcionForm(request.POST)
    pago_form = PagoSimuladoForm(request.POST)

    if not (suscripcion_form.is_valid() and pago_form.is_valid()):
        messages.error(request, "Revisa los datos del plan y del pago.")
        return redirect("mi_suscripcion")

    tipo_plan = suscripcion_form.cleaned_data["tipoplan"]
    hoy = date.today()
    monto = plan_price(tipo_plan)
    metodo_pago = pago_form.cleaned_data["metodopago"]
    estado_pago = pago_form.cleaned_data["estadopago"]
    active_subscription = sync_subscription_status(request, user)

    if active_subscription and active_subscription.estado == "Activa":
        try:
            create_direct_payment(active_subscription.suscripcionid, monto, metodo_pago, "Fallido")
            notify_user(
                request,
                user.usuarioid,
                "Pago rechazado",
                "Ya tienes una suscripción activa; el nuevo intento de pago se registró como fallido.",
                "error",
                "suscripcion",
                active_subscription.suscripcionid,
            )
        except DatabaseError as exc:
            messages.error(request, f"No fue posible registrar el pago fallido: {exc}")
        return redirect("mi_suscripcion")

    suscripcion = Suscripcion.objects.filter(usuario_id=user.usuarioid, estado__in=["Pendiente", "Cancelada", "Vencida"]).first()

    try:
        if suscripcion:
            suscripcion.tipoplan = tipo_plan
            suscripcion.estado = "Pendiente"
            suscripcion.fechainicio = hoy
            suscripcion.fechafin = calculate_end_date(tipo_plan, hoy)
            suscripcion.save()
        else:
            suscripcion = Suscripcion.objects.create(
                usuario=user,
                tipoplan=tipo_plan,
                estado="Pendiente",
                fechainicio=hoy,
                fechafin=calculate_end_date(tipo_plan, hoy),
                fechacreacion=timezone.now(),
            )

        if db_object_exists("transacciones.sp_RegistrarPago", ["P"]):
            # Se usa el procedimiento del servidor para mantener la activación según estado del pago.
            execute_procedure(
                "transacciones.sp_RegistrarPago",
                [suscripcion.suscripcionid, monto, metodo_pago, estado_pago],
            )
        else:
            Pago.objects.create(
                suscripcion=suscripcion,
                monto=monto,
                fechapago=timezone.now(),
                metodopago=metodo_pago,
                estadopago=estado_pago,
            )
            suscripcion.estado = "Activa" if estado_pago == "Aprobado" else "Pendiente"
            suscripcion.save()

        if estado_pago == "Aprobado":
            notify_user(
                request,
                user.usuarioid,
                "Suscripción Premium activa",
                f"Tu plan {tipo_plan} se activó correctamente. Ahora eres usuario Premium.",
                "success",
                "suscripcion",
                suscripcion.suscripcionid,
            )
        elif estado_pago == "Fallido":
            notify_user(
                request,
                user.usuarioid,
                "Pago fallido",
                "El pago falló y la suscripción quedó pendiente.",
                "error",
                "suscripcion",
                suscripcion.suscripcionid,
            )
        else:
            notify_user(
                request,
                user.usuarioid,
                "Pago pendiente",
                "El pago quedó registrado en estado pendiente.",
                "info",
                "suscripcion",
                suscripcion.suscripcionid,
            )
    except DatabaseError as exc:
        messages.error(request, f"No fue posible procesar el pago: {exc}")

    return redirect("mi_suscripcion")


@session_login_required
@role_required("Usuario")
def cancelar_suscripcion(request):
    if request.method != "POST":
        return redirect("mi_suscripcion")

    user = current_user(request)
    suscripcion = Suscripcion.objects.filter(usuario_id=user.usuarioid, estado="Activa").order_by("-fechacreacion").first()
    if not suscripcion:
        messages.warning(request, "No tienes una suscripción activa para cancelar.")
        return redirect("mi_suscripcion")

    try:
        suscripcion.estado = "Cancelada"
        suscripcion.save()
        notify_user(
            request,
            user.usuarioid,
            "Suscripción cancelada",
            "Tu suscripción fue cancelada correctamente.",
            "warning",
            "suscripcion",
            suscripcion.suscripcionid,
        )
    except DatabaseError as exc:
        messages.error(request, f"No se pudo cancelar la suscripción: {exc}")

    return redirect("mi_suscripcion")


def user_report_context(usuario_id, fecha_inicio=None, fecha_fin=None):
    # Reune los bloques del dashboard/reportes de usuario en un solo punto
    # para evitar repetir consultas en varias vistas.
    historial = []
    historial_filtrado = []
    top_canciones = []
    top_artistas = []
    top_generos = []
    liked_songs = []
    total_tiempo = 0
    recomendaciones = []

    params = [usuario_id]
    date_clause = ""
    if fecha_inicio and fecha_fin:
        date_clause = " AND CAST(r.fechaHora AS DATE) BETWEEN %s AND %s"
        params.extend([fecha_inicio, fecha_fin])

    try:
        if db_object_exists("reportes.sp_ReporteUsuario", ["P"]):
            historial = execute_procedure("reportes.sp_ReporteUsuario", [usuario_id], fetch=True)
        else:
            historial = query_rows(
                """
                SELECT c.titulo AS cancion, r.fechaHora, r.duracionEscuchada, r.dispositivo
                FROM transacciones.Reproduccion r
                INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
                WHERE r.usuarioId = %s
                ORDER BY r.fechaHora DESC
                """,
                [usuario_id],
            )
    except DatabaseError:
        historial = []

    historial_vista = []
    try:
        if db_object_exists("reportes.vw_HistorialReproducciones", ["V"]):
            historial_vista = query_rows(
                """
                SELECT TOP 10 *
                FROM reportes.vw_HistorialReproducciones
                WHERE usuarioId = %s
                ORDER BY fechaHora DESC
                """,
                [usuario_id],
            )
            if fecha_inicio and fecha_fin:
                historial_filtrado = query_rows(
                    """
                    SELECT *
                    FROM reportes.vw_HistorialReproducciones
                    WHERE usuarioId = %s
                      AND CAST(fechaHora AS DATE) BETWEEN %s AND %s
                    ORDER BY fechaHora DESC
                    """,
                    [usuario_id, fecha_inicio, fecha_fin],
                )
    except DatabaseError:
        historial_vista = []
        historial_filtrado = []

    try:
        top_canciones = query_rows(
            """
            SELECT TOP 5 c.titulo, COUNT(*) AS total
            FROM transacciones.Reproduccion r
            INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
            WHERE r.usuarioId = %s
            """ + date_clause + """
            GROUP BY c.titulo
            ORDER BY total DESC
            """,
            params,
        )
        top_artistas = query_rows(
            """
            SELECT TOP 5 ar.nombre AS artista, COUNT(*) AS total
            FROM transacciones.Reproduccion r
            INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
            INNER JOIN catalogo.Album al ON al.albumId = c.albumId
            INNER JOIN catalogo.Artista ar ON ar.artistaId = al.artistaId
            WHERE r.usuarioId = %s
            """ + date_clause + """
            GROUP BY ar.nombre
            ORDER BY total DESC
            """,
            params,
        )

        if db_object_exists("reportes.sp_GenerosMasEscuchados", ["P"]):
            rows = execute_procedure("reportes.sp_GenerosMasEscuchados", fetch=True)
            user_song_ids = [row["cancionId"] for row in query_rows("SELECT cancionId FROM transacciones.Reproduccion WHERE usuarioId = %s", [usuario_id])]
            top_generos = rows if not user_song_ids else query_rows(
                """
                SELECT TOP 5 g.nombre AS genero, COUNT(*) AS totalReproducciones
                FROM transacciones.Reproduccion r
                INNER JOIN catalogo.Cancion_Genero cg ON cg.cancionId = r.cancionId
                INNER JOIN catalogo.Genero g ON g.generoId = cg.generoId
                WHERE r.usuarioId = %s
                """ + date_clause + """
                GROUP BY g.nombre
                ORDER BY totalReproducciones DESC
                """,
                params,
            )
        else:
            top_generos = query_rows(
                """
                SELECT TOP 5 g.nombre AS genero, COUNT(*) AS total
                FROM transacciones.Reproduccion r
                INNER JOIN catalogo.Cancion_Genero cg ON cg.cancionId = r.cancionId
                INNER JOIN catalogo.Genero g ON g.generoId = cg.generoId
                WHERE r.usuarioId = %s
                """ + date_clause + """
                GROUP BY g.nombre
                ORDER BY total DESC
                """,
                params,
            )

        total_tiempo = query_value(
            "SELECT COALESCE(SUM(duracionEscuchada), 0) FROM transacciones.Reproduccion r WHERE r.usuarioId = %s" + date_clause,
            params,
            default=0,
        )
        liked_songs = query_rows(
            """
            SELECT c.titulo, ar.nombre AS artista, lc.fechaLike
            FROM usuarios.Like_Cancion lc
            INNER JOIN catalogo.Cancion c ON c.cancionId = lc.cancionId
            INNER JOIN catalogo.Album al ON al.albumId = c.albumId
            INNER JOIN catalogo.Artista ar ON ar.artistaId = al.artistaId
            WHERE lc.usuarioId = %s
            ORDER BY lc.fechaLike DESC
            """,
            [usuario_id],
        )
        recomendaciones = query_rows(
            """
            SELECT TOP 10 c.titulo, ar.nombre AS artista, r.motivo, r.fechaGeneracion
            FROM usuarios.Recomendacion r
            INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
            INNER JOIN catalogo.Album al ON al.albumId = c.albumId
            INNER JOIN catalogo.Artista ar ON ar.artistaId = al.artistaId
            WHERE r.usuarioId = %s
            ORDER BY r.fechaGeneracion DESC
            """,
            [usuario_id],
        )
    except DatabaseError:
        pass

    for genero in top_generos:
        if "total" not in genero and "totalReproducciones" in genero:
            genero["total"] = genero["totalReproducciones"]
        elif "totalReproducciones" not in genero and "total" in genero:
            genero["totalReproducciones"] = genero["total"]

    return {
        "historial_usuario": historial,
        "historial_vista_usuario": historial_vista,
        "historial_filtrado_usuario": historial_filtrado,
        "top_canciones_usuario": top_canciones,
        "top_artistas_usuario": top_artistas,
        "top_generos_usuario": top_generos,
        "tiempo_total_usuario": total_tiempo or 0,
        "likes_usuario": liked_songs,
        "recomendaciones_usuario": recomendaciones,
    }


@session_login_required
@role_required("Creador")
def dashboard_creador(request):
    user = current_user(request)
    artista = get_creator_artist(user)
    albumes = Album.objects.filter(artista=artista) if artista else Album.objects.none()
    canciones = Cancion.objects.select_related("album").filter(album__artista=artista) if artista else Cancion.objects.none()
    metrics = creator_metrics(artista.artistaid if artista else None)
    return render(
        request,
        "core/dashboard_creador.html",
        {
            "artista": artista,
            "albumes": albumes[:5],
            "canciones": canciones[:5],
            "stats": {
                "albumes": safe_count(albumes),
                "canciones": safe_count(canciones),
                "reproducciones": metrics["reproducciones_totales"],
                "regalias": metrics["regalias_totales"],
            },
            "metrics": metrics,
        },
    )


def creator_metrics(artista_id):
    # Este bloque consolida metricas del creador a partir de vistas,
    # tablas transaccionales y agregaciones directas.
    if not artista_id:
        return {
            "reproducciones_totales": 0,
            "reproducciones_por_cancion": [],
            "top_canciones": [],
            "paises": [],
            "regalias": [],
            "regalias_totales": 0,
            "oyentes_mensuales": 0,
            "popularidad_evolucion": [],
            "regalias_por_cancion_periodo": [],
        }

    try:
        top_canciones = (
            execute_procedure("reportes.sp_TopCancionesPorArtista", [artista_id], fetch=True)
            if db_object_exists("reportes.sp_TopCancionesPorArtista", ["P"])
            else []
        )
    except DatabaseError:
        top_canciones = []

    reproducciones_por_cancion = query_rows(
        """
        SELECT c.titulo, COUNT(r.reproduccionId) AS total
        FROM catalogo.Cancion c
        INNER JOIN catalogo.Album al ON al.albumId = c.albumId
        LEFT JOIN transacciones.Reproduccion r ON r.cancionId = c.cancionId
        WHERE al.artistaId = %s
        GROUP BY c.titulo
        ORDER BY total DESC
        """,
        [artista_id],
    )
    paises = query_rows(
        """
        SELECT TOP 10 r.paisReproduccion, COUNT(*) AS total
        FROM transacciones.Reproduccion r
        INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
        INNER JOIN catalogo.Album al ON al.albumId = c.albumId
        WHERE al.artistaId = %s
        GROUP BY r.paisReproduccion
        ORDER BY total DESC
        """,
        [artista_id],
    )
    regalias = (
        query_rows("SELECT * FROM reportes.vw_RegaliasPorArtista WHERE artistaId = %s", [artista_id])
        if db_object_exists("reportes.vw_RegaliasPorArtista", ["V"])
        else query_rows(
            """
            SELECT rg.estadoPago, SUM(rg.montoTotal) AS totalRegalias, SUM(rg.totalReproducciones) AS totalReproducciones
            FROM transacciones.Regalia rg
            WHERE rg.artistaId = %s
            GROUP BY rg.estadoPago
            """,
            [artista_id],
        )
    )
    oyentes_mensuales = query_value(
        """
        SELECT COUNT(DISTINCT r.usuarioId)
        FROM transacciones.Reproduccion r
        INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
        INNER JOIN catalogo.Album al ON al.albumId = c.albumId
        WHERE al.artistaId = %s
          AND YEAR(r.fechaHora) = YEAR(GETDATE())
          AND MONTH(r.fechaHora) = MONTH(GETDATE())
        """,
        [artista_id],
        default=0,
    )
    popularidad_evolucion = query_rows(
        """
        SELECT TOP 6
            YEAR(r.fechaHora) AS anio,
            MONTH(r.fechaHora) AS mes,
            COUNT(r.reproduccionId) AS totalReproducciones
        FROM transacciones.Reproduccion r
        INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
        INNER JOIN catalogo.Album al ON al.albumId = c.albumId
        WHERE al.artistaId = %s
        GROUP BY YEAR(r.fechaHora), MONTH(r.fechaHora)
        ORDER BY anio DESC, mes DESC
        """,
        [artista_id],
    )
    regalias_por_cancion_periodo = query_rows(
        """
        SELECT
            c.titulo,
            rg.periodoInicio,
            rg.periodoFin,
            rg.totalReproducciones,
            rg.montoTotal
        FROM transacciones.Regalia rg
        INNER JOIN catalogo.Cancion c ON c.cancionId = rg.cancionId
        WHERE rg.artistaId = %s
        ORDER BY rg.periodoFin DESC, c.titulo
        """,
        [artista_id],
    )

    for regalia in regalias:
        if "totalRegalias" not in regalia and "montoTotal" in regalia:
            regalia["totalRegalias"] = regalia["montoTotal"]
        elif "montoTotal" not in regalia and "totalRegalias" in regalia:
            regalia["montoTotal"] = regalia["totalRegalias"]

    reproducciones_totales = sum((row.get("total") or row.get("totalReproducciones") or 0) for row in reproducciones_por_cancion)
    regalias_totales = sum((row.get("totalRegalias") or row.get("montoTotal") or 0) for row in regalias)
    return {
        "reproducciones_totales": reproducciones_totales,
        "reproducciones_por_cancion": reproducciones_por_cancion,
        "top_canciones": top_canciones or reproducciones_por_cancion[:5],
        "paises": paises,
        "regalias": regalias,
        "regalias_totales": regalias_totales,
        "oyentes_mensuales": oyentes_mensuales or 0,
        "popularidad_evolucion": popularidad_evolucion,
        "regalias_por_cancion_periodo": regalias_por_cancion_periodo,
    }


@session_login_required
@role_required("Creador", "Administrador")
def creador_albumes(request):
    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    artist_queryset = Artista.objects.all() if is_admin else None
    form = AlbumForm(request.POST or None, artist_queryset=artist_queryset)
    if request.method == "POST" and form.is_valid():
        try:
            album = form.save(commit=False)
            album.artista = form.cleaned_data["artista"] if is_admin else artista
            if not album.artista:
                messages.error(request, "Selecciona un artista válido para el álbum.")
                return redirect("creador_albumes")
            if not is_admin:
                # Los álbumes creados por el creador se publican activos por defecto.
                album.estado = "Activo"
            album.save()
            messages.success(request, "Álbum creado correctamente.")
            notify_followers_new_release(album.artista.artistaid, album.nombre, "album")
            notify_user(
                request,
                user.usuarioid,
                "Métricas actualizadas",
                f"Se actualizaron las métricas disponibles tras el lanzamiento del álbum {album.nombre}.",
                "info",
                "album",
                album.albumid,
            )
            return redirect("creador_albumes")
        except DatabaseError as exc:
            messages.error(request, f"No se pudo crear el álbum: {exc}")

    albumes = Album.objects.select_related("artista").all() if is_admin else Album.objects.filter(artista=artista)
    return render(
        request,
        "core/creador_albumes.html",
        {"form": form, "albumes": albumes, "artista": artista, "is_admin_catalog": is_admin},
    )


@session_login_required
@role_required("Creador", "Administrador")
def editar_album(request, album_id):
    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    artist_queryset = Artista.objects.all() if is_admin else None
    album = get_object_or_404(Album, pk=album_id) if is_admin else get_object_or_404(Album, pk=album_id, artista=artista)
    initial = {"artista": album.artista} if is_admin else None
    form = AlbumForm(request.POST or None, instance=album, artist_queryset=artist_queryset, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            album = form.save(commit=False)
            if is_admin and form.cleaned_data["artista"]:
                album.artista = form.cleaned_data["artista"]
            album.save()
            messages.success(request, "Álbum actualizado.")
            return redirect("creador_albumes")
        except DatabaseError as exc:
            messages.error(request, f"No se pudo actualizar el álbum: {exc}")

    return render(request, "core/form_page.html", {"form": form, "title": "Editar álbum", "back_url": "creador_albumes"})


@session_login_required
@role_required("Creador", "Administrador")
def creador_canciones(request):
    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    albumes = Album.objects.select_related("artista").all() if is_admin else Album.objects.filter(artista=artista)
    form = CancionForm(request.POST or None, album_queryset=albumes)

    if request.method == "POST" and form.is_valid():
        try:
            cancion = form.save(commit=False)
            if not is_admin:
                # Las canciones del creador quedan visibles para usuarios al crearse.
                cancion.estado = "Activa"
            cancion.save()
            messages.success(request, "Canción creada correctamente y publicada en el catálogo.")
            notify_followers_new_release(cancion.album.artista.artistaid, cancion.titulo, "cancion")
            notify_user(
                request,
                user.usuarioid,
                "Métricas actualizadas",
                f"Tu nueva canción {cancion.titulo} ya está disponible y las métricas se actualizarán en tus reportes.",
                "info",
                "cancion",
                cancion.cancionid,
            )
            return redirect("creador_canciones")
        except DatabaseError as exc:
            messages.error(request, f"No se pudo crear la canción: {exc}")

    canciones = Cancion.objects.select_related("album__artista").all() if is_admin else Cancion.objects.select_related("album").filter(album__artista=artista)
    return render(
        request,
        "core/creador_canciones.html",
        {"form": form, "canciones": canciones, "albumes": albumes, "artista": artista, "is_admin_catalog": is_admin},
    )


@session_login_required
@role_required("Creador", "Administrador")
def editar_cancion(request, cancion_id):
    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    albumes = Album.objects.all() if is_admin else Album.objects.filter(artista=artista)
    cancion = get_object_or_404(Cancion, pk=cancion_id) if is_admin else get_object_or_404(Cancion, pk=cancion_id, album__artista=artista)
    form = CancionForm(request.POST or None, instance=cancion, album_queryset=albumes)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
            messages.success(request, "Canción actualizada.")
            return redirect("creador_canciones")
        except DatabaseError as exc:
            messages.error(request, f"No se pudo actualizar la canción: {exc}")

    return render(request, "core/form_page.html", {"form": form, "title": "Editar canción", "back_url": "creador_canciones"})


@session_login_required
@role_required("Creador", "Administrador")
def cambiar_estado_cancion(request, cancion_id):
    if request.method != "POST":
        return redirect("creador_canciones")

    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    cancion = get_object_or_404(Cancion, pk=cancion_id) if is_admin else get_object_or_404(Cancion, pk=cancion_id, album__artista=artista)
    cancion.estado = "Inactiva" if cancion.estado == "Activa" else "Activa"
    try:
        cancion.save()
        messages.success(request, f"Estado actualizado a {cancion.estado}.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo cambiar el estado: {exc}")
    return redirect("creador_canciones")


@session_login_required
@role_required("Administrador")
def dashboard_admin(request):
    recent_users = Usuario.objects.all()[:5]
    recent_payments = Pago.objects.select_related("suscripcion__usuario")[:5]
    top_canciones = (
        query_rows("SELECT TOP 5 * FROM reportes.vw_TopCanciones ORDER BY totalReproducciones DESC")
        if db_object_exists("reportes.vw_TopCanciones", ["V"])
        else []
    )
    context = {
        "recent_users": recent_users,
        "recent_payments": recent_payments,
        "top_canciones": top_canciones,
        "stats": {
            "usuarios": safe_count(Usuario.objects.all()),
            "artistas": safe_count(Artista.objects.all()),
            "albumes": safe_count(Album.objects.all()),
            "canciones": safe_count(Cancion.objects.all()),
            "suscripciones": safe_count(Suscripcion.objects.all()),
            "pagos": safe_count(Pago.objects.all()),
            "regalias": safe_count(Regalia.objects.all()),
        },
    }
    return render(request, "core/dashboard_admin.html", context)


@session_login_required
@role_required("Administrador")
def admin_usuarios(request):
    form = AdminUserForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            Usuario.objects.create(
                nombre=form.cleaned_data["nombre"],
                email=form.cleaned_data["email"],
                contrasena=form.cleaned_data["contrasena"] or "temporal123",
                tipousuario=form.cleaned_data["tipousuario"],
                pais=form.cleaned_data["pais"],
                estado=form.cleaned_data["estado"],
                fecharegistro=timezone.now(),
            )
            messages.success(request, "Usuario creado desde administración.")
            return redirect("admin_usuarios")
        except IntegrityError:
            form.add_error("email", "Ya existe un usuario con ese correo.")
        except DatabaseError as exc:
            messages.error(request, f"No fue posible crear el usuario: {exc}")

    usuarios = Usuario.objects.all()
    return render(request, "core/admin_usuarios.html", {"form": form, "usuarios": usuarios})


@session_login_required
@role_required("Administrador")
def editar_usuario(request, usuario_id):
    usuario = get_object_or_404(Usuario, pk=usuario_id)
    initial = {
        "nombre": usuario.nombre,
        "email": usuario.email,
        "tipousuario": usuario.tipousuario,
        "pais": usuario.pais,
        "estado": usuario.estado,
    }
    form = AdminUserForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            usuario.nombre = form.cleaned_data["nombre"]
            usuario.email = form.cleaned_data["email"]
            if form.cleaned_data["contrasena"]:
                usuario.contrasena = form.cleaned_data["contrasena"]
            usuario.tipousuario = form.cleaned_data["tipousuario"]
            usuario.pais = form.cleaned_data["pais"]
            usuario.estado = form.cleaned_data["estado"]
            usuario.save()
            messages.success(request, "Usuario actualizado.")
            return redirect("admin_usuarios")
        except DatabaseError as exc:
            messages.error(request, f"No se pudo actualizar el usuario: {exc}")

    return render(request, "core/form_page.html", {"form": form, "title": "Editar usuario", "back_url": "admin_usuarios"})


@session_login_required
@role_required("Administrador")
def eliminar_usuario(request, usuario_id):
    if request.method != "POST":
        return redirect("admin_usuarios")
    usuario = get_object_or_404(Usuario, pk=usuario_id)
    try:
        if request.session.get("usuarioId") == usuario.usuarioid:
            messages.warning(request, "No puedes inactivar tu propio usuario desde esta sesión.")
            return redirect("admin_usuarios")
        usuario.estado = "Inactivo"
        usuario.save()
        messages.success(request, "Usuario inactivado correctamente.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo inactivar el usuario: {exc}")
    return redirect("admin_usuarios")


@session_login_required
@role_required("Administrador")
def gestionar_artistas(request):
    form = ArtistaForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
            messages.success(request, "Artista creado.")
            return redirect("gestionar_artistas")
        except DatabaseError as exc:
            messages.error(request, f"No se pudo crear el artista: {exc}")

    artistas = Artista.objects.select_related("disquera").all()
    return render(request, "core/gestionar_artistas.html", {"form": form, "artistas": artistas})


@session_login_required
@role_required("Usuario", "Creador", "Administrador")
def reportes_view(request):
    # La misma vista sirve para los tres roles y arma el contexto segun
    # el usuario autenticado.
    user = current_user(request)
    sync_subscription_status(request, user)
    role = user.tipousuario if user else None
    context = {"role": role}

    if role == "Usuario":
        filtro_form = ReportePeriodoForm(request.GET or None)
        fecha_inicio = fecha_fin = None
        if filtro_form.is_valid():
            fecha_inicio = filtro_form.cleaned_data.get("fechainicio")
            fecha_fin = filtro_form.cleaned_data.get("fechafin")
        context.update(user_report_context(user.usuarioid, fecha_inicio, fecha_fin))
        context["filtro_form"] = filtro_form

    if role == "Creador":
        artista = get_creator_artist(user)
        context["metrics"] = creator_metrics(artista.artistaid if artista else None)
        context["artista"] = artista

    if role == "Administrador":
        regalia_form = CalculoRegaliasForm()
        try:
            context["ingresos"] = (
                query_rows("SELECT * FROM reportes.vw_IngresosSuscripciones")
                if db_object_exists("reportes.vw_IngresosSuscripciones", ["V"])
                else []
            )
            context["reproducciones_pais"] = (
                query_rows("SELECT * FROM reportes.vw_ReproduccionesPorPais ORDER BY totalReproducciones DESC")
                if db_object_exists("reportes.vw_ReproduccionesPorPais", ["V"])
                else []
            )
            context["canciones_populares"] = (
                query_rows("SELECT TOP 10 * FROM reportes.vw_TopCanciones ORDER BY totalReproducciones DESC")
                if db_object_exists("reportes.vw_TopCanciones", ["V"])
                else []
            )
            context["artistas_mas_escuchados"] = (
                query_rows("SELECT TOP 10 * FROM reportes.vw_ArtistasMasEscuchados ORDER BY totalReproducciones DESC")
                if db_object_exists("reportes.vw_ArtistasMasEscuchados", ["V"])
                else []
            )
            context["historial_global"] = (
                query_rows("SELECT TOP 10 * FROM reportes.vw_HistorialReproducciones ORDER BY fechaHora DESC")
                if db_object_exists("reportes.vw_HistorialReproducciones", ["V"])
                else []
            )
            context["suscripciones"] = Suscripcion.objects.select_related("usuario").all()[:20]
            context["pagos"] = Pago.objects.select_related("suscripcion__usuario").all()[:20]
            context["regalias"] = Regalia.objects.select_related("artista", "cancion").all()[:20]
            context["usuarios_activos_periodo"] = []
            context["regalia_form"] = regalia_form
            if db_object_exists("reportes.sp_UsuariosActivosPorPeriodo", ["P"]):
                context["usuarios_activos_periodo"] = execute_procedure(
                    "reportes.sp_UsuariosActivosPorPeriodo",
                    [date.today().replace(day=1), date.today()],
                    fetch=True,
                )
        except DatabaseError:
            pass

    return render(request, "core/reportes.html", context)


@session_login_required
@role_required("Usuario")
def eliminar_playlist(request, playlist_id):
    if request.method != "POST":
        return redirect("playlists")

    user = current_user(request)
    playlist = get_object_or_404(Playlist, pk=playlist_id, usuario_id=user.usuarioid)
    try:
        playlist.estado = "Eliminada"
        playlist.save()
        messages.success(request, "Playlist eliminada correctamente.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo eliminar la playlist: {exc}")
    return redirect("playlists")


@session_login_required
@role_required("Creador", "Administrador")
def eliminar_album(request, album_id):
    if request.method != "POST":
        return redirect("creador_albumes")

    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    album = get_object_or_404(Album, pk=album_id) if is_admin else get_object_or_404(Album, pk=album_id, artista=artista)

    try:
        album.estado = "Inactivo"
        album.save()
        Cancion.objects.filter(album=album).update(estado="Inactiva")
        messages.success(request, "Álbum ocultado del catálogo y canciones asociadas inactivadas.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo eliminar el álbum: {exc}")
    return redirect("creador_albumes")


@session_login_required
@role_required("Creador", "Administrador")
def eliminar_cancion(request, cancion_id):
    if request.method != "POST":
        return redirect("creador_canciones")

    user = current_user(request)
    is_admin = user.tipousuario == "Administrador"
    artista = None if is_admin else get_creator_artist(user)
    cancion = get_object_or_404(Cancion, pk=cancion_id) if is_admin else get_object_or_404(Cancion, pk=cancion_id, album__artista=artista)

    try:
        cancion.estado = "Inactiva"
        cancion.save()
        messages.success(request, "Canción eliminada del catálogo de usuario.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo eliminar la canción: {exc}")
    return redirect("creador_canciones")


@session_login_required
def notificaciones_view(request):
    # Al abrir la pantalla se listan las notificaciones y se marcan como leidas.
    user = current_user(request)
    notifications = list_notifications(user.usuarioid, limit=50)
    mark_notifications_as_read(user.usuarioid)
    return render(
        request,
        "core/notificaciones.html",
        {
            "notifications": notifications,
            "has_notification_table": table_exists("usuarios.Notificacion"),
        },
    )


@session_login_required
@role_required("Administrador")
def calcular_regalias(request):
    if request.method != "POST":
        return redirect("reportes")

    form = CalculoRegaliasForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Revisa los datos del cálculo de regalías.")
        return redirect("reportes")

    procedure_name = form.cleaned_data["procedimiento"]
    params = [
        form.cleaned_data["periodoinicio"],
        form.cleaned_data["periodofin"],
        form.cleaned_data["montoporreproduccion"],
    ]

    try:
        if db_object_exists(procedure_name, ["P"]):
            execute_procedure(procedure_name, params)
            rows = query_rows(
                """
                SELECT DISTINCT artistaId
                FROM transacciones.Regalia
                WHERE periodoInicio = %s AND periodoFin = %s
                """,
                [form.cleaned_data["periodoinicio"], form.cleaned_data["periodofin"]],
            )
            for row in rows:
                artist_owner = Artista.objects.filter(artistaid=row["artistaId"]).first()
                if artist_owner:
                    creator_user = Usuario.objects.filter(nombre=artist_owner.nombre, tipousuario="Creador").first()
                    if creator_user:
                        create_notification(
                            creator_user.usuarioid,
                            "Regalías generadas",
                            f"Ya están disponibles tus regalías del período {form.cleaned_data['periodoinicio']} al {form.cleaned_data['periodofin']}.",
                            "success",
                            "regalia",
                            row["artistaId"],
                        )
            messages.success(request, f"Regalías calculadas con {procedure_name.split('.')[-1]}.")
        else:
            messages.error(request, "El procedimiento seleccionado no existe en la base de datos.")
    except DatabaseError as exc:
        messages.error(request, f"No se pudo ejecutar el cálculo de regalías: {exc}")

    return redirect("reportes")

from django.core.management.base import BaseCommand

from core.models import Artista, Usuario
from core.utils import create_notification, query_value


class Command(BaseCommand):
    help = "Actualiza popularidad diaria y notifica a creadores sobre métricas actualizadas."

    def handle(self, *args, **options):
        # Recorre artistas activos y genera una notificacion simple
        # para indicar que sus metricas del dia ya fueron recalculadas.
        notified = 0
        for artista in Artista.objects.filter(estado="Activo"):
            creator = Usuario.objects.filter(nombre=artista.nombre, tipousuario="Creador", estado="Activo").first()
            if not creator:
                continue
            reproducciones = query_value(
                """
                SELECT COUNT(*)
                FROM transacciones.Reproduccion r
                INNER JOIN catalogo.Cancion c ON c.cancionId = r.cancionId
                INNER JOIN catalogo.Album al ON al.albumId = c.albumId
                WHERE al.artistaId = %s
                  AND CAST(r.fechaHora AS DATE) = CAST(GETDATE() AS DATE)
                """,
                [artista.artistaid],
                default=0,
            )
            create_notification(
                creator.usuarioid,
                "Métricas actualizadas",
                f"Las métricas del artista {artista.nombre} fueron actualizadas. Reproducciones del día: {reproducciones}.",
                "info",
                "artista",
                artista.artistaid,
            )
            notified += 1

        self.stdout.write(self.style.SUCCESS(f"Creadores notificados: {notified}"))

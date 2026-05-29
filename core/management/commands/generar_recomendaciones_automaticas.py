from django.core.management.base import BaseCommand

from core.models import Recomendacion, Usuario
from core.utils import create_notification, query_rows


class Command(BaseCommand):
    help = "Genera recomendaciones automáticas diarias según el historial del usuario."

    def handle(self, *args, **options):
        # Toma los generos mas escuchados por cada usuario y propone
        # canciones activas que todavia no formen parte de su historial.
        usuarios = Usuario.objects.filter(tipousuario="Usuario", estado="Activo")
        total = 0
        for usuario in usuarios:
            top_genres = query_rows(
                """
                SELECT TOP 3 g.generoId
                FROM (
                    SELECT g.generoId, COUNT(*) AS total
                    FROM transacciones.Reproduccion r
                    INNER JOIN catalogo.Cancion_Genero cg ON cg.cancionId = r.cancionId
                    INNER JOIN catalogo.Genero g ON g.generoId = cg.generoId
                    WHERE r.usuarioId = %s
                    GROUP BY g.generoId
                    ORDER BY total DESC
                ) g
                """,
                [usuario.usuarioid],
            )
            genre_ids = [row["generoId"] for row in top_genres]
            if not genre_ids:
                continue

            placeholders = ", ".join(["%s"] * len(genre_ids))
            songs = query_rows(
                f"""
                SELECT TOP 3 c.cancionId
                FROM catalogo.Cancion c
                INNER JOIN catalogo.Cancion_Genero cg ON cg.cancionId = c.cancionId
                WHERE c.estado = 'Activa'
                  AND cg.generoId IN ({placeholders})
                  AND c.cancionId NOT IN (
                      SELECT cancionId FROM transacciones.Reproduccion WHERE usuarioId = %s
                  )
                GROUP BY c.cancionId
                ORDER BY c.cancionId DESC
                """,
                [*genre_ids, usuario.usuarioid],
            )
            for song in songs:
                exists = Recomendacion.objects.filter(usuario_id=usuario.usuarioid, cancion_id=song["cancionId"]).exists()
                if not exists:
                    Recomendacion.objects.create(
                        usuario_id=usuario.usuarioid,
                        cancion_id=song["cancionId"],
                        motivo="Recomendación automática diaria por historial",
                    )
                    total += 1
            if songs:
                create_notification(
                    usuario.usuarioid,
                    "Recomendaciones actualizadas",
                    "Tus recomendaciones musicales personalizadas fueron actualizadas automáticamente.",
                    "info",
                    "recomendacion",
                    usuario.usuarioid,
                )

        self.stdout.write(self.style.SUCCESS(f"Recomendaciones generadas: {total}"))

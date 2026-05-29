from datetime import date, timedelta

from django.core.management.base import BaseCommand

from core.models import Artista, Usuario
from core.utils import create_notification, db_object_exists, execute_procedure, query_rows


class Command(BaseCommand):
    help = "Calcula regalías del mes anterior y notifica a creadores."

    def handle(self, *args, **options):
        # Calcula las regalias del mes anterior con el procedure disponible
        # y luego notifica a los creadores que tengan resultados en ese periodo.
        first_day_current_month = date.today().replace(day=1)
        periodo_fin = first_day_current_month - timedelta(days=1)
        periodo_inicio = periodo_fin.replace(day=1)
        monto = 0.0100

        if db_object_exists("transacciones.sp_CalcularRegaliasMensuales", ["P"]):
            execute_procedure("transacciones.sp_CalcularRegaliasMensuales", [periodo_inicio, periodo_fin, monto])
        elif db_object_exists("transacciones.sp_CalcularRegaliasConCursor", ["P"]):
            execute_procedure("transacciones.sp_CalcularRegaliasConCursor", [periodo_inicio, periodo_fin, monto])

        rows = query_rows(
            """
            SELECT DISTINCT artistaId
            FROM transacciones.Regalia
            WHERE periodoInicio = %s AND periodoFin = %s
            """,
            [periodo_inicio, periodo_fin],
        )
        notified = 0
        for row in rows:
            artista = Artista.objects.filter(artistaid=row["artistaId"]).first()
            if not artista:
                continue
            creator = Usuario.objects.filter(nombre=artista.nombre, tipousuario="Creador", estado="Activo").first()
            if not creator:
                continue
            create_notification(
                creator.usuarioid,
                "Regalías generadas",
                f"Se generaron tus regalías del período {periodo_inicio} al {periodo_fin}.",
                "success",
                "regalia",
                artista.artistaid,
            )
            notified += 1

        self.stdout.write(self.style.SUCCESS(f"Regalías calculadas y creadores notificados: {notified}"))

from datetime import date, timedelta
from decimal import Decimal

from django.db import connection
from django.db.utils import DatabaseError, OperationalError, ProgrammingError


# Convierte el resultado del cursor en una lista de diccionarios para simplificar
# el consumo de vistas, procedures y funciones desde Python.
def dictfetchall(cursor):
    columns = [col[0] for col in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in cursor.fetchall()] if columns else []


def parse_db_object_name(full_name):
    if "." in full_name:
        schema, object_name = full_name.split(".", 1)
        return schema, object_name
    return "dbo", full_name


# Permite verificar si un procedure, vista o funcion existe antes de usarlo.
def db_object_exists(full_name, object_types=None):
    schema, object_name = parse_db_object_name(full_name)
    object_types = object_types or ["P", "V", "FN", "TF", "IF"]
    placeholders = ", ".join(["%s"] * len(object_types))
    sql = f"""
        SELECT 1
        FROM sys.objects o
        INNER JOIN sys.schemas s ON s.schema_id = o.schema_id
        WHERE s.name = %s AND o.name = %s AND o.type IN ({placeholders})
    """
    params = [schema, object_name, *object_types]
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone() is not None
    except (DatabaseError, OperationalError, ProgrammingError):
        return False


# Se usa para detectar tablas opcionales, como el modulo de notificaciones.
def table_exists(full_name):
    schema, object_name = parse_db_object_name(full_name)
    sql = """
        SELECT 1
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute(sql, [schema, object_name])
            return cursor.fetchone() is not None
    except (DatabaseError, OperationalError, ProgrammingError):
        return False


# Ejecuta stored procedures existentes en SQL Server y opcionalmente devuelve filas.
def execute_procedure(full_name, params=None, fetch=False):
    params = params or []
    placeholders = ", ".join(["%s"] * len(params))
    sql = f"EXEC {full_name}"
    if placeholders:
        sql += f" {placeholders}"
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        if fetch and cursor.description:
            return dictfetchall(cursor)
    return []


def query_rows(sql, params=None):
    params = params or []
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        return dictfetchall(cursor)


def query_value(sql, params=None, default=None):
    params = params or []
    with connection.cursor() as cursor:
        cursor.execute(sql, params)
        row = cursor.fetchone()
        return row[0] if row else default


# Estas utilidades centralizan la logica de suscripcion para reutilizarla
# en dashboards, reportes, pagos y barra de navegacion.
def has_active_subscription(usuario_id):
    if db_object_exists("usuarios.fn_TieneSuscripcionActiva", ["FN", "IF", "TF"]):
        value = query_value("SELECT usuarios.fn_TieneSuscripcionActiva(%s)", [usuario_id], default=0)
        return bool(value)

    sql = """
        SELECT TOP 1 1
        FROM usuarios.Suscripcion
        WHERE usuarioId = %s
          AND estado = 'Activa'
          AND fechaFin >= CAST(GETDATE() AS DATE)
    """
    return bool(query_value(sql, [usuario_id], default=0))


def get_active_subscription(usuario_id):
    rows = query_rows(
        """
        SELECT TOP 1 *
        FROM usuarios.Suscripcion
        WHERE usuarioId = %s
          AND estado = 'Activa'
          AND fechaFin >= CAST(GETDATE() AS DATE)
        ORDER BY fechaFin DESC, fechaCreacion DESC
        """,
        [usuario_id],
    )
    return rows[0] if rows else None


def get_latest_subscription(usuario_id):
    rows = query_rows(
        """
        SELECT TOP 1 *
        FROM usuarios.Suscripcion
        WHERE usuarioId = %s
        ORDER BY fechaCreacion DESC
        """,
        [usuario_id],
    )
    return rows[0] if rows else None


def calculate_end_date(tipo_plan, start_date=None):
    start_date = start_date or date.today()
    if tipo_plan == "Trimestral":
        return start_date + timedelta(days=90)
    if tipo_plan == "Anual":
        return start_date + timedelta(days=365)
    return start_date + timedelta(days=30)


def plan_price(tipo_plan):
    prices = {
        "Mensual": Decimal("5.99"),
        "Trimestral": Decimal("14.99"),
        "Anual": Decimal("49.99"),
    }
    return prices.get(tipo_plan, Decimal("5.99"))


# Las notificaciones se guardan en una tabla adicional del esquema usuarios.
def create_notification(usuario_id, titulo, mensaje, tipo="info", referencia_tipo=None, referencia_id=None):
    if not table_exists("usuarios.Notificacion"):
        return False
    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO usuarios.Notificacion
                (usuarioId, titulo, mensaje, tipo, leida, fechaCreacion, referenciaTipo, referenciaId)
            VALUES
                (%s, %s, %s, %s, 0, GETDATE(), %s, %s)
            """,
            [usuario_id, titulo, mensaje, tipo, referencia_tipo, referencia_id],
        )
    return True


def list_notifications(usuario_id, limit=20):
    if not table_exists("usuarios.Notificacion"):
        return []
    return query_rows(
        f"""
        SELECT TOP {int(limit)} *
        FROM usuarios.Notificacion
        WHERE usuarioId = %s
        ORDER BY fechaCreacion DESC
        """,
        [usuario_id],
    )


def mark_notifications_as_read(usuario_id):
    if not table_exists("usuarios.Notificacion"):
        return
    with connection.cursor() as cursor:
        cursor.execute(
            """
            UPDATE usuarios.Notificacion
            SET leida = 1
            WHERE usuarioId = %s AND leida = 0
            """,
            [usuario_id],
        )

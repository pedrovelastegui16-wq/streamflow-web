from datetime import date, timedelta
from decimal import Decimal

from django.db import connection
from django.db.utils import DatabaseError, OperationalError, ProgrammingError


def dictfetchall(cursor):
    columns = [col[0] for col in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in cursor.fetchall()] if columns else []


def parse_db_object_name(full_name):
    if "." in full_name:
        schema, object_name = full_name.split(".", 1)
        return schema, object_name
    return "dbo", full_name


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

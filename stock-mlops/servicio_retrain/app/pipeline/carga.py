"""Paso A: traer las ventas desde PostgreSQL (ya no desde un CSV)."""
import pandas as pd
from sqlalchemy import create_engine, text

from app import config

CONSULTA = """
SELECT v.fecha, p.nombre AS producto, p.categoria,
       v.precio::float AS precio, v.promocion::int AS promocion, v.unidades
FROM ventas v JOIN productos p ON p.id = v.producto_id
ORDER BY p.nombre, v.fecha
"""


def conectar():
    return create_engine(config.DATABASE_URL, connect_args={"connect_timeout": 5})


def cargar_ventas() -> pd.DataFrame:
    with conectar().connect() as conexion:
        datos = pd.read_sql(text(CONSULTA), conexion, parse_dates=["fecha"])
    if datos.empty:
        raise ValueError("La tabla 'ventas' esta vacia: carga primero los datos.")
    return datos

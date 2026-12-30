"""Pasa un CSV a PostgreSQL. Se puede repetir: actualiza en vez de duplicar.

Uso: python -m herramientas.cargar_csv /datos/ventas.csv
Columnas: fecha, producto, categoria, precio, promocion (0/1), unidades
"""
import sys

import pandas as pd
from sqlalchemy import text

from app.pipeline.carga import conectar

COLUMNAS = {"fecha", "producto", "categoria", "precio", "promocion", "unidades"}


def main(ruta: str) -> None:
    datos = pd.read_csv(ruta, parse_dates=["fecha"])
    if faltan := COLUMNAS - set(datos.columns):
        sys.exit(f"Al CSV le faltan columnas: {sorted(faltan)}")
    if datos[list(COLUMNAS)].isna().any().any():
        sys.exit("El CSV tiene celdas vacias: limpialas en el cuaderno 01 antes de cargar.")
    datos["promocion"] = datos["promocion"].astype(bool)
    datos["fecha"] = datos["fecha"].dt.date
    with conectar().begin() as conexion:  # si algo falla, no queda nada a medias
        conexion.execute(text(
            "INSERT INTO productos (nombre, categoria) VALUES (:producto, :categoria) "
            "ON CONFLICT (nombre) DO UPDATE SET categoria = EXCLUDED.categoria"),
            datos[["producto", "categoria"]].drop_duplicates("producto").to_dict("records"))
        conexion.execute(text(
            "INSERT INTO ventas (fecha, producto_id, precio, promocion, unidades) "
            "SELECT :fecha, id, :precio, :promocion, :unidades FROM productos WHERE nombre = :producto "
            "ON CONFLICT (fecha, producto_id) DO UPDATE SET precio = EXCLUDED.precio, "
            "promocion = EXCLUDED.promocion, unidades = EXCLUDED.unidades"),
            datos.drop(columns="categoria").to_dict("records"))
        total = conexion.execute(text("SELECT count(*) FROM ventas")).scalar()
    print(f"Cargadas {len(datos)} filas. La tabla ventas tiene ahora {total}.")


if __name__ == "__main__":
    main(sys.argv[1])

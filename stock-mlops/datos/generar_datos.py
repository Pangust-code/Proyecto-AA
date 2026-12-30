"""Inventa ventas de una tienda para practicar. NO son datos reales.

Crea ventas.csv (historia) y ventas_nuevas.csv (240 dias mas, con un cambio de demanda).
"""
from pathlib import Path

import numpy as np
import pandas as pd

PRODUCTOS = [  # nombre, categoria, precio, ventas medias por dia
    ("Aceite de oliva", "Alimentos", 8.5, 40), ("Arroz 5kg", "Alimentos", 6.0, 55),
    ("Cafe molido", "Alimentos", 4.2, 30), ("Detergente", "Limpieza", 5.0, 18),
    ("Jabon", "Limpieza", 1.2, 25), ("Sarten", "Hogar", 22.0, 2),
    ("Olla grande", "Hogar", 35.0, 1), ("Licuadora", "Electro", 60.0, 1),
]
azar = np.random.default_rng(42)


def generar(inicio: str, dias: int, cambio: float = 1.0) -> pd.DataFrame:
    filas = []
    for fecha in pd.date_range(inicio, periods=dias):
        for nombre, categoria, precio, media in PRODUCTOS:
            promo = int(azar.random() < 0.1)
            esperado = media * cambio * (1.3 if fecha.day_of_week >= 5 else 1) \
                * (1.5 if fecha.month == 12 else 1) * (1.4 if promo else 1)
            filas.append((fecha.date(), nombre, categoria, round(precio * (0.85 if promo else 1), 2),
                          promo, azar.poisson(esperado)))
    return pd.DataFrame(filas, columns=["fecha", "producto", "categoria", "precio", "promocion", "unidades"])


if __name__ == "__main__":
    carpeta = Path(__file__).parent
    generar("2025-01-01", 400).to_csv(carpeta / "ventas.csv", index=False)
    generar("2026-02-05", 240, cambio=1.6).to_csv(carpeta / "ventas_nuevas.csv", index=False)

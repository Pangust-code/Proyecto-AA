"""Paso B: convertir ventas diarias en ejemplos para el modelo.

Pregunta que responde el modelo: con lo que se hasta hoy, cuantas unidades se
venderan en los proximos 7 dias? Ese es el stock que conviene tener.
"""
import pandas as pd

HORIZONTE = 7
CATEGORICAS = ["producto", "categoria"]
NUMERICAS = ["precio", "promocion", "mes", "ventas_7d", "ventas_28d"]
COLUMNAS = CATEGORICAS + NUMERICAS
OBJETIVO = "stock_7d"


def _agregar_columnas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Espera una fila por producto y dia."""
    datos = ventas.sort_values(["producto", "fecha"]).reset_index(drop=True)
    unidades = datos.groupby("producto")["unidades"]
    datos["mes"] = datos["fecha"].dt.month
    datos["ventas_7d"] = unidades.transform(lambda s: s.rolling(7).sum())
    datos["ventas_28d"] = unidades.transform(lambda s: s.rolling(28).sum())
    return datos.dropna(subset=["ventas_28d"])


def crear_caracteristicas(ventas: pd.DataFrame) -> pd.DataFrame:
    """Ejemplos con respuesta conocida, para entrenar y evaluar."""
    datos = _agregar_columnas(ventas)
    # Suma de los 7 dias SIGUIENTES (no incluye hoy).
    datos[OBJETIVO] = datos.groupby("producto")["unidades"].transform(
        lambda s: s.rolling(HORIZONTE).sum().shift(-HORIZONTE))
    return datos.dropna(subset=[OBJETIVO])[["fecha", *COLUMNAS, OBJETIVO]]


def situacion_actual(ventas: pd.DataFrame) -> pd.DataFrame:
    """El ultimo dia de cada producto: con esto se genera el reporte de stock."""
    return _agregar_columnas(ventas).groupby("producto").tail(1)[["fecha", *COLUMNAS]]


def separar_por_fecha(datos: pd.DataFrame, proporcion_prueba: float = 0.2):
    """Entrena con el pasado y prueba con lo mas reciente, como en la vida real.

    Deja 7 dias libres entre ambos: sin ese hueco, el objetivo de las ultimas
    filas de entrenamiento incluiria ventas del periodo de prueba (fuga de datos).
    """
    fechas = sorted(datos["fecha"].unique())
    corte = fechas[int(len(fechas) * (1 - proporcion_prueba))]
    entrenamiento = datos[datos["fecha"] < corte - pd.Timedelta(days=HORIZONTE)]
    prueba = datos[datos["fecha"] >= corte]
    if entrenamiento.empty or prueba.empty:
        raise ValueError("No hay suficientes dias de ventas para entrenar y probar.")
    return entrenamiento, prueba

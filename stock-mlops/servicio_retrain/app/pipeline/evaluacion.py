"""Paso D: medir el RMSE y decidir si el modelo nuevo mejora."""
from sklearn.metrics import root_mean_squared_error

from app.pipeline.preprocesamiento import COLUMNAS, OBJETIVO


MEJORA_MINIMA = 0.01  # 1 %: evita desplegar por diferencias de redondeo


def calcular_rmse(modelo, datos) -> float:
    return float(root_mean_squared_error(datos[OBJETIVO], modelo.predict(datos[COLUMNAS])))


def hay_que_desplegar(rmse_nuevo: float, rmse_actual: float | None) -> bool:
    """RMSE es un error: mas bajo es mejor. Sin modelo previo, se despliega."""
    return rmse_actual is None or rmse_nuevo < rmse_actual * (1 - MEJORA_MINIMA)

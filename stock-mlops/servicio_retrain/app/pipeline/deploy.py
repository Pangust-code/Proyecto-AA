"""Paso E: registrar en MLflow (storage) y, si mejora, ponerlo en produccion."""
import httpx
import mlflow
from mlflow.exceptions import MlflowException
from mlflow.tracking import MlflowClient

from app import config

mlflow.set_tracking_uri(config.MLFLOW_TRACKING_URI)


def cargar_modelo_actual():
    """Devuelve (modelo, version) en produccion, o (None, None) si aun no hay."""
    try:
        version = MlflowClient().get_model_version_by_alias(
            config.NOMBRE_MODELO, config.ALIAS_PRODUCCION).version
    except MlflowException as error:
        # Solo "no existe" significa primer entrenamiento; un fallo de red debe verse.
        if error.error_code in ("RESOURCE_DOES_NOT_EXIST", "INVALID_PARAMETER_VALUE"):
            return None, None
        raise
    return mlflow.sklearn.load_model(f"models:/{config.NOMBRE_MODELO}/{version}"), str(version)


def registrar(modelo, parametros: dict, metricas: dict, ejemplo, situacion) -> str:
    """Guarda SIEMPRE el experimento, gane o pierda. Devuelve la version."""
    mlflow.set_experiment("retrain_stock")
    with mlflow.start_run():
        mlflow.log_params(parametros)
        mlflow.log_metrics(metricas)
        # Ultimas ventas por producto: el servidor de prediccion arma el reporte con esto.
        mlflow.log_dict(situacion.to_dict("records"), "situacion_actual.json")
        info = mlflow.sklearn.log_model(
            modelo, name="modelo", input_example=ejemplo,
            registered_model_name=config.NOMBRE_MODELO, serialization_format="cloudpickle")
    return str(info.registered_model_version)


def desplegar(version: str) -> None:
    """Mueve la etiqueta 'produccion' y avisa al servidor de prediccion."""
    MlflowClient().set_registered_model_alias(
        config.NOMBRE_MODELO, config.ALIAS_PRODUCCION, version)
    httpx.post(f"{config.URL_PREDICCION}/recargar",
               headers={"X-API-Key": config.API_KEY}, timeout=60).raise_for_status()

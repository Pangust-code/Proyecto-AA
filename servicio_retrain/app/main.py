"""API de reentrenamiento. Documentacion interactiva (Swagger) en /docs."""
import logging
import secrets
from threading import Lock

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text

from app import config
from app.pipeline.carga import conectar
from app.pipeline.flujo import ejecutar_retrain

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
app = FastAPI(title="Servicio de Retrain")
candado = Lock()


class ParametrosRetrain(BaseModel):
    n_estimators: int = Field(200, ge=1, le=1000)
    max_depth: int | None = Field(12, ge=1, le=50)


def exigir_clave(x_api_key: str = Header()):
    if not config.API_KEY or not secrets.compare_digest(x_api_key, config.API_KEY):
        raise HTTPException(401, "API key incorrecta")


@app.get("/salud")
def salud():
    return {"estado": "ok"}


@app.get("/verificar")
def verificar():
    """Comprueba que este servidor llega a la base de datos, al storage y a prediccion."""
    def probar(accion):
        try:
            accion()
            return "ok"
        except Exception as error:
            logging.exception("Fallo de conexion")
            return f"error: {type(error).__name__}"

    def base_datos():
        with conectar().connect() as conexion:
            conexion.execute(text("SELECT 1 FROM ventas LIMIT 1"))

    resultado = {
        "base_datos": probar(base_datos),
        "storage": probar(lambda: httpx.get(f"{config.MLFLOW_TRACKING_URI}/health", timeout=5).raise_for_status()),
        "prediccion": probar(lambda: httpx.get(f"{config.URL_PREDICCION}/salud", timeout=5).raise_for_status()),
    }
    if any(valor != "ok" for valor in resultado.values()):
        raise HTTPException(503, resultado)
    return resultado


@app.post("/retrain", dependencies=[Depends(exigir_clave)])
def retrain(parametros: ParametrosRetrain | None = None):
    if not candado.acquire(blocking=False):
        raise HTTPException(409, "Ya hay un reentrenamiento en curso")
    try:
        parametros = parametros or ParametrosRetrain()
        return ejecutar_retrain(parametros.n_estimators, parametros.max_depth)
    finally:
        candado.release()

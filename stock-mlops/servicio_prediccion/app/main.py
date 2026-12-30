"""API de prediccion: carga el modelo en produccion y responde al usuario final."""
import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import mlflow
import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from mlflow.tracking import MlflowClient
from pydantic import BaseModel, Field

NOMBRE_MODELO, ALIAS = "stock_random_forest", "produccion"
API_KEY = os.getenv("API_KEY", "")
log = logging.getLogger("uvicorn.error")
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
estado = {"modelo": None, "version": None}


def cargar_modelo():
    version = MlflowClient().get_model_version_by_alias(NOMBRE_MODELO, ALIAS).version
    modelo = mlflow.sklearn.load_model(f"models:/{NOMBRE_MODELO}/{version}")
    # Se reemplaza solo cuando ya cargo bien: si falla, sigue atendiendo el anterior.
    estado.update(modelo=modelo, version=str(version))
    log.info("Modelo version %s cargado", version)


@asynccontextmanager
async def al_arrancar(_: FastAPI):
    try:
        cargar_modelo()
    except Exception as error:
        log.warning("Aun no hay modelo en produccion (%s). Ejecuta /retrain.", type(error).__name__)
    yield


app = FastAPI(title="Servicio de Prediccion", lifespan=al_arrancar)


class Entrada(BaseModel):
    producto: str = Field(examples=["Aceite de oliva"])
    categoria: str = Field(examples=["Alimentos"])
    precio: float = Field(ge=0, examples=[8.5])
    promocion: int = Field(0, ge=0, le=1)
    mes: int = Field(ge=1, le=12, examples=[8])
    ventas_7d: float = Field(ge=0, description="Unidades vendidas en los ultimos 7 dias", examples=[300])
    ventas_28d: float = Field(ge=0, description="Unidades vendidas en los ultimos 28 dias", examples=[1200])


def exigir_modelo():
    if estado["modelo"] is None:
        raise HTTPException(503, "Todavia no hay modelo desplegado. Ejecuta primero /retrain.")
    return estado["modelo"]


def exigir_clave(x_api_key: str = Header()):
    if not API_KEY or not secrets.compare_digest(x_api_key, API_KEY):
        raise HTTPException(401, "API key incorrecta")


@app.get("/", include_in_schema=False)
def pagina():
    return FileResponse(Path(__file__).parent / "index.html")


@app.get("/salud")
def salud():
    return {"estado": "ok", "version_modelo": estado["version"]}


@app.post("/predecir")
def predecir(entrada: Entrada, modelo=Depends(exigir_modelo)):
    prediccion = modelo.predict(pd.DataFrame([entrada.model_dump()]))[0]
    return {"producto": entrada.producto, "stock_recomendado_7d": round(float(prediccion)),
            "version_modelo": estado["version"]}


@app.get("/reporte")
def reporte(modelo=Depends(exigir_modelo)):
    """Stock recomendado de todos los productos, con las ultimas ventas conocidas."""
    versiones = MlflowClient().search_model_versions(f"name='{NOMBRE_MODELO}'")
    ultima = max(versiones, key=lambda v: int(v.version))  # la mas nueva, desplegada o no
    productos = pd.DataFrame(mlflow.artifacts.load_dict(f"runs:/{ultima.run_id}/situacion_actual.json"))
    productos["stock_recomendado_7d"] = modelo.predict(productos.drop(columns="fecha")).round().astype(int)
    columnas = ["producto", "categoria", "ventas_7d", "stock_recomendado_7d"]
    return {"version_modelo": estado["version"], "datos_hasta": productos["fecha"].max(),
            "productos": productos[columnas].to_dict("records")}


@app.post("/recargar", dependencies=[Depends(exigir_clave)])
def recargar():
    cargar_modelo()
    return {"version_modelo": estado["version"]}

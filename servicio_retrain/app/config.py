"""Toda la configuracion llega por variables de entorno (archivo .env)."""
import os

DATABASE_URL = os.getenv("DATABASE_URL", "")
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
URL_PREDICCION = os.getenv("URL_PREDICCION", "http://localhost:8000")
API_KEY = os.getenv("API_KEY", "")
NOMBRE_MODELO = "stock_random_forest"
ALIAS_PRODUCCION = "produccion"

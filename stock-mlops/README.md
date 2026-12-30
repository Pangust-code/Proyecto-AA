# stock-mlops: el código del sistema

Tres servidores: base de datos, reentrenamiento (con Airflow) y predicción (con el storage de modelos).

```
notebooks/            01 exploratorio, 02 entrenamiento, 03 predicción
datos/                ventas de ejemplo (inventadas) y el script que las genera
base_datos/           tablas de PostgreSQL
servicio_retrain/     API que carga, preprocesa, entrena, evalúa y despliega
servicio_prediccion/  API que predice + página web con el reporte
infra/                un compose.yaml por servidor; el DAG está en vm2-retrain/dags/
```

La guía del montaje y los planes están en [`docs`](../docs/).

## Arranque rápido en una sola PC

Necesitas Docker Desktop y Git. Descarga el proyecto:

```
git clone https://github.com/Pangust-code/Proyecto-AA.git
cd Proyecto-AA/stock-mlops
```

Copia `.env.example` como `.env`, cambia las claves (el [Paso 0 del plan](../docs/plan/README.md#paso-0-preparar-tu-pc-todos) trae los comandos que las generan) y ejecuta desde esta carpeta:

```
docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
docker compose --env-file .env -f infra/vm3-prediccion/compose.yaml up -d --build
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d --build
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml exec api-retrain python -m herramientas.cargar_csv /datos/ventas.csv
```

Después abre Swagger, ejecuta `POST /retrain` con tu `API_KEY` y genera el reporte en la página web.

| Qué | Dirección | Servidor |
|---|---|---|
| Página web | http://localhost:8000 | predicción |
| Swagger de retrain | http://localhost:8001/docs | retrain |
| MLflow | http://localhost:5000 | predicción |
| Airflow (usuario `admin`) | http://localhost:8080 | retrain |
| Correos de prueba | http://localhost:8025 | retrain |

## Pruebas

```
pip install -r servicio_retrain/requirements.txt pytest
cd servicio_retrain
python -m pytest
```

Es un montaje de laboratorio: Airflow corre en modo `standalone` y MLflow no pide contraseña. No lo expongas a internet.

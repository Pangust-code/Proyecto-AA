"""DAG de reentrenamiento: 4 pasos en secuencia. Si uno falla, los demas no corren y llega un correo."""
import os
import socket

import pendulum
import requests
from airflow.providers.smtp.notifications.smtp import SmtpNotifier
from airflow.sdk import dag, task

URL_RETRAIN = os.environ["URL_RETRAIN"]
URL_PREDICCION = os.environ["URL_PREDICCION"]

alerta = SmtpNotifier(
    from_email=os.environ["CORREO_REMITENTE"],
    to=os.environ["CORREOS_ALERTA"].split(","),
    subject="[ALERTA] Fallo {{ ti.task_id }} en {{ dag.dag_id }}",
    html_content="<p>Fallo el paso <b>{{ ti.task_id }}</b>.</p><p>Ejecucion: {{ run_id }}</p>"
                 "<p>Error: {{ exception | e }}</p><p>Abre Airflow, entra al paso en rojo y mira la pestana Logs.</p>",
)


@dag(
    dag_id="dag_retrain",
    schedule=os.environ["HORARIO_RETRAIN"],
    start_date=pendulum.datetime(2026, 1, 1, tz=os.environ["ZONA_HORARIA"]),
    catchup=False,
    max_active_runs=1,
    default_args={"on_failure_callback": alerta},
    tags=["mlops"],
)
def dag_retrain():
    @task
    def verificar_infraestructura():
        """Paso 1: puertos abiertos y servicios vivos."""
        for nombre, host, puerto in [("PostgreSQL", os.environ["IP_DATOS"], 5432),
                                     ("Storage MLflow", os.environ["IP_PREDICCION"], 5000),
                                     ("API prediccion", os.environ["IP_PREDICCION"], 8000)]:
            try:
                socket.create_connection((host, puerto), timeout=5).close()
            except OSError as error:
                raise RuntimeError(f"Sin conexion a {nombre} ({host}:{puerto}): {error}") from error
            print(f"OK {nombre} {host}:{puerto}")
        respuesta = requests.get(f"{URL_RETRAIN}/verificar", timeout=30)
        if not respuesta.ok:
            raise RuntimeError(f"El servicio de retrain reporta: {respuesta.text}")

    @task
    def ejecutar_pipeline() -> dict:
        """Paso 2: carga, preprocesamiento, train, evaluacion y deploy."""
        respuesta = requests.post(f"{URL_RETRAIN}/retrain", timeout=1800,
                                  headers={"X-API-Key": os.environ["API_KEY"]})
        if not respuesta.ok:
            raise RuntimeError(f"/retrain respondio {respuesta.status_code}: {respuesta.text}")
        return respuesta.json()

    @task
    def verificar_resultados(resultado: dict) -> dict:
        """Paso 3: prediccion usa la version correcta y responde de verdad."""
        salud = requests.get(f"{URL_PREDICCION}/salud", timeout=30).json()
        if salud["version_modelo"] != resultado["version_produccion"]:
            raise RuntimeError(f"Prediccion usa la version {salud['version_modelo']}, "
                               f"se esperaba {resultado['version_produccion']}")
        ejemplo = {"producto": "Aceite de oliva", "categoria": "Alimentos", "precio": 8.5,
                   "promocion": 0, "mes": 8, "ventas_7d": 300, "ventas_28d": 1200}
        respuesta = requests.post(f"{URL_PREDICCION}/predecir", json=ejemplo, timeout=30)
        respuesta.raise_for_status()
        print("Prediccion de prueba:", respuesta.json())
        return resultado

    @task
    def cierre(resultado: dict):
        """Paso 4: resumen de la ejecucion."""
        accion = "DESPLEGADO" if resultado["desplegado"] else "NO desplegado, sigue el anterior"
        print(f"Modelo nuevo v{resultado['version_nueva']}: {accion}. "
              f"RMSE nuevo={resultado['rmse_nuevo']:.3f}, anterior={resultado['rmse_anterior']}")

    resultado = ejecutar_pipeline()
    verificar_infraestructura() >> resultado
    cierre(verificar_resultados(resultado))


dag_retrain()

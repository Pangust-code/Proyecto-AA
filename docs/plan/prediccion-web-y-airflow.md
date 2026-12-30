# Plan de Predicción, página web, MLflow y Airflow

**Responsable:** [Cynthia](https://github.com/CinthyLu)

Tu objetivo es mostrar **lo que ve el usuario final** y **cómo el sistema trabaja solo y avisa cuando falla**. El código base ya funciona: tu trabajo es entenderlo, probarlo, mejorarlo y explicarlo.

Son dos partes: la A es lo que ve el usuario y la B es la automatización.

**Antes de empezar**, completa el [Paso 0](README.md#paso-0-preparar-tu-pc-todos) y crea tu rama:

```powershell
git switch -c prediccion
```

## Los archivos que son tuyos

| Archivo | Qué hace |
|---|---|
| `servicio_prediccion/app/main.py` | API: `/predecir`, `/reporte`, `/salud` y `/recargar` |
| `servicio_prediccion/app/index.html` | La página web |
| `infra/vm3-prediccion/compose.yaml` | Enciende MLflow y la API |
| `infra/vm2-retrain/dags/dag_retrain.py` | Los cuatro pasos de Airflow y la alerta |
| `notebooks/03_prediccion.ipynb` | Tu cuaderno |

# Parte A: predicción, página web y MLflow

## Tarea 1: entiende la API

Abre http://localhost:8000/docs y ejecuta `GET /salud`, `GET /reporte` y `POST /predecir` con **Try it out**.

- [ ] Puedes explicar el recorrido: la página llama a `/reporte`, la API usa el modelo en producción y devuelve la tabla.
- [ ] Sabes que `/recargar` pide clave porque cambia el modelo en uso. Lo llama el servicio de retrain cuando despliega.

## Tarea 2: muestra dos predicciones distintas

El profesor pide al menos dos ejemplos que den resultados distintos. En http://localhost:8000 abre **Probar con otros valores**:

| Campo | Se vende mucho | Se vende poco |
|---|---|---|
| Producto | Aceite de oliva | Sarten |
| Categoría | Alimentos | Hogar |
| Precio | 8.50 | 22 |
| Promoción | No | No |
| Mes | 2 | 2 |
| Últimos 7 días | 300 | 14 |
| Últimos 28 días | 1200 | 56 |
| **Resultado con el modelo inicial** | **alrededor de 327** | **alrededor de 21** |

Escribe `Sarten` sin tilde, como está en la base de datos. Si la parte de Datos ya cambió el modelo o los datos, los números serán otros, pero la diferencia debe mantenerse.

- [ ] Captura de cada predicción.

## Tarea 3: conoce MLflow

Abre http://localhost:5000:

1. En **Experiments**, entra a `retrain_stock`. Hay una fila por entrenamiento, con sus parámetros y su RMSE.
2. En **Models**, entra a `stock_random_forest`. La etiqueta `produccion` indica qué versión usa la página.

- [ ] Captura del modelo con la etiqueta `produccion`.
- [ ] La versión coincide con la que muestra `GET /salud`.

## Tarea 4: agrega pruebas automáticas a la API

La API de predicción todavía no tiene pruebas. Crea la carpeta `servicio_prediccion/tests` y dentro el archivo `test_api.py`:

```python
import pytest
from fastapi.testclient import TestClient

from app import main


class ModeloFalso:
    def predict(self, datos):
        return datos["ventas_7d"] * 1.1


ENTRADA = {"producto": "Aceite de oliva", "categoria": "Alimentos", "precio": 8.5,
           "promocion": 0, "mes": 8, "ventas_7d": 300, "ventas_28d": 1200}
cliente = TestClient(main.app)  # sin "with": no intenta conectarse a MLflow


@pytest.fixture
def con_modelo(monkeypatch):
    monkeypatch.setitem(main.estado, "modelo", ModeloFalso())
    monkeypatch.setitem(main.estado, "version", "1")


def test_sin_modelo_responde_503():
    assert cliente.post("/predecir", json=ENTRADA).status_code == 503


def test_predice_y_dice_la_version(con_modelo):
    respuesta = cliente.post("/predecir", json=ENTRADA)
    assert respuesta.status_code == 200
    assert respuesta.json()["stock_recomendado_7d"] == 330
    assert respuesta.json()["version_modelo"] == "1"


def test_rechaza_un_mes_imposible(con_modelo):
    assert cliente.post("/predecir", json={**ENTRADA, "mes": 13}).status_code == 422


def test_recargar_exige_la_clave():
    assert cliente.post("/recargar", headers={"X-API-Key": "incorrecta"}).status_code == 401
```

Usa un modelo falso para probar la API sin depender de MLflow. Con el entorno `.venv` activado:

```powershell
cd servicio_prediccion
python -m pytest
cd ..
```

- [ ] Responde `4 passed`.

## Tarea 5: mejora la página

Edita `servicio_prediccion/app/index.html` y aplica los cambios con:

```powershell
docker compose --env-file .env -f infra/vm3-prediccion/compose.yaml up -d --build
```

- [ ] Ordena la tabla de mayor a menor stock recomendado.
- [ ] Marca los productos cuyo stock recomendado supera lo vendido en los últimos 7 días.
- [ ] Agrega un botón para descargar el reporte. El profesor mencionó PDF o Excel; un CSV es lo más sencillo y se abre en Excel.
- [ ] Prueba la página también en el celular o con la ventana angosta.

## Tarea 6: haz tuyo el cuaderno 03

El profesor pide que tenga **20 líneas de código como máximo**: solo carga el modelo y muestra dos ejemplos.

1. Ejecuta antes el cuaderno 02, porque crea `modelo.joblib`.
2. Abre `jupyter lab` y ejecuta el 03 de arriba abajo.

- [ ] Muestra un producto que se vende mucho y uno que se vende poco.
- [ ] Debajo explica con tus palabras por qué los resultados son distintos.

## Tarea 7: botón "Explicar" (después de la clase)

El profesor quiere un botón junto a cada producto que diga por qué conviene comprar esa cantidad. Por ejemplo: *"Conviene tener 20 porque en los últimos 28 días este producto se vendió poco"*.

- [ ] Acuerda con quien lleva Datos qué datos devuelve la explicación.
- [ ] Agrega a la API un endpoint `GET /explicar/{producto}` que use la función de la parte de Datos.
- [ ] Agrega el botón en cada fila de la tabla y muestra la respuesta debajo.
- [ ] Escribe primero la frase con una plantilla fija. Cuando funcione, pueden usar un modelo de lenguaje para redactarla, como pidió el profesor.
- [ ] Agrega una explicación general de todo el reporte.
- [ ] Agrega una prueba automática del endpoint.

La clave de un modelo de lenguaje va en `.env`, nunca en el código ni en la página.

# Parte B: Airflow y alertas

## Tarea 8: ejecuta el DAG

1. Entra a http://localhost:8080 con el usuario `admin` y la `AIRFLOW_PASSWORD` de tu `.env`.
2. Abre **Dags**, busca `dag_retrain` y actívalo con el interruptor. Puede lanzar una primera ejecución solo.
3. Pulsa **Trigger** para ejecutarlo a mano.

| Paso | Qué hace |
|---|---|
| `verificar_infraestructura` | Prueba los puertos y las conexiones |
| `ejecutar_pipeline` | Llama a `/retrain` |
| `verificar_resultados` | Confirma que la predicción usa la versión correcta |
| `cierre` | Escribe el resumen |

- [ ] Captura de los cuatro pasos en verde.
- [ ] Captura de la pestaña **Logs** del paso `cierre`, con el RMSE y la decisión.
- [ ] Puedes explicar cada paso en `dag_retrain.py`.

## Tarea 9: provoca una falla

**1.** Apaga la base de datos. No borra los datos:

```powershell
docker stop vm1-datos-postgres-1
```

**2.** Pulsa **Trigger**. El primer paso queda en rojo y los demás no se ejecutan.

**3.** Haz clic en el paso rojo y abre **Logs**. Debe decir `Sin conexion a PostgreSQL`.

**4.** Abre el buzón de pruebas en http://localhost:8025. Ahí está el correo de alerta.

**5.** Enciende la base y pulsa **Trigger** otra vez:

```powershell
docker start vm1-datos-postgres-1
```

- [ ] Capturas del paso rojo, de los logs, del correo y de la recuperación en verde.

La parte de Infraestructura ya hizo esta demostración en las tres máquinas. [Así debe verse](../como-se-realizo.md#fase-7-demostración-de-una-falla).

## Tarea 10: recibe las alertas en un correo real

Hasta ahora las alertas solo llegan al buzón de pruebas. **Todavía no hemos probado el envío por Gmail.**

1. Crea una [contraseña de aplicación de Google](https://support.google.com/accounts/answer/185833). No sirve tu clave normal, y necesitas tener activada la verificación en dos pasos.
2. Cambia estas líneas en tu `.env`:

```text
CORREOS_ALERTA=correo1@gmail.com,correo2@gmail.com
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_USER=tu_correo@gmail.com
SMTP_PASSWORD=la_contraseña_de_aplicacion_sin_espacios
SMTP_SIN_CIFRADO=false
```

3. Aplica el cambio y repite la Tarea 9:

```powershell
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d
```

- [ ] Llega el correo. Revisa también la carpeta de spam.

## Tarea 11: demuestra que corre solo

La hora está en `HORARIO_RETRAIN`, dentro de `.env`:

| Valor | Significa |
|---|---|
| `0 3 * * *` | Todos los días a las 3:00 |
| `0 * * * *` | Cada hora |
| `*/10 * * * *` | Cada 10 minutos, útil para demostrarlo |

- [ ] Ponlo cada 10 minutos, aplica el cambio con el `up -d` de la Tarea 10 y espera dos ejecuciones sin tocar nada.
- [ ] Captura del historial con varias barras.
- [ ] Vuelve a poner `0 3 * * *`.

## Lista de entrega

- [ ] Capturas de las Tareas 2, 3, 8, 9 y 11
- [ ] Cuatro pruebas de la API en verde
- [ ] Página mejorada
- [ ] Cuaderno 03 propio, de 20 líneas como máximo
- [ ] Una línea en `CHANGELOG.md` por cada cambio
- [ ] Pull request revisado y unido a `main`

## Preguntas que te pueden hacer

- **¿Qué diferencia hay entre concurrencia y paralelismo?** Concurrencia es atender muchas solicitudes, aunque sea por turnos. Paralelismo es ejecutar varias tareas al mismo tiempo, en varios núcleos.
- **¿Por qué FastAPI?** Atiende bien muchas solicitudes a la vez y trae Swagger, la página de pruebas.
- **¿Qué es un DAG?** Pasos en orden que nunca vuelven atrás. Si uno falla, los siguientes no se ejecutan.
- **¿Qué diferencia hay entre el DAG y el pipeline?** El pipeline prepara los datos y entrena. El DAG coordina todo: verifica la infraestructura, llama al pipeline y avisa si algo falla.
- **¿Para qué sirve MLflow?** Guarda cada modelo con su RMSE y sabe cuál está en producción.
- **¿Qué pasa si el modelo nuevo es peor?** Queda guardado en MLflow, pero la página sigue usando el anterior.

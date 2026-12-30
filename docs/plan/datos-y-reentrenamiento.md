# Plan de Datos y reentrenamiento

**Responsable:** [Alex](https://github.com/kennypallchizaca-coder)

Tu objetivo es demostrar que el sistema **aprende de datos nuevos y solo cambia el modelo cuando mejora**. El código base ya funciona: tu trabajo es entenderlo, demostrarlo, mejorarlo y explicarlo.

**Antes de empezar**, completa el [Paso 0](README.md#paso-0-preparar-tu-pc-todos) y crea tu rama:

```powershell
git switch -c datos
```

## Los archivos que son tuyos

| Archivo | Qué hace |
|---|---|
| `base_datos/01_esquema.sql` | Crea las tablas `productos` y `ventas` |
| `servicio_retrain/herramientas/cargar_csv.py` | Pasa un CSV a PostgreSQL |
| `servicio_retrain/app/pipeline/carga.py` | Paso A: lee las ventas de la base |
| `servicio_retrain/app/pipeline/preprocesamiento.py` | Paso B: crea las variables y separa por fecha |
| `servicio_retrain/app/pipeline/entrenamiento.py` | Paso C: entrena el Random Forest |
| `servicio_retrain/app/pipeline/evaluacion.py` | Paso D: calcula el RMSE y decide |
| `servicio_retrain/app/pipeline/deploy.py` | Paso E: guarda el modelo y lo despliega |
| `servicio_retrain/app/pipeline/flujo.py` | Une los cinco pasos y escribe los logs |
| `notebooks/01_exploratorio.ipynb` y `02_entrenamiento.ipynb` | Tus cuadernos |

## Tarea 1: entiende los datos

Entra a la base de datos:

```powershell
docker exec -it vm1-datos-postgres-1 psql -U mlops -d retail
```

Ejecuta una por una estas consultas y sal con `\q`:

```sql
SELECT count(*) FROM ventas;
SELECT * FROM productos;
SELECT min(fecha), max(fecha) FROM ventas;
SELECT p.nombre, round(avg(v.unidades), 1) AS promedio
FROM ventas v JOIN productos p ON p.id = v.producto_id
GROUP BY p.nombre ORDER BY promedio DESC;
```

- [ ] Sabes cuántas filas hay (3200), de qué fechas (del 1 de enero de 2025 al 4 de febrero de 2026) y qué producto se vende más.
- [ ] Tienes una captura de la última consulta.

## Tarea 2: lee el pipeline en los logs

En una ventana de PowerShell deja abiertos los registros:

```powershell
docker logs -f vm2-retrain-api-retrain-1
```

En http://localhost:8001/docs ejecuta `POST /retrain`. Verás pasar los pasos `[A]` a `[E]`. Abre los archivos de la tabla de arriba en ese mismo orden y ubica la línea que escribe cada mensaje.

- [ ] Puedes explicar qué hace cada paso sin leer.
- [ ] Tienes una captura de los logs.

## Tarea 3: demuestra cuándo NO se despliega

En `POST /retrain`, cambia el cuerpo por este, que entrena un modelo muy malo:

```json
{"n_estimators": 1, "max_depth": 1}
```

Debe responder `"desplegado": false`. El RMSE nuevo ronda 112 y el del modelo en producción es 74,34. En los logs aparece `[E] NO MEJORA: se mantiene la version ...`.

- [ ] Captura de la respuesta.
- [ ] En http://localhost:5000 ves la versión nueva guardada, pero la etiqueta `produccion` sigue en la anterior.

## Tarea 4: demuestra cuándo SÍ se despliega

`ventas_nuevas.csv` trae 240 días más, en los que la demanda sube un 60 %. El modelo viejo no conoce ese cambio.

**1.** Captura el reporte de http://localhost:8000 como "antes".

**2.** Carga las ventas nuevas:

```powershell
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml exec api-retrain python -m herramientas.cargar_csv /datos/ventas_nuevas.csv
```

Debe responder `Cargadas 1920 filas. La tabla ventas tiene ahora 5120`.

**3.** Ejecuta `POST /retrain` con los valores normales:

```json
{"n_estimators": 200, "max_depth": 12}
```

**4.** Compara con lo esperado:

| | RMSE |
|---|---|
| Modelo viejo, medido con las ventas recientes | alrededor de 124 |
| Modelo nuevo, con las mismas ventas | alrededor de 49 |

Debe responder `"desplegado": true`.

**5.** Genera otra vez el reporte. Debe cambiar la versión del modelo y la fecha de los datos.

- [ ] Capturas de antes, de la respuesta y de después.
- [ ] Puedes explicar por qué el modelo viejo pasó de 74 a 124 sin haber cambiado: **cambiaron los datos**. Eso es degradarse.

## Tarea 5: mejora el modelo

Prueba varias combinaciones en `POST /retrain` y anota el RMSE de cada una. MLflow guarda cada intento y permite compararlos.

Con las ventas del CSV original se midió esto:

| Árboles | Profundidad | RMSE |
|---|---|---|
| 200 | 12 (valor actual) | 74,34 |
| 50 | 12 | 75,11 |
| 200 | 4 | 70,03 |
| 50 | 4 | 69,96 |

Con las ventas nuevas incluidas, bajar la profundidad de 12 a 4 llevó el RMSE de 49,3 a 37,5. Es decir, **los árboles menos profundos funcionan mejor aquí**: los profundos memorizan detalles que no se repiten.

- [ ] Prueba al menos cuatro combinaciones más, por ejemplo profundidad 3, 5, 6 y 8.
- [ ] Si confirmas una mejor, cambia el valor por defecto en **dos** lugares: `max_depth` en `servicio_retrain/app/main.py` y en `servicio_retrain/app/pipeline/entrenamiento.py`.
- [ ] Reconstruye el servicio y vuelve a entrenar:

```powershell
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d --build
```

Una advertencia para la defensa: si eliges la combinación mirando siempre el mismo período de prueba, el RMSE final sale algo optimista. Lo correcto es confirmarla con ventas que no usaste para elegir.

## Tarea 6: agrega una prueba automática

Ya hay tres pruebas en `servicio_retrain/tests/test_pipeline.py`. Agrega esta al final:

```python
def test_la_situacion_actual_es_el_ultimo_dia_de_cada_producto():
    a = ventas_ejemplo()
    ventas = pd.concat([a, a.assign(producto="B")])
    actual = prep.situacion_actual(ventas)
    assert sorted(actual["producto"]) == ["A", "B"]
    assert (actual["fecha"] == a["fecha"].max()).all()
```

Con el entorno `.venv` activado:

```powershell
cd servicio_retrain
python -m pytest
cd ..
```

- [ ] Responde `4 passed`.

## Tarea 7: haz tuyos los cuadernos 01 y 02

```powershell
jupyter lab
```

**Cuaderno 01, exploratorio.** El actual solo muestra promedios y un gráfico por mes. Agrega, con una conclusión escrita debajo de cada punto:

- [ ] Celdas vacías y duplicados: `ventas.isna().sum()`.
- [ ] Ventas por día de la semana. ¿Se vende más el fin de semana?
- [ ] Efecto de la promoción: promedio con promoción y sin ella.
- [ ] Efecto de diciembre.
- [ ] Un párrafo final: qué variables parecen útiles para predecir y por qué.

**Cuaderno 02, entrenamiento:**

- [ ] Explica por qué se separa por fecha y no al azar: para no entrenar con el futuro.
- [ ] Incluye tu tabla de combinaciones de la Tarea 5.
- [ ] Compara con una regla simple: predecir que se venderá lo mismo que en los últimos 7 días. Si el modelo no le gana, no vale la pena.
- [ ] Grafica la predicción contra el valor real.
- [ ] Registra los experimentos en MLflow, que el profesor pide como buena práctica.
- [ ] Ejecuta todo de arriba abajo con **Kernel > Restart Kernel and Run All Cells**.

El cuaderno 02 guarda `modelo.joblib`, que usa el cuaderno 03, de la parte de Predicción. Ese archivo no se sube a Git: cada uno lo genera en su PC.

## Tarea 8: datos reales

El profesor quiere dos o tres meses de ventas de una empresa. El CSV necesita estas columnas:

| Columna | Ejemplo | Regla |
|---|---|---|
| `fecha` | 2026-10-01 | Año-mes-día |
| `producto` | Aceite de oliva | Siempre escrito igual |
| `categoria` | Alimentos | Una por producto |
| `precio` | 8.50 | Con punto decimal |
| `promocion` | 0 | 0 = no, 1 = sí |
| `unidades` | 42 | Número entero, sin negativos |

- [ ] **Una fila por producto y día, también los días con cero ventas.** Si faltan días, las sumas de 7 y 28 días salen mal.
- [ ] Sin nombres de clientes ni otros datos personales.
- [ ] Con permiso de la empresa. No subas el archivo al repositorio, que es público: agrega su nombre a `.gitignore`.
- [ ] Ten en cuenta que se pierden los primeros 27 días de cada producto y los últimos 7, y que con tres meses el modelo no puede aprender el efecto de cada mes.

Los datos reales no deben mezclarse con los inventados. Este es el único caso en que se borra la base, y **se pierde todo lo cargado**:

```powershell
docker compose --env-file .env -f infra/vm1-datos/compose.yaml down -v
docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
```

Guarda tu archivo en `datos/`, cárgalo como en la Tarea 4 y vuelve a entrenar. Avisa a quien lleva Predicción, porque cambian los productos.

## Tarea 9: explicabilidad (después de la clase)

Con quien lleva Predicción, acuerden qué devuelve la explicación. Propuesta: el producto, el stock recomendado y las tres variables que más influyeron, con su efecto en unidades.

- [ ] Aplica en el cuaderno 02 el método que enseñe el profesor.
- [ ] Explica un producto que se vende mucho y uno que se vende poco.
- [ ] Pasa el cálculo a una función para que la use la API de predicción.

## Lista de entrega

- [ ] Capturas de las Tareas 1 a 4
- [ ] Tabla de combinaciones y valor por defecto actualizado
- [ ] Cuatro pruebas en verde
- [ ] Cuadernos 01 y 02 propios, con conclusiones escritas
- [ ] Una línea en `CHANGELOG.md` por cada cambio
- [ ] Pull request revisado y unido a `main`

## Preguntas que te pueden hacer

- **¿Qué es el RMSE?** El tamaño típico del error, en unidades vendidas. Castiga más los errores grandes. Más bajo es mejor.
- **¿Qué predice el modelo?** Cuántas unidades se venderán en los próximos 7 días.
- **¿Qué es que un modelo se degrade?** Que su error suba porque los datos cambiaron.
- **¿Por qué se exige mejorar al menos un 1 %?** Para no cambiar el modelo por diferencias mínimas.
- **¿Por qué se comparan los dos modelos con las mismas ventas?** Para que la comparación sea justa.
- **¿Por qué quedan 7 días libres entre entrenamiento y prueba?** Porque el objetivo suma los 7 días siguientes. Sin ese hueco, el modelo vería parte de la respuesta.

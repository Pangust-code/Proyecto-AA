# Plan de trabajo del equipo

La infraestructura ya está hecha y probada. Falta trabajar el modelo, los datos, los cuadernos, las pruebas y la explicación. Cada persona tiene su plan completo:

| Quién | Parte | Estado | Plan |
|---|---|---|---|
| [Daniel Guanga](https://github.com/Pangust-code) | **Infraestructura:** Docker, máquinas virtuales, GNS3 y demostración de falla | Terminado, queda integrar | [Ver plan](infraestructura.md) |
| [Alex Pallchizaca](https://github.com/kennypallchizaca-coder) | **Datos:** PostgreSQL, reentrenamiento y cuadernos 01 y 02 | Por hacer | [Ver plan](datos-y-reentrenamiento.md) |
| [Cynthia Ramon](https://github.com/CinthyLu) | **Predicción:** API, página web, MLflow, Airflow y cuaderno 03 | Por hacer | [Ver plan](prediccion-web-y-airflow.md) |

El reparto se puede cambiar. Para intercambiar partes, cambien los nombres en esta tabla y en la línea **Responsable** de cada plan: el resto habla de Infraestructura, Datos y Predicción, no de personas.

El profesor habló de equipos de cuatro. Como son tres, Predicción también lleva Airflow, que está separado en la Parte B de su plan.

## Qué pide el profesor

| Requisito | Quién | Estado |
|---|---|---|
| Datos en PostgreSQL y ya no en un CSV | Datos | El código funciona, con ventas inventadas |
| API de retrain: carga, preprocesamiento, entrenamiento, RMSE y despliegue solo si mejora | Datos | Funciona; falta demostrar la mejora |
| API de predicción y página web con el stock de cada producto | Predicción | Funciona; faltan pruebas automáticas |
| Almacén de modelos separado (MLflow) | Predicción | Funciona |
| Airflow con cuatro pasos, historial y alerta por correo | Predicción | Funciona; el correo solo se probó con el buzón de pruebas |
| Servidores separados, unidos con GNS3 | Infraestructura | Terminado |
| Tres cuadernos: exploratorio, entrenamiento y predicción | Datos y Predicción | Hay una versión mínima; falta hacerlos propios |
| Dos predicciones que den resultados distintos | Predicción | El ejemplo está en el cuaderno 03 |
| Repositorio sin los resultados de las celdas, con README y Changelog al día | Todos | Configurado; cada uno debe ejecutar `nbstripout --install` |
| Explicabilidad y botón "Explicar" | Datos y Predicción | Después de la clase sobre el tema |
| Datos reales de una empresa, dos o tres meses | Todos | Por conseguir |

Los cuadernos y la explicabilidad son la práctica de Random Forest, que vale 10 puntos y se defiende con preguntas. El sistema completo es la base del proyecto final.

## Paso 0: preparar tu PC (todos)

No necesitas las máquinas virtuales. Todo corre en tu PC con Docker.

**1. Instala** [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/), [Git](https://git-scm.com/downloads) y [Python 3.12](https://www.python.org/downloads/). Abre Docker Desktop y espera a que termine de arrancar.

**2. Consigue permiso para subir cambios.** Pídeselo al dueño del repositorio. Si no te agrega, pulsa **Fork** en GitHub y clona tu propia copia.

**3. Descarga el proyecto.** Abre PowerShell:

```powershell
git clone https://github.com/Pangust-code/Proyecto-AA.git
cd Proyecto-AA\stock-mlops
```

Todos los comandos de los planes se ejecutan dentro de `stock-mlops`, y las rutas de los archivos parten de ahí.

**4. Crea tu archivo de claves.** Estos comandos copian la plantilla y generan claves nuevas:

```powershell
if (!(Test-Path .env)) { copy .env.example .env }
function Clave { [guid]::NewGuid().ToString("N") }
(Get-Content .env) | ForEach-Object { if ($_ -match '^(\w+)=cambia_') { $n = $Matches[1]; if ($n -like '*JWT*') { "$n=$(Clave)$(Clave)" } else { "$n=$(Clave)" } } else { $_ } } | Set-Content .env -Encoding ascii
Select-String "cambia_" .env
```

La última línea no debe mostrar nada. El archivo `.env` es solo tuyo: no lo subas ni lo envíes por chat.

**5. Enciende el sistema.** La primera vez descarga varios GB:

```powershell
docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
docker compose --env-file .env -f infra/vm3-prediccion/compose.yaml up -d --build
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d --build
docker ps --format "table {{.Names}}\t{{.Status}}"
```

Deben aparecer seis contenedores: postgres, mlflow, api-prediccion, api-retrain, airflow y mailpit.

**6. Carga las ventas:**

```powershell
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml exec api-retrain python -m herramientas.cargar_csv /datos/ventas.csv
```

Debe responder `Cargadas 3200 filas`.

**7. Entrena el primer modelo.** Abre http://localhost:8001/docs:

1. En `GET /verificar`, pulsa **Try it out** y **Execute**. Las tres conexiones deben decir `ok`.
2. En `POST /retrain`, pulsa **Try it out**, escribe en `x-api-key` el valor de `API_KEY` de tu `.env` y pulsa **Execute**.
3. Debe responder `"desplegado": true`.

**8. Comprueba el resultado.** Abre http://localhost:8000 y pulsa **Generar reporte**. Si ves la tabla de productos, tu PC está lista.

**9. Prepara Python para los cuadernos y las pruebas:**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r notebooks/requirements.txt -r servicio_retrain/requirements.txt
nbstripout --install
```

Si PowerShell no deja activar el entorno, ejecuta `Set-ExecutionPolicy -Scope Process RemoteSigned` y repite la segunda línea.

## Cómo subir tu trabajo sin pisar el de otros

Trabaja siempre en una rama propia. Cambia `mi-parte` por un nombre corto, como `datos` o `prediccion`:

```powershell
git switch main
git pull
git switch -c mi-parte
# ... haces tus cambios ...
git status
git add .
git commit -m "Explica en una frase qué cambiaste"
git push -u origin mi-parte
```

Luego abre el repositorio en GitHub, pulsa **Compare & pull request** y pide a otra persona que lo revise antes de unirlo a `main`.

`git add .` solo agrega lo que está en la carpeta donde te encuentras. Antes de cada `git add`, mira `git status`: no deben aparecer `.env`, claves ni datos privados de una empresa. **El repositorio es público.** Si consiguen datos reales, no los suban sin permiso escrito de la empresa.

## Orden de trabajo

| Etapa | Infraestructura | Datos | Predicción |
|---|---|---|---|
| 1. Preparar | Ayuda con el Paso 0 | Paso 0 | Paso 0 |
| 2. Demostrar | Ya terminó la falla | Cuándo se despliega y cuándo no | Predicciones distintas y Airflow |
| 3. Mejorar | Revisa los pull requests | Ajusta el modelo; cuadernos 01 y 02 | Pruebas de la API; cuaderno 03 |
| 4. Explicar | Revisa los textos | Calcula la explicación | Botón "Explicar" en la página |
| 5. Integrar | Pasa todo a las tres máquinas | Repite la demostración allí | Repite la demostración allí |
| 6. Ensayar | Todos presentan su parte y contestan preguntas de las otras dos | | |

Datos y Predicción pueden avanzar a la vez. Solo dependen entre sí en dos puntos:

- **Si Datos cambia las columnas del modelo**, avisa a Predicción, porque la API de predicción y el DAG reciben las mismas columnas.
- **El botón "Explicar"** necesita que las dos partes acuerden antes qué datos devuelve.

## Apagar y volver a encender

```powershell
docker stop $(docker ps -q --filter "name=vm")
```

Para encender, repite los tres comandos `up -d` del Paso 0. Los datos y los modelos se conservan. **No uses `down -v`**: borra la base de datos o los modelos.

## Si algo falla

| Síntoma | Qué hacer |
|---|---|
| `docker` no responde | Abre Docker Desktop y espera a que arranque |
| `/verificar` dice error | Mira con `docker ps` cuál contenedor falta y enciéndelo |
| `/retrain` responde 401 | La `x-api-key` no es la `API_KEY` de tu `.env` |
| `/retrain` responde 409 | Ya hay un reentrenamiento en curso: espera |
| La página dice que no hay modelo | Falta ejecutar `/retrain` por primera vez |
| Cambiaste la clave de PostgreSQL y ya no entra | La clave se fija la primera vez. Vuelve a poner la anterior |
| Otro error | Lee los registros: `docker logs vm2-retrain-api-retrain-1 --tail 50` |

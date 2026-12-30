"""Pipeline completo: carga -> preprocesamiento -> train -> evaluacion -> deploy."""
import logging

from app.pipeline import carga, deploy, entrenamiento, evaluacion, preprocesamiento as prep

log = logging.getLogger("retrain")


def ejecutar_retrain(n_estimators: int, max_depth: int | None) -> dict:
    log.info("[A] Extrayendo datos de PostgreSQL...")
    ventas = carga.cargar_ventas()
    log.info("[A] Datos extraidos: %d filas, %d productos", len(ventas), ventas["producto"].nunique())

    log.info("[B] Preprocesando...")
    datos = prep.crear_caracteristicas(ventas)
    entrenamiento_, prueba = prep.separar_por_fecha(datos)
    log.info("[B] Listo: %d columnas, %d filas de entrenamiento, %d de prueba",
             len(prep.COLUMNAS), len(entrenamiento_), len(prueba))

    log.info("[C] Entrenando Random Forest (%d arboles)...", n_estimators)
    nuevo = entrenamiento.entrenar(entrenamiento_, n_estimators, max_depth)

    log.info("[D] Evaluando...")
    rmse_nuevo = evaluacion.calcular_rmse(nuevo, prueba)
    actual, version_actual = deploy.cargar_modelo_actual()
    # Los dos modelos se miden con LOS MISMOS datos recientes: comparacion justa.
    rmse_actual = evaluacion.calcular_rmse(actual, prueba) if actual is not None else None
    log.info("[D] RMSE nuevo=%.3f | RMSE en produccion=%s", rmse_nuevo,
             "ninguno" if rmse_actual is None else f"{rmse_actual:.3f}")

    metricas = {"rmse": rmse_nuevo}
    if rmse_actual is not None:
        metricas["rmse_produccion"] = rmse_actual
    version = deploy.registrar(
        nuevo, {"n_estimators": n_estimators, "max_depth": max_depth,
                "filas_entrenamiento": len(entrenamiento_)},
        metricas, prueba[prep.COLUMNAS].head(2),
        prep.situacion_actual(ventas).astype({"fecha": str}))

    desplegado = evaluacion.hay_que_desplegar(rmse_nuevo, rmse_actual)
    if desplegado:
        deploy.desplegar(version)
        log.info("[E] MEJORA: version %s desplegada en produccion", version)
    else:
        log.info("[E] NO MEJORA: se mantiene la version %s", version_actual)
    return {"desplegado": desplegado, "version_nueva": version,
            "version_produccion": version if desplegado else version_actual,
            "rmse_nuevo": rmse_nuevo, "rmse_anterior": rmse_actual}

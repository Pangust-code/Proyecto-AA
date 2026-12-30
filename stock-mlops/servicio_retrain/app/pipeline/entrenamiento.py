"""Paso C: entrenar el Random Forest."""
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from app.pipeline.preprocesamiento import CATEGORICAS, COLUMNAS, OBJETIVO


def entrenar(datos, n_estimators: int = 200, max_depth: int | None = 12) -> Pipeline:
    # El codificador viaja DENTRO del modelo: prediccion recibe los mismos datos crudos.
    modelo = Pipeline([
        ("codificar", ColumnTransformer(
            [("categorias", OneHotEncoder(handle_unknown="ignore"), CATEGORICAS)],
            remainder="passthrough")),
        ("bosque", RandomForestRegressor(
            n_estimators=n_estimators, max_depth=max_depth,
            min_samples_leaf=2, random_state=42, n_jobs=-1)),
    ])
    return modelo.fit(datos[COLUMNAS], datos[OBJETIVO])

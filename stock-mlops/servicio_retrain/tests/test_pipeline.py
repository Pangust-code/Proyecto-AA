import pandas as pd

from app.pipeline import evaluacion, preprocesamiento as prep


def ventas_ejemplo(dias=100):
    fechas = pd.date_range("2026-01-01", periods=dias)
    return pd.DataFrame({"fecha": fechas, "producto": "A", "categoria": "X", "precio": 1.0,
                         "promocion": 0, "unidades": range(dias)})


def test_despliega_solo_si_mejora():
    assert evaluacion.hay_que_desplegar(10.0, None)
    assert evaluacion.hay_que_desplegar(9.0, 10.0)
    assert not evaluacion.hay_que_desplegar(10.0, 10.0)
    assert not evaluacion.hay_que_desplegar(9.9999999, 10.0)
    assert not evaluacion.hay_que_desplegar(11.0, 10.0)


def test_objetivo_es_la_suma_de_los_siete_dias_siguientes():
    primera = prep.crear_caracteristicas(ventas_ejemplo()).iloc[0]  # dia 27 (el 28vo)
    assert primera["ventas_7d"] == sum(range(21, 28))
    assert primera[prep.OBJETIVO] == sum(range(28, 35))


def test_no_hay_fuga_entre_entrenamiento_y_prueba():
    entrenamiento, prueba = prep.separar_por_fecha(prep.crear_caracteristicas(ventas_ejemplo()))
    assert entrenamiento["fecha"].max() + pd.Timedelta(days=prep.HORIZONTE) < prueba["fecha"].min()

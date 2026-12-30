<img src="docs/logo-ups.png" alt="Universidad Politécnica Salesiana, Ecuador" width="380">

# Proyecto AA: predicción de stock con reentrenamiento automático

El sistema predice cuántas unidades de cada producto conviene tener, vuelve a entrenar el modelo solo y lo cambia únicamente cuando mejora. Funciona en una sola PC con Docker y también repartido en tres máquinas virtuales unidas con GNS3.

**Integrantes:** Daniel Guanga, Alex Pallchizaca y Cynthia Ramon.

## Por dónde empezar

| Quiero... | Documento |
|---|---|
| Saber qué me toca hacer | [Plan de trabajo del equipo](docs/plan/README.md) |
| Ver cómo se montó todo, con capturas | [Cómo se realizó](docs/como-se-realizo.md) |
| Leer el informe para entregar (Word, APA 7) | [Informe del montaje](docs/Informe%20del%20montaje.docx) |
| Encenderlo ya en mi PC | [Arranque rápido](stock-mlops/README.md) |
| Ver qué cambió | [Changelog](stock-mlops/CHANGELOG.md) |

Las ventas incluidas son **inventadas**: sirven para probar el sistema, no describen un negocio real.

## Qué hay en cada carpeta

| Carpeta | Contenido |
|---|---|
| [`stock-mlops`](stock-mlops/README.md) | El código: APIs, página web, Airflow, base de datos y cuadernos |
| [`docs`](docs/) | El informe, la guía del montaje con capturas y el plan de cada integrante |
| [`GNS3`](GNS3/README.md) | El dibujo de la red con las tres máquinas |
| [`Ubuntu`](Ubuntu/README.md) | De dónde descargar la imagen de Ubuntu Server que usamos |

Es un montaje de laboratorio, pensado para practicar. No lo expongas a internet.

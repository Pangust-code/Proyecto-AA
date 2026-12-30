# Plan de Infraestructura: Docker, máquinas virtuales y GNS3

**Responsable:** [Daniel](https://github.com/Pangust-code)

**Tu parte está terminada.** Queda ayudar a los demás a arrancar, pasar su trabajo a las tres máquinas y presentar.

## Lo que ya está hecho

- [x] Sistema completo en una sola PC con Docker
- [x] Tres máquinas Ubuntu Server en VirtualBox
- [x] Red en GNS3 con un hub y salida a Windows por el nodo Cloud
- [x] Un servicio en cada máquina
- [x] Airflow con los cuatro pasos en verde
- [x] Demostración de una falla: paso en rojo, correo de alerta y recuperación
- [x] [Guía completa del montaje](../como-se-realizo.md) con capturas

## Lo que falta

### 1. Ayudar con el Paso 0

- [ ] Da permiso a tus compañeros: en GitHub, **Settings > Collaborators > Add people**. Si prefieres no agregarlos, que usen **Fork**.
- [ ] Comprueba que a cada uno le abra http://localhost:8000 con la tabla de productos.

### 2. Pasar el trabajo del equipo a las máquinas

Hazlo cuando los cambios ya estén unidos a `main`. **Todavía no hemos probado este procedimiento**, así que hazlo unos días antes de presentar. Antes, apaga las tres máquinas y crea en VirtualBox una instantánea de cada una, para poder volver atrás.

En cada máquina, descarga el repositorio y reutiliza las claves que ya tenía:

```bash
git clone https://github.com/Pangust-code/Proyecto-AA.git ~/proyecto-aa
cp ~/stock-mlops/.env ~/proyecto-aa/stock-mlops/.env
cd ~/proyecto-aa/stock-mlops
```

Después enciende cada servicio desde la carpeta nueva, en este orden:

```bash
# En vm1-datos
sudo docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
# En vm3-prediccion
sudo docker compose --env-file .env -f infra/vm3-prediccion/compose.yaml up -d --build
# En vm2-retrain
sudo docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d --build
```

La base y los modelos deberían conservarse, porque Docker los guarda fuera de la carpeta del proyecto. Para las siguientes actualizaciones basta con `git pull` y repetir el `up`.

- [ ] Desde vm2, `curl http://localhost:8001/verificar` responde `ok` en las tres conexiones.
- [ ] La página abre en http://192.168.50.30:8000.
- [ ] **Trigger** en Airflow deja los cuatro pasos en verde.

### 3. Preparar la presentación

- [ ] El día anterior, enciende todo siguiendo [Encender y apagar el sistema](../como-se-realizo.md#encender-y-apagar-el-sistema).
- [ ] Prueba también el [túnel SSH](../como-se-realizo.md#52-túnel-ssh-el-camino-alternativo), por si el Cloud falla.
- [ ] Ten a mano las capturas, por si algo no enciende.

### 4. Opcional: repartir las máquinas en dos PC

El profesor lo propuso como un paso más. Pon vm2 en una PC, y vm1 y vm3 en la otra. En cada GNS3, une el hub a un nodo **Cloud** con la tarjeta Ethernet física, y conecta las PC por cable. No lo hemos probado.

## Preguntas que te pueden hacer

- **¿Por qué tres servidores?** Para aislar: si se cae el de reentrenamiento, la predicción sigue atendiendo con el último modelo.
- **¿Qué diferencia hay entre un simulador y un emulador?** Packet Tracer imita el comportamiento de los equipos. GNS3 conecta máquinas y sistemas reales.
- **¿Qué diferencia hay entre hub y switch?** El switch aprende en qué puerto está cada máquina. El hub envía todo a todos.
- **¿Por qué cada máquina tiene dos tarjetas?** Una da internet y SSH, y la otra es la red del laboratorio.
- **¿Qué fue lo más difícil?** El puerto UDP 10012, que NVIDIA ocupaba, y el Cloud, que necesitó Npcap 1.90 y un hub.

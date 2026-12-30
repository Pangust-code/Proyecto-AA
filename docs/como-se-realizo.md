# Cómo se realizó el montaje, paso a paso

Trabajo hecho el 29 y 30 de diciembre de 2026. Esta guía permite repetirlo desde cero: Docker, tres máquinas virtuales, una red en GNS3 y el reentrenamiento automático con Airflow.

**Si solo vas a trabajar en el código, no necesitas las máquinas virtuales.** Haz la Fase 1 y sigue con [tu plan de trabajo](plan/README.md).

> **Para no repetir los problemas que ya resolvimos**, aplica esto desde el principio:
> 1. En GNS3, cambia el rango de puertos UDP a 30000-31000 ([3.4](#34-primer-problema-vm3-no-respondía)).
> 2. Conecta las máquinas a un **Ethernet hub**, no a un switch ([5.3](#53-solución-del-nodo-cloud)).
> 3. Instala Npcap 1.90 y crea el valor `SendToRxAdapters` ([5.3](#53-solución-del-nodo-cloud)).
> 4. Después de copiar el proyecto con `scp`, corrige los permisos ([4.3](#43-problema-la-base-de-datos-se-reiniciaba)).
> 5. Apaga siempre las máquinas con `sudo poweroff` ([3.5](#35-segundo-problema-vm3-no-encendía)).

## Resumen

El objetivo fue montar el sistema que el profesor explicó en clase: un modelo de Machine Learning que predice el stock de cada producto, se vuelve a entrenar solo y se reparte en tres servidores conectados por una red de GNS3. **El sistema funciona completo en las tres máquinas virtuales, se abre directamente desde Windows y avisa por correo cuando un servidor falla.**

| Parte                                       | Estado | Cómo lo comprobamos                                                            |
|-------------------------------------------------|------------|----------------------------------------------------------------------------------|
| Sistema completo en una sola PC                 | Funciona   | Las tres conexiones en ok y el modelo v1 desplegado                              |
| Tres servidores Ubuntu en GNS3                  | Funciona   | ping entre máquinas con 0 % de pérdida                                           |
| Servicios repartidos en las tres máquinas       | Funciona   | 3200 ventas cargadas y modelo v1 desplegado, con RMSE de 74,34                   |
| Página web abierta desde Windows                | Funciona   | Se abre en 192.168.50.30:8000 por el nodo Cloud de GNS3                          |
| Reentrenamiento automático con Airflow          | Funciona   | Los cuatro pasos de dag_retrain en verde                                         |
| Demostración de una falla con alerta por correo | Funciona   | Apagamos la base de datos: paso en rojo, correo recibido y recuperación en verde |
| Demostración de un modelo que mejora            | Pendiente  | Falta hacerla                                                                   |

**Las ventas son inventadas.** Sirven para probar el sistema, pero las predicciones no describen un negocio real.

### Contenido

- [Qué se construyó](#qué-se-construyó)
- [Fase 1: todo el sistema en una sola PC](#fase-1-todo-el-sistema-en-una-sola-pc)
- [Fase 2: las tres máquinas virtuales](#fase-2-las-tres-máquinas-virtuales)
- [Fase 3: la red en GNS3](#fase-3-la-red-en-gns3)
- [Fase 4: un servicio en cada máquina](#fase-4-un-servicio-en-cada-máquina)
- [Fase 5: entrar desde Windows](#fase-5-entrar-desde-windows)
- [Fase 6: reentrenamiento automático con Airflow](#fase-6-reentrenamiento-automático-con-airflow)
- [Fase 7: demostración de una falla](#fase-7-demostración-de-una-falla)
- [Problemas encontrados y soluciones](#problemas-encontrados-y-soluciones)
- [Encender y apagar el sistema](#encender-y-apagar-el-sistema)
- [Lo que falta](#lo-que-falta)

## Qué se construyó

El sistema tiene dos servicios, uno para reentrenar (Retrain) y otro para predecir, y Airflow automatiza el proceso.

```mermaid
flowchart LR
    BD[("vm1-datos<br/>PostgreSQL")]
    RE["vm2-retrain<br/>API de retrain + Airflow"]
    ST[("vm3-prediccion<br/>MLflow: modelos")]
    PR["vm3-prediccion<br/>API de predicción + web"]
    US(["Usuario en Windows"])
    BD -- ventas --> RE
    RE -- modelo nuevo --> ST
    ST -- modelo en producción --> PR
    US -- pide el reporte --> PR
```

Cada parte quedó en su propio servidor:

| Máquina    | IP en GNS3 | Qué contiene                                             | Puertos       |
|----------------|----------------|--------------------------------------------------------------|-------------------|
| vm1-datos      | 192.168.50.10  | PostgreSQL, la base de datos con las ventas                  | 5432              |
| vm2-retrain    | 192.168.50.20  | API de reentrenamiento, Airflow y Mailpit (buzón de pruebas) | 8001, 8080 y 8025 |
| vm3-prediccion | 192.168.50.30  | API de predicción, página web y MLflow (almacén de modelos)  | 8000 y 5000       |

### Cómo trabaja el reentrenamiento

1.  **Carga:** vm2 lee las ventas desde PostgreSQL, en vm1.

2.  **Preprocesamiento:** calcula, por producto, lo vendido en los últimos 7 y 28 días, y separa los datos por fecha.

3.  **Entrenamiento:** entrena un Random Forest que estima las unidades que se venderán en los próximos 7 días.

4.  **Evaluación:** mide el RMSE, que es el error del modelo. Mientras más bajo, mejor.

5.  **Despliegue:** el modelo nuevo se guarda siempre en MLflow, pero solo pasa a producción si baja el error más de 1 %. El primero se despliega siempre, porque no hay otro con qué compararlo.

### Programas usados

| Programa           | Versión | Para qué lo usamos                           |
|------------------------|-------------|------------------------------------------------|
| Docker en Windows      | 29.9.3      | Probar todo el sistema en una sola PC          |
| VirtualBox             | No la anotamos | Crear las tres máquinas virtuales              |
| Ubuntu Server          | 26.04.1 LTS | Sistema operativo de cada máquina              |
| Docker en las máquinas | 29.10.2     | Ejecutar los servicios de cada servidor        |
| GNS3                   | 2.2.64      | Unir las máquinas en una red virtual           |
| Npcap                  | 1.90        | Conectar GNS3 con la tarjeta de red de Windows |
| Airflow                | 3.4.1       | Automatizar el reentrenamiento                 |

La PC tiene 32 GB de RAM y al empezar tenía 137 GB libres.

## Fase 1: todo el sistema en una sola PC

Primero probamos el proyecto en Windows, sin máquinas virtuales. Así, si después algo fallaba en GNS3, sabríamos que el problema era la red y no el código.

### 1.1 Comprobar Docker

```powershell
docker --version
docker compose version
docker run --rm hello-world
```

El último comando respondió **Hello from Docker!**, señal de que la instalación estaba bien.

### 1.2 Preparar el proyecto y las claves

El proyecto se descarga de GitHub y se crea el archivo `.env`, donde van las direcciones y las claves. Las claves no se buscan en ningún sitio: son nuevas y las genera PowerShell. (El primer día usamos un archivo .zip, porque el proyecto aún no estaba en GitHub.)

```powershell
git clone https://github.com/Pangust-code/Proyecto-AA.git
cd Proyecto-AA
if (!(Test-Path .env)) { copy .env.example .env }
function Clave { [guid]::NewGuid().ToString("N") }
(Get-Content .env) | ForEach-Object { if ($_ -match '^(\w+)=cambia_') { $n = $Matches[1]; if ($n -like '*JWT*') { "$n=$(Clave)$(Clave)" } else { "$n=$(Clave)" } } else { $_ } } | Set-Content .env -Encoding ascii
Select-String "cambia_" .env
```

Si la última línea no muestra nada, no quedó ninguna clave de ejemplo. El archivo `.env` no se comparte ni se sube a Git.

### 1.3 Encender los servicios

```powershell
docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
docker compose --env-file .env -f infra/vm3-prediccion/compose.yaml up -d --build
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d --build
docker ps --format "table {{.Names}}\t{{.Status}}"
```

Los seis contenedores quedaron encendidos: postgres, mlflow, api-prediccion, api-retrain, airflow y mailpit.

### 1.4 Cargar las ventas y entrenar

```powershell
docker compose --env-file .env -f infra/vm2-retrain/compose.yaml exec api-retrain python -m herramientas.cargar_csv /datos/ventas.csv
```

Respondió **Cargadas 3200 filas**. Después, en http://localhost:8001/docs, ejecutamos `GET /verificar` para probar las conexiones y `POST /retrain` para entrenar.

![/verificar: base de datos, almacén de modelos y predicción responden ok.](capturas/01-pc-verificar-ok.png)

*/verificar: base de datos, almacén de modelos y predicción responden ok.*

![/retrain: modelo v1 desplegado con un RMSE de 74,34. El anterior sale null porque es el primero.](capturas/02-pc-retrain-desplegado.png)

*/retrain: modelo v1 desplegado con un RMSE de 74,34. El anterior sale null porque es el primero.*

![La página web en http://localhost:8000, con el stock recomendado para los próximos 7 días.](capturas/03-pc-pagina-web.png)

*La página web en http://localhost:8000, con el stock recomendado para los próximos 7 días.*

## Fase 2: las tres máquinas virtuales

Creamos una sola máquina con Ubuntu y Docker, y luego la clonamos dos veces para no repetir la instalación. Antes apagamos los contenedores de Windows para liberar memoria:

```powershell
docker stop $(docker ps -q --filter "name=vm")
```

### 2.1 Instalar VirtualBox y GNS3

VirtualBox se instala primero, para que GNS3 lo encuentre. En GNS3 no hizo falta la GNS3 VM, porque los servidores corren en VirtualBox.

![VirtualBox recién instalado. Expert Mode muestra todas las opciones.](capturas/05-virtualbox-inicio.png)

*VirtualBox recién instalado. Expert Mode muestra todas las opciones.*

![Componentes de GNS3, con la GNS3 VM sin marcar.](capturas/04-gns3-instalador-componentes.png)

*Componentes de GNS3, con la GNS3 VM sin marcar.*

![Npcap, que GNS3 usa para llegar a las tarjetas de red. La opción 802.11 es para Wi-Fi y no se necesita. Después la actualizamos a la 1.90.](capturas/06-npcap-opciones.png)

*Npcap, que GNS3 usa para llegar a las tarjetas de red. La opción 802.11 es para Wi-Fi y no se necesita. Después la actualizamos a la 1.90.*

### 2.2 Crear la máquina vm1-datos

Las cuatro capturas siguientes muestran las pantallas **antes** de ajustar los valores. Estos son los que pusimos:

| Opción              | Valor                              |
|-------------------------|----------------------------------------|
| Nombre                  | vm1-datos                              |
| Imagen ISO              | Ubuntu Server 26.04.1                  |
| Instalación desatendida | Sin marcar                             |
| Memoria y procesadores  | 4096 MB y 2 CPU                        |
| Disco                   | 30 GB, sin reservar el tamaño completo |

![Nombre e ISO. La versión es solo una etiqueta: como la 26.04 no estaba en la lista, dejamos la 25.04.](capturas/07-vm-nombre-e-iso.png)

*Nombre e ISO. La versión es solo una etiqueta: como la 26.04 no estaba en la lista, dejamos la 25.04.*

![Instalación desatendida. No se llena, porque el usuario se crea dentro de Ubuntu.](capturas/08-vm-instalacion-desatendida.png)

*Instalación desatendida. No se llena, porque el usuario se crea dentro de Ubuntu.*

![Memoria y procesadores con los valores iniciales, antes de subirlos.](capturas/09-vm-hardware.png)

*Memoria y procesadores con los valores iniciales, antes de subirlos.*

![Disco virtual con el tamaño inicial de 25 GB, antes de subirlo a 30.](capturas/10-vm-disco.png)

*Disco virtual con el tamaño inicial de 25 GB, antes de subirlo a 30.*

### 2.3 Instalar Ubuntu Server

Aceptamos lo que venía por defecto, salvo estos puntos:

- **Disco:** quitar la marca de **Set up this disk as an LVM group**, para que Ubuntu use todo el espacio.

- **Perfil:** servidor vm1-datos y usuario mlops.

- **SSH:** marcar **Install OpenSSH server**, para poder entrar desde Windows.

- **Snaps:** no marcar nada. Docker se instala después.

![Tipo de instalación: Ubuntu Server.](capturas/11-ubuntu-tipo-instalacion.png)

*Tipo de instalación: Ubuntu Server.*

![Perfil: nombre del servidor, usuario y contraseña.](capturas/12-ubuntu-perfil.png)

*Perfil: nombre del servidor, usuario y contraseña.*

![Lista de programas extra, sin marcar ninguno.](capturas/13-ubuntu-snaps.png)

*Lista de programas extra, sin marcar ninguno.*

![Primer arranque de Ubuntu 26.04.1 en vm1-datos.](capturas/14-ubuntu-primer-arranque.png)

*Primer arranque de Ubuntu 26.04.1 en vm1-datos.*

### 2.4 Entrar por SSH e instalar Docker

Escribir comandos en la ventana de VirtualBox es incómodo, así que entramos por SSH desde PowerShell, donde se puede copiar y pegar. El puerto 2221 de Windows lleva al puerto 22 de la máquina:

```powershell
& "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" controlvm vm1-datos natpf1 "ssh,tcp,127.0.0.1,2221,,22"
ssh -p 2221 mlops@127.0.0.1
```

![Primera entrada por SSH a vm1-datos. El disco mide 29,36 GB.](capturas/15-ssh-vm1.png)

*Primera entrada por SSH a vm1-datos. El disco mide 29,36 GB.*

Ya dentro de la máquina, instalamos Docker:

```bash
sudo apt update && sudo apt install -y git curl
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo docker run --rm hello-world
sudo poweroff
```

### 2.5 Clonar la máquina

Con vm1-datos apagada, activamos una segunda tarjeta de red (la que usa GNS3), creamos los clones y dimos a cada uno su propio puerto SSH:

```powershell
$vb = "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
& $vb modifyvm vm1-datos --nic2 null
& $vb clonevm vm1-datos --name vm2-retrain --register
& $vb clonevm vm1-datos --name vm3-prediccion --register
& $vb modifyvm vm2-retrain --natpf1 delete ssh
& $vb modifyvm vm2-retrain --natpf1 "ssh,tcp,127.0.0.1,2222,,22"
& $vb modifyvm vm3-prediccion --natpf1 delete ssh
& $vb modifyvm vm3-prediccion --natpf1 "ssh,tcp,127.0.0.1,2223,,22"
& $vb list vms
```

### 2.6 Dar a cada máquina su nombre y su IP fija

Los clones nacen con el mismo nombre que la original. Este es el comando que usamos en vm2. En vm3 fue igual, con N=vm3-prediccion e IP=192.168.50.30:

```bash
sudo bash -c 'N=vm2-retrain; IP=192.168.50.20; hostnamectl set-hostname $N; sed -i "s/vm1-datos/$N/g" /etc/hosts; printf "network:\n  version: 2\n  ethernets:\n    enp0s8:\n      addresses: [$IP/24]\n      optional: true\n" > /etc/netplan/60-lab.yaml; chmod 600 /etc/netplan/60-lab.yaml; netplan generate; truncate -s 0 /etc/machine-id; hostname; ip -br link; cat /etc/netplan/60-lab.yaml'
```

En vm1 solo escribimos el archivo 60-lab.yaml con la IP 192.168.50.10, porque ya tenía su nombre.

| Máquina    | IP en GNS3 | Entrada desde Windows   |
|----------------|----------------|-----------------------------|
| vm1-datos      | 192.168.50.10  | ssh -p 2221 mlops@127.0.0.1 |
| vm2-retrain    | 192.168.50.20  | ssh -p 2222 mlops@127.0.0.1 |
| vm3-prediccion | 192.168.50.30  | ssh -p 2223 mlops@127.0.0.1 |

Cada máquina tiene dos tarjetas: enp0s3 da internet y SSH, y enp0s8 es la red de GNS3.

## Fase 3: la red en GNS3

### 3.1 Configurar GNS3

En el asistente elegimos la segunda opción, **Run appliances on my local computer**. El aviso amarillo de la captura indica que GNS3 estaba abierto dos veces: hay que cerrarlo y abrirlo una sola vez.

![Asistente de GNS3. En la captura aún está marcada la primera opción.](capturas/16-gns3-asistente-servidor.png)

*Asistente de GNS3. En la captura aún está marcada la primera opción.*

![Servidor local en localhost, puerto 3080.](capturas/17-gns3-servidor-local.png)

*Servidor local en localhost, puerto 3080.*

![Proyecto nuevo. Cambiamos untitled por stock-mlops.](capturas/18-gns3-proyecto-nuevo.png)

*Proyecto nuevo. Cambiamos untitled por stock-mlops.*

### 3.2 Agregar las máquinas

1.  En **Edit > Preferences > VirtualBox VMs**, pulsar **New** y elegir cada máquina.

2.  En **Edit > Network**, poner **Adapters** en 2.

3.  Desmarcar **Allow GNS3 to use any configured VirtualBox adapter**. Si queda marcada, GNS3 toma también la primera tarjeta y se pierden internet y SSH.

![Agregar vm1-datos, sin usarla como base enlazada.](capturas/19-gns3-agregar-vm.png)

*Agregar vm1-datos, sin usarla como base enlazada.*

![Pestaña Network antes de desmarcar la última casilla.](capturas/20-gns3-red-casilla-por-desmarcar.png)

*Pestaña Network antes de desmarcar la última casilla.*

### 3.3 Dibujar la red

Arrastramos las tres máquinas y un **Ethernet switch** al lienzo. Conectamos cada una desde su **Ethernet1**, porque Ethernet0 es la tarjeta de internet. Más adelante cambiamos el switch por un hub, como explicamos en la Fase 5. Si empiezas de cero, pon el hub desde ahora.

![Las tres máquinas conectadas al switch.](capturas/21-gns3-topologia.png)

*Las tres máquinas conectadas al switch.*

### 3.4 Primer problema: vm3 no respondía

vm1 y vm2 se comunicaban, pero vm3 no contestaba el ping. Lo revisamos por partes:

- Por dentro, vm3 tenía su IP correcta y la tarjeta encendida.

- El cable salía de Ethernet1 y el switch tenía todos los puertos en la VLAN 1.

- La plantilla de vm3 estaba configurada igual que las otras dos.

- Rehacer el cable no lo arregló.

![El enlace de vm3 va de su Ethernet1 al Ethernet2 del switch.](capturas/22-gns3-enlace-vm3.png)

*El enlace de vm3 va de su Ethernet1 al Ethernet2 del switch.*

![Puertos del switch, todos en la VLAN 1.](capturas/23-gns3-switch-vlan.png)

*Puertos del switch, todos en la VLAN 1.*

![Plantilla de vm3: 2 adaptadores y Use any adapter en False.](capturas/24-gns3-plantilla-vm3.png)

*Plantilla de vm3: 2 adaptadores y Use any adapter en False.*

**La causa estaba en Windows.** GNS3 usa puertos UDP como si fueran cables. Este comando muestra qué programa ocupa cada uno:

```powershell
Get-NetUDPEndpoint | Where-Object { $_.LocalPort -ge 10000 -and $_.LocalPort -le 20000 } | Sort-Object LocalPort | Format-Table LocalAddress,LocalPort,@{n="Programa";e={(Get-Process -Id $_.OwningProcess).Name}}
```

El puerto 10012 aparecía dos veces:

```text
127.0.0.1 10012 nvcontainer
0.0.0.0 10012 VirtualBoxVM
```

nvcontainer es un programa de NVIDIA y ocupaba el mismo puerto que GNS3 había dado a vm3.

**Solución:** en **Edit > Preferences > Server**, cambiar **UDP tunneling port range** de 10000-20000 a **30000-31000**, y cerrar y abrir GNS3.

### 3.5 Segundo problema: vm3 no encendía

Tras el cambio, GNS3 mostró el mensaje “VirtualBox VM was not saved from GNS3”. vm3 había quedado en **estado guardado**, como suspendida, y no apagada. Descartamos ese estado:

![vm3 en rojo, sin encender.](capturas/25-gns3-vm3-no-inicia.png)

*vm3 en rojo, sin encender.*

```powershell
& $vb discardstate vm3-prediccion
& $vb showvminfo vm3-prediccion | Select-String "^State"
```

Para evitarlo, las máquinas se apagan siempre con sudo poweroff y no cerrando su ventana.

### 3.6 La red completa

Los primeros ping aún fallaron. Después de reiniciar vm2, respondieron las dos máquinas:

```text
mlops@vm2-retrain:~$ ping -c 4 192.168.50.10
4 packets transmitted, 4 received, 0% packet loss, time 3189ms
mlops@vm2-retrain:~$ ping -c 4 192.168.50.30
4 packets transmitted, 4 received, 0% packet loss, time 3024ms
```

![Las tres máquinas encendidas y todos los enlaces en verde.](capturas/28-gns3-red-en-verde.png)

*Las tres máquinas encendidas y todos los enlaces en verde.*

## Fase 4: un servicio en cada máquina

### 4.1 Copiar el proyecto

En Windows preparamos una configuración con las IP de las máquinas y copiamos la carpeta a las tres. En este montaje la carpeta se llamaba `stock-mlops`; si clonaste el repositorio, se llama `Proyecto-AA` y hay que cambiar el nombre en estos comandos y en los de la sección 4.2:

```powershell
(Get-Content .env) -replace '^IP_DATOS=.*','IP_DATOS=192.168.50.10' -replace '^IP_RETRAIN=.*','IP_RETRAIN=192.168.50.20' -replace '^IP_PREDICCION=.*','IP_PREDICCION=192.168.50.30' | Set-Content .env.vm -Encoding ascii
cd ..
scp -P 2221 -r stock-mlops mlops@127.0.0.1:
scp -P 2222 -r stock-mlops mlops@127.0.0.1:
scp -P 2223 -r stock-mlops mlops@127.0.0.1:
```

### 4.2 Encender los servicios

Estos comandos son de Linux: se pegan dentro de cada máquina, cuando la línea empieza por mlops@, y no en PowerShell. En las tres, primero:

```bash
cd ~/stock-mlops && sed 's/\r$//' .env.vm > .env
```

Y después, el comando de cada una:

```bash
# En vm1-datos
sudo docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
# En vm3-prediccion
sudo docker compose --env-file .env -f infra/vm3-prediccion/compose.yaml up -d --build
# En vm2-retrain
sudo docker compose --env-file .env -f infra/vm2-retrain/compose.yaml up -d --build
```

La construcción tardó unos 16 minutos en vm2 y 17 en vm3.

![PostgreSQL iniciado en vm1-datos.](capturas/26-vm1-postgres-levantado.png)

*PostgreSQL iniciado en vm1-datos.*

![MLflow y la API de predicción iniciados en vm3-prediccion.](capturas/27-vm3-servicios-levantados.png)

*MLflow y la API de predicción iniciados en vm3-prediccion.*

### 4.3 Problema: la base de datos se reiniciaba

Desde vm2, curl http://localhost:8001/verificar daba error solo en la base de datos. En vm1, el contenedor aparecía como **Restarting** y su registro repetía:

```text
ls: cannot open directory '/docker-entrypoint-initdb.d/': Permission denied
```

Al copiar con scp desde Windows, la carpeta base_datos quedó con permisos drwx------: solo la podía abrir el usuario mlops, y PostgreSQL usa otro. Corregimos los permisos y creamos la base de nuevo:

```bash
# En vm1-datos
chmod -R a+rX base_datos
sudo docker compose --env-file .env -f infra/vm1-datos/compose.yaml down -v
sudo docker compose --env-file .env -f infra/vm1-datos/compose.yaml up -d
# En vm2-retrain
chmod -R a+rX datos infra/vm2-retrain/dags
```

**Cuidado:** down -v borra la base de datos. Aquí lo usamos porque todavía estaba vacía.

### 4.4 Entrenar a través de la red

Con los tres servicios en ok, cargamos las ventas y entrenamos desde vm2:

```bash
sudo docker compose --env-file .env -f infra/vm2-retrain/compose.yaml exec api-retrain python -m herramientas.cargar_csv /datos/ventas.csv
curl -X POST http://localhost:8001/retrain -H "x-api-key: $(grep '^API_KEY=' .env | cut -d= -f2)" -H "Content-Type: application/json" -d '{}'
```

Resultado:

```text
Cargadas 3200 filas. La tabla ventas tiene ahora 3200.
{"desplegado":true,"version_nueva":"1","version_produccion":"1",
"rmse_nuevo":74.34405835175184,"rmse_anterior":null}
```

vm2 leyó las ventas de vm1, entrenó el modelo y lo desplegó en vm3. El RMSE fue el mismo que en la prueba con una sola PC.

## Fase 5: entrar desde Windows

Faltaba el usuario final: abrir la página desde Windows. El primer día lo logramos con un túnel SSH y el segundo, directamente por la red de GNS3.

### 5.1 Primer intento con el nodo Cloud

Un nodo **Cloud** une la red de GNS3 con una tarjeta de red de Windows. Primero probamos con una tarjeta Host-Only de VirtualBox, que en esta PC se llamó Ethernet 3, con la IP 192.168.50.1.

![El Cloud con la tarjeta Ethernet 3.](capturas/29-cloud-ethernet3.png)

*El Cloud con la tarjeta Ethernet 3.*

![El Cloud unido al puerto Ethernet3 del switch.](capturas/30-cloud-enlace-switch.png)

*El Cloud unido al puerto Ethernet3 del switch.*

Windows no llegaba a las máquinas. Para ver dónde se cortaba, escuchamos la red en vm3 mientras Windows hacía ping:

![tcpdump en vm3: no llegó ningún paquete de Windows.](capturas/31-vm3-tcpdump-sin-paquetes.png)

*tcpdump en vm3: no llegó ningún paquete de Windows.*

Después reemplazamos esa tarjeta por la de bucle invertido de Microsoft (KM-TEST). Se agrega con hdwwiz, en **Adaptadores de red > Microsoft**, y se configura en PowerShell como administrador:

```powershell
Get-NetAdapter | Where-Object InterfaceDescription -like "*KM-TEST*" | Rename-NetAdapter -NewName "GNS3-Loopback"
New-NetIPAddress -InterfaceAlias "GNS3-Loopback" -IPAddress 192.168.50.1 -PrefixLength 24
```

![Selección de la tarjeta GNS3-Loopback en el Cloud.](capturas/32-cloud-gns3-loopback.png)

*Selección de la tarjeta GNS3-Loopback en el Cloud.*

El cambio de tarjeta no bastó por sí solo. Para no quedarnos detenidos, usamos un túnel SSH.

### 5.2 Túnel SSH, el camino alternativo

El túnel entra a vm2 y desde ahí llega a vm3 por la red de GNS3. No depende del Cloud, así que sirve de respaldo. La ventana debe quedar abierta mientras se usa:

```powershell
ssh -p 2222 -L 9000:192.168.50.30:8000 -L 9080:localhost:8080 mlops@127.0.0.1
```

- Página web: http://localhost:9000

- Airflow: http://localhost:9080

![La página web servida por vm3 y abierta desde Windows por el túnel.](capturas/33-web-por-tunel-ssh.png)

*La página web servida por vm3 y abierta desde Windows por el túnel.*

### 5.3 Solución del nodo Cloud

El 30 de diciembre abrimos GNS3 como administrador y escuchamos la red en vm2. La pregunta de Windows sí llegaba y vm2 respondía, pero **Windows no recibía la respuesta**. Lo resolvimos en dos partes.

**Primera parte: Npcap.** Con las máquinas apagadas y GNS3 cerrado, actualizamos Npcap de la 1.78 a la 1.90. Después, en PowerShell como administrador, le indicamos que entregara los datos de esa tarjeta como recibidos:

```powershell
$g = (Get-NetAdapter -Name "GNS3-Loopback").InterfaceGuid
$k = "HKLM:\SYSTEM\CurrentControlSet\Services\npcap\Parameters"
New-ItemProperty -Path $k -Name SendToRxAdapters -PropertyType String -Value "\Device\$g" -Force
```

Tras reiniciar la PC, Windows hizo ping a vm2 y vm3 con 0 % de pérdida. Pero la conexión se cortaba al rato y la página no abría.

**Segunda parte: un hub en lugar del switch.** Apagamos las máquinas y conectamos los cuatro cables a un **Ethernet hub**: el Ethernet1 de cada máquina y GNS3-Loopback del Cloud. Las IP no cambiaron.

![La red final: las tres máquinas y el Cloud conectados al hub.](capturas/37-gns3-hub-y-nube.png)

*La red final: las tres máquinas y el Cloud conectados al hub.*

![Con el hub, vm3 responde al ping de Windows sin cortes.](capturas/38-ping-estable-con-hub.png)

*Con el hub, vm3 responde al ping de Windows sin cortes.*

![La página abierta directamente en 192.168.50.30:8000, sin túnel. Ocultamos los marcadores del navegador.](capturas/39-web-directa-por-la-nube.png)

*La página abierta directamente en 192.168.50.30:8000, sin túnel. Ocultamos los marcadores del navegador.*

![El reporte de stock generado el 30 de diciembre, con el modelo v1.](capturas/40-web-reporte.png)

*El reporte de stock generado el 30 de diciembre, con el modelo v1.*

**Por qué ayudó el hub:** un switch anota en qué puerto está cada máquina. Lo más probable es que el Cloud le devolviera copias de los paquetes y el switch anotara puertos equivocados. El hub no lleva esa lista: envía todo a todos. No pudimos comprobar esta explicación, porque la consola del switch no abrió. Lo que sí vimos es que con el hub la conexión se mantuvo.

El ping en sentido contrario, de vm2 a Windows, seguía sin respuesta la última vez que lo probamos, antes de poner el hub. El sistema no lo necesita, porque es Windows quien abre la página.

## Fase 6: reentrenamiento automático con Airflow

El 29 de diciembre entramos por el túnel a http://localhost:9080, con el usuario admin y la clave AIRFLOW_PASSWORD del archivo .env.

![Inicio de Airflow, con todos sus componentes en verde.](capturas/34-airflow-inicio.png)

*Inicio de Airflow, con todos sus componentes en verde.*

Al activar dag_retrain, la primera ejecución arrancó sola. El proceso tiene cuatro pasos, y si uno falla los siguientes no corren:

| Paso                  | Qué hace                                                     |
|---------------------------|------------------------------------------------------------------|
| verificar_infraestructura | Comprueba que respondan la base de datos, MLflow y la predicción |
| ejecutar_pipeline         | Carga, preprocesa, entrena, evalúa y decide si despliega         |
| verificar_resultados      | Confirma que la predicción usa la versión correcta y responde    |
| cierre                    | Escribe el resumen con el RMSE y la decisión                     |

![Primer paso en ejecución y los otros tres en espera.](capturas/35-airflow-dag-en-ejecucion.png)

*Primer paso en ejecución y los otros tres en espera.*

![Los cuatro pasos en verde. La ejecución duró 14 segundos.](capturas/36-airflow-cuatro-pasos-verdes.png)

*Los cuatro pasos en verde. La ejecución duró 14 segundos.*

El horario `0 3 * * *` significa todos los días a las 3:00. Solo corre si las tres máquinas están encendidas a esa hora.

**Esta ejecución no cambió el modelo.** No revisamos el registro del paso cierre, pero al día siguiente la página seguía usando el modelo v1. Es lo esperable: las ventas eran las mismas y el modelo nuevo no mejoraba.

## Fase 7: demostración de una falla

Apagamos un servidor a propósito para comprobar que el sistema lo detecta, avisa y se recupera.

### 7.1 Apagar la base de datos

En vm1 detuvimos PostgreSQL. Este comando no borra los datos:

```bash
sudo docker stop vm1-datos-postgres-1
```

![PostgreSQL detenido en vm1-datos.](capturas/41-falla-postgres-apagado.png)

*PostgreSQL detenido en vm1-datos.*

### 7.2 El sistema detecta la falla

En Airflow, http://192.168.50.20:8080, pulsamos **Trigger** en dag_retrain. El primer paso falló y los otros tres no se ejecutaron, así que no se intentó entrenar sin datos.

![verificar_infraestructura en rojo. Los demás quedan en Fallido en Upstream: no corrieron porque falló el paso anterior.](capturas/42-falla-paso-en-rojo.png)

*verificar_infraestructura en rojo. Los demás quedan en Fallido en Upstream: no corrieron porque falló el paso anterior.*

![El registro indica la causa: Sin conexion a PostgreSQL (192.168.50.10:5432).](capturas/43-falla-log-sin-conexion.png)

*El registro indica la causa: Sin conexion a PostgreSQL (192.168.50.10:5432).*

### 7.3 Llega la alerta

El correo llegó a Mailpit, el buzón de pruebas, en http://192.168.50.20:8025. Mailpit guarda los correos sin enviarlos a nadie; para usar Gmail habría que configurarlo, y eso no lo hemos probado.

![Correo de alerta con el paso que falló y el motivo.](capturas/44-falla-correo-de-alerta.png)

*Correo de alerta con el paso que falló y el motivo.*

### 7.4 Recuperación

Encendimos la base de datos y pulsamos **Trigger** otra vez:

```bash
sudo docker start vm1-datos-postgres-1
```

![Los cuatro pasos en Exitoso. A la izquierda se ve la columna de la falla y, a su lado, la de la recuperación.](capturas/45-recuperacion-cuatro-pasos-verdes.png)

*Los cuatro pasos en Exitoso. A la izquierda se ve la columna de la falla y, a su lado, la de la recuperación.*

Airflow tardó en cargar al recargar la página justo después de encender la base, y luego volvió a abrir. No investigamos la causa.

## Problemas encontrados y soluciones

| Problema                                | Causa                                              | Solución                                               |
|---------------------------------------------|--------------------------------------------------------|------------------------------------------------------------|
| Expand-Archive no encontraba el zip         | El archivo no estaba en esa carpeta                    | Descomprimirlo desde Descargas                             |
| Aviso de GNS3 ya abierto                    | GNS3 se había abierto dos veces                        | Cerrar todo y abrirlo una sola vez                         |
| vm3 no respondía al ping                    | NVIDIA (nvcontainer) ocupaba el puerto UDP 10012       | Cambiar el rango UDP de GNS3 a 30000-31000                 |
| vm3 no encendía en GNS3                     | Estaba en estado guardado                              | VBoxManage discardstate y apagar siempre con sudo poweroff |
| Los comandos de Linux fallaban              | Se pegaron en PowerShell                               | Entrar por ssh y esperar a ver mlops@...                   |
| PostgreSQL se reiniciaba                    | Permisos cerrados tras copiar con scp                  | chmod -R a+rX y crear la base otra vez                     |
| Windows no recibía respuestas por el Cloud  | La forma en que Npcap entregaba los datos a la tarjeta | Npcap 1.90, valor SendToRxAdapters y reiniciar la PC       |
| La conexión por el Cloud se cortaba al rato | Probable: el switch anotaba puertos equivocados        | Usar un Ethernet hub en lugar del switch                   |

## Encender y apagar el sistema

### Encender

1.  Abrir GNS3 una sola vez, como administrador, y el proyecto stock-mlops.

2.  Pulsar el triángulo verde y esperar unos dos minutos. Los servicios arrancan solos.

3.  Abrir las direcciones de la tabla en el navegador.

| Qué          | Dirección             |
|------------------|---------------------------|
| Página web       | http://192.168.50.30:8000 |
| Airflow          | http://192.168.50.20:8080 |
| Buzón de alertas | http://192.168.50.20:8025 |

Si no abren, borrar el cable entre el Cloud y el hub, volver a conectarlo en GNS3-Loopback y esperar 10 segundos. Como respaldo queda el túnel, con la página en http://localhost:9000 y Airflow en http://localhost:9080:

```powershell
ssh -p 2222 -L 9000:192.168.50.30:8000 -L 9080:localhost:8080 mlops@127.0.0.1
```

### Apagar

1.  Entrar a cada máquina por SSH y ejecutar sudo poweroff.

2.  Cuando las tres estén apagadas, cerrar GNS3.

## Lo que falta

- **Demostrar una mejora** con `ventas_nuevas.csv`, **los cuadernos** y **los datos reales**: [plan de Datos](plan/datos-y-reentrenamiento.md).
- **Pruebas de la API, demostración de Airflow y botón Explicar:** [plan de Predicción](plan/prediccion-web-y-airflow.md).
- **Opcional:** repartir las tres máquinas en varias PC, uniendo las redes con el nodo Cloud. No se ha probado.

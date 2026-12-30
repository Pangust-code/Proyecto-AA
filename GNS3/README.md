# Proyecto de GNS3

`stock-mlops/stock-mlops-1.gns3` es el dibujo de la red: las tres máquinas y el nodo Cloud, unidos por un hub. Se hizo con GNS3 2.2.64.

**El archivo no incluye las máquinas virtuales.** Para abrirlo en otra PC:

1. Crea en VirtualBox tres máquinas con los mismos nombres: `vm1-datos`, `vm2-retrain` y `vm3-prediccion`. Los pasos están en la [guía del montaje](../docs/como-se-realizo.md#fase-2-las-tres-máquinas-virtuales).
2. Crea en Windows la tarjeta `GNS3-Loopback`, como explica la [Fase 5](../docs/como-se-realizo.md#fase-5-entrar-desde-windows).
3. Abre el archivo desde **File > Open project**.
4. Si el cable del Cloud sale con error, bórralo y vuelve a unir `GNS3-Loopback` con el hub, porque los nombres de las tarjetas cambian en cada PC.

No hemos probado abrirlo en otra computadora. En la copia publicada quitamos el identificador de una red privada.

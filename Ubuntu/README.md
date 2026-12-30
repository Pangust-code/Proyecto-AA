# Imagen de Ubuntu Server

Las tres máquinas virtuales usan **Ubuntu Server 26.04.1 LTS** (`ubuntu-26.04.1-live-server-amd64.iso`).

La imagen pesa 2,9 GB y GitHub no acepta archivos de más de 100 MB, así que no está en el repositorio. Descárgala de la página oficial: https://releases.ubuntu.com/26.04/

Para comprobar que se descargó bien, ejecuta esto en PowerShell y compara el resultado con el archivo [SHA256SUMS](https://releases.ubuntu.com/26.04/SHA256SUMS) de esa misma página:

```powershell
Get-FileHash "$HOME\Downloads\ubuntu-26.04.1-live-server-amd64.iso" -Algorithm SHA256
```

Los pasos para instalarla están en la [guía del montaje](../docs/como-se-realizo.md#fase-2-las-tres-máquinas-virtuales).

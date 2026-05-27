# WhatsApp Desktop para Linux

![Icon](assets/icon.png)

Un cliente de escritorio no oficial para WhatsApp Web, diseñado para una integración nativa y segura en sistemas Linux. Este proyecto actúa como un contenedor (wrapper) alrededor de la interfaz web oficial, proporcionando una experiencia de aplicación de escritorio independiente y con todas las funciones.

Fue creado para ofrecer una solución robusta y de código abierto para los usuarios de Linux que desean una mejor integración de WhatsApp en su flujo de trabajo diario, superando las limitaciones de usarlo simplemente en una pestaña del navegador.

## ✨ Características Principales

*   **Experiencia de Escritorio Autónoma**: Se ejecuta en su propia ventana, independiente del navegador.
*   **Sesión Persistente**: Inicia sesión una vez y la aplicación recordará tu sesión, evitando la necesidad de escanear el código QR repetidamente.
*   **Integración con la Bandeja del Sistema**: Se minimiza a la bandeja del sistema para un acceso rápido y para mantenerse en segundo plano sin estorbar.
*   **Notificaciones Nativas de Escritorio**: Recibe notificaciones de mensajes nuevos directamente en tu escritorio, con agrupación de mensajes por chat.
*   **Instancia Única**: Evita la apertura de múltiples ventanas. Al intentar abrir una nueva instancia, se enfoca la ventana existente.
*   **Manejo de Enlaces Externos**: Los enlaces que no son de WhatsApp se abren automáticamente en tu navegador web predeterminado para mayor seguridad y comodidad.
*   **Gestor de Descargas**: Se integra con el gestor de archivos del sistema para guardar los archivos que descargues.

## 🛠️ Tecnologías Utilizadas

*   **Lenguaje**: Python 3
*   **Framework de Interfaz Gráfica**: PyQt6
*   **Motor Web**: PyQt6-WebEngine (basado en Chromium)
*   **Empaquetado**: Scripts de shell para `dpkg-deb` (Debian) y `makepkg` (Arch).

## 📦 Instalación

A continuación se detallan las instrucciones para dos de las familias de distribuciones más populares: Debian (y derivados como Ubuntu, Mint) y Arch Linux (y derivados como CachyOS, Manjaro).

---

### 🐧 Para Debian, Ubuntu, Linux Mint, etc.

El proceso consiste en construir un paquete `.deb` desde el código fuente y luego instalarlo con `apt`.

#### 1. Instalar Prerrequisitos

Primero, asegúrate de tener las herramientas necesarias para compilar y las dependencias que la aplicación necesita para funcionar.

```bash
sudo apt update
sudo apt install python3 python3-pyqt6 python3-pyqt6.qtwebengine libnotify-bin
```

#### 2. Construir el Paquete `.deb`

Navega al directorio raíz del proyecto y ejecuta el script de construcción.

```bash
# Dar permisos de ejecución al script (solo la primera vez)
chmod +x build_deb.sh

# Ejecutar el script para crear el paquete
./build_deb.sh
```

Al finalizar, tendrás un archivo llamado `whatsapp-linux_1.9.0.deb` (la versión puede variar) en el directorio del proyecto.

#### 3. Instalar el Paquete

Usa `apt` para instalar el paquete generado. Usar `apt` en lugar de `dpkg` es recomendable porque manejará automáticamente cualquier dependencia que falte.

```bash
sudo apt install ./whatsapp-linux_1.9.0.deb
```

Una vez instalado, podrás encontrar "WhatsApp Desktop" en el menú de aplicaciones de tu escritorio.

---

### ARCH PARA Arch Linux, CachyOS, Manjaro, etc.

Para sistemas basados en Arch, el método estándar es usar `makepkg` con un archivo `PKGBUILD`.

#### 1. Instalar Prerrequisitos y Herramientas

Asegúrate de tener el grupo de paquetes `base-devel`, que incluye `makepkg` y otras herramientas de compilación. Luego, instala las dependencias específicas de la aplicación usando `pacman`.

```bash
# Instalar herramientas de compilación si no las tienes
sudo pacman -S --needed base-devel

# Instalar dependencias de la aplicación
sudo pacman -S python-pyqt6 python-pyqt6-webengine libnotify
```

#### 2. Preparar el `PKGBUILD`

En la raíz del directorio del proyecto, ya se encuentra un archivo `PKGBUILD` listo para usar. Este archivo le dice a `makepkg` cómo construir e instalar el paquete.

*(Si no lo tienes, crea un archivo llamado `PKGBUILD` en la raíz del proyecto y pega el contenido que se encuentra en el archivo `PKGBUILD` del repositorio).*

#### 3. Construir e Instalar el Paquete

Ahora, desde la raíz del proyecto (donde está el `PKGBUILD`), ejecuta `makepkg`.

```bash
# Construye el paquete e instala las dependencias y el paquete final
makepkg -si
```

Desglose de los comandos:
*   `makepkg`: Construye el paquete.
*   `-s` (`--syncdeps`): Instala automáticamente las dependencias listadas en el `PKGBUILD` usando `pacman`.
*   `-i` (`--install`): Instala el paquete recién construido en tu sistema una vez que la compilación es exitosa.

`makepkg` creará un archivo como `whatsapp-linux-1.9.0-1-any.pkg.tar.zst` y luego `pacman` lo instalará. Después de este proceso, "WhatsApp Desktop" estará disponible en tu menú de aplicaciones y se integrará correctamente en tu sistema Arch.

## 🚀 Uso

Simplemente busca "WhatsApp Desktop" en el menú de aplicaciones de tu sistema y lánzalo. La primera vez, tendrás que escanear el código QR con tu teléfono como lo harías en WhatsApp Web. Tu sesión se guardará para futuros inicios.

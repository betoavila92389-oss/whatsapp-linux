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

A continuación se detallan las instrucciones para dos de las familias de distribuciones más populares: Debian (y derivados como Ubuntu, Mint) y Arch Linux (y derivados como CachyOS, Manjaro). El proceso está diseñado para ser lo más simple posible, donde el propio paquete se encarga de gestionar sus dependencias.

---

### 🐧 Para Debian, Ubuntu, Linux Mint, etc.

El proceso se simplifica a dos pasos: construir el paquete `.deb` y dejar que `apt` lo instale junto a sus dependencias.

#### 1. Construir el Paquete `.deb`

Navega al directorio raíz del proyecto y ejecuta el script de construcción.

```bash
# Dar permisos de ejecución al script (solo la primera vez)
chmod +x build_deb.sh

# Ejecutar el script para crear el paquete
./build_deb.sh
```

Al finalizar, tendrás un archivo llamado `whatsapp-linux_1.9.0.deb` (la versión puede variar) en el directorio del proyecto.

#### 2. Instalar el Paquete y sus Dependencias

Usa `apt` para instalar el paquete generado. `apt` leerá las dependencias definidas dentro del paquete y las instalará automáticamente desde los repositorios oficiales de tu distribución.

```bash
# Este comando instala la aplicación y todas sus dependencias en un solo paso
sudo apt install ./whatsapp-linux_1.9.0.deb
```

¡Y eso es todo! Una vez instalado, podrás encontrar "WhatsApp Desktop" en el menú de aplicaciones de tu escritorio.

---

### ARCH PARA Arch Linux, CachyOS, Manjaro, etc.

Para sistemas basados en Arch, el método estándar es usar `makepkg`. Este proceso compila el paquete y gestiona las dependencias de forma automática.

#### 1. Requisito Único: Herramientas de Compilación

Si nunca has compilado paquetes de Arch, asegúrate de tener el grupo de paquetes `base-devel`, que incluye `makepkg`. Esto solo se hace una vez.

```bash
# Instalar herramientas de compilación si no las tienes
sudo pacman -S --needed base-devel
```

#### 2. Construir e Instalar Todo en un Paso

Navega a la raíz del directorio del proyecto (donde se encuentra el archivo `PKGBUILD`) y ejecuta un solo comando:

```bash
# Este comando construye el paquete, instala sus dependencias y finalmente instala la aplicación
makepkg -si
```

Desglose del comando `-si`:
*   `-s` (`--syncdeps`): Busca e instala automáticamente las dependencias (`python-pyqt6`, `libnotify`, etc.) desde los repositorios de Arch.
*   `-i` (`--install`): Instala el paquete `whatsapp-linux` recién construido en tu sistema.

`makepkg` creará un archivo como `whatsapp-linux-1.9.0-1-any.pkg.tar.zst` y luego `pacman` lo instalará, resolviendo todas las dependencias en el proceso. Después de esto, "WhatsApp Desktop" estará disponible en tu menú de aplicaciones.

## 🚀 Uso

Simplemente busca "WhatsApp Desktop" en el menú de aplicaciones de tu sistema y lánzalo. La primera vez, tendrás que escanear el código QR con tu teléfono como lo harías en WhatsApp Web. Tu sesión se guardará para futuros inicios.

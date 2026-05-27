#!/bin/bash

# =========================================================================================
# --- DEFINICIÓN DE VARIABLES ---
# =========================================================================================
# Nombre del paquete. Debe ser en minúsculas y sin espacios.
PKG_NAME="whatsapp-linux"
# Directorio temporal donde se construirá la estructura del paquete.
BUILD_DIR="debian_build"
# Versión del paquete. Es importante incrementarla en cada nueva publicación.
VERSION="1.9.0"
# Nombre del archivo .deb final que se generará.
DEB_FILE="${PKG_NAME}_${VERSION}.deb"

# =========================================================================================
# --- INICIO DEL SCRIPT ---
# =========================================================================================
# Detiene el script si cualquier comando falla (set -e podría ser una alternativa).
echo "==> Verificando recursos..."
# Comprueba si el icono principal de la aplicación existe antes de continuar.
if [ ! -f "assets/icon.png" ]; then
    echo "¡ERROR FATAL! No se encontró el archivo 'assets/icon.png'."
    echo "Asegúrate de que la carpeta 'assets' exista y la imagen se llame 'icon.png'."
    exit 1
fi

echo "==> Limpiando compilaciones anteriores..."
# Elimina el directorio de compilación si existe de una ejecución anterior.
# Esto asegura que empecemos desde cero, evitando archivos obsoletos.
rm -rf $BUILD_DIR

echo "==> Creando estructura de directorios del paquete Debian..."
# Crea la estructura de directorios estándar que seguirá el paquete una vez instalado en el sistema.
mkdir -p $BUILD_DIR/DEBIAN                                  # Contiene metainformación del paquete (control, postinst, etc.).
mkdir -p $BUILD_DIR/usr/bin                                 # Para los archivos ejecutables.
mkdir -p $BUILD_DIR/usr/share/$PKG_NAME/src                  # Directorio para el código fuente de la aplicación.
mkdir -p $BUILD_DIR/usr/share/$PKG_NAME/assets               # Directorio para los recursos (imágenes, etc.).
mkdir -p $BUILD_DIR/usr/share/applications                  # Para los archivos .desktop (accesos directos del menú).
mkdir -p $BUILD_DIR/usr/share/pixmaps                       # Para los iconos del sistema.

echo "==> Generando archivo de control (DEBIAN/control)..."
# El archivo 'control' es obligatorio y contiene los metadatos más importantes del paquete.
# Usamos una "here document" (cat << EOF) para escribir el contenido fácilmente.
cat << EOF > $BUILD_DIR/DEBIAN/control
Package: $PKG_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Maintainer: Alberto <alberto@debian>
Depends: python3, python3-pyqt6, python3-pyqt6.qtwebengine, libnotify-bin
Description: Cliente personal y seguro de WhatsApp Web para Debian usando PyQt6.
EOF

echo "==> Copiando archivos de la aplicación..."
# Copia los archivos del proyecto a su ubicación final dentro de la estructura del paquete.
cp src/main.py $BUILD_DIR/usr/share/$PKG_NAME/src/main.py
cp assets/icon.png $BUILD_DIR/usr/share/$PKG_NAME/assets/icon.png

# Se copia el icono también a /usr/share/pixmaps con el nombre esperado por el .desktop.
# Esto asegura que el sistema encuentre el icono, independientemente del tema de iconos del usuario.
cp assets/icon.png $BUILD_DIR/usr/share/pixmaps/whatsapp-linux.png

echo "==> Creando lanzador ejecutable en /usr/bin..."
# Crea un script simple en /usr/bin que permite lanzar la aplicación desde la terminal
# con solo escribir 'whatsapp-linux'.
cat << 'EOF' > $BUILD_DIR/usr/bin/whatsapp-linux
#!/bin/bash
# Ejecuta el script principal de Python. "$@" pasa cualquier argumento adicional.
python3 /usr/share/whatsapp-linux/src/main.py "$@"
EOF
# Le da permisos de ejecución a este script.
chmod +x $BUILD_DIR/usr/bin/whatsapp-linux

echo "==> Creando acceso directo del menú de aplicaciones (.desktop)..."
# Este archivo .desktop permite que la aplicación aparezca en el menú de aplicaciones del escritorio.
cat << 'EOF' > $BUILD_DIR/usr/share/applications/whatsapp-linux.desktop
[Desktop Entry]
Type=Application
Name=WhatsApp Desktop
Comment=Cliente seguro de WhatsApp Web
Exec=whatsapp-linux
Icon=whatsapp-linux
Terminal=false
Categories=Network;InstantMessaging;
StartupWMClass=whatsapp-linux
EOF

echo "==> Configurando permisos de archivos..."
# Es una buena práctica establecer permisos explícitos para los archivos del paquete.
# 755 (rwxr-xr-x) para directorios, permitiendo entrar en ellos.
find $BUILD_DIR/usr -type d -exec chmod 755 {} +
# 644 (rw-r--r--) para archivos normales (solo lectura para otros).
find $BUILD_DIR/usr -type f -exec chmod 644 {} +
# El lanzador principal necesita ser ejecutable.
chmod 755 $BUILD_DIR/usr/bin/whatsapp-linux
# El archivo de control debe tener permisos 644.
chmod 644 $BUILD_DIR/DEBIAN/control

echo "==> Compilando el paquete .deb..."
# Usa la herramienta dpkg-deb para construir el paquete .deb a partir del directorio preparado.
# --root-owner-group asegura que todos los archivos dentro del paquete pertenezcan al usuario root,
# lo cual es la convención para paquetes de sistema.
dpkg-deb --root-owner-group --build $BUILD_DIR $DEB_FILE

echo "==> Limpiando el directorio de compilación..."
# Elimina el directorio temporal, ya que no es necesario después de crear el .deb.
rm -rf $BUILD_DIR

# =========================================================================================
# --- FIN DEL SCRIPT ---
# =========================================================================================
echo "========================================================="
echo " ¡ÉXITO! El paquete $DEB_FILE ha sido creado."
echo "========================================================="

#!/bin/bash

PKG_NAME="whatsapp-linux"
BUILD_DIR="debian_build"
# Extract current version from the control file block (we'll start by defining a NEW_VERSION variable instead)
# For simplicity, let's set a version variable at the top
VERSION="1.9.0"
DEB_FILE="${PKG_NAME}_${VERSION}.deb"

echo "==> Verificando recursos..."
if [ ! -f "assets/icon.png" ]; then
    echo "¡ERROR FATAL! No encuentro el archivo 'assets/icon.png'."
    echo "Asegúrate de que la carpeta 'assets' exista y la imagen se llame exactamente 'icon.png'."
    exit 1
fi

echo "==> Limpiando compilaciones anteriores en progreso..."
rm -rf $BUILD_DIR

echo "==> Creando estructura de paquetes Debian..."
mkdir -p $BUILD_DIR/DEBIAN
mkdir -p $BUILD_DIR/usr/bin
mkdir -p $BUILD_DIR/usr/share/$PKG_NAME/src
mkdir -p $BUILD_DIR/usr/share/$PKG_NAME/assets
mkdir -p $BUILD_DIR/usr/share/applications
mkdir -p $BUILD_DIR/usr/share/pixmaps

echo "==> Generando archivo de control..."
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

echo "==> Copiando código fuente e iconos..."
cp src/main.py $BUILD_DIR/usr/share/$PKG_NAME/src/main.py
cp assets/icon.png $BUILD_DIR/usr/share/$PKG_NAME/assets/icon.png
# Copia de respaldo universal (Ruta Absoluta para GNOME y la barra de tareas)
cp assets/icon.png $BUILD_DIR/usr/share/pixmaps/whatsapp-linux.png

echo "==> Creando lanzador en /usr/bin..."
cat << 'EOF' > $BUILD_DIR/usr/bin/whatsapp-linux
#!/bin/bash
python3 /usr/share/whatsapp-linux/src/main.py "$@"
EOF
chmod +x $BUILD_DIR/usr/bin/whatsapp-linux

echo "==> Creando acceso directo (Con ruta absoluta)..."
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

echo "==> Configurando permisos correctos..."
# Las carpetas deben tener permiso de ejecución (para poder entrar) y lectura
find $BUILD_DIR/usr -type d -exec chmod 755 {} +
# Los archivos normales (python, imagenes, desktop) solo lectura
find $BUILD_DIR/usr -type f -exec chmod 644 {} +
# El ejecutable principal sí debe ser 755
chmod 755 $BUILD_DIR/usr/bin/whatsapp-linux
chmod 644 $BUILD_DIR/DEBIAN/control

echo "==> Compilando paquete .deb nativo..."
# --root-owner-group asigna root:root a todos los archivos dentro del paquete
dpkg-deb --root-owner-group --build $BUILD_DIR $DEB_FILE

rm -rf $BUILD_DIR

echo "========================================================="
echo " ¡LISTO! Tu paquete profesional $DEB_FILE ha sido creado."
echo "========================================================="
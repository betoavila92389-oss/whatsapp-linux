#!/bin/bash

# Nombre del paquete y carpetas de construcción
PKG_NAME="whatsapp-linux"
BUILD_DIR="debian_build"

echo "==> Limpiando compilaciones anteriores..."
rm -rf $BUILD_DIR *.deb

echo "==> Creando estructura de paquetes Debian..."
mkdir -p $BUILD_DIR/DEBIAN
mkdir -p $BUILD_DIR/usr/bin
mkdir -p $BUILD_DIR/usr/share/$PKG_NAME/src
mkdir -p $BUILD_DIR/usr/share/$PKG_NAME/assets
mkdir -p $BUILD_DIR/usr/share/applications

# 1. Crear el archivo de CONTROL (Aquí se gestionan las dependencias automáticas)
echo "==> Generando archivo de control..."
cat << 'EOF' > $BUILD_DIR/DEBIAN/control
Package: whatsapp-linux
Version: 1.0.0
Section: utils
Priority: optional
Architecture: all
Maintainer: Alberto <alberto@debian>
Depends: python3, python3-pyqt6, python3-pyqt6.qtwebengine, libnotify-bin
Description: Cliente personal y seguro de WhatsApp Web para Debian usando PyQt6.
EOF

# 2. Copiar tu código fuente al directorio del sistema
echo "==> Copiando código fuente..."
cp src/main.py $BUILD_DIR/usr/share/$PKG_NAME/src/main.py

# Si tienes un icono en assets lo copia, si no, crea una carpeta vacía
if [ -f "assets/icon.png" ]; then
    cp assets/icon.png $BUILD_DIR/usr/share/$PKG_NAME/assets/icon.png
fi

# 3. Crear el Lanzador Ejecutable (El comando que correrá el sistema)
echo "==> Creando lanzador en /usr/bin..."
cat << 'EOF' > $BUILD_DIR/usr/bin/whatsapp-linux
#!/bin/bash
python3 /usr/share/whatsapp-linux/src/main.py "$@"
EOF
chmod +x $BUILD_DIR/usr/bin/whatsapp-linux

# 4. Crear el acceso directo para el menú de aplicaciones de Debian (.desktop)
echo "==> Creando acceso directo para el menú de aplicaciones..."
cat << 'EOF' > $BUILD_DIR/usr/share/applications/whatsapp-linux.desktop
[Desktop Entry]
Type=Application
Name=WhatsApp Desktop
Comment=Cliente seguro de WhatsApp Web
Exec=whatsapp-linux
Icon=chat-message-new
Terminal=false
Categories=Network;InstantMessaging;
EOF

# 5. Permisos requeridos por Debian
chmod -R 755 $BUILD_DIR/usr
chmod 644 $BUILD_DIR/DEBIAN/control

# 6. Compilación final con la herramienta del sistema
echo "==> Compilando paquete .deb nativo..."
dpkg-deb --build $BUILD_DIR ${PKG_NAME}.deb

# Limpieza
rm -rf $BUILD_DIR

echo "========================================================="
echo " ¡LISTO! Tu paquete nativo ha sido creado: ${PKG_NAME}.deb"
echo "========================================================="
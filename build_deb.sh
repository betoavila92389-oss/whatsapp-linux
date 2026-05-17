#!/bin/bash

# 1. Construimos la aplicación base con Flet
echo "==> Compilando la aplicación base..."
flet build deb src/main.py --product "WhatsAppDesktop" --description "Cliente personal de WhatsApp Web"

# 2. Preparamos la inyección en el .deb generado
echo "==> Inyectando dependencias nativas en el instalador..."
cd build/linux/deb/

# Nombre del archivo generado por Flet (Flet suele poner todo en minúsculas)
DEB_FILE="whatsappdesktop.deb"
TMP_DIR="tmp_repack"

# Desempaquetamos el .deb en una carpeta temporal
dpkg-deb -R $DEB_FILE $TMP_DIR

# Modificamos el archivo 'control' para agregar las dependencias de notificaciones y tray
sed -i 's/^Depends: /Depends: libnotify-bin, gir1.2-appindicator3-0.1, libappindicator3-1, /' $TMP_DIR/DEBIAN/control

# Volvemos a empaquetar el .deb ya con las reglas actualizadas
dpkg-deb -b $TMP_DIR "WhatsApp_Linux_Instalador.deb"

# Limpiamos la basura temporal
rm -rf $TMP_DIR $DEB_FILE
cd ../../../

echo "========================================================="
echo "¡ÉXITO! Tu instalador profesional está listo."
echo "Ruta: build/linux/deb/WhatsApp_Linux_Instalador.deb"
echo "========================================================="
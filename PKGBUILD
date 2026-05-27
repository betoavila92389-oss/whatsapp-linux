# Maintainer: Alberto <alberto@debian>
# Contributor: Gemini

pkgname=whatsapp-linux
_pkgver=$(grep -m 1 "VERSION=" build_deb.sh | cut -d'"' -f 2)
pkgver=${_pkgver:-1.9.0}
pkgrel=1
pkgdesc="Cliente personal y seguro de WhatsApp Web para Arch Linux usando PyQt6."
arch=('any')
url="" # Reemplazar con la URL del repositorio real
license=('GPL3') # O la licencia que corresponda
depends=('python-pyqt6' 'python-pyqt6-webengine' 'libnotify' 'qt6-wayland' 'glib2')
makedepends=()
source=()
sha256sums=()


# Este PKGBUILD está diseñado para ser construido desde la raíz del proyecto.
# Asume que los directorios 'src' y 'assets' están presentes.
# Para construir: Coloca este PKGBUILD en la raíz del proyecto y ejecuta:
# makepkg -si

package() {
    # Usamos $startdir para referenciar la raíz del proyecto local.
    
    echo "==> Creando estructura de directorios del paquete..."
    install -d "$pkgdir/usr/bin"
    install -d "$pkgdir/usr/share/$pkgname"
    install -d "$pkgdir/usr/share/applications"
    install -d "$pkgdir/usr/share/pixmaps"

    echo "==> Copiando archivos de la aplicación..."
    # Usamos cp -RT para copiar el contenido de los directorios correctamente
    cp -RT "$startdir/src" "$pkgdir/usr/share/$pkgname/src"
    cp -RT "$startdir/assets" "$pkgdir/usr/share/$pkgname/assets"

    # Verificación de seguridad
    if [ ! -f "$pkgdir/usr/share/$pkgname/src/main.py" ]; then
        echo "ERROR: main.py no se encontró. Contenido de src origen:"
        ls -la "$startdir/src"
        exit 1
    fi

    # Asegurar permisos: directorios 755, archivos 644
    find "$pkgdir/usr/share/$pkgname" -type d -exec chmod 755 {} +
    find "$pkgdir/usr/share/$pkgname" -type f -exec chmod 644 {} +

    # Copia el icono a la ubicación estándar
    install -Dm644 "$startdir/assets/icon.png" "$pkgdir/usr/share/pixmaps/${pkgname}.png"

    echo "==> Creando lanzador ejecutable en /usr/bin..."
    # IMPORTANTE: La ruta debe coincidir exactamente con donde se instaló main.py
    cat <<EOF > "$pkgdir/usr/bin/$pkgname"
#!/bin/bash
python3 /usr/share/$pkgname/src/main.py "\$@"
EOF
    chmod 755 "$pkgdir/usr/bin/$pkgname"

    echo "==> Creando acceso directo del menú de aplicaciones (.desktop)..."
    cat <<EOF > "$pkgdir/usr/share/applications/${pkgname}.desktop"
[Desktop Entry]
Type=Application
Name=WhatsApp Desktop
Comment=Cliente seguro de WhatsApp Web
Exec=$pkgname
Icon=$pkgname
Terminal=false
Categories=Network;InstantMessaging;
StartupWMClass=whatsapp-linux
EOF
    chmod 644 "$pkgdir/usr/share/applications/${pkgname}.desktop"
}

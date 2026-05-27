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
depends=('python-pyqt6' 'python-pyqt6-webengine' 'libnotify')
makedepends=()
source=("$pkgname-$pkgver.tar.gz::https://foo.bar/nonexistent.tar.gz")
sha256sums=('SKIP')


# Este PKGBUILD está diseñado para ser construido desde la raíz del proyecto.
# Asume que los directorios 'src' y 'assets' están presentes.
# Para construir: Coloca este PKGBUILD en la raíz del proyecto y ejecuta:
# makepkg -si

package() {
    # El comando makepkg copia el contenido del directorio del PKGBUILD a $srcdir
    # por lo que trabajamos directamente sobre los archivos del proyecto.
    
    echo "==> Creando estructura de directorios del paquete..."
    install -d "$pkgdir/usr/bin"
    install -d "$pkgdir/usr/share/$pkgname"
    install -d "$pkgdir/usr/share/applications"
    install -d "$pkgdir/usr/share/pixmaps"

    echo "==> Copiando archivos de la aplicación..."
    # Copia el código fuente y los assets a /usr/share/whatsapp-linux/
    cp -r "$srcdir/src" "$pkgdir/usr/share/$pkgname/"
    cp -r "$srcdir/assets" "$pkgdir/usr/share/$pkgname/"

    # Copia el icono a la ubicación estándar para que el sistema lo encuentre
    install -Dm644 "$srcdir/assets/icon.png" "$pkgdir/usr/share/pixmaps/${pkgname}.png"

    echo "==> Creando lanzador ejecutable en /usr/bin..."
    # Crea el script lanzador que estará en el PATH del sistema
    install -Dm755 /dev/stdin "$pkgdir/usr/bin/$pkgname" <<EOF
#!/bin/bash
python /usr/share/$pkgname/src/main.py "\$@"
EOF

    echo "==> Creando acceso directo del menú de aplicaciones (.desktop)..."
    # Crea el archivo .desktop para la integración con el menú de aplicaciones del escritorio
    install -Dm644 /dev/stdin "$pkgdir/usr/share/applications/${pkgname}.desktop" <<EOF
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

    echo "==> Limpieza final del paquete..."
    # Elimina la carpeta __pycache__ si se ha generado
    find "$pkgdir" -type d -name "__pycache__" -exec rm -r {} +
}

import sys
import os
import subprocess
import threading
from PyQt6.QtCore import QUrl, Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtWidgets import QApplication, QMainWindow, QSystemTrayIcon, QMenu, QFileDialog
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineNotification, QWebEngineSettings
from PyQt6.QtNetwork import QLocalSocket, QLocalServer

class CustomWebEnginePage(QWebEnginePage):
    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)

    def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):
        pass # Mantiene la terminal limpia

class WhatsAppApp(QMainWindow):
    # Señal personalizada para comunicar el hilo de la notificación con la ventana principal
    notificacion_clic_signal = pyqtSignal(QWebEngineNotification)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("WhatsApp Desktop")
        self.resize(1100, 800)

        # Conectar la señal de clic al método que abre la ventana
        self.notificacion_clic_signal.connect(self.procesar_clic_notificacion)

        # --- 1. SERVIDOR DE INSTANCIA ÚNICA ---
        self.server = QLocalServer(self)
        self.server.removeServer("WhatsAppLinuxApp") # Limpia bloqueos anteriores
        self.server.listen("WhatsAppLinuxApp")
        self.server.newConnection.connect(self.manejar_nueva_conexion)

        # Rutas de Iconos
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.icon_path = os.path.join(base_dir, "assets", "icon.png")
        if not os.path.exists(self.icon_path):
            self.icon_path = os.path.abspath("assets/icon.png")

        self.setWindowIcon(QIcon(self.icon_path))
        self.notificaciones_activas = []

        # --- 2. SESIÓN PERSISTENTE REFORZADA ---
        storage_path = os.path.expanduser("~/.config/whatsapp-linux-data")
        os.makedirs(storage_path, exist_ok=True)

        self.profile = QWebEngineProfile("WhatsAppWebProfile", self)
        self.profile.setPersistentStoragePath(storage_path)
        self.profile.setCachePath(storage_path)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.profile.setHttpUserAgent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
        self.profile.setHttpAcceptLanguage("es-MX,es;q=0.9,en;q=0.8")
        self.profile.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)

        self.profile.downloadRequested.connect(self.manejar_descarga)
        self.profile.setNotificationPresenter(self.manejar_notificacion)
        
        self.page = CustomWebEnginePage(self.profile, self)
        self.page.featurePermissionRequested.connect(self.conceder_permisos)
        
        self.browser = QWebEngineView()
        self.browser.setPage(self.page)
        self.browser.setUrl(QUrl("https://web.whatsapp.com"))
        self.setCentralWidget(self.browser)

        # Configurar el System Tray
        self.tray_icon = QSystemTrayIcon(self)
        if os.path.exists(self.icon_path):
            self.tray_icon.setIcon(QIcon(self.icon_path))
        else:
            self.tray_icon.setIcon(QIcon.fromTheme("whatsapp"))

        if QSystemTrayIcon.isSystemTrayAvailable():
            tray_menu = QMenu()
            show_action = QAction("Abrir WhatsApp", self)
            show_action.triggered.connect(self.mostrar_ventana)
            tray_menu.addAction(show_action)
            
            quit_action = QAction("Salir", self)
            quit_action.triggered.connect(QApplication.instance().quit)
            tray_menu.addAction(quit_action)

            self.tray_icon.setContextMenu(tray_menu)
            self.tray_icon.show()

    # --- FUNCIONES DE INSTANCIA ÚNICA ---
    def manejar_nueva_conexion(self):
        socket = self.server.nextPendingConnection()
        if socket:
            socket.readyRead.connect(lambda: self.leer_socket(socket))

    def leer_socket(self, socket):
        msg = socket.readAll().data()
        if b"DESPERTAR" in msg:
            self.mostrar_ventana() # Si intentan abrir la app de nuevo, solo maximizamos
        socket.disconnectFromServer()

    # --- FUNCIONES DE DESCARGA Y PERMISOS ---
    def manejar_descarga(self, download):
        default_path = os.path.join(os.path.expanduser("~"), "Descargas", download.downloadFileName())
        path, _ = QFileDialog.getSaveFileName(self, "Guardar archivo", default_path)
        if path:
            download.setDownloadDirectory(os.path.dirname(path))
            download.setDownloadFileName(os.path.basename(path))
            download.accept()

    def conceder_permisos(self, url, feature):
        if feature == QWebEnginePage.Feature.Notifications:
            self.page.setFeaturePermission(url, feature, QWebEnginePage.PermissionPolicy.PermissionGrantedByUser)

    # --- 3. NOTIFICACIONES PUSH CLICKEABLES ---
    def manejar_notificacion(self, notification: QWebEngineNotification):
        self.notificaciones_activas.append(notification)
        
        # Ejecutamos la notificación en un hilo secundario para poder "esperar" el clic del usuario
        # sin congelar la aplicación principal
        def ejecutar_notificacion():
            try:
                # El parámetro '--action=default' hace que el globo de Debian sea "Clickeable"
                res = subprocess.run([
                    "notify-send",
                    notification.title(), notification.message(),
                    "-i", self.icon_path,
                    "-a", "WhatsApp Desktop",
                    "--action=default=Abrir", 
                    "--hint=int:transient:1"
                ], capture_output=True, text=True, check=True)
                
                # Si el usuario hace clic, notify-send imprime "default"
                if "default" in res.stdout:
                    self.notificacion_clic_signal.emit(notification)
            except subprocess.CalledProcessError:
                # Si la versión del sistema operativo es muy antigua y no soporta --action,
                # mandamos la notificación normal de respaldo
                subprocess.run([
                    "notify-send", notification.title(), notification.message(),
                    "-i", self.icon_path, "-a", "WhatsApp Desktop", "--hint=int:transient:1"
                ])
                
        threading.Thread(target=ejecutar_notificacion, daemon=True).start()
        notification.closed.connect(lambda: self.limpiar_notificacion(notification))

    def procesar_clic_notificacion(self, notification):
        self.mostrar_ventana()
        notification.click() # Le avisa a WhatsApp Web que abra ese chat específico

    def limpiar_notificacion(self, notification):
        if notification in self.notificaciones_activas:
            self.notificaciones_activas.remove(notification)

    # --- FUNCIONES DE VENTANA ---
    def mostrar_ventana(self):
        self.show()
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        event.ignore() 
        self.hide()

    def guardar_sesion_segura(self):
        # Esta función se llama sola justo cuando el sistema se va a apagar o cierras la app,
        # forzando el guardado en el disco para no perder la sesión.
        try:
            self.page.deleteLater()
            self.profile.deleteLater()
        except:
            pass

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("WhatsApp Desktop")
    app.setOrganizationName("WhatsAppLinux")
    app.setDesktopFileName("whatsapp-linux.desktop")
    
    # --- 4. VERIFICACIÓN DE INSTANCIA ÚNICA AL ARRANCAR ---
    socket = QLocalSocket()
    socket.connectToServer("WhatsAppLinuxApp")
    if socket.waitForConnected(500):
        # ¡La app ya está abierta en segundo plano!
        # Le enviamos un mensaje para que se despierte y cerramos este proceso nuevo.
        socket.write(b"DESPERTAR")
        socket.waitForBytesWritten(500)
        socket.disconnectFromServer()
        sys.exit(0)

    window = WhatsAppApp()
    
    # Asegurarnos de guardar la sesión en caso de apagado o salida
    app.aboutToQuit.connect(window.guardar_sesion_segura)
    
    window.show()
    sys.exit(app.exec())
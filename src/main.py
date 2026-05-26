import sys
import os
import subprocess
import threading
from PyQt6.QtCore import QUrl, Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QAction, QDesktopServices # <-- Añadimos QDesktopServices
from PyQt6.QtWidgets import QApplication, QMainWindow, QSystemTrayIcon, QMenu, QFileDialog
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineNotification, QWebEngineSettings
from PyQt6.QtNetwork import QLocalSocket, QLocalServer

class CustomWebEnginePage(QWebEnginePage):
    def __init__(self, profile, parent=None):
        super().__init__(profile, parent)

    def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):
        pass # Mantiene la terminal limpia de advertencias de JavaScript

    # --- NUEVO: Interceptar clics en enlaces normales ---
    def acceptNavigationRequest(self, url, _type, isMainFrame):
        if _type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
            # Si el enlace NO es de WhatsApp, lo abrimos en el navegador del sistema
            if "whatsapp.com" not in url.host() and "whatsapp.net" not in url.host():
                QDesktopServices.openUrl(url)
                return False # Cancelamos la carga dentro de nuestra app
        return super().acceptNavigationRequest(url, _type, isMainFrame)

    # --- NUEVO: Interceptar enlaces que exigen abrir "Una nueva pestaña" (target="_blank") ---
    def createWindow(self, _type):
        # Creamos una página invisible temporal para atrapar la URL que WhatsApp intenta abrir
        temp_page = QWebEnginePage(self.profile(), self)
        temp_page.urlChanged.connect(lambda url, p=temp_page: self.abrir_externo(url, p))
        return temp_page

    def abrir_externo(self, url, page):
        QDesktopServices.openUrl(url) # Abre tu Firefox/Chrome predeterminado
        page.deleteLater()            # Destruimos la página temporal

class WhatsAppApp(QMainWindow):
    notificacion_clic_signal = pyqtSignal(QWebEngineNotification, str)

    def __init__(self, icon_path):
        super().__init__()
        self.setWindowTitle("WhatsApp Desktop")
        self.resize(1100, 800)
        self.icon_path = icon_path

        self.notificacion_clic_signal.connect(self.procesar_clic_notificacion)

        # 1. SERVIDOR DE INSTANCIA ÚNICA
        self.server = QLocalServer(self)
        self.server.removeServer("WhatsAppLinuxApp") 
        self.server.listen("WhatsAppLinuxApp")
        self.server.newConnection.connect(self.manejar_nueva_conexion)

        self.setWindowIcon(QIcon(self.icon_path))
        self.notificaciones_activas = []
        self.notification_lock = threading.Lock()

        # 3. SESIÓN PERSISTENTE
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

        # 5. CONFIGURAR SYSTEM TRAY
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(self.icon_path))

        self.init_tray_timer = QTimer(self)
        self.init_tray_timer.timeout.connect(self.intentar_iniciar_tray)
        self.init_tray_timer.start(2000)
        self.intentar_iniciar_tray()

    def intentar_iniciar_tray(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.init_tray_timer.stop()
            tray_menu = QMenu()
            show_action = QAction("Abrir WhatsApp", self)
            show_action.triggered.connect(self.mostrar_ventana)
            tray_menu.addAction(show_action)
            
            quit_action = QAction("Salir", self)
            quit_action.triggered.connect(QApplication.instance().quit)
            tray_menu.addAction(quit_action)

            self.tray_icon.setContextMenu(tray_menu)
            self.tray_icon.activated.connect(self.tray_icon_activated)
            self.tray_icon.show()

    def tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.mostrar_ventana()

    def manejar_nueva_conexion(self):
        socket = self.server.nextPendingConnection()
        if socket:
            socket.readyRead.connect(lambda: self.leer_socket(socket))

    def leer_socket(self, socket):
        msg = socket.readAll().data()
        if b"DESPERTAR" in msg:
            self.mostrar_ventana() 
        socket.disconnectFromServer()

    def manejar_descarga(self, download):
        default_path = os.path.join(os.path.expanduser("~"), "Descargas", download.downloadFileName())
        path, _ = QFileDialog.getSaveFileName(self, "Guardar archivo", default_path)
        if path:
            download.setDownloadDirectory(os.path.dirname(path))
            download.setDownloadFileName(os.path.basename(path))
            download.accept()

    def conceder_permisos(self, url, feature):
        print(f"[PERMISOS] WhatsApp está solicitando permiso para: {feature}", flush=True)
        if feature in (
            QWebEnginePage.Feature.Notifications,
            QWebEnginePage.Feature.MediaAudioCapture,
            QWebEnginePage.Feature.MediaVideoCapture,
            QWebEnginePage.Feature.MediaAudioVideoCapture
        ):
            self.page.setFeaturePermission(url, feature, QWebEnginePage.PermissionPolicy.PermissionGrantedByUser)
            print(f"[PERMISOS] -> Permiso concedido automáticamente.", flush=True)

    def manejar_notificacion(self, notification: QWebEngineNotification):
        tag = f"whatsapp-linux-{notification.title()}"

        print("\n" + "="*50, flush=True)
        print(f"[RECEPCIÓN] Nueva notificación:", flush=True)
        print(f"  -> Remitente : {notification.title()}", flush=True)
        print(f"  -> Mensaje   : {notification.message()}", flush=True)
        print("="*50, flush=True)

        def ejecutar_notificacion():
            try:
                existing_sys_id = None
                historico_mensajes = []

                with self.notification_lock:
                    for n in self.notificaciones_activas:
                        if n['tag'] == tag:
                            existing_sys_id = n['sys_id']
                            historico_mensajes = n.get('mensajes', [])
                            break

                # Agrupamos los mensajes del mismo remitente
                historico_mensajes.append(notification.message())
                mensajes_mostrar = historico_mensajes[-5:]
                cuerpo_notificacion = "\n".join(mensajes_mostrar)

                cmd = [
                    "notify-send",
                    notification.title(), cuerpo_notificacion,
                    "-i", self.icon_path,
                    "-a", "WhatsApp Linux",
                    "-h", f"string:desktop-entry:whatsapp-linux",
                    "--action=default=Abrir",
                    "-p"
                ]

                if existing_sys_id is not None:
                    cmd.extend(["-r", str(existing_sys_id)])

                print(f"[SISTEMA] Ejecutando: {' '.join(cmd)}", flush=True)
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

                sys_id_str = proc.stdout.readline().strip()
                if not sys_id_str.isdigit():
                    proc.wait()
                    if "default" in proc.stdout.read():
                        self.notificacion_clic_signal.emit(notification, tag)
                    return

                sys_id = int(sys_id_str)
                print(f"[SISTEMA] ID asignado/actualizado: {sys_id}", flush=True)

                notif_data = {
                    'qt': notification, 
                    'sys_id': sys_id, 
                    'tag': tag,
                    'process': proc,
                    'mensajes': historico_mensajes
                }

                with self.notification_lock:
                    # Quitamos cualquier registro anterior de este remitente
                    self.notificaciones_activas = [n for n in self.notificaciones_activas if n['tag'] != tag]
                    self.notificaciones_activas.append(notif_data)

                # Esperar a que el usuario interactúe (o que el SO cierre esta burbuja específica)
                stdout, _ = proc.communicate()

                if "default" in stdout:
                    self.notificacion_clic_signal.emit(notification, tag)

                # Limpieza de memoria: Solo borrar si el proceso que acaba de terminar sigue siendo el más reciente
                with self.notification_lock:
                    self.notificaciones_activas = [
                        n for n in self.notificaciones_activas 
                        if n['process'] != proc
                    ]

            except (subprocess.SubprocessError, FileNotFoundError):
                cmd_fallback = [
                    "notify-send", notification.title(), notification.message(),
                    "-i", self.icon_path, "-a", "WhatsApp Linux",
                    "-h", f"string:desktop-entry:whatsapp-linux"
                ]
                subprocess.run(cmd_fallback)

        threading.Thread(target=ejecutar_notificacion, daemon=True).start()

    def procesar_clic_notificacion(self, clicked_notification, clicked_tag):
        print(f"\n[ACCIÓN] Clic detectado. Abriendo chat de: {clicked_tag}", flush=True)
        self.mostrar_ventana()

        try:
            clicked_notification.click() 
        except Exception:
            pass

        with self.notification_lock:
            ids_to_close = [n['sys_id'] for n in self.notificaciones_activas if n['tag'] == clicked_tag]

            print(f"[ACCIÓN] Limpiando {len(ids_to_close)} notificaciones del OS asociadas...", flush=True)
            for sys_id in ids_to_close:
                try:
                    subprocess.run([
                        "gdbus", "call", "--session",
                        "--dest", "org.freedesktop.Notifications",
                        "--object-path", "/org/freedesktop/Notifications",
                        "--method", "org.freedesktop.Notifications.CloseNotification",
                        f"uint32 {sys_id}"
                    ], check=False, capture_output=True)
                    print(f"  -> Notificación {sys_id} forzada a cerrar.", flush=True)
                except Exception:
                    pass 

            self.notificaciones_activas = [n for n in self.notificaciones_activas if n['tag'] != clicked_tag]

    def limpiar_notificacion(self, notification_to_clean):
        with self.notification_lock:
            # Elimina la notificación si el usuario la cierra manualmente
            self.notificaciones_activas = [
                n for n in self.notificaciones_activas if n['qt'] is not notification_to_clean
            ]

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
        try:
            self.page.deleteLater()
            self.profile.deleteLater()
        except Exception:
            pass

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Configuración de identidad de la aplicación (Crucial para Linux/Wayland/GNOME)
    app.setApplicationName("whatsapp-linux")
    app.setDesktopFileName("whatsapp-linux")
    app.setOrganizationName("WhatsAppLinux")
    
    # 2. RUTAS DE ICONOS (Detectar antes de la ventana para el icono de la App)
    if os.path.exists("/usr/share/pixmaps/whatsapp-linux.png"):
        icon_path = "/usr/share/pixmaps/whatsapp-linux.png"
    else:
        # Intentar ruta relativa al script
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_dir, "assets", "icon.png")
    
    app.setWindowIcon(QIcon(icon_path))
    
    # Verificación de instancia única al inicio
    socket = QLocalSocket()
    socket.connectToServer("WhatsAppLinuxApp")
    if socket.waitForConnected(500):
        socket.write(b"DESPERTAR")
        socket.waitForBytesWritten(500)
        socket.disconnectFromServer()
        sys.exit(0)

    window = WhatsAppApp(icon_path)
    app.aboutToQuit.connect(window.guardar_sesion_segura)
    window.show()
    
    sys.exit(app.exec())
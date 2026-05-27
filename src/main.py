# -*- coding: utf-8 -*-

# =========================================================================================
# --- IMPORTACIONES DE MÓDULOS ---
# =========================================================================================
# Módulos estándar de Python
import sys
import os
import subprocess
import threading

# Módulos de PyQt6 para la interfaz gráfica, URLs, señales y temporizadores
from PyQt6.QtCore import QUrl, Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QAction, QDesktopServices
from PyQt6.QtWidgets import QApplication, QMainWindow, QSystemTrayIcon, QMenu, QFileDialog

# Módulos de PyQt6 para el motor web que renderiza WhatsApp Web
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineNotification, QWebEngineSettings

# Módulos de PyQt6 para comunicación entre procesos (usado para instancia única)
from PyQt6.QtNetwork import QLocalSocket, QLocalServer


# =========================================================================================
# --- CLASE CustomWebEnginePage ---
# =========================================================================================
# Hereda de QWebEnginePage para personalizar el comportamiento de la página web cargada.
class CustomWebEnginePage(QWebEnginePage):
    """
    Esta clase extiende QWebEnginePage para interceptar y manejar eventos específicos
    de la página web, como mensajes de la consola de JavaScript y clics en enlaces.
    """
    def __init__(self, profile, parent=None):
        """
        Constructor de la clase.
        - profile: El perfil de sesión (cookies, cache, etc.).
        - parent: El widget padre.
        """
        super().__init__(profile, parent)

    def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):
        """
        Sobrescribe el método que maneja los mensajes de la consola de JavaScript.
        Al dejarlo vacío, evitamos que la terminal se llene de mensajes y advertencias
        de depuración de WhatsApp Web.
        """
        pass

    def acceptNavigationRequest(self, url, _type, isMainFrame):
        """
        Se llama cada vez que el usuario hace clic en un enlace.
        Permite interceptar la navegación antes de que ocurra.
        """
        # Comprueba si la navegación fue iniciada por un clic en un enlace.
        if _type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
            # Si el dominio del enlace NO es de WhatsApp, lo abre en el navegador externo.
            if "whatsapp.com" not in url.host() and "whatsapp.net" not in url.host():
                print(f"[NAVEGACIÓN] Enlace externo detectado: {url.toString()}. Abriendo en navegador del sistema.")
                QDesktopServices.openUrl(url)
                return False  # Cancela la navegación dentro de la aplicación.
        # Para cualquier otro tipo de navegación, permite que continúe normalmente.
        return super().acceptNavigationRequest(url, _type, isMainFrame)

    def createWindow(self, _type):
        """
        Se llama cuando la página web solicita abrir una nueva ventana o pestaña
        (típicamente por enlaces con `target="_blank"`).
        """
        # WhatsApp a veces intenta abrir enlaces (ej. "Términos y condiciones") en una nueva pestaña.
        # Creamos una página "fantasma" temporal para capturar la URL que intenta abrir.
        temp_page = QWebEnginePage(self.profile(), self)
        # Cuando la URL de la página fantasma cambia, llamamos a nuestro método para abrirla externamente.
        temp_page.urlChanged.connect(lambda url, p=temp_page: self.abrir_externo(url, p))
        return temp_page

    def abrir_externo(self, url, page):
        """
        Abre una URL en el navegador web predeterminado del sistema.
        """
        print(f"[NAVEGACIÓN] Enlace 'target_blank' detectado: {url.toString()}. Abriendo en navegador del sistema.")
        QDesktopServices.openUrl(url)  # Abre la URL en Firefox, Chrome, etc.
        page.deleteLater()            # Destruye la página "fantasma" para liberar recursos.


# =========================================================================================
# --- CLASE WhatsAppApp (Ventana Principal) ---
# =========================================================================================
class WhatsAppApp(QMainWindow):
    """
    Clase principal de la aplicación. Define la ventana, la vista web, la bandeja
    del sistema y toda la lógica de integración con el escritorio.
    """
    # Define una señal personalizada que se emitirá cuando el usuario haga clic en una notificación del sistema.
    # Pasa el objeto de notificación de Qt y una etiqueta de identificación.
    notificacion_clic_signal = pyqtSignal(QWebEngineNotification, str)

    def __init__(self, icon_path):
        """
        Constructor de la ventana principal.
        - icon_path: Ruta al archivo de icono de la aplicación.
        """
        super().__init__()
        self.setWindowTitle("WhatsApp Desktop")
        self.resize(1100, 800)  # Tamaño inicial de la ventana
        self.icon_path = icon_path

        # Conecta la señal de clic en notificación a su método de procesamiento.
        self.notificacion_clic_signal.connect(self.procesar_clic_notificacion)

        # --- LÓGICA DE INSTANCIA ÚNICA ---
        # Crea un servidor local para detectar si ya hay una instancia de la app en ejecución.
        self.server = QLocalServer(self)
        # Si un servidor con este nombre ya existe (de una ejecución anterior que no se cerró bien), lo eliminamos.
        self.server.removeServer("WhatsAppLinuxApp")
        # El servidor se pone a escuchar en un socket con un nombre único.
        self.server.listen("WhatsAppLinuxApp")
        # Cuando una nueva instancia intenta conectarse, se llama a `manejar_nueva_conexion`.
        self.server.newConnection.connect(self.manejar_nueva_conexion)

        # --- CONFIGURACIÓN GENERAL ---
        self.setWindowIcon(QIcon(self.icon_path))
        self.notificaciones_activas = []  # Lista para rastrear notificaciones activas del sistema.
        self.notification_lock = threading.Lock()  # Lock para manejar el acceso a la lista de notificaciones desde múltiples hilos.

        # --- CONFIGURACIÓN DE LA SESIÓN PERSISTENTE ---
        # Define una ruta en el directorio del usuario para guardar datos de sesión (cookies, etc.).
        storage_path = os.path.expanduser("~/.config/whatsapp-linux-data")
        os.makedirs(storage_path, exist_ok=True)  # Crea el directorio si no existe.

        # Crea un perfil de motor web con un nombre único.
        self.profile = QWebEngineProfile("WhatsAppWebProfile", self)
        # Asigna la ruta de almacenamiento para que la sesión sea persistente entre reinicios.
        self.profile.setPersistentStoragePath(storage_path)
        self.profile.setCachePath(storage_path)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        # Cambia el User-Agent para evitar que WhatsApp muestre advertencias de navegador no compatible.
        self.profile.setHttpUserAgent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
        self.profile.setHttpAcceptLanguage("es-MX,es;q=0.9,en;q=0.8") # Idiomas preferidos
        self.profile.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)

        # --- CONEXIÓN DE SEÑALES DEL PERFIL ---
        # Conecta la solicitud de descarga de un archivo a nuestro manejador personalizado.
        self.profile.downloadRequested.connect(self.manejar_descarga)
        # Asigna un manejador para presentar las notificaciones web.
        self.profile.setNotificationPresenter(self.manejar_notificacion)

        # --- CREACIÓN DE LA VISTA WEB ---
        # Usa nuestra página personalizada en lugar de la predeterminada.
        self.page = CustomWebEnginePage(self.profile, self)
        # Conecta la solicitud de permisos (cámara, micrófono, etc.) a nuestro manejador.
        self.page.featurePermissionRequested.connect(self.conceder_permisos)

        # Crea el widget de la vista web.
        self.browser = QWebEngineView()
        self.browser.setPage(self.page)
        self.browser.setUrl(QUrl("https://web.whatsapp.com"))  # Carga la URL de WhatsApp Web.
        self.setCentralWidget(self.browser)  # Establece la vista web como el widget central de la ventana.

        # --- CONFIGURACIÓN DE LA BANDEJA DEL SISTEMA (SYSTEM TRAY) ---
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(QIcon(self.icon_path))

        # Intenta iniciar la bandeja del sistema. A veces, el tray no está disponible de inmediato.
        # Se usa un temporizador para reintentar si el primer intento falla.
        self.init_tray_timer = QTimer(self)
        self.init_tray_timer.timeout.connect(self.intentar_iniciar_tray)
        self.init_tray_timer.start(2000)  # Reintenta cada 2 segundos.
        self.intentar_iniciar_tray()

    def intentar_iniciar_tray(self):
        """
        Comprueba si la bandeja del sistema está disponible y, si es así, la configura.
        """
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.init_tray_timer.stop()  # Detiene el temporizador de reintentos.
            
            # Crea el menú contextual para el icono de la bandeja.
            tray_menu = QMenu()
            show_action = QAction("Abrir WhatsApp", self)
            show_action.triggered.connect(self.mostrar_ventana)
            tray_menu.addAction(show_action)

            quit_action = QAction("Salir", self)
            quit_action.triggered.connect(QApplication.instance().quit)
            tray_menu.addAction(quit_action)

            self.tray_icon.setContextMenu(tray_menu)
            # Conecta la activación del icono (clic) a su manejador.
            self.tray_icon.activated.connect(self.tray_icon_activated)
            self.tray_icon.show()
            print("[TRAY] Bandeja del sistema iniciada correctamente.")

    def tray_icon_activated(self, reason):
        """
        Se llama cuando el usuario hace clic en el icono de la bandeja del sistema.
        """
        # Si es un clic normal (no clic derecho, que abre el menú).
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            # Si la ventana está visible, la oculta. Si está oculta, la muestra.
            if self.isVisible():
                self.hide()
            else:
                self.mostrar_ventana()

    def manejar_nueva_conexion(self):
        """
        Manejador para cuando una segunda instancia de la aplicación intenta iniciarse.
        """
        socket = self.server.nextPendingConnection()
        if socket:
            # Lee el mensaje enviado por la nueva instancia.
            socket.readyRead.connect(lambda: self.leer_socket(socket))

    def leer_socket(self, socket):
        """
        Lee el mensaje del socket de la nueva instancia y actúa en consecuencia.
        """
        msg = socket.readAll().data()
        if b"DESPERTAR" in msg:
            # Si recibe la señal de "despertar", muestra la ventana principal.
            self.mostrar_ventana()
        socket.disconnectFromServer()

    def manejar_descarga(self, download):
        """
        Manejador para cuando WhatsApp Web inicia la descarga de un archivo.
        """
        # Abre un diálogo "Guardar como..." para que el usuario elija dónde guardar.
        default_path = os.path.join(os.path.expanduser("~"), "Descargas", download.downloadFileName())
        path, _ = QFileDialog.getSaveFileName(self, "Guardar archivo", default_path)
        if path:
            # Si el usuario selecciona una ruta, configura y acepta la descarga.
            download.setDownloadDirectory(os.path.dirname(path))
            download.setDownloadFileName(os.path.basename(path))
            download.accept()
        else:
            # Si el usuario cancela, la descarga se cancela.
            download.cancel()

    def conceder_permisos(self, url, feature):
        """
        Manejador para solicitudes de permisos de la página web (micrófono, cámara, etc.).
        """
        print(f"[PERMISOS] WhatsApp solicita permiso para: {feature.name}", flush=True)
        # Concede automáticamente los permisos necesarios para notificaciones y llamadas.
        if feature in (
            QWebEnginePage.Feature.Notifications,
            QWebEnginePage.Feature.MediaAudioCapture,
            QWebEnginePage.Feature.MediaVideoCapture,
            QWebEnginePage.Feature.MediaAudioVideoCapture
        ):
            self.page.setFeaturePermission(url, feature, QWebEnginePage.PermissionPolicy.PermissionGrantedByUser)
            print(f"[PERMISOS] -> Permiso concedido automáticamente.", flush=True)

    def manejar_notificacion(self, notification: QWebEngineNotification):
        """
        Recibe las notificaciones de WhatsApp Web y las transforma en notificaciones
        nativas del sistema operativo usando `notify-send`.
        Se ejecuta en un hilo separado para no bloquear la aplicación principal.
        """
        # Crea una etiqueta única para agrupar notificaciones del mismo remitente.
        tag = f"whatsapp-linux-{notification.title()}"
        print(f"\n[RECEPCIÓN] Nueva notificación de: {notification.title()}", flush=True)

        def ejecutar_notificacion_en_hilo():
            """Función que se ejecutará en un hilo para manejar la notificación del sistema."""
            try:
                existing_sys_id = None
                historico_mensajes = []

                # Busca si ya hay una notificación activa del mismo remitente.
                with self.notification_lock:
                    for n in self.notificaciones_activas:
                        if n['tag'] == tag:
                            existing_sys_id = n['sys_id']
                            historico_mensajes = n.get('mensajes', [])
                            break

                # Agrupa mensajes del mismo remitente en una sola notificación.
                historico_mensajes.append(notification.message())
                cuerpo_notificacion = "\n".join(historico_mensajes[-5:]) # Muestra los últimos 5 mensajes

                # Construye el comando `notify-send`.
                cmd = [
                    "notify-send",
                    notification.title(),  # Título (Remitente)
                    cuerpo_notificacion,   # Cuerpo (Mensajes)
                    "-i", self.icon_path,  # Icono
                    "-a", "WhatsApp Linux",# Nombre de la aplicación
                    "-h", f"string:desktop-entry:whatsapp-linux", # Para asociar con el .desktop
                    "--action=default=Abrir", # Añade un botón de acción
                    "-p" # Pide a notify-send que imprima el ID y espere
                ]

                # Si ya existe una notificación, la reemplaza usando su ID.
                if existing_sys_id is not None:
                    cmd.extend(["-r", str(existing_sys_id)])

                # Ejecuta el comando en un subproceso.
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

                # Lee el ID de la notificación que `notify-send` imprime.
                sys_id_str = proc.stdout.readline().strip()
                # Si no obtenemos un ID numérico, puede ser una versión de notify-send que no lo soporta.
                if not sys_id_str.isdigit():
                    proc.wait() # Esperamos a que termine
                    # Comprobamos si la salida contiene "default", que indica un clic en la acción.
                    if "default" in proc.stdout.read():
                        self.notificacion_clic_signal.emit(notification, tag)
                    return

                sys_id = int(sys_id_str)
                print(f"[SISTEMA] Notificación ID asignado/actualizado: {sys_id}", flush=True)

                # Guarda la información de la notificación activa.
                notif_data = {
                    'qt': notification,
                    'sys_id': sys_id,
                    'tag': tag,
                    'process': proc,
                    'mensajes': historico_mensajes
                }

                with self.notification_lock:
                    # Reemplaza cualquier registro anterior del mismo remitente.
                    self.notificaciones_activas = [n for n in self.notificaciones_activas if n['tag'] != tag]
                    self.notificaciones_activas.append(notif_data)

                # Espera a que el proceso `notify-send` termine (el usuario hizo clic o la cerró).
                stdout, _ = proc.communicate()

                # Si el usuario hizo clic en la acción "Abrir".
                if "default" in stdout:
                    self.notificacion_clic_signal.emit(notification, tag)

                # Limpia la notificación de la lista de activas.
                with self.notification_lock:
                    self.notificaciones_activas = [n for n in self.notificaciones_activas if n['process'] != proc]

            except (subprocess.SubprocessError, FileNotFoundError):
                # Plan B: Si `notify-send` falla o no está, usa una versión simple sin acciones.
                cmd_fallback = [
                    "notify-send", notification.title(), notification.message(),
                    "-i", self.icon_path, "-a", "WhatsApp Linux",
                    "-h", "string:desktop-entry:whatsapp-linux"
                ]
                subprocess.run(cmd_fallback, check=False)

        # Inicia el hilo para manejar la notificación.
        threading.Thread(target=ejecutar_notificacion_en_hilo, daemon=True).start()


    def procesar_clic_notificacion(self, clicked_notification, clicked_tag):
        """
        Se ejecuta cuando el usuario hace clic en el botón "Abrir" de una notificación.
        """
        print(f"\n[ACCIÓN] Clic en notificación detectado. Abriendo chat de: {clicked_tag}", flush=True)
        # Muestra y trae la ventana de la aplicación al frente.
        self.mostrar_ventana()

        try:
            # Simula un clic en la notificación dentro de la página web para abrir el chat correcto.
            clicked_notification.click()
        except Exception as e:
            print(f"[ERROR] No se pudo simular el clic en la notificación web: {e}", flush=True)


        # Cierra todas las notificaciones del sistema asociadas a ese chat.
        with self.notification_lock:
            ids_to_close = [n['sys_id'] for n in self.notificaciones_activas if n['tag'] == clicked_tag]
            print(f"[ACCIÓN] Limpiando {len(ids_to_close)} notificaciones del sistema...", flush=True)
            for sys_id in ids_to_close:
                try:
                    # Usa D-Bus para cerrar la notificación del sistema por su ID.
                    subprocess.run([
                        "gdbus", "call", "--session",
                        "--dest", "org.freedesktop.Notifications",
                        "--object-path", "/org/freedesktop/Notifications",
                        "--method", "org.freedesktop.Notifications.CloseNotification",
                        f"uint32 {sys_id}"
                    ], check=False, capture_output=True)
                except Exception:
                    pass # Falla silenciosamente si no se puede cerrar.
            
            # Elimina las notificaciones de la lista activa.
            self.notificaciones_activas = [n for n in self.notificaciones_activas if n['tag'] != clicked_tag]

    def limpiar_notificacion(self, notification_to_clean):
        """
        Elimina una notificación de la lista de seguimiento interna.
        (Este método parece no estar siendo llamado actualmente, pero es buena práctica tenerlo).
        """
        with self.notification_lock:
            self.notificaciones_activas = [
                n for n in self.notificaciones_activas if n['qt'] is not notification_to_clean
            ]

    def mostrar_ventana(self):
        """
        Muestra, desminimiza y trae la ventana al frente de todas las demás.
        """
        self.show()
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        """
        Sobrescribe el evento de cierre de la ventana (clic en la 'X').
        """
        # En lugar de cerrar la aplicación, simplemente la oculta.
        # La aplicación seguirá corriendo en segundo plano con el icono en la bandeja.
        event.ignore()
        self.hide()

    def guardar_sesion_segura(self):
        """
        Se llama justo antes de que la aplicación se cierre por completo.
        Intenta limpiar los objetos del motor web para un cierre limpio.
        """
        try:
            self.page.deleteLater()
            self.profile.deleteLater()
        except Exception:
            pass # Ignora errores durante el cierre.

# =========================================================================================
# --- PUNTO DE ENTRADA PRINCIPAL ---
# =========================================================================================
if __name__ == "__main__":
    # Crea la instancia de la aplicación.
    app = QApplication(sys.argv)

    # --- IDENTIDAD DE LA APLICACIÓN ---
    # Es crucial en Linux (especialmente con Wayland/GNOME) para que el gestor de ventanas
    # asocie correctamente la ventana con su icono y archivo .desktop.
    app.setApplicationName("whatsapp-linux")
    app.setDesktopFileName("whatsapp-linux")
    app.setOrganizationName("WhatsAppLinux")

    # --- DETECCIÓN DE RUTA DEL ICONO ---
    # Comprueba si el icono está instalado en el sistema.
    if os.path.exists("/usr/share/pixmaps/whatsapp-linux.png"):
        icon_path = "/usr/share/pixmaps/whatsapp-linux.png"
    else:
        # Si no, usa el icono local del proyecto (útil para desarrollo).
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_dir, "assets", "icon.png")

    app.setWindowIcon(QIcon(icon_path))

    # --- VERIFICACIÓN DE INSTANCIA ÚNICA AL INICIO ---
    # Intenta conectarse al servidor local.
    socket = QLocalSocket()
    socket.connectToServer("WhatsAppLinuxApp")
    # Si la conexión es exitosa en 500ms, significa que ya hay otra instancia corriendo.
    if socket.waitForConnected(500):
        print("Una instancia ya está en ejecución. Enviando señal para mostrar la ventana.")
        # Envía un mensaje a la instancia existente para que se ponga en primer plano.
        socket.write(b"DESPERTAR")
        socket.waitForBytesWritten(500)
        socket.disconnectFromServer()
        # Cierra esta nueva instancia.
        sys.exit(0)

    # --- INICIALIZACIÓN DE LA VENTANA PRINCIPAL ---
    # Si no hay otra instancia, crea y muestra la ventana principal.
    window = WhatsAppApp(icon_path)
    # Conecta la señal de "a punto de salir" para realizar la limpieza final.
    app.aboutToQuit.connect(window.guardar_sesion_segura)
    window.show()

    # Inicia el bucle de eventos de la aplicación.
    sys.exit(app.exec())

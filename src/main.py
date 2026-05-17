import sys
import os
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtWidgets import QApplication, QMainWindow, QSystemTrayIcon, QMenu
from PyQt6.QtWebEngineWidgets import QWebEngineView
# Importamos QWebEngineNotification para poder controlar los clics en los avisos
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineNotification

class WhatsAppApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("WhatsApp Desktop")
        self.resize(1100, 800)

        # Lista para mantener vivas las notificaciones en memoria y que no se rompa el click
        self.notificaciones_activas = []

        # 1. Configuración del motor web y perfil
        self.browser = QWebEngineView()
        self.page = self.browser.page()
        self.profile = self.page.profile()
        
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.profile.setHttpUserAgent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        self.profile.setHttpAcceptLanguage("es-MX,es;q=0.9,en;q=0.8")

        # Autorizar permisos automáticos (como el de enviar notificaciones)
        self.page.featurePermissionRequested.connect(self.conceder_permisos)
        
        # --- ¡NUEVO!: Interceptamos las notificaciones del sistema ---
        self.profile.setNotificationPresenter(self.manejar_notificacion)
        
        self.browser.setUrl(QUrl("https://web.whatsapp.com"))
        self.setCentralWidget(self.browser)

        # 2. Configurar el System Tray inteligente
        self.tray_available = QSystemTrayIcon.isSystemTrayAvailable()
        
        if self.tray_available:
            self.tray_icon = QSystemTrayIcon(self)
            
            icon_path = os.path.abspath("assets/icon.png")
            if os.path.exists(icon_path):
                self.tray_icon.setIcon(QIcon(icon_path))
            else:
                self.tray_icon.setIcon(QIcon.fromTheme("chat-message-new")) 

            tray_menu = QMenu()
            show_action = QAction("Abrir WhatsApp", self)
            show_action.triggered.connect(self.mostrar_ventana)
            tray_menu.addAction(show_action)
            
            quit_action = QAction("Salir", self)
            quit_action.triggered.connect(QApplication.instance().quit)
            tray_menu.addAction(quit_action)

            self.tray_icon.setContextMenu(tray_menu)
            self.tray_icon.show()

    def conceder_permisos(self, url, feature):
        if feature == QWebEnginePage.Feature.Notifications:
            self.page.setFeaturePermission(url, feature, QWebEnginePage.PermissionPolicy.PermissionGrantedByUser)

    # --- ¡NUEVO!: Captura la notificación y vincula el click ---
    def manejar_notificacion(self, notification: QWebEngineNotification):
        # Guardamos la referencia para que Python no la borre de la memoria antes de tiempo
        self.notificaciones_activas.append(notification)
        
        # Conectamos los eventos
        notification.clicked.connect(self.mostrar_ventana)
        notification.closed.connect(lambda: self.limpiar_notificacion(notification))
        
        # Le decimos al sistema operativo que finalmente muestre la notificación en pantalla
        notification.show()

    def limpiar_notificacion(self, notification):
        if notification in self.notificaciones_activas:
            self.notificaciones_activas.remove(notification)

    # --- ¡NUEVO!: Forzar a la ventana a ponerse al frente de todo ---
    def mostrar_ventana(self):
        self.show()                     # La vuelve a mostrar si estaba oculta (hide)
        self.setWindowState(self.windowState() & ~sys.modules['PyQt6.QtCore'].Qt.WindowState.WindowMinimized) # La desminimiza si estaba en la barra de tareas
        self.raise_()                   # La pone por encima de otras ventanas en Linux
        self.activateWindow()           # Le da el foco del teclado y mouse inmediatamente

    # 3. Minimizar al cerrar (SÓLO SI HAY BANDEJA)
    def closeEvent(self, event):
        if self.tray_available:
            event.ignore()
            self.hide()
        else:
            event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("WhatsAppLinux")
    app.setOrganizationName("ProyectoPersonal")
    
    window = WhatsAppApp()
    window.show()
    
    sys.exit(app.exec())
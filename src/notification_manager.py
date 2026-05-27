# -*- coding: utf-8 -*-

# =========================================================================================
# --- IMPORTACIONES DE MÓDULOS ---
# =========================================================================================
import threading
from PyQt6.QtCore import QObject, pyqtSlot
import subprocess

# =========================================================================================
# --- CLASE NotificationManager ---
# =========================================================================================
# NOTA: Este archivo parece ser una versión alternativa o anterior de la lógica de 
# notificaciones que está integrada en `main.py`. La lógica en `main.py` es la que
# actualmente parece estar en uso, con un manejo más detallado del agrupamiento de
# mensajes. Este gestor es más genérico.

class NotificationManager(QObject):
    """
    Gestiona la creación y la interacción con las notificaciones de escritorio nativas.
    Está diseñado para ejecutarse de forma segura en hilos separados para no bloquear la
    interfaz de usuario principal.
    """
    def __init__(self, app, icon_path):
        """
        Constructor del gestor de notificaciones.
        - app: Referencia a la instancia principal de la aplicación (para poder mostrar la ventana).
        - icon_path: Ruta al archivo de icono que se mostrará en las notificaciones.
        """
        super().__init__()
        self.app = app
        self.icon_path = icon_path
        # Diccionario para rastrear las notificaciones activas por su ID del sistema.
        self.active_notifications = {}
        # Un Lock para evitar problemas de concurrencia al acceder al diccionario desde varios hilos.
        self.lock = threading.Lock()

    @pyqtSlot(str, str, str)
    def show(self, title, message, tag):
        """

        Ranura (slot) pública para mostrar una notificación. Al ser un slot, puede ser
        conectado a señales de Qt.
        
        Inicia un nuevo hilo para hacer el trabajo real, asegurando que la GUI no se congele.
        - title: Título de la notificación (ej. nombre del remitente).
        - message: Contenido del mensaje.
        - tag: Una etiqueta para agrupar notificaciones (ej. "chat-con-juan").
        """
        # Crea y lanza un hilo demonio. 'daemon=True' significa que el hilo no impedirá que la aplicación se cierre.
        threading.Thread(target=self._show_notification, args=(title, message, tag), daemon=True).start()

    def _show_notification(self, title, message, tag):
        """
        Método privado que construye y ejecuta el comando `notify-send` para mostrar
        la notificación del sistema. Este método se ejecuta en un hilo secundario.
        """
        try:
            # Construcción del comando `notify-send`.
            cmd = [
                "notify-send",
                title,
                message,
                "-i", self.icon_path,                                  # Icono de la aplicación.
                "-a", "WhatsApp Desktop",                              # Nombre de la aplicación.
                "-h", f"string:x-dunst-stack-tag:{tag}",                # Pista para apilar notificaciones (usado por Dunst y otros).
                "-h", "string:desktop-entry:whatsapp-linux",           # Asocia la notificación con el archivo .desktop.
                "--action=default,Abrir",                              # Añade una acción por defecto (un botón "Abrir").
                "-p"                                                   # Imprime el ID de la notificación en stdout y espera una acción.
            ]

            # Ejecuta el comando como un subproceso.
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            # Lee la primera línea de la salida estándar, que debería ser el ID de la notificación.
            notification_id_str = proc.stdout.readline().strip()
            
            if notification_id_str.isdigit():
                notification_id = int(notification_id_str)
                # Protegemos el acceso al diccionario con el lock.
                with self.lock:
                    # Almacena el proceso y la información asociada a la notificación.
                    self.active_notifications[notification_id] = {
                        "process": proc,
                        "tag": tag,
                        "title": title
                    }
                
                # Espera a que el proceso `notify-send` termine (el usuario hizo clic o la cerró).
                stdout, _ = proc.communicate()
                # Si la salida contiene "default", el usuario hizo clic en la acción.
                if "default" in stdout:
                    self.handle_click(tag)
                
                # Una vez que la notificación se cierra, la eliminamos del diccionario.
                with self.lock:
                    self.active_notifications.pop(notification_id, None)
            else:
                # Plan B: para servidores de notificaciones que no soportan `-p` y no devuelven un ID.
                stdout, _ = proc.communicate()
                if "default" in stdout:
                    self.handle_click(tag)

        except (FileNotFoundError, subprocess.SubprocessError):
            # Plan C: Si `notify-send` no existe o falla, se ejecuta una versión más simple.
            subprocess.run([
                "notify-send", title, message,
                "-i", self.icon_path, "-a", "WhatsApp Desktop",
                "-h", f"string:x-dunst-stack-tag:{tag}"
            ], check=False)

    def handle_click(self, tag):
        """
        Manejador para cuando el usuario hace clic en la acción de una notificación.
        """
        # Llama al método de la aplicación principal para mostrar la ventana.
        if self.app:
            self.app.mostrar_ventana()
        
        # Cierra todas las notificaciones que compartan la misma etiqueta.
        with self.lock:
            # Se crea una copia de la lista de IDs para evitar modificar el diccionario mientras se itera sobre él.
            ids_to_close = []
            for notif_id, data in self.active_notifications.items():
                if data["tag"] == tag:
                    ids_to_close.append(notif_id)
            
            for notif_id in ids_to_close:
                self.close_notification(notif_id)

    def close_notification(self, notification_id):
        """
        Cierra una notificación específica usando `gdbus` para comunicarse con el
        servidor de notificaciones de freedesktop.
        """
        try:
            # Comando para cerrar la notificación por su ID a través de D-Bus.
            subprocess.run([
                "gdbus", "call", "--session",
                "--dest", "org.freedesktop.Notifications",
                "--object-path", "/org/freedesktop/Notifications",
                "--method", "org.freedesktop.Notifications.CloseNotification",
                f"uint32 {notification_id}" # El ID debe ser un entero de 32 bits sin signo.
            ], check=False, capture_output=True)
        except (FileNotFoundError, subprocess.SubprocessError):
            # Falla silenciosamente si gdbus no está disponible o da un error.
            pass
        finally:
            # En cualquier caso, elimina la notificación del diccionario de seguimiento.
            with self.lock:
                self.active_notifications.pop(notification_id, None)

    def close_all(self):
        """
        Cierra todas las notificaciones activas que este gestor está rastreando.
        """
        with self.lock:
            # Crea una copia de las claves para poder modificar el diccionario durante la iteración.
            ids_to_close = list(self.active_notifications.keys())
            for notif_id in ids_to_close:
                self.close_notification(notif_id)

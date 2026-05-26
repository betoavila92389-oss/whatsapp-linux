import threading
from PyQt6.QtCore import QObject, pyqtSlot
import subprocess

class NotificationManager(QObject):
    def __init__(self, app, icon_path):
        super().__init__()
        self.app = app
        self.icon_path = icon_path
        self.active_notifications = {}
        self.lock = threading.Lock()

    @pyqtSlot(str, str, str)
    def show(self, title, message, tag):
        threading.Thread(target=self._show_notification, args=(title, message, tag), daemon=True).start()

    def _show_notification(self, title, message, tag):
        try:
            cmd = [
                "notify-send",
                title,
                message,
                "-i", self.icon_path,
                "-a", "WhatsApp Desktop",
                "-h", f"string:x-dunst-stack-tag:{tag}",
                "-h", "string:desktop-entry:whatsapp-linux",
                "--action=default,Abrir",
                "-p"
            ]

            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            # Leer el ID de la notificación y almacenar el proceso
            notification_id_str = proc.stdout.readline().strip()
            if notification_id_str.isdigit():
                notification_id = int(notification_id_str)
                with self.lock:
                    self.active_notifications[notification_id] = {
                        "process": proc,
                        "tag": tag,
                        "title": title
                    }
                
                # Esperar la acción del usuario
                stdout, _ = proc.communicate()
                if "default" in stdout:
                    self.handle_click(tag)
                
                # Limpiar la notificación una vez que se cierra o se actúa sobre ella
                with self.lock:
                    self.active_notifications.pop(notification_id, None)
            else:
                # Fallback para servidores que no devuelven ID
                stdout, _ = proc.communicate()
                if "default" in stdout:
                    self.handle_click(tag)

        except (FileNotFoundError, subprocess.SubprocessError) as e:
            # Fallback simple si notify-send falla
            subprocess.run([
                "notify-send", title, message,
                "-i", self.icon_path, "-a", "WhatsApp Desktop",
                "-h", f"string:x-dunst-stack-tag:{tag}"
            ])

    def handle_click(self, tag):
        # Activar la ventana principal
        self.app.mostrar_ventana()
        
        # Cerrar todas las notificaciones con la misma etiqueta
        with self.lock:
            # Creamos una copia de las claves para iterar sobre ellas
            ids_to_close = []
            for notif_id, data in self.active_notifications.items():
                if data["tag"] == tag:
                    ids_to_close.append(notif_id)
            
            for notif_id in ids_to_close:
                self.close_notification(notif_id)

    def close_notification(self, notification_id):
        try:
            subprocess.run([
                "gdbus", "call", "--session",
                "--dest", "org.freedesktop.Notifications",
                "--object-path", "/org/freedesktop/Notifications",
                "--method", "org.freedesktop.Notifications.CloseNotification",
                str(notification_id)
            ], check=False, capture_output=True)
        except (FileNotFoundError, subprocess.SubprocessError):
            pass # Ignorar si gdbus falla o no está disponible
        finally:
            with self.lock:
                self.active_notifications.pop(notification_id, None)

    def close_all(self):
        with self.lock:
            # Creamos una copia de las claves para iterar sobre ellas
            ids_to_close = list(self.active_notifications.keys())
            for notif_id in ids_to_close:
                self.close_notification(notif_id)

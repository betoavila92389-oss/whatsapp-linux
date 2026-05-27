# -*- coding: utf-8 -*-

# =========================================================================================
# --- SCRIPT DE PRUEBA PARA `notify-send` ---
# =========================================================================================
# Este script no es parte de la aplicación principal, sino una herramienta de desarrollo
# para experimentar y entender el comportamiento del comando `notify-send` del sistema.
# Su objetivo es probar la capacidad de reemplazar notificaciones existentes.

import subprocess
import time

# --- 1. ENVIAR PRIMERA NOTIFICACIÓN ---
# Se lanza el comando `notify-send` como un subproceso.
# -p: Pide a `notify-send` que imprima el ID de la notificación en su salida estándar.
# -A "default=Abrir": Añade un botón de acción llamado "Abrir".
# "Test": Es el título de la notificación.
# "Msg 1": Es el cuerpo del mensaje.
# `stdout=subprocess.PIPE` captura la salida para poder leer el ID.
print("Enviando Notificación 1...")
p1 = subprocess.Popen(["notify-send", "-p", "-A", "default=Abrir", "Test", "Msg 1"], stdout=subprocess.PIPE, text=True)

# Leemos el ID que `notify-send` imprimió. `.strip()` elimina espacios o saltos de línea.
id1 = p1.stdout.readline().strip()
print(f"ID de Notificación 1: {id1}")

# Esperamos un segundo para que la notificación sea visible.
time.sleep(1)

# --- 2. REEMPLAZAR LA PRIMERA NOTIFICACIÓN ---
# Se lanza un segundo comando `notify-send`.
# -r [ID]: Es la clave de este script. Le dice a `notify-send` que reemplace
#           la notificación con el ID especificado (id1) en lugar de crear una nueva.
# "Msg 2": Es el nuevo cuerpo del mensaje.
print("
Enviando Notificación 2 para reemplazar la Notificación 1...")
p2 = subprocess.Popen(["notify-send", "-p", "-r", id1, "Test", "Msg 2"], stdout=subprocess.PIPE, text=True)

# Leemos el ID de la "nueva" notificación. En la mayoría de los sistemas, será el mismo ID.
id2 = p2.stdout.readline().strip()
print(f"ID de Notificación 2 (reemplazo): {id2}")

# --- 3. VERIFICAR EL ESTADO DEL PRIMER PROCESO ---
# Esperamos otro momento.
time.sleep(1)
# `p1.poll()` comprueba si el primer proceso (`p1`) ha terminado.
# No bloquea la ejecución, simplemente devuelve el código de salida si ha terminado, o `None` si sigue en ejecución.
p1.poll()
print(f"
Después del reemplazo, ¿el proceso de la Notificación 1 ha terminado? (Código de retorno: {p1.returncode})")

# Nota sobre la ejecución:
# El comportamiento exacto puede variar ligeramente dependiendo del servidor de notificaciones
# que se esté usando en el sistema (como Dunst, Mako, o el de GNOME/KDE).
# Este script ayuda a confirmar cómo se manejan los reemplazos en un entorno específico.
# Cuando `p2` reemplaza la notificación de `p1`, el proceso `p1` generalmente termina.

# Para ver el resultado de las acciones (clics), se debería esperar a que los procesos terminen
# y leer el resto de su `stdout`. Por ejemplo:
# stdout1, _ = p1.communicate()
# if "default" in stdout1:
#     print("¡Clic en la Notificación 1!")

import subprocess
import time

p1 = subprocess.Popen(["notify-send", "-p", "-A", "default=Abrir", "Test", "Msg 1"], stdout=subprocess.PIPE, text=True)
id1 = p1.stdout.readline().strip()
print("ID 1:", repr(id1))

time.sleep(1)

p2 = subprocess.Popen(["notify-send", "-p", "-r", id1, "Test", "Msg 2"], stdout=subprocess.PIPE, text=True)
id2 = p2.stdout.readline().strip()
print("ID 2:", repr(id2))

# Wait a moment, check if p1 exited
time.sleep(1)
p1.poll()
print("p1 returncode:", p1.returncode)

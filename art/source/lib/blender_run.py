"""Клиент постоянных Blender: python3 blender_run.py скрипт.py [-- арг ...]
Берёт первый свободный сервер из BLENDER_SERVER_PORTS (по умолчанию 47117,47118), занятость — через файл-замок.
Если все заняты — ждёт первый. Если серверов нет — запускает Blender обычным способом. Выход — код скрипта."""
import fcntl, json, os, socket, subprocess, sys, tempfile

PORTS = [int(p) for p in os.environ.get('BLENDER_SERVER_PORTS', '47117,47118').split(',')]
BLENDER = os.path.expanduser('~/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender')
PASS_ENV = ('LOOK', 'WB_RENDERS')  # переменные, которые скрипты читают из окружения

argv = sys.argv[1:]
script = os.path.abspath(argv[0])
args = argv[2:] if len(argv) > 1 and argv[1] == '--' else argv[1:]
req = {'script': script, 'args': args, 'cwd': os.getcwd(),
       'env': {k: os.environ[k] for k in PASS_ENV if k in os.environ}}
def lock(port, block):
    f = open(os.path.join(tempfile.gettempdir(), f'blender_server_{port}.lock'), 'w')
    try:
        fcntl.flock(f, fcntl.LOCK_EX | (0 if block else fcntl.LOCK_NB))
        return f
    except BlockingIOError:
        f.close()
        return None


def alive(port):
    try:
        socket.create_connection(('127.0.0.1', port), timeout=1).close()
        return True
    except OSError:
        return False


live = [p for p in PORTS if alive(p)]
if not live:
    sys.exit(subprocess.call([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blender_slot.py'), '-b', '--factory-startup', '--python', script, '--python-exit-code', '1', '--'] + args))
held = None
for p in live:
    held = lock(p, False)
    if held:
        port = p
        break
if not held:
    port = live[0]
    held = lock(port, True)
s = socket.create_connection(('127.0.0.1', port), timeout=5)
s.settimeout(None)
s.sendall((json.dumps(req) + '\n').encode())
data = b''
while not data.endswith(b'\n'):
    chunk = s.recv(1 << 20)
    if not chunk:
        break
    data += chunk
res = json.loads(data)
sys.stdout.write(res['out'])
sys.exit(res['code'])

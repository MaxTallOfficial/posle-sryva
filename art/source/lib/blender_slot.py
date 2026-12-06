"""Очередь на Blender: одновременно не больше BLENDER_SLOTS процессов (по умолчанию 2) на всю машину.
У Mac 8 ГБ памяти: 9 Blender разом уходят в своп и каждый идёт в разы медленнее, чем по очереди.

python3 -I blender_slot.py <аргументы Blender ...>   — ждёт свободное место, потом запускает Blender с этими аргументами.
Место держится, пока Blender работает; освобождается само, даже если процесс упал."""
import fcntl, os, subprocess, sys, tempfile, time

BLENDER = os.path.expanduser('~/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender')
SLOTS = int(os.environ.get('BLENDER_SLOTS', '2'))
DIR = os.path.join(tempfile.gettempdir(), 'blender_slots')
os.makedirs(DIR, exist_ok=True)


def take():
    said = False
    while True:
        for i in range(SLOTS):
            f = open(os.path.join(DIR, f'slot{i}.lock'), 'w')
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except BlockingIOError:
                f.close()
        if not said:
            print(f'[blender_slot] все {SLOTS} места заняты, жду очереди…', file=sys.stderr, flush=True)
            said = True
        time.sleep(5)


held = take()
env = dict(os.environ, PYTHONUNBUFFERED='1')
sys.exit(subprocess.call([BLENDER] + sys.argv[1:], env=env))

# Несколько скриптов подряд в одном вызове постоянного Blender (поток 1): сервер не уходит другим между шагами.
# Запуск: python3 art/source/lib/blender_run.py art/source/lib/run_chain.py -- "скрипт1.py арг арг" "скрипт2.py" …
# Каждый шаг — отдельная строка «путь аргументы»; ошибка шага печатается и цепочка идёт дальше.
import sys, os, runpy, traceback, shlex, time
steps = sys.argv[sys.argv.index('--') + 1:]
for st in steps:
    parts = shlex.split(st)
    path = os.path.abspath(parts[0])
    sys.argv = [path, '--'] + parts[1:]
    t = time.time()
    print('STEP', st, flush=True)
    try:
        runpy.run_path(path, run_name='__main__')
        print('STEP OK %.0fs' % (time.time() - t), st, flush=True)
    except SystemExit:
        print('STEP EXIT %.0fs' % (time.time() - t), st, flush=True)
    except Exception:
        traceback.print_exc()
        print('STEP FAIL', st, flush=True)

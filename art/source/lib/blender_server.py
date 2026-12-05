"""Постоянный Blender для конвейера: не тратим время на запуск на каждый шаг.

Запуск серверов (держать в фоне; второй — с BLENDER_SERVER_PORT=47118):
    Blender -b --factory-startup --python art/source/lib/blender_server.py
Выполнить скрипт:
    python3 art/source/lib/blender_run.py путь/к/скрипту.py -- арг1 арг2

Перед каждым скриптом сцена сбрасывается к заводским настройкам (как --factory-startup),
sys.argv выставляется как при обычном запуске, вывод скрипта возвращается клиенту.
Слушает только 127.0.0.1. Один скрипт за раз.
"""
import bpy, io, json, os, runpy, socket, sys, traceback, contextlib

HOST, PORT = '127.0.0.1', int(os.environ.get('BLENDER_SERVER_PORT', '47117'))


def run(req):
    script, args, cwd, env = req['script'], req.get('args', []), req.get('cwd'), req.get('env', {})
    bpy.ops.wm.read_factory_settings(use_empty=False)
    # модули проекта (lib, скрипты моделей) грузим заново: иначе берутся старые версии и ссылки на объекты прошлой сцены
    proj = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, '__file__', None) or ''
        if f.startswith(proj) and name != __name__:
            del sys.modules[name]
    old_cwd, old_env = os.getcwd(), {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    if cwd:
        os.chdir(cwd)
    sys.argv = [bpy.app.binary_path, '-b', '--python', script, '--'] + args
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    buf, code = io.StringIO(), 0
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            try:
                runpy.run_path(script, run_name='__main__')
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
            except Exception:
                traceback.print_exc()
                code = 1
    finally:
        sys.path.pop(0)
        os.chdir(old_cwd)
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return {'code': code, 'out': buf.getvalue()}


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(4)
    print(f'blender_server: слушаю {HOST}:{PORT}', flush=True)
    while True:
        conn, _ = srv.accept()
        with conn:
            data = b''
            try:
                while not data.endswith(b'\n'):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
            except OSError:
                continue   # клиент оборвал соединение — ждём следующего
            if not data.strip():   # проверка «жив ли сервер» — пустое соединение
                continue
            try:
                req = json.loads(data)
                if req.get('cmd') == 'quit':
                    conn.sendall(b'{"code":0,"out":"bye"}\n')
                    return
                res = run(req)
            except Exception:
                res = {'code': 1, 'out': traceback.format_exc()}
            try:
                conn.sendall((json.dumps(res, ensure_ascii=False) + '\n').encode())
            except OSError:
                pass   # клиент ушёл — сервер живёт дальше


main()

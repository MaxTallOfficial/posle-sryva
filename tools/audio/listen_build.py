#!/usr/bin/env python3
"""Страница прослушивания из того, что лежит в игре: python3 tools/audio/listen_build.py <rows.json из ТЗ> <куда положить sounds.js>.

Переписывает список в tools/audio/listen.html и пишет файл со звуками.
"""
import base64, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
rows = {r["id"].strip("`"): r for r in json.load(open(sys.argv[1]))}
sounds = json.load(open(ROOT / "game/content/core/sounds.json"))
fresh = {p.stem for p in (ROOT / "art/source/audio/q1r").glob("*.mp3")}
MUSIC_NAMES = {"mus_home_day": "В игре: двор днём", "mus_home_night": "В игре: двор ночью", "mus_sortie": "В игре: вылазка",
               "radio_motif": "Мотив Опекуна перед голосом", "sting_build_done": "Стройка закончена", "sting_worker_built": "Работник собран",
               "sting_night": "Наступает ночь", "sting_dawn": "Рассвет", "sting_death": "Гибель героя", "sting_extract": "Вышел с вылазки",
               "sting_collection": "Коллекция собрана"}
# музыка — отдельными файлами: пробные направления, затем то, что стоит в игре
music, files = [], []
for way, ru in (("A", "А"), ("B", "Б"), ("V", "В")):
    for place, where in (("home", "двор"), ("sortie", "вылазка")):
        for tail, extra in (("", ""), ("_2", ", вторая")):
            p = ROOT / f"art/source/audio/probe/mus_{way}_{place}{tail}.mp3"
            if p.exists():
                music.append([f"mus_{way}_{place}{tail}", p.name, f"Проба {ru}: {where}{extra}"])
                files.append(p)
for sid, name in MUSIC_NAMES.items():
    for f in sounds.get(sid, {}).get("files", []):
        stem = Path(f).stem
        music.append([stem + ("_r2" if stem in fresh else ""), stem + ".mp4", name + (" · новый" if stem in fresh else "")])
        files.append(ROOT / "game/public/audio" / f)
groups, packed = {}, {}
for sid, d in sounds.items():
    if d["files"] and sid not in MUSIC_NAMES:
        r = rows[sid]
        for f in d["files"]:
            packed[Path(f).name] = base64.b64encode((ROOT / "game/public/audio" / f).read_bytes()).decode()
        groups.setdefault(r["group"], []).append(
            [sid, (r.get("когда") or sid).capitalize(), int(bool(d.get("loop"))),
             [[Path(f).name, Path(f).stem + ("_r2" if Path(f).stem in fresh else "")] for f in d["files"]]])
data = [[t.split(". ", 1)[1], groups[t]] for t in sorted(groups, key=lambda t: int(t.split(".")[0]))]
page = Path(__file__).with_name("listen.html")
text = page.read_text()
for var, value in (("MUSIC", music), ("G", data)):
    text = re.sub(rf"const {var}=.*?;\n(?=const )", lambda m: f"const {var}=" + json.dumps(value, ensure_ascii=False, separators=(",", ":")) + ";\n",
                  text, count=1, flags=re.S)
page.write_text(text)
Path(sys.argv[2]).write_text("const A=" + json.dumps(packed) + ";\n")
# m4a — тот же контейнер mp4, а расширение .m4a артефакт не раздаёт
print(json.dumps([{"as": "a/" + p.name.replace(".m4a", ".mp4"), "path": str(p)} for p in files], separators=(",", ":")))

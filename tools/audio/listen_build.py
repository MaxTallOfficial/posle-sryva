#!/usr/bin/env python3
"""Страница прослушивания из того, что лежит в игре: python3 tools/audio/listen_build.py <rows.json из ТЗ> <куда положить sounds.js>.

Переписывает список в tools/audio/listen.html и пишет файл со звуками.
"""
import base64, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
rows = {r["id"].strip("`"): r for r in json.load(open(sys.argv[1]))}
sounds = json.load(open(ROOT / "game/content/core/sounds.json"))
groups = {}
for sid, d in sounds.items():
    if d["files"]:
        r = rows[sid]
        groups.setdefault(r["group"], []).append(
            [sid, r.get("что слышно") or r.get("когда") or sid, int(bool(d.get("loop"))),
             [Path(f).name for f in d["files"]]])
data = [[t.split(". ", 1)[1], groups[t]] for t in sorted(groups, key=lambda t: int(t.split(".")[0]))]
page = Path(__file__).with_name("listen.html")
page.write_text(re.sub(r"const G=.*?;\n(?=const list)", lambda m: "const G=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                       page.read_text(), flags=re.S))
# все звуки одним файлом рядом со страницей: публикуются index.html и sounds.js
out = Path(sys.argv[2])
out.write_text("const A=" + json.dumps({Path(f).name: base64.b64encode((ROOT / "game/public/audio" / f).read_bytes()).decode()
                                       for d in sounds.values() for f in d["files"]}) + ";\n")

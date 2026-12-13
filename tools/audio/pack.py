#!/usr/bin/env python3
"""Из сырых mp3 очереди — в игру: обрезка тишины, громкость, m4a, sounds.json, SOURCES.md.

Запуск из корня: python3 tools/audio/pack.py <rows.json из ТЗ>
Повторный запуск переписывает файлы тех же id; id после rows.json — только эти.
"""
import array, json, math, re, subprocess, sys, tempfile, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
Q1, PROBE = ROOT / "art/source/audio/q1", ROOT / "art/source/audio/probe"
REDO = ROOT / "art/source/audio/q1r"  # переделки: имя как у файла в игре, <id>_<n>.mp3
OUT, SOUNDS = ROOT / "game/public/audio", ROOT / "game/content/core/sounds.json"

# номер группы ТЗ -> папка, важность, голосов разом
GROUPS = {"1": ("hero", 1, 2), "2": ("gather", 2, 3), "3": ("combat", 2, 4), "4": ("machines", 2, 3),
          "5": ("shelter", 1, 2), "6": ("loot", 1, 2), "7": ("ui", 1, 2), "8": ("radio", 2, 1),
          "10": ("ambience", 0, 1), "11": ("music", 0, 1)}
# принятое и готовое из пробы: id в ТЗ -> файлы пробы
READY = {i: [i] for i in ("ui_tap", "ready", "sting_dawn", "mower_windup", "mower_off", "loop_sawmill")}
READY |= {"step_grass": [f"step_grass_{n}" for n in (2, 3, 4)],
          "step_dirt": [f"step_dirt_{n}" for n in (1, 2, 3)],
          "step_metal": [f"step_metal_{n}" for n in (1, 2, 3)],
          "step_wood": [f"step_wood_{n}" for n in (1, 2, 3)],
          "hit_wood": [f"chop_wood_{n}" for n in (2, 3, 4, 5)],
          "gun_zip_revolver": [f"gun_zip_revolver_{n}" for n in (2, 3, 4, 5)],
          "ui_claim": [f"ui_claim_{n}" for n in (2, 3, 4, 5)]}
RENAMED = ["wpn_pipe", "wpn_machete", "wpn_fireaxe", "reload", "node_break"]


def gate(d, ch, rate):
    """Тихое между звуками — почти в ноль: иначе после усиления слышен белый шум."""
    n = rate // 50 * ch
    rms = [math.sqrt(sum(v * v for v in d[i:i + n]) / max(1, len(d[i:i + n]))) for i in range(0, len(d), n)]
    floor = sorted(rms)[len(rms) // 5]
    open_ = [r > floor * 2.5 for r in rms]
    g, out = 0.08, array.array("h", d)
    for b in range(len(rms)):
        want = 1.0 if any(open_[max(0, b - 3):b + 2]) else 0.08  # хвост 60 мс, вход на 20 мс раньше
        for k in range(b * n, min(len(d), (b + 1) * n), ch):
            g += (want - g) * (0.02 if want > g else 0.0006)
            for c in range(ch):
                out[k + c] = round(d[k + c] * g)
    return out


def process(src, sid, tmp):
    wav = Path(tmp) / "in.wav"
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(src), str(wav)], check=True)
    with wave.open(str(wav)) as w:
        ch, rate = w.getnchannels(), w.getframerate()
        d = array.array("h", w.readframes(w.getnframes()))
    if ch > 1 and not sid.startswith(("mus_", "sting_", "radio_motif")):  # эффектам стерео не нужно
        d = array.array("h", ((sum(d[i:i + ch]) // ch) for i in range(0, len(d), ch)))
        ch = 1
    loop = sid.startswith(("loop_", "amb_", "mus_")) or sid.endswith(("_move", "_idle", "_loop"))
    peak = max(map(abs, d), default=0) or 1
    if not loop:
        first = next((i for i, v in enumerate(d) if abs(v) > peak * 0.02), 0) // ch
        last = (len(d) - 1 - next((i for i, v in enumerate(reversed(d)) if abs(v) > peak * 0.01), 0)) // ch
        d = d[max(0, first - rate // 200) * ch:(last + rate // 33) * ch]
    if sid == "mower_windup":
        d = d[:int(rate * 0.8) * ch]
    peak = (max(map(abs, d), default=0) or 1) / 32768
    if sid.startswith(("amb_home", "spot_")):  # только то, где пользователь слышал шум
        d = gate(d, ch, rate)
    if sid.startswith(("loop_", "amb_", "mus_")):
        rms = math.sqrt(sum(v * v for v in d) / len(d)) / 32768
        gain = min(10 ** (-21 / 20) / rms, 10 ** (-1 / 20) / peak)
    else:
        gain = 10 ** (-3 / 20) / peak
    gain = min(gain, 10 ** (30 / 20))
    d = array.array("h", (max(-32768, min(32767, round(v * gain))) for v in d))
    if not loop:  # без щелчка на обрезе
        n = min(rate // 100, len(d) // ch)
        for k in range(n):
            for c in range(ch):
                i = len(d) - (k + 1) * ch + c
                d[i] = d[i] * k // n
    out = Path(tmp) / "out.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(d.tobytes())
    return out


def main(rows_path, only=()):
    rows = {r["id"].strip("`"): r for r in json.load(open(rows_path))}
    sounds = json.load(open(SOUNDS))
    listed = []
    q1 = {}
    for p in sorted(Q1.glob("*.mp3")):
        q1.setdefault(re.sub(r"_\d+$", "", p.stem), []).append(p)
    todo = {sid: (files, "q1") for sid, files in q1.items()}
    todo |= {sid: ([PROBE / f"{n}.mp3" for n in names], "probe") for sid, names in READY.items()}
    for old in RENAMED:
        sounds.pop(old, None)
    with tempfile.TemporaryDirectory() as tmp:
        for sid in sorted(todo, key=lambda s: (int(rows[s]["group"].split(".")[0]), s)):
            files, kind = todo[sid]
            g = rows[sid]["group"].split(".")[0]
            folder, prio, voices = GROUPS[g]
            (OUT / folder).mkdir(exist_ok=True)
            names = []
            for n, src in enumerate(files, 1):
                name = f"{folder}/{sid}_{n}.m4a"
                if (REDO / f"{sid}_{n}.mp3").exists():
                    src = REDO / f"{sid}_{n}.mp3"
                names.append(name)
                model = "eleven_music_v2_5" if g == "11" else "eleven_text_to_sound_v3"
                listed.append(f"| {name} | ElevenLabs, {model} | сгенерировано для игры | "
                              f"коммерческая по платному тарифу | https://elevenlabs.io/terms-of-use |")
                if only and sid not in only:  # чужие файлы не перекодируем: m4a каждый раз выходит новым
                    continue
                wav = process(src, sid, tmp)
                with wave.open(str(wav)) as w:
                    rate = "64000" if w.getnchannels() == 1 else "96000"
                subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", rate,
                                str(wav), str(OUT / name)], check=True)
            entry = sounds.get(sid)
            if entry is None:
                entry = sounds[sid] = {"files": [], "bus": "music" if sid.startswith("mus_") else "sfx",
                                       "prio": int(rows[sid].get("в", prio) or prio), "max": voices}
                if rows[sid].get("тип") == "П":
                    entry["loop"] = True
            entry["files"] = names
    lines = ",\n".join(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in sounds.items())
    SOUNDS.write_text("{\n" + lines + "\n}\n")
    md = OUT / "SOURCES.md"
    head = md.read_text().split("|---|---|---|---|---|")[0]
    md.write_text(head + "|---|---|---|---|---|\n" + "\n".join(listed) + "\n")
    print(len(todo), "событий,", len(listed), "файлов")


if __name__ == "__main__":
    main(sys.argv[1], set(sys.argv[2:]))

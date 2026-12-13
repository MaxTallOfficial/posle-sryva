#!/usr/bin/env python3
"""Проверка звуков: длина, пики и перегруз, тишина в начале, громкость, стык петли, вес.

Запуск: python3 tools/audio/check.py <файл или папка> ...
Нужен macOS (afconvert). Громкость — средняя RMS в dBFS, не LUFS.
"""
import array, math, subprocess, sys, tempfile
from pathlib import Path

LOOPS = ("loop_", "amb_")          # по имени: такие играют по кругу
MUSIC = ("mus_",)


def db(v):
    return 20 * math.log10(v) if v > 0 else -120.0


def read(path, tmp):
    out = Path(tmp) / (path.stem + ".wav")
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16", str(path), str(out)], check=True)
    # wave не читает WAVE_FORMAT_EXTENSIBLE (так afconvert пишет из m4a) — разбираем куски сами
    b, i, data = out.read_bytes(), 12, array.array("h")
    while i + 8 <= len(b):
        tag, n = b[i:i + 4], int.from_bytes(b[i + 4:i + 8], "little")
        if tag == b"fmt ":
            ch, rate = int.from_bytes(b[i + 10:i + 12], "little"), int.from_bytes(b[i + 12:i + 16], "little")
        elif tag == b"data":
            data.frombytes(b[i + 8:i + 8 + n])
        i += 8 + n + n % 2
    if sys.byteorder == "big":
        data.byteswap()
    return data, ch, rate


def rms(a):
    return math.sqrt(sum(v * v for v in a) / len(a)) / 32768 if len(a) else 0.0


def check(path, tmp):
    data, ch, rate = read(path, tmp)
    sec = len(data) / ch / rate
    peak = max(map(abs, data), default=0) / 32768
    clipped = sum(1 for v in data if abs(v) >= 32700)
    loud = db(rms(data))
    # тишина в начале: до первого отсчёта громче -45 dBFS
    lead = next((i // ch for i, v in enumerate(data) if abs(v) > 184), len(data) // ch) / rate
    notes = []
    if clipped > 8:
        notes.append(f"перегруз ({clipped} отсчётов у потолка)")
    if peak < 0.1:
        notes.append("очень тихо")
    if lead > 0.05 and not path.stem.startswith(MUSIC):
        notes.append(f"тишина в начале {lead * 1000:.0f} мс")
    seam = ""
    if path.stem.startswith(LOOPS):
        n = int(rate * 0.05) * ch
        jump = db(rms(data[-n:])) - db(rms(data[:n]))
        step = max(abs(data[c] - data[len(data) - ch + c]) for c in range(ch)) / 32768
        seam = f"{jump:+.1f} dB / {step:.3f}"
        if abs(jump) > 6 or step > 0.2:
            notes.append("стык петли слышен")
    kb = path.stat().st_size / 1024
    return (path.name, f"{sec:.2f}", f"{db(peak):.1f}", f"{loud:.1f}", f"{lead * 1000:.0f}",
            seam or "—", f"{kb:.0f}", "; ".join(notes) or "ок")


def main(args):
    files = []
    for a in map(Path, args):
        files += sorted(p for p in a.rglob("*") if p.suffix in (".mp3", ".m4a", ".wav", ".ogg")) if a.is_dir() else [a]
    if not files:
        sys.exit("нет файлов: python3 tools/audio/check.py <файл или папка>")
    print("файл | сек | пик dB | громкость dB | тишина мс | стык петли | КБ | замечания")
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            print(" | ".join(check(f, tmp)))


if __name__ == "__main__":
    main(sys.argv[1:])

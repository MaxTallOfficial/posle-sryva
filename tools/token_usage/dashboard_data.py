#!/usr/bin/env python3
"""Данные для пульта «После Срыва»: чаты, запуски агентов, состав агентов, расход по дням.

  python3 tools/token_usage/dashboard_data.py     # пишет tools/token_usage/out/*.json

Каждый файл — {"rows": [...], "meta": [...]}; пульт читает их как прикреплённые файлы.
Только этот проект: ~/.claude/projects/-Users-maxtall-Farm*.
"""
import glob, json, os, re, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import token_usage as t  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
AGENTS_DIR = os.path.join(REPO, ".claude", "agents")

STAGE = {  # агент → этап пульта
    "object-author": "3D через Tripo", "image-maker": "3D через Tripo", "tripo-operator": "3D через Tripo",
    "tripo-reviewer": "3D через Tripo", "blender-fixer": "3D через Tripo",
    "ui-designer": "Интерфейс 2.0", "ui-screens": "Интерфейс 2.0", "ui-builder": "Интерфейс 2.0",
    "ui-checker": "Интерфейс 2.0", "ui-acceptance": "Интерфейс 2.0", "copywriter": "Интерфейс 2.0",
    "finder": "Общее", "doc-editor": "Общее", "game-dev": "Общее", "ops": "Общее",
    "model-builder": "Старые", "model-reviewer": "Старые",
}
ROLE = {"tripo-reviewer": "приёмка", "ui-acceptance": "приёмка"}
EFFORT_RU = {"low": "низкое", "medium": "среднее", "high": "высокое", "xhigh": "очень высокое", "max": "максимум"}
FAMILY_RU = {"opus": "Opus", "sonnet": "Sonnet", "haiku": "Haiku", "fable": "Fable"}


def first_user_text(path):
    try:
        for line in open(path, errors="replace"):
            if '"type":"user"' not in line:
                continue
            d = json.loads(line)
            c = (d.get("message") or {}).get("content")
            if isinstance(c, str) and not c.startswith("<"):
                return re.sub(r"\s+", " ", c)[:60]
    except Exception:
        pass
    return None


def frontmatter(path):
    meta, body = {}, open(path, encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---", body, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    return meta


def dump(name, rows, meta):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False, indent=0)


def project_name(folder):
    f = folder.split("--claude-worktrees")[0]
    if f.startswith("-Users-maxtall-Farm"): return "Игра (После Срыва)"
    if "spectre" in f.lower(): return "Spectre"
    for key, name in (("Letteros", "Letteros"), ("SiteConstructor", "Letteros"), ("Cameramty", "Cameramty"),
                      ("Vibelock", "Vibelock"), ("SuperProjects", "SuperProjects"), ("scratch", "Разовые чаты")):
        if key in f: return name
    return "Прочее"


def project_rows():
    """Доли проектов по ценам API: сегодня, 7 дней и текущее пятичасовое окно (начало — оценка)."""
    now = datetime.now().astimezone()
    start = (date.today() - timedelta(days=6)).isoformat()
    old, pts = t.PROJECT_GLOB, []
    for d in os.listdir(t.ROOT):
        if not os.path.isdir(os.path.join(t.ROOT, d)): continue
        t.PROJECT_GLOB = glob.escape(d)
        pts += [(r["ts"], r["cost"], project_name(d)) for r in t.collect(day_from=start)]
    t.PROJECT_GLOB = old
    for f in glob.glob(os.path.join(HERE, "external", "usage-*.json")):  # другие компьютеры: remote_usage.py
        for r in json.load(open(f, encoding="utf-8"))["rows"]:
            ts = datetime.fromisoformat(r["hour"])
            if ts.astimezone().date().isoformat() < start: continue
            name = "Spectre" if "spectre" in r["project"].lower() else r["project"] + " (другой компьютер)"
            pts.append((ts, r["cost"], name))
    pts.sort(key=lambda x: x[0])
    group = lambda n: n if n in ("Игра (После Срыва)", "Spectre") else "Остальное"  # пульт открыт по ссылке: без названий
    pts = [(ts, c, group(n)) for ts, c, n in pts]
    block = None
    for ts, _, _ in pts:  # окно 5 ч открывается первым шагом после конца прошлого, с начала часа
        if block is None or ts >= block + timedelta(hours=5):
            block = ts.astimezone().replace(minute=0, second=0, microsecond=0)
    if block and now >= block + timedelta(hours=5): block = None
    today = date.today()
    out = []
    for period, keep in (("5-часовое окно", lambda ts: block is not None and ts >= block),
                         ("Сегодня", lambda ts: ts.astimezone().date() == today),
                         ("7 дней", lambda ts: True)):
        sums = {"Игра (После Срыва)": 0.0, "Spectre": None}
        for ts, c, name in pts:
            if keep(ts): sums[name] = (sums.get(name) or 0.0) + c
        total = sum(v for v in sums.values() if v) or 0
        for name, v in sorted(sums.items(), key=lambda kv: -(kv[1] or -1)):
            out.append({"period": period, "project": name, "cost": None if v is None else round(v, 2),
                        "share": None if v is None or not total else round(100 * v / total, 1)})
    label = block.strftime("%H:%M") + "–" + (block + timedelta(hours=5)).strftime("%H:%M") if block else "нет активного"
    return out, label


def main():
    today = date.today().isoformat()
    week_from = (date.today() - timedelta(days=6)).isoformat()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows = t.collect()

    # --- имена чатов: заголовок, иначе первая фраза пользователя
    titles = t.session_titles()
    for proj in glob.glob(os.path.join(t.ROOT, t.PROJECT_GLOB)):
        for f in glob.glob(os.path.join(proj, "*.jsonl")):
            sid = os.path.basename(f)[:-6]
            if sid not in titles:
                titles[sid] = first_user_text(f) or ("Без названия " + sid[:8])

    # --- запуски подагентов: одна строка на файл подагента
    runs = {}
    for f, sid, meta in t.iter_files():
        if meta is None:
            continue
        key = f
        runs[key] = {"sid": sid, "meta": meta or {}, "first": None, "last": None,
                     "steps": 0, "cost": 0.0, "model": None, "effort": None}
    # сопоставим строки с файлами: collect не хранит файл, поэтому пройдём заново быстро
    for key, r in runs.items():
        seen = set()
        for line in open(key, errors="replace"):
            if '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            msg = d.get("message") or {}
            u = msg.get("usage")
            if not u or d.get("type") != "assistant" or msg.get("model") == "<synthetic>":
                continue
            mid = msg.get("id")
            if mid in seen:
                continue
            seen.add(mid)
            ts = d.get("timestamp")
            r["first"] = r["first"] or ts
            r["last"] = ts
            r["steps"] += 1
            r["cost"] += t.cost(msg.get("model"), u)
            r["model"] = msg.get("model")
            r["effort"] = d.get("effort") or r["effort"]

    run_rows = []
    for key, r in runs.items():
        if not r["first"]:
            continue
        day = t.local_day(r["first"])
        if day < week_from:
            continue
        m = r["meta"]
        a, b = datetime.fromisoformat(r["first"].replace("Z", "+00:00")), datetime.fromisoformat(r["last"].replace("Z", "+00:00"))
        run_rows.append({
            "run": os.path.basename(key)[6:-6][:10],
            "chat": titles.get(r["sid"], r["sid"][:8]),
            "agent": m.get("agentType") or "без типа",
            "task": m.get("description") or "—",
            "model": FAMILY_RU.get(t.family(r["model"]), r["model"]),
            "effort": EFFORT_RU.get(r["effort"], r["effort"] or "—"),
            "started": r["first"], "ended": r["last"],
            "minutes": round((b - a).total_seconds() / 60, 1),
            "steps": r["steps"], "cost": round(r["cost"], 2),
            "status": "закончил" if m.get("finished") else ("работает" if (datetime.now(timezone.utc) - b).total_seconds() < 900 else "прервался"),
        })
    run_rows.sort(key=lambda x: x["started"], reverse=True)

    # --- чаты
    chats = defaultdict(lambda: {"cost_today": 0.0, "cost_7d": 0.0, "cost_all": 0.0, "steps_7d": 0,
                                 "ctx_7d": 0, "main_steps_7d": 0, "last": "", "models": defaultdict(int), "agents_7d": 0})
    for r in rows:
        c = chats[r["session"]]
        c["cost_all"] += r["cost"]
        if r["day"] == today:
            c["cost_today"] += r["cost"]
        if r["day"] >= week_from:
            c["cost_7d"] += r["cost"]
            c["steps_7d"] += 1
            if r["agent"] == "main":
                c["ctx_7d"] += r["ctx"]; c["main_steps_7d"] += 1
                c["models"][t.family(r["model"])] += 1
            if r["agent"] == "main":
                c["last_model"] = t.family(r["model"])
    for rr in run_rows:
        pass
    agents_by_sid = defaultdict(int)
    for key, r in runs.items():
        if r["first"] and t.local_day(r["first"]) >= week_from:
            agents_by_sid[r["sid"]] += 1
    # последнее время — по файлу главного чата
    last_by_sid = {}
    for proj in glob.glob(os.path.join(t.ROOT, t.PROJECT_GLOB)):
        for f in glob.glob(os.path.join(proj, "*.jsonl")):
            last_by_sid[os.path.basename(f)[:-6]] = datetime.fromtimestamp(os.path.getmtime(f), timezone.utc).isoformat(timespec="seconds")
    chat_rows = []
    for sid, c in chats.items():
        if c["cost_7d"] < 0.01:
            continue
        model = c.get("last_model") or "—"
        chat_rows.append({
            "chat": titles.get(sid, sid[:8]), "chat_id": sid[:8],
            "model": FAMILY_RU.get(model, model),
            "last_active": last_by_sid.get(sid, ""),
            "cost_today": round(c["cost_today"], 2), "cost_7d": round(c["cost_7d"], 2), "cost_all": round(c["cost_all"], 2),
            "history_k": round(c["ctx_7d"] / max(c["main_steps_7d"], 1) / 1000),
            "agents_7d": agents_by_sid.get(sid, 0),
        })
    chat_rows.sort(key=lambda x: x["last_active"], reverse=True)

    # --- состав агентов
    used = defaultdict(lambda: [0, 0.0])
    for rr in run_rows:
        used[rr["agent"]][0] += 1; used[rr["agent"]][1] += rr["cost"]
    roster = []
    for p in sorted(glob.glob(os.path.join(AGENTS_DIR, "*.md"))):
        fm = frontmatter(p)
        name = fm.get("name") or os.path.basename(p)[:-3]
        desc = fm.get("description", "")
        roster.append({
            "agent": name, "stage": STAGE.get(name, "Другое"), "role": ROLE.get(name, "работа"),
            "model": FAMILY_RU.get(fm.get("model", ""), fm.get("model", "как у чата")),
            "effort": EFFORT_RU.get(fm.get("effort", ""), fm.get("effort", "—")),
            "limit_k": int(fm["autoCompactWindow"]) // 1000 if fm.get("autoCompactWindow", "").isdigit() else None,
            "does": re.split(r"(?<=\.)\s", desc.split(")", 1)[-1].strip(" .—"), 1)[0][:160],
            "runs_7d": used[name][0], "cost_7d": round(used[name][1], 2),
        })
    order = ["3D через Tripo", "Интерфейс 2.0", "Общее", "Старые", "Другое"]
    roster.sort(key=lambda x: (order.index(x["stage"]) if x["stage"] in order else 9))

    # --- по дням и моделям
    daily = defaultdict(float)
    for r in rows:
        daily[(r["day"], FAMILY_RU.get(t.family(r["model"]), "?"))] += r["cost"]
    daily_rows = [{"day": d, "model": m, "cost": round(v, 2)} for (d, m), v in sorted(daily.items())]

    src = {"label": "Скрипт", "value": "tools/token_usage/dashboard_data.py"}
    when = {"label": "Собрано", "value": now}
    note = {"label": "Деньги", "value": "по ценам API; при подписке — доля лимита"}
    dump("chats.json", chat_rows, [src, when, note])
    dump("agent_runs.json", run_rows, [src, when, note])
    dump("roster.json", roster, [src, when, {"label": "Источник", "value": ".claude/agents/*.md"}])
    dump("daily.json", daily_rows, [src, when, note])
    proj_rows, win = project_rows()
    dump("projects.json", proj_rows, [{"label": "Источник", "value": "журналы Claude Code этого Mac, все проекты"}, when, note,
         {"label": "Пятичасовое окно (оценка по первому шагу)", "value": win},
         {"label": "Другие компьютеры", "value": "по присланным файлам расхода, точность до часа; без них Spectre не посчитан"}])
    print(f"chats {len(chat_rows)}, runs {len(run_rows)}, roster {len(roster)}, days {len(daily_rows)} → {OUT}")


if __name__ == "__main__":
    main()

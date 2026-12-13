#!/usr/bin/env python3
"""Расход токенов Claude Code по проекту «После Срыва» (только папка Farm и её worktree).

Читает переписки из ~/.claude/projects/-Users-maxtall-Farm*/ (главные чаты и подагенты),
считает токены и условную стоимость по ценам API, группирует по дням, чатам, моделям,
типам агентов и инструментам.

  python3 tools/token_usage/token_usage.py                 # всё время
  python3 tools/token_usage/token_usage.py --day 2026-12-10  # один день
  python3 tools/token_usage/token_usage.py --days 1        # вчера+сегодня (для ежедневной проверки)
  python3 tools/token_usage/token_usage.py --json out.json

Цены — $ за 1M токенов (API, 2026-11): вход / выход / чтение кэша; запись кэша на 1 ч = 2× входа.
При подписке это не деньги, а доля лимита — но пропорции те же.
"""
import argparse, glob, json, os, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.expanduser("~/.claude/projects")
PROJECT_GLOB = "-Users-maxtall-Farm*"   # только «После Срыва»: Farm и его worktree

PRICES = {  # in, out, cache_read
    "opus": (4.0, 20.0, 0.20),
    "sonnet": (2.0, 10.0, 0.10),
    "haiku": (0.10, 0.50, 0.01),
    "fable": (8.0, 40.0, 0.20),
}

def family(model):
    m = (model or "").lower()
    for k in PRICES:
        if k in m:
            return k
    return "opus"

def cost(model, u):
    pin, pout, pcr = PRICES[family(model)]
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0)
    w5m = cc.get("ephemeral_5m_input_tokens", 0)
    if not cc:
        w1h = u.get("cache_creation_input_tokens", 0)
    return (u.get("input_tokens", 0) * pin + w5m * pin * 1.25 + w1h * pin * 2.0
            + u.get("cache_read_input_tokens", 0) * pcr + u.get("output_tokens", 0) * pout) / 1e6

def session_titles():
    titles = {}
    for d in glob.glob(os.path.join(ROOT, PROJECT_GLOB, "*", "custom-title.json")):
        try:
            titles[os.path.basename(os.path.dirname(d))] = json.load(open(d)).get("customTitle")
        except Exception:
            pass
    return titles

def iter_files():
    for proj in glob.glob(os.path.join(ROOT, PROJECT_GLOB)):
        for f in glob.glob(os.path.join(proj, "*.jsonl")):
            sid = os.path.basename(f)[:-6]
            yield f, sid, None
        for f in glob.glob(os.path.join(proj, "*", "subagents", "*.jsonl")):
            sid = f.split(os.sep)[-3]
            meta = {}
            mp = f[:-6] + ".meta.json"
            if os.path.exists(mp):
                try:
                    meta = json.load(open(mp))
                except Exception:
                    pass
            yield f, sid, meta

def local_day(ts):
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date().isoformat()

def collect(day_from=None, day_to=None):
    titles = session_titles()
    rows = []
    for f, sid, meta in iter_files():
        seen = set()
        pending_tools = []
        try:
            fh = open(f, errors="replace")
        except Exception:
            continue
        for line in fh:
            if '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            msg = d.get("message") or {}
            u = msg.get("usage")
            if not u or d.get("type") != "assistant":
                continue
            ts = d.get("timestamp")
            if not ts:
                continue
            day = local_day(ts)
            if (day_from and day < day_from) or (day_to and day > day_to):
                continue
            tools = [c.get("name") for c in msg.get("content") or [] if isinstance(c, dict) and c.get("type") == "tool_use"]
            mid = msg.get("id") or d.get("requestId")
            if mid in seen:  # одна реплика пишется несколькими строками — usage один
                if rows and rows[-1]["mid"] == mid:
                    rows[-1]["tools"] += tools
                continue
            seen.add(mid)
            model = msg.get("model") or "?"
            if model == "<synthetic>":
                continue
            rows.append({
                "mid": mid, "day": day, "ts": datetime.fromisoformat(ts.replace("Z", "+00:00")), "session": sid, "title": titles.get(sid) or sid[:8],
                "agent": (meta or {}).get("agentType") if meta is not None else "main",
                "agent_desc": (meta or {}).get("description"),
                "model": model, "effort": d.get("effort"),
                "in": u.get("input_tokens", 0), "cw": u.get("cache_creation_input_tokens", 0),
                "cr": u.get("cache_read_input_tokens", 0), "out": u.get("output_tokens", 0),
                "ctx": u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0),
                "cost": cost(model, u), "tools": tools,
            })
    return rows

def agg(rows, key):
    out = defaultdict(lambda: {"calls": 0, "cost": 0.0, "out": 0, "cr": 0, "cw": 0, "ctx_sum": 0})
    for r in rows:
        k = key(r)
        a = out[k]
        a["calls"] += 1; a["cost"] += r["cost"]; a["out"] += r["out"]
        a["cr"] += r["cr"]; a["cw"] += r["cw"]; a["ctx_sum"] += r["ctx"]
    for a in out.values():
        a["avg_ctx"] = a["ctx_sum"] // max(a["calls"], 1)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["cost"]))

def fmt(n):
    return f"{n/1e6:.1f}M" if n >= 1e6 else f"{n/1e3:.0f}k"

def print_table(title, data, limit=15):
    total = sum(a["cost"] for a in data.values()) or 1
    print(f"\n## {title}")
    print(f"{'':44} {'$':>8} {'%':>5} {'вызовов':>8} {'ср.контекст':>11} {'выход':>7} {'запись кэша':>11}")
    for k, a in list(data.items())[:limit]:
        name = str(k)[:44]
        print(f"{name:44} {a['cost']:8.2f} {100*a['cost']/total:5.1f} {a['calls']:8} {fmt(a['avg_ctx']):>11} {fmt(a['out']):>7} {fmt(a['cw']):>11}")

def tool_costs(rows):
    """Стоимость вызова делим поровну между инструментами, которые он вызвал."""
    out = defaultdict(lambda: {"calls": 0, "cost": 0.0, "out": 0, "cr": 0, "cw": 0, "ctx_sum": 0})
    for r in rows:
        tl = r["tools"] or ["(текст без инструментов)"]
        for t in tl:
            if t and t.startswith("mcp__"):
                t = "mcp:" + t.split("__")[1][:12] + ":" + t.split("__")[-1]
            a = out[t]
            a["calls"] += 1; a["cost"] += r["cost"] / len(tl); a["ctx_sum"] += r["ctx"]
            a["out"] += r["out"] // len(tl); a["cw"] += r["cw"] // len(tl)
    for a in out.values():
        a["avg_ctx"] = a["ctx_sum"] // max(a["calls"], 1)
    return dict(sorted(out.items(), key=lambda kv: -kv[1]["cost"]))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--day"); p.add_argument("--days", type=int)
    p.add_argument("--json")
    a = p.parse_args()
    dfrom = dto = None
    if a.day:
        dfrom = dto = a.day
    elif a.days is not None:
        dfrom = (date.today() - timedelta(days=a.days)).isoformat()
    rows = collect(dfrom, dto)
    total = sum(r["cost"] for r in rows)
    print(f"# Расход токенов «После Срыва» {dfrom or 'всё время'}…{dto or 'сегодня'}: ${total:.2f} (по ценам API), вызовов {len(rows)}")
    print_table("По дням", dict(sorted(agg(rows, lambda r: r["day"]).items())), 40)
    print_table("По моделям", agg(rows, lambda r: r["model"]))
    print_table("По агентам (main = сам чат)", agg(rows, lambda r: f"{r['agent']} [{family(r['model'])}]"))
    print_table("По чатам (вместе с их подагентами)", agg(rows, lambda r: r["title"]), 20)
    print_table("Подагенты по задачам", agg([r for r in rows if r["agent"] != "main"], lambda r: f"{r['agent']}: {r['agent_desc']}"), 20)
    print_table("По инструментам", tool_costs(rows), 25)
    big = [r for r in rows if r["ctx"] > 300_000]
    print(f"\nВызовов с контекстом > 300k: {len(big)}, их стоимость ${sum(r['cost'] for r in big):.2f}")
    cw = sum(r['cw'] for r in rows); cr = sum(r['cr'] for r in rows)
    print(f"Кэш: прочитано {fmt(cr)}, записано {fmt(cw)} (доля записи {100*cw/max(cw+cr,1):.1f}%)")
    if a.json:
        json.dump({"total": total, "rows": len(rows),
                   "by_day": agg(rows, lambda r: r["day"]),
                   "by_model": agg(rows, lambda r: r["model"]),
                   "by_agent": agg(rows, lambda r: r["agent"]),
                   "by_session": agg(rows, lambda r: r["title"]),
                   "by_tool": tool_costs(rows)}, open(a.json, "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()

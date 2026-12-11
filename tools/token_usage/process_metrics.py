#!/usr/bin/env python3
"""Как работали чаты и агенты за день: повторы, ошибки, ожидание, тяжёлые выводы, рост контекста.

  python3 tools/token_usage/process_metrics.py --day 2026-12-10 [--min-steps 15] [--top 12]

Только проект «После Срыва» (~/.claude/projects/-Users-maxtall-Farm*). Печатает короткую сводку:
по каждому чату/агенту с заметным числом шагов — признаки лишней работы. Ничего не меняет.
"""
import argparse, glob, json, os, re
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.expanduser("~/.claude/projects")
POLL = re.compile(r"\bsleep\s+\d|tripo_get_(model|image)_task")


def text_len(c):
    if isinstance(c, str):
        return len(c)
    if isinstance(c, list):
        return sum(len(x.get("text", "")) if isinstance(x, dict) else len(str(x)) for x in c)
    return 0


def local_day(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d")
    except Exception:
        return ""


def analyse(path, day):
    steps = 0
    tools = Counter()
    reads = Counter()
    errors = Counter()
    ids = {}
    big = []
    poll = 0
    ctx_first = ctx_last = 0
    first_user = ""
    title = ""
    models = set()
    same_cmd = Counter()
    for line in open(path, errors="replace"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        if d.get("customTitle"):
            title = d["customTitle"]
        ts = d.get("timestamp", "")
        if ts and local_day(ts) != day:
            continue
        m = d.get("message") or {}
        c = m.get("content")
        if d.get("type") == "assistant":
            u = m.get("usage") or {}
            tot = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            if tot:
                steps += 1
                ctx_first = ctx_first or tot
                ctx_last = tot
            if m.get("model"):
                models.add(m["model"])
            if isinstance(c, list):
                for b in c:
                    if b.get("type") != "tool_use":
                        continue
                    n = b["name"]
                    inp = b.get("input") or {}
                    ids[b["id"]] = n
                    tools[n] += 1
                    if n == "Read":
                        reads[(inp.get("file_path"), inp.get("offset"), inp.get("limit"))] += 1
                    if n == "Bash":
                        cmd = (inp.get("command") or "")
                        if POLL.search(cmd):
                            poll += 1
                        same_cmd[cmd[:120]] += 1
                    elif POLL.search(n):
                        poll += 1
        elif d.get("type") == "user" and isinstance(c, list):
            for b in c:
                if b.get("type") == "tool_result":
                    n = ids.get(b.get("tool_use_id"), "?")
                    ln = text_len(b.get("content"))
                    if ln > 20000:
                        big.append((ln, n))
                    if b.get("is_error"):
                        errors[n] += 1
        elif d.get("type") == "user" and not first_user and isinstance(c, str):
            first_user = c[:90].replace("\n", " ")
    return dict(file=path, title=title, first=first_user, steps=steps, tools=tools,
                rereads=sum(v - 1 for v in reads.values() if v > 1),
                rereads_top=[k[0] for k, v in reads.most_common(2) if v > 2],
                errors=sum(errors.values()), err_by=errors.most_common(2),
                big=sorted(big, reverse=True)[:3], poll=poll,
                repeat_cmds=sum(v - 1 for v in same_cmd.values() if v > 2),
                ctx_first=ctx_first, ctx_last=ctx_last, models=sorted(models))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    ap.add_argument("--min-steps", type=int, default=15)
    ap.add_argument("--top", type=int, default=12)
    a = ap.parse_args()
    rows = []
    for proj in glob.glob(os.path.join(ROOT, "-Users-maxtall-Farm*")):
        for p in glob.glob(proj + "/*.jsonl") + glob.glob(proj + "/*/subagents/*.jsonl"):
            if datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d") < a.day:
                continue
            r = analyse(p, a.day)
            if r["steps"] >= a.min_steps:
                kind = "агент" if "/subagents/" in p else "чат"
                meta = p[:-6] + ".meta.json"
                if kind == "агент" and os.path.exists(meta):
                    try:
                        j = json.load(open(meta))
                        r["title"] = r["title"] or f'{j.get("agentType", "")} {j.get("description", "")}'.strip()
                    except Exception:
                        pass
                r["kind"] = kind
                # «вес» лишней работы
                r["waste"] = r["rereads"] + r["errors"] * 2 + r["poll"] + r["repeat_cmds"] + sum(1 for _ in r["big"]) * 3
                rows.append(r)
    rows.sort(key=lambda r: -r["waste"])
    print(f"# Как работали за {a.day}: {len(rows)} чатов и агентов с {a.min_steps}+ шагами; показано {min(a.top, len(rows))} с наибольшей лишней работой\n")
    for r in rows[:a.top]:
        t = (r["title"] or r["first"] or os.path.basename(r["file"]))[:70]
        tops = ", ".join(f"{k} {v}" for k, v in r["tools"].most_common(3))
        print(f"- [{r['kind']}] {t} | шагов {r['steps']}, контекст {r['ctx_first']//1000}→{r['ctx_last']//1000} тыс. | {tops}")
        flags = []
        if r["rereads"]: flags.append(f"перечитал то же {r['rereads']} раз" + (f" ({', '.join(os.path.basename(str(x)) for x in r['rereads_top'])})" if r["rereads_top"] else ""))
        if r["errors"]: flags.append(f"ошибок инструментов {r['errors']} ({', '.join(f'{n} {c}' for n, c in r['err_by'])})")
        if r["poll"] > 5: flags.append(f"ожидание/опрос {r['poll']} раз")
        if r["repeat_cmds"]: flags.append(f"те же команды повторял {r['repeat_cmds']} раз")
        if r["big"]: flags.append("тяжёлые выводы: " + ", ".join(f"{n} {ln//1000} тыс. симв." for ln, n in r["big"]))
        if r["ctx_last"] > 2 * max(r["ctx_first"], 1) and r["ctx_last"] > 150000: flags.append("контекст вырос больше чем вдвое")
        print("    " + ("; ".join(flags) if flags else "без явных признаков"))


if __name__ == "__main__":
    main()

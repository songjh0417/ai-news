"""data/news.json -> public/index.html(최신)과 public/날짜.html(날짜별). 그날 뉴스는 data/archive/날짜.json에 보관한다. 검증에 실패하면 기존 페이지를 건드리지 않고 종료한다."""
import json, sys
from datetime import datetime, timedelta
from html import escape as e
from pathlib import Path
R = Path(__file__).parent
A = R/"data/archive"
def load(p): return json.loads(p.read_text("utf-8"))
def check(d):
    a, b = (datetime.fromisoformat(d[k]) for k in ("window_start", "window_end"))
    errs = []
    if b - a != timedelta(hours=24): errs.append("수집 구간이 24시간이 아님")
    if len(d["stories"]) < 3: errs.append("기사가 3건 미만")
    for s in d["stories"]:
        if not s["sources"]: errs.append("출처 없음: " + s["title"])
        if any(not x["url"].startswith(("https://", "http://")) for x in s["sources"]): errs.append("잘못된 링크: " + s["title"])
        if "T" in s["published"]:
            if not a <= datetime.fromisoformat(s["published"]) <= b: errs.append("24시간 범위 밖: " + s["title"])
        elif not s.get("date_note"): errs.append("시각 미상 표기 필요: " + s["title"])
    return errs
news = load(R/"data/news.json")
days = {p.stem: load(p) for p in A.glob("????-??-??.json")}
days[news["window_end"][:10]] = news
errs = [f"[{k}] {x}" for k, d in sorted(days.items()) for x in check(d)]
errs += [f"[{k}] 파일 이름과 날짜가 다름" for k, d in days.items() if d["window_end"][:10] != k]
if errs: sys.exit("\n".join(errs))
W = "월화수목금토일"
def when(s):
    if "T" not in s["published"]: return e(s["date_note"])
    t = datetime.fromisoformat(s["published"]); return f"{t.month}월 {t.day}일 {t:%H:%M}"
def card(s):
    src = "".join(f'<li><a href="{e(x["url"])}" target="_blank" rel="noopener noreferrer">{e(x["name"])}</a></li>' for x in s["sources"])
    return (f'<article><h3>{e(s["title"])}</h3><p>{e(s["summary"])}</p>'
            f'<footer><span>{when(s)}</span><ul aria-label="출처">{src}</ul></footer></article>')
f = lambda t: f"{t.month}월 {t.day}일 {t:%H:%M}"
order = sorted(days, reverse=True); latest = order[0]
def tabs(cur):
    out = ""
    for m in sorted({k[:7] for k in order}, reverse=True):
        li = ""
        for k in (k for k in order if k[:7] == m):
            t = datetime.fromisoformat(k); href = "./" if k == latest else k + ".html"
            li += (f'<li><a href="{href}"{" aria-current=page" if k == cur else ""}>{t.month}월 {t.day}일 ({W[t.weekday()]})'
                   f'<span>{len(days[k]["stories"])}건</span></a></li>')
        out += f'<details{" open" if m in (cur[:7], latest[:7]) else ""}><summary>{m[:4]}년 {int(m[5:])}월</summary><ul>{li}</ul></details>'
    return out
def page(k):
    d = days[k]; a, b = (datetime.fromisoformat(d[x]) for x in ("window_start", "window_end")); body = ""
    for sec in ("국내", "해외"):
        L = [s for s in d["stories"] if s["section"] == sec]
        if L: body += f'<section><h2>{sec}</h2><div>{"".join(map(card, L))}</div></section>'
    out = (R/"template.html").read_text("utf-8")
    for key, v in {"TITLE": "오늘의 AI 뉴스" if k == latest else "지난 AI 뉴스", "LATEST": "true" if k == latest else "false",
                   "DATE": f"{b.year}년 {b.month}월 {b.day}일 {W[b.weekday()]}요일", "RANGE": f"{f(a)} ~ {f(b)} 보도",
                   "COUNT": str(len(d["stories"])), "ISO": b.isoformat(), "DAYS": tabs(k), "BODY": body}.items(): out = out.replace("{{%s}}" % key, v)
    return out
pages = {k: page(k) for k in order}
P = R/"public"; P.mkdir(exist_ok=True); A.mkdir(parents=True, exist_ok=True)
(A/f'{news["window_end"][:10]}.json').write_text(json.dumps(news, ensure_ascii=False, indent=1), "utf-8")
for k, h in pages.items(): (P/f"{k}.html").write_text(h, "utf-8")
(P/"index.html").write_text(pages[latest], "utf-8")
print("ok", len(news["stories"]), "/ 보관", len(days), "일")

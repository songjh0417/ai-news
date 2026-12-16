"""data/news.json -> public/index.html. 검증에 실패하면 기존 페이지를 건드리지 않고 종료한다."""
import json, sys
from datetime import datetime, timedelta
from html import escape as e
from pathlib import Path
R = Path(__file__).parent
d = json.loads((R/"data/news.json").read_text("utf-8"))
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
if errs: sys.exit("\n".join(errs))
W = "월화수목금토일"
def when(s):
    if "T" not in s["published"]: return e(s["date_note"])
    t = datetime.fromisoformat(s["published"]); return f"{t.month}월 {t.day}일 {t:%H:%M}"
def card(s):
    src = "".join(f'<li><a href="{e(x["url"])}" target="_blank" rel="noopener noreferrer">{e(x["name"])}</a></li>' for x in s["sources"])
    return (f'<article><h3>{e(s["title"])}</h3><p>{e(s["summary"])}</p>'
            f'<footer><span>{when(s)}</span><ul aria-label="출처">{src}</ul></footer></article>')
body = ""
for sec in ("국내", "해외"):
    L = [s for s in d["stories"] if s["section"] == sec]
    if L: body += f'<section><h2>{sec}</h2><div>{"".join(map(card, L))}</div></section>'
f = lambda t: f"{t.month}월 {t.day}일 {t:%H:%M}"
out = (R/"template.html").read_text("utf-8")
for k, v in {"DATE": f"{b.year}년 {b.month}월 {b.day}일 {W[b.weekday()]}요일", "RANGE": f"{f(a)} ~ {f(b)} 보도",
             "COUNT": str(len(d["stories"])), "ISO": b.isoformat(), "BODY": body}.items(): out = out.replace("{{%s}}" % k, v)
(R/"public").mkdir(exist_ok=True); (R/"public/index.html").write_text(out, "utf-8"); print("ok", len(d["stories"]))

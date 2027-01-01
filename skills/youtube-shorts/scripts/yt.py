#!/usr/bin/env python3
"""만든 숏츠를 유튜브에 올리고 확인한다. 브라우저는 ELDO만 쓴다.

    python3 yt.py list JOB               쇼츠 목록(제목, 공개 상태, 날짜)
    python3 yt.py upload JOB 번호 …        올리기 → 본편 연결 → 예약 → 표지 → 확인
    python3 yt.py resume JOB 번호          멈춘 업로드 창을 이어서 한다. 다시 올리지 않는다
    python3 yt.py cover JOB 번호 …         표지만 바꾼다
    python3 yt.py verify JOB [번호 …]      편집 화면과 목록을 다시 읽어 대조한다
    python3 yt.py record JOB [번호 …]      확인을 통과한 편을 중복 방지 장부에 적는다
    python3 yt.py done JOB               이 작업의 브라우저 공간을 닫는다
"""

import hashlib
import json
import os
import re
import subprocess as sp
import sys
import unicodedata
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
CAB = HOME / ".connect-ai/connect-ai-browser/current/bin/cab.mjs"
PERSONAL = LEDGER = None  # 따로 쓰는 공용 장부가 있으면 여기에 적는다
CHECK = HERE / "check_upload.py"
LOCAL = HOME / ".local/share/youtube-shorts/uploaded.json"  # 공용 장부가 없는 컴퓨터에서 쓰는 기록
BAD = re.compile(r'[\\/:*?"<>|]')


def nfc(s):
    return unicodedata.normalize("NFC", s)


def squeeze(s):
    return " ".join(nfc(s).split())


def die(m):
    sys.exit("중단: " + m)


class Job:
    def __init__(j, d):
        j.dir = Path(d).expanduser().resolve()
        j.c = json.loads((j.dir / "shorts.json").read_text("utf-8"))
        j.clips = j.c["clips"]
        o = Path(j.c["out"]).expanduser()
        j.out = o if o.is_absolute() else j.dir / o
        j.yt = j.dir / "yt"
        j.yt.mkdir(exist_ok=True)

    def ids(j, a):
        for k in a:
            if k not in j.clips:
                die(f"{k}번은 shorts.json에 없습니다")
        return a or [k for k in j.clips if j.idf(k).exists()]

    def idf(j, k):
        return j.yt / f"{k}.id"

    def title(j, k):
        return squeeze(re.sub(r"[\[\]]", "", j.clips[k]["title"].replace("/", " ")))

    def file(j, k):
        return j.out / (f"{k}. " + BAD.sub("", j.title(k)).strip() + ".mp4")

    def cover(j, k):
        return j.out / f"표지/{k}.jpg"

    def desc(j, k):
        m, c = j.c["main"], j.clips[k]
        return f"{c['desc']}\n\n본편 보기: {m['title']}\nhttps://youtu.be/{m['id']}\n\n{c['tags']}"

    def when(j, k):
        p = j.clips[k].get("publish_at")
        return datetime.fromisoformat(p) if p else None

    def call(j, op, k="목록"):
        v = {"op": op, "key": k, "dir": str(j.yt), "space": "shorts-" + j.dir.name[:24], "channelId": j.c["channel_id"], "main": j.c["main"]}
        if k in j.clips:
            f, t = j.file(k), j.when(k)
            v |= {"title": j.title(k), "fileTitle": nfc(f.stem), "description": j.desc(k), "videoPath": str(f), "cover": str(j.cover(k)), "idFile": str(j.idf(k))}
            v["visibility"] = j.clips[k].get("visibility", "UNLISTED")
            if t:
                v["schedule"] = {"date": f"{t.year}. {t.month}. {t.day}.", "time": f"{'오전' if t.hour < 12 else '오후'} {t.hour % 12 or 12}:{t.minute:02d}"}
            if j.idf(k).exists():
                v["videoId"] = j.idf(k).read_text().strip()
        s = j.yt / f"run_{op}_{k}_{os.getpid()}.mjs"  # 실행마다 이름이 달라야 동시에 돌려도 섞이지 않는다
        s.write_text("const JOB = " + json.dumps(v, ensure_ascii=False) + ";\n" + (HERE / "studio.js").read_text("utf-8"), "utf-8")
        try:
            r = sp.run(["node", CAB, "nodejs", "-f", s], capture_output=True, text=True, timeout=900, env={**os.environ, "CAB_AGENT": "claude-shorts"})
        finally:
            s.unlink()
        m = re.findall(r"^RESULT (.*)$", r.stdout, re.M)
        return json.loads(m[-1]) if m else {"ok": False, "code": "NO_RESULT", "message": (r.stdout + r.stderr)[-400:]}


def local_log():
    return json.loads(LOCAL.read_text("utf-8")) if LOCAL.exists() else {}


def many(f, ids):
    """탭 세 개까지 동시에 쓴다. 세 개는 2027-01-01에 문제가 없었다."""
    with ThreadPoolExecutor(3) as p:
        return list(p.map(f, ids))


def listing(j, _):
    r = j.call("list")
    if not r["ok"]:
        die(r["message"])
    for x in r["rows"]:
        print(" | ".join([x["id"] or "-", x["title"], x["visibility"], x["restrictions"], x["date"]]))


def ready(j, k):
    """올리기 전 확인. 하나라도 어긋나면 올리지 않는다."""
    f, c = j.file(k), j.clips[k]
    if not j.c.get("privacy", "").strip():
        die("shorts.json의 privacy가 비었습니다. 화면과 말의 개인정보를 점검한 결과를 적으세요")
    for p, n in ((f, "완성 영상"), (j.cover(k), "표지")):
        if not p.exists():
            die(f"{k}번 {n}이(가) 없습니다: {p}")
    if not c.get("desc") or not c.get("tags"):
        die(f"{k}번 desc와 tags를 채우세요")
    t = j.when(k)
    if t and t <= datetime.now():
        die(f"{k}번 예약 시각이 지났습니다: {t}")
    if j.idf(k).exists():
        die(f"{k}번은 이미 올렸습니다({j.idf(k).read_text()}). resume나 verify를 쓰세요")
    u = {
        "file": str(f),
        "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
        "channel_id": j.c["channel_id"],
        "visibility": "PRIVATE" if t else c.get("visibility", "UNLISTED"),
        "title": j.title(k),
        "description": j.desc(k),
        "chapters": [],
    }
    p = j.yt / f"{k}_upload.json"
    p.write_text(json.dumps(u, ensure_ascii=False, indent=1), "utf-8")
    r = sp.run([sys.executable, CHECK, p], capture_output=True, text=True)
    if r.returncode:
        die(f"{k}번 업로드 검사: {r.stdout}{r.stderr}")
    a = j.yt / f"{k}_action.json"
    a.write_text(r.stdout, "utf-8")
    if not (LEDGER and LEDGER.exists()):
        old = local_log().get(u["channel_id"] + " " + u["sha256"])
        if old:
            die(f"{k}번은 이미 올린 파일입니다: {old}")
    else:
        r = sp.run([sys.executable, "-B", LEDGER, "check", "--cwd", PERSONAL, "--spec", a], capture_output=True, text=True)
        # 장부는 이미 올린 파일이어도 종료 번호 0을 준다. 답의 action을 읽는다.
        # review는 같은 채널에 다른 영상이 있다는 뜻이라 늘 나온다
        if r.returncode or json.loads(r.stdout).get("action") not in ("allow", "review"):
            die(f"{k}번은 장부에서 막혔습니다. 이미 올린 파일인지 확인하세요: {(r.stdout + r.stderr)[:300]}")
    return f"{k}. {j.title(k)} → " + (f"{t:%Y-%m-%d %H:%M} 예약" if t else u["visibility"])


def check(j, ids):
    for k in ids or list(j.clips):
        print(ready(j, k))


def after(j, ids):
    """표지를 바꾸고 다시 읽는다."""
    bad = [(k, r) for k, r in zip(ids, many(lambda k: j.call("cover", k), ids)) if not r["ok"]]
    for k, r in bad:
        print(f"{k}번 표지 멈춤: {r['message']}")
    return verify(j, ids) + len(bad)


def upload(j, ids):
    if not ids:
        die("올릴 번호를 적으세요")
    check(j, j.ids(ids))
    R = many(lambda k: j.call("upload", k), ids)
    for k, r in zip(ids, R):
        print(f"{k}번", "올림 https://youtu.be/" + r["id"] if r["ok"] else f"멈춤 [{r['code']}] {r['message']}")
    good = [k for k, r in zip(ids, R) if r["ok"]]
    return (after(j, good) if good else 0) + len(ids) - len(good)


def resume(j, ids):
    if len(ids) != 1 or not j.idf(ids[0]).exists():
        die("올리다 멈춘 번호 하나를 적으세요")
    r = j.call("resume", ids[0])
    if not r["ok"]:
        die(f"[{r['code']}] {r['message']}")
    return after(j, ids)


def cover(j, ids):
    if not ids:
        die("표지를 바꿀 번호를 적으세요")
    for k in j.ids(ids):
        if not j.cover(k).exists() or not j.idf(k).exists():
            die(f"{k}번 표지 파일이나 올린 기록이 없습니다")
    return after(j, ids)


def public(v):
    """로그인하지 않은 사람에게 보이는지"""
    try:
        with urllib.request.urlopen(f"https://www.youtube.com/oembed?url=https://youtu.be/{v}&format=json", timeout=15) as r:
            return r.status == 200
    except urllib.error.HTTPError:
        return False
    except OSError:
        return None


def verify(j, ids):
    ids = j.ids(ids)
    if not ids:
        die("올린 숏츠가 없습니다")
    R = many(lambda k: j.call("verify", k), ids)
    L = j.call("list")
    if not L["ok"]:
        print("목록을 읽지 못했습니다:", L["message"])
    rows = {x["id"]: x for x in L.get("rows", [])}
    bad = 0
    for k, r in zip(ids, R):
        v, t = j.idf(k).read_text().strip(), j.when(k)
        x = rows.get(v, {})
        P = []
        if not r["ok"]:
            P.append(r["message"])
        else:
            if r["title"] != j.title(k):
                P.append("제목이 다릅니다")
            if r["description"] != squeeze(j.desc(k)):
                P.append("설명이 다릅니다")
            if squeeze(j.c["main"]["title"]) not in r["link"]:
                P.append("본편이 연결되지 않았습니다")
            if not x:
                P.append("목록에 없습니다")
            elif t and t > datetime.now():
                if "예약" not in r["visibility"] or f"{t.year}. {t.month}. {t.day}." not in x["date"]:
                    P.append(f"예약이 다릅니다: {r['visibility']} / {x['date']}")
                if public(v):
                    P.append("예약 전인데 밖에서 보입니다")
            n = sum(y["title"] == j.title(k) for y in rows.values())
            if n > 1:
                P.append(f"같은 제목이 {n}개입니다")
        w = {"id": v, "url": f"https://youtu.be/{v}", "problems": P, "checked_at": datetime.now().isoformat(timespec="seconds"), "row": x, **r}
        (j.yt / f"{k}_verify.json").write_text(json.dumps(w, ensure_ascii=False, indent=1), "utf-8")
        print(f"{k}번 https://youtu.be/{v} | {x.get('visibility', '')} | {x.get('date', '')} | 제한 {x.get('restrictions') or '-'} |", "정상" if not P else ", ".join(P))
        bad += len(P)
    return bad


def record(j, ids):
    bad = 0
    for k in j.ids(ids):
        f = j.yt / f"{k}_verify.json"
        v = json.loads(f.read_text("utf-8")) if f.exists() else {}
        if v.get("problems") != []:
            die(f"{k}번은 verify를 통과하지 않았습니다")
        a = json.loads((j.yt / f"{k}_action.json").read_text("utf-8"))
        a["result_state"] = "verified_completed"
        a["evidence"] = [
            {"kind": "youtube_video", "reference": v["url"]},
            {"kind": "studio", "reference": f"https://studio.youtube.com/video/{v['id']}/edit"},
            {"kind": "verification", "reference": f"{v['visibility']}, 제목·설명·본편 연결 확인 {v['checked_at']}"},
        ]
        if not (LEDGER and LEDGER.exists()):
            u = json.loads((j.yt / f"{k}_upload.json").read_text("utf-8"))
            LOCAL.parent.mkdir(parents=True, exist_ok=True)
            LOCAL.write_text(json.dumps(local_log() | {u["channel_id"] + " " + u["sha256"]: v["url"]}, ensure_ascii=False, indent=1), "utf-8")
            print(k, "기록:", v["url"])
            continue
        p = j.yt / f"{k}_record.json"
        p.write_text(json.dumps(a, ensure_ascii=False, indent=1), "utf-8")
        r = sp.run([sys.executable, "-B", LEDGER, "record", "--cwd", PERSONAL, "--spec", p], capture_output=True, text=True)
        print(k, (r.stdout or r.stderr).replace("\n", " ")[:160])
        bad += r.returncode != 0
    return bad


def done(j, _):
    print(j.call("done"))


def main():
    F = dict(list=listing, check=check, upload=upload, resume=resume, cover=cover, verify=verify, record=record, done=done)
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in F:
        sys.exit(__doc__)
    sys.exit(1 if F[a[0]](Job(a[1]), a[2:]) else 0)


if __name__ == "__main__":
    main()

"""본편 영상에서 숏츠를 만드는 도구. 작업 폴더(JOB)의 shorts.json과 scenes.py를 읽는다.

    bash shorts.sh plan JOB               구간마다 자막, 길이, 끝나는 곳을 보여 준다
    bash shorts.sh titles JOB             제목 모양을 한 판에 모은다
    bash shorts.sh prepare JOB [번호 …]     얼굴 프레임과 말소리를 꺼낸다
    bash shorts.sh sheet JOB 번호 [초 …]     장면 확인용 한 판. 초는 본편 시각이다
    bash shorts.sh lint JOB [번호 …]        첫 화면, 짧은 장면, 긴 자막을 찾는다
    bash shorts.sh render JOB [번호 …]      완성 영상과 SRT를 만든다. 끊기면 이어서 한다
    bash shorts.sh check JOB [번호 …]       완성 영상을 다시 읽어 검사한다
    bash shorts.sh cover JOB 번호 [프레임]    표지 후보를 보여 준다. 프레임을 적으면 그 화면으로 정한다
"""

import glob
import json
import os
import re
import shutil
import subprocess as sp
import sys
import types
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CACHE = Path.home() / "Library/Caches/youtube-shorts"


def die(m):
    sys.exit("중단: " + m)


def run(*a, **k):
    return sp.run([str(x) for x in a], capture_output=True, text=True, **k)


# ---------- 그림 도구: scenekit.py를 세로 칸 크기로 불러온다 ----------
def load_kit():
    P = [HERE / "scenekit.py", HERE.parent.parent / "youtube-solo-infographic/scripts/scenekit.py", Path.home() / ".claude/skills/youtube-solo-infographic/scripts/scenekit.py"]
    f = next((p for p in P if p.exists()), None)
    if not f:
        die("그림 도구 scenekit.py를 찾지 못했습니다")
    s = f.read_text("utf-8")
    if s.count("W, H = 1920, 1080") != 1:
        die(f"그림 도구의 화면 크기 줄이 바뀌었습니다: {f}")
    m = types.ModuleType("shortskit")
    m.__file__ = str(f)
    exec(compile(s.replace("W, H = 1920, 1080", "W, H = 1080, 1060"), str(f), "exec"), m.__dict__)
    return m


KIT = load_kit()
W, H = KIT.W, KIT.H

# ---------- 확정한 모양 (references/style.md) ----------
NAVY, YELLOW, WHITE = (7, 57, 103), (255, 236, 128), (255, 255, 255)
VIDEO_Y, VIDEO_H = 520, 920  # 영상 칸
TITLE_Y = (256, 414)  # 제목 두 줄의 가운데
CAPTION_Y = 1346
SPEED = 1.2


def font(size, weight=8):
    F = [f for d in ("~/Library/Fonts", "/Library/Fonts") for f in glob.glob(os.path.expanduser(f"{d}/Paperlogy-{weight}*.ttf"))]
    if not F:
        die(f"Paperlogy 글꼴(굵기 {weight})이 없습니다. 9가지 굵기를 모두 설치하세요")
    return ImageFont.truetype(F[0], size)


def place(t, s, wt, gap, sp_):
    """글자끼리 실제로 가장 가까운 틈을 gap으로 똑같이 맞춘다."""
    f = font(s, wt)
    P, edge, right = [], None, 0
    for ch in t:
        if ch == " ":
            edge = None
            right += sp_ * s
            continue
        M = Image.new("L", (s * 2, s * 2), 0)
        ImageDraw.Draw(M).text((s // 2, int(s * 1.4)), ch, fill=255, font=f, anchor="ls")
        a = np.array(M) > 110
        L = np.where(a.any(1), a.argmax(1), 10**6).astype(float)
        R = np.where(a.any(1), a.shape[1] - 1 - a[:, ::-1].argmax(1), -(10**6)).astype(float)
        k = int(s * 0.05)
        Rm = np.array([R[max(0, i - k) : i + k + 1].max() for i in range(len(R))])
        x0 = (right - L.min()) if edge is None else max((edge - L).max() + gap * s, right - L.min() - 0.13 * s)
        P.append((ch, x0 + s // 2))
        edge = Rm + x0
        right = R.max() + x0
    return P, right


def parse_title(s):
    """'일은 [AI]가 다 하는데' → [(글자, 네모칸 여부, 앞 틈)]. 대괄호 옆을 띄어 쓰면 넓게, 붙이면 좁게 놓는다."""
    out, wide = [], False
    for p in re.split(r"(\[[^\]]+\])", s.strip()):
        if not p:
            continue
        box = p[0] == "["
        t = p[1:-1] if box else p
        gap = 0.13 if wide or (not box and t[0] == " ") else 0.05
        wide = not box and t[-1] == " "
        if t.strip():
            out.append((t.strip(), box, gap))
    return out


def title_line(im, cy, runs, size, bx=0.13, wt=8):
    k = 3
    s = size * k
    f = font(s, wt)
    L = Image.new("RGBA", (1080 * k, int(size * 1.7) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    loose = lambda t: t.startswith("ㅇㅋ")  # 좁히면 'ㅇㅋ'가 '여'로 읽힌다
    Q = [place(t, s, wt, 0.13 if loose(t) else 0.030, 0.30 if loose(t) else 0.17) for t, _, _ in runs]
    w = [q[1] + (2 * bx * s if r[1] else 0) for q, r in zip(Q, runs)]
    G_ = [0] + [r[2] * s for r in runs[1:]]
    X = (L.width - sum(w) - sum(G_)) / 2
    a = f.getbbox("대맞", anchor="ls")
    up, dn = -a[1], a[3]
    base = L.height / 2 + (up - dn) / 2
    for (t, box, _), (P, _), q, gp in zip(runs, Q, w, G_):
        X += gp
        if box:
            d.rounded_rectangle((X, base - up - 0.11 * s, X + q, base + dn + 0.11 * s), 0.06 * s, fill=YELLOW)
        for ch, x in P:
            d.text((X + x + (bx * s if box else 0), base), ch, fill=NAVY if box else WHITE, font=f, anchor="ls")
        X += q
    L = L.resize((1080, L.height // k), Image.LANCZOS)
    im.paste(L, (0, int(cy - L.height / 2)), L)
    return round((sum(w) + sum(G_)) / k)


def draw_title(im, title):
    L = [parse_title(x) for x in title.split("/")]
    if len(L) != 2:
        die(f"제목은 '/'로 나눈 두 줄입니다: {title}")
    for runs, cy, z, mx in zip(L, TITLE_Y, (124, 136), (960, 980)):
        while title_line(Image.new("RGB", (1080, 1920)), cy, runs, z) > mx and z > 60:
            z -= 2
        title_line(im, cy, runs, z)


def caption(t, s=66):
    """반투명 남색 상자와 흰 글씨. 테두리 없음."""
    k = 3
    f = font(s * k, 5)
    x0, _, x1, _ = f.getbbox(t, anchor="ls")
    L = Image.new("RGBA", (x1 - x0 + 84 * k, int(s * 1.72) * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    d.rounded_rectangle((0, 0, L.width - 1, L.height - 1), 12 * k, fill=(20, 28, 60, 234))
    d.text((42 * k - x0, L.height / 2), t, fill="white", font=f, anchor="lm")
    return L.resize((L.width // k, L.height // k), Image.LANCZOS)


# ---------- 작업 읽기 ----------
def plain(title):
    return unicodedata.normalize("NFC", " ".join(re.sub(r"[\[\]]", "", title.replace("/", " ")).split()))


def safe(s):
    return re.sub(r'[\\/:*?"<>|]', "", s).strip()


class Job:
    def __init__(j, d):
        j.dir = Path(d).expanduser().resolve()
        f = j.dir / "shorts.json"
        if not f.exists():
            die(f"shorts.json이 없습니다: {f}")
        j.c = json.loads(f.read_text("utf-8"))
        j.face = j.path(j.c["face"])
        j.voice = j.path(j.c.get("voice") or j.c["face"])
        j.srt = j.path(j.c["srt"])
        j.out = j.path(j.c["out"])
        # 프레임 그림이 수천 장이라 NAS가 아니라 이 컴퓨터의 캐시에 둔다
        j.work = j.path(j.c["work"]) if j.c.get("work") else CACHE / (unicodedata.normalize("NFC", j.dir.parent.parent.name) + "__" + unicodedata.normalize("NFC", j.dir.name))
        j.clips = j.c["clips"]
        for p in (j.face, j.voice, j.srt):
            if not p.exists():
                die(f"파일이 없습니다: {p}")
        r = run("ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,avg_frame_rate", "-of", "json", j.face)
        v = json.loads(r.stdout)["streams"][0]
        if v["r_frame_rate"] != v["avg_frame_rate"]:
            print("주의: 프레임 간격이 고르지 않은 영상입니다. 입 모양을 꼭 확인하세요.")
        j.rate = v["r_frame_rate"]
        a, b = map(int, j.rate.split("/"))
        j.fps = a / b
        j.fast = f"{round(a * SPEED)}/{b}"
        j.size = (v["width"], v["height"])
        j.cues = KIT.read_srt(j.srt)

    def path(j, p):
        p = Path(p).expanduser()
        return p if p.is_absolute() else j.dir / p

    def ids(j, a):
        for k in a:
            if k not in j.clips:
                die(f"{k}번은 shorts.json에 없습니다")
        return a or list(j.clips)

    def span(j, k):
        """(첫 프레임, 끝 프레임). 끝에는 숨 쉴 틈 6프레임을 두고 소리는 끈다."""
        c = j.clips[k]
        return round(c["in"] * j.fps), round(c["out"] * j.fps) + int(c.get("tail", 6))

    def lines(j, k):
        c = j.clips[k]
        return [q for q in j.cues if c["in"] - 0.1 <= q[0] < c["out"] - 0.05]

    def file(j, k, ext="mp4"):
        return j.out / f"{k}. {safe(plain(j.clips[k]['title']))}.{ext}"


# ---------- 장면 ----------
def face(z=1.0, cy=0.5, cx=None):
    """얼굴 화면. z는 확대, cy는 위아래 자리(0 위, 1 아래), cx는 얼굴의 가로 자리(원본 픽셀)."""

    def f(n, t):
        a = cv2.imread(str(J.work / f"frames/{n:06d}.jpg"))
        if a is None:
            die(f"{n}번 얼굴 프레임이 없습니다. prepare를 먼저 실행하세요")
        ih, iw = a.shape[:2]
        h_ = int(ih / z)
        w_ = int(h_ * W / H)
        x0 = int(min(iw - w_, max(0, (cx or J.c.get("face_x") or iw / 2) - w_ / 2)))
        y0 = int((ih - h_) * cy)
        return cv2.resize(a[y0 : y0 + h_, x0 : x0 + w_], (W, H), interpolation=cv2.INTER_LANCZOS4)[..., ::-1].astype("f4")

    f.face = True
    return f


def two(g, t, t0, a, b, y1, y2, z=84, c2=None, t1=None):
    """두 줄 글자. 둘째 줄은 주황이고 t1에 나온다."""
    t1 = t0 if t1 is None else t1
    KIT.word(g, 540, y1, a, 6, z, KIT.u(t, t0, 0.2), k=KIT.pop(t, t0))
    KIT.word(g, 540, y2, b, 6, z, KIT.u(t, t1, 0.2), KIT.HI if c2 is None else c2, k=KIT.pop(t, t1))


J = None


def open_job(d, scenes=True):
    global J, CUTS
    J = Job(d)
    KIT.JOB.update(cues=J.cues, fps=J.fps)
    KIT.__dict__.update(face=face, two=two, FAR=face(1.0), NEAR=face(1.28, 0.12), LIN=lambda a, b, y_, n=80: [(a + (b - a) * v, y_) for v in np.linspace(0, 1, n)])
    CUTS = {}
    if scenes:
        sys.modules["shortskit"] = KIT
        KIT.__all__ = [n for n in KIT.__dict__ if not n.startswith("__")]
        f = J.dir / "scenes.py"
        if not f.exists():
            die(f"scenes.py가 없습니다: {f}")
        m = types.ModuleType("scenes")
        exec(compile(f.read_text("utf-8"), str(f), "exec"), m.__dict__)
        CUTS = {str(k): v for k, v in m.CUTS.items()}
    return J


def setup(k):
    global BASE, CUT, CAPS, N0, N1
    if k not in CUTS:
        die(f"scenes.py의 CUTS에 {k}번이 없습니다")
    c = J.clips[k]
    N0, N1 = J.span(k)
    BASE = Image.new("RGB", (1080, 1920), NAVY)
    draw_title(BASE, c["title"])
    CUT = [(round(a * J.fps) if a else 0, f) for a, f in CUTS[k]]
    CAPS = []
    for a, b, t in J.lines(k):
        z = 66
        im = caption(t, z)
        while im.width > 1000:
            z -= 2
            im = caption(t, z)
        CAPS.append((N0 if a < c["in"] + 0.12 else round(a * J.fps), min(round(b * J.fps), N1 - 3 if b > c["out"] - 0.2 else 10**9), im, t, z))


def frame(n):
    f = [f for a, f in CUT if a <= n][-1]
    im = f(n, n / J.fps)
    fc = hasattr(f, "face")
    im = np.clip(im if fc else im + KIT.GR, 0, 255).astype("u1")
    F = BASE.copy()
    F.paste(Image.fromarray(im[:VIDEO_H] if fc else im[30 : 30 + VIDEO_H]), (0, VIDEO_Y))
    for a, b, c, _, _ in CAPS:
        if a <= n < b:
            F.paste(c, (540 - c.width // 2, CAPTION_Y - c.height // 2), c)
    return F


def sheet_of(items, out, cols=8, size=(234, 416)):
    w, h_ = size
    S = Image.new("RGB", (cols * (w + 6), -(-len(items) // cols) * (h_ + 34)), "white")
    d = ImageDraw.Draw(S)
    for i, (n, im) in enumerate(items):
        x, y = i % cols * (w + 6), i // cols * (h_ + 34)
        S.paste(im.resize(size, Image.LANCZOS), (x, y + 30))
        d.text((x + 4, y + 2), n, fill="black", font=font(20, 6))
    S.save(out)
    print("저장:", out)


# ---------- 명령 ----------
def plan(j, ids):
    for k in j.ids(ids):
        c = j.clips[k]
        L = j.lines(k)
        d = (c["out"] - c["in"]) / SPEED
        after = [q for q in j.cues if q[0] >= c["out"] - 0.05][:1]
        print(f"\n{k}. {plain(c['title'])}\n   본편 {mmss(c['in'])}~{mmss(c['out'])} · 1.2배로 {d:.1f}초 · 자막 {len(L)}개")
        print("   " + " / ".join(q[2] for q in L))
        if after:
            print(f"   다음 말: {after[0][2]} ({after[0][0] - c['out']:+.2f}초 뒤)")
        if not L:
            print("   확인: 구간에 자막이 없습니다")
        elif L[-1][1] > c["out"] + 0.3:
            print(f"   확인: 마지막 자막이 {L[-1][1] - c['out']:.2f}초 잘립니다")
        if d > 60:
            print("   확인: 60초가 넘습니다")


def mmss(t):
    return f"{int(t) // 60}:{t % 60:05.2f}"


def titles(j, ids):
    P = []
    for k in j.ids(ids):
        im = Image.new("RGB", (1080, 1920), NAVY)
        draw_title(im, j.clips[k]["title"])
        P.append((k, im.crop((0, 120, 1080, 540))))
    sheet_of(P, j.work / "제목.png", 3, (540, 210))


def prepare(j, ids):
    (j.work / "frames").mkdir(parents=True, exist_ok=True)
    (j.work / "voice").mkdir(exist_ok=True)

    def one(k):
        a, b = j.span(k)
        if not all((j.work / f"frames/{n:06d}.jpg").exists() for n in range(a, b)):
            V = "scale=in_color_matrix=bt709:out_color_matrix=bt601:in_range=tv:out_range=pc:flags=accurate_rnd+full_chroma_int,format=yuvj444p"
            r = run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0, (a - 0.5) / j.fps):.5f}", "-i", j.face, "-frames:v", b - a, "-fps_mode", "passthrough", "-vf", V, "-q:v", 2, "-start_number", a, j.work / "frames/%06d.jpg")
            miss = [n for n in range(a, b) if not (j.work / f"frames/{n:06d}.jpg").exists()]
            if r.returncode or miss:
                die(f"{k}번 프레임 {len(miss)}장이 없습니다. {r.stderr[-300:]}")
        A, D = a / j.fps, (b - a) / j.fps
        r = run("ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{A:.5f}", "-t", f"{D:.5f}", "-i", j.voice, "-vn", "-af", f"aformat=channel_layouts=mono,afade=t=in:d=0.01,volume=enable='gt(t,{j.clips[k]['out'] - A:.3f})':volume=0", "-ar", 48000, j.work / f"voice/{k}.wav")
        if r.returncode:
            die(r.stderr[-300:])
        return f"{k}번 준비: 프레임 {b - a}장"

    with ThreadPoolExecutor(3) as p:
        for s in p.map(one, j.ids(ids)):
            print(s, flush=True)


def sheet(j, a):
    if not a:
        die("번호를 적으세요")
    k = j.ids(a[:1])[0]
    setup(k)
    if a[1:]:
        P = [round(float(t) * j.fps) for t in a[1:]]
    else:
        E = [max(x, N0) for x, _ in CUT] + [N1]
        P = []
        for i, (_, f) in enumerate(CUT):
            p, q = E[i], E[i + 1]
            P += [p, (p + q) // 2] if i == 0 else [(p + q) // 2] if hasattr(f, "face") else [p + (q - p) // 3, p + (q - p) * 2 // 3, q - 2]
    sheet_of([(f"{n / j.fps:.2f}", frame(n)) for n in P if N0 <= n < N1], j.work / f"장면 {k}.png")


def lint(j, ids):
    bad = 0
    for k in j.ids(ids):
        setup(k)
        W_ = []
        E = [max(x, N0) for x, _ in CUT] + [N1]
        if not hasattr(CUT[0][1], "face"):
            W_.append("첫 화면이 얼굴이 아닙니다")
        for i, (_, f) in enumerate(CUT):
            s = (E[i + 1] - E[i]) / j.fps / SPEED
            if s <= 0:
                W_.append(f"{i + 1}번째 장면의 시각이 구간 밖입니다")
            elif not hasattr(f, "face") and s < 2:
                W_.append(f"{f.__name__} 그림이 {s:.1f}초만 나옵니다(2초 이상)")
            elif hasattr(f, "face") and i and s > 7:
                W_.append(f"{E[i] / j.fps:.1f}초부터 얼굴만 {s:.1f}초 이어집니다")
        if not any(a <= N0 < b for a, b, *_ in CAPS):
            W_.append("첫 화면에 자막이 없습니다")
        W_ += [f"자막이 길어 글자가 {z}까지 작아집니다: {t}" for *_, t, z in CAPS if z < 56]
        print(f"{k}번", "고칠 것 없음" if not W_ else "")
        for w in W_:
            print("   -", w)
        bad += len(W_)
    return bad


def _draw(a):
    """한 편의 일부 프레임을 그린다(작업자 하나)."""
    d, k, part, n_parts = a
    open_job(d)
    setup(k)
    o = J.work / "out" / k
    for n in range(N0 + part, N1, n_parts):
        p = o / f"{n - N0:05d}.png"
        if not p.exists():
            t = p.with_suffix(".tmp.png")
            cv2.imwrite(str(t), np.asarray(frame(n))[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
            t.rename(p)


def loud(f, af):
    e = run("ffmpeg", "-nostdin", "-hide_banner", "-i", f, "-vn", "-af", af + ",ebur128=peak=true", "-f", "null", "-").stderr
    e = e[e.rindex("Summary:") :]
    return float(re.search(r"I:\s+(-?[\d.]+)", e)[1]), float(re.search(r"Peak:\s+(-?[\d.]+)", e)[1])


def stamp(v):
    ms = round(max(v, 0) * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def render(j, ids):
    import hashlib
    from multiprocessing import get_context

    ids = j.ids(ids)
    if lint(j, ids):
        print("위의 확인 사항을 그대로 두고 만듭니다.")
    j.out.mkdir(parents=True, exist_ok=True)
    par = min(8, max(2, (os.cpu_count() or 4) - 2))
    for k in ids:
        o = j.work / "out" / k
        o.mkdir(parents=True, exist_ok=True)
        # 설정이나 장면이 바뀌면 처음부터 다시 그린다
        key = hashlib.sha256(json.dumps([j.clips[k], j.lines(k), j.c.get("face_x")]).encode() + (j.dir / "scenes.py").read_bytes() + Path(__file__).read_bytes()).hexdigest()
        if (o / "key").exists() and (o / "key").read_text() != key:
            shutil.rmtree(o)
            o.mkdir()
        (o / "key").write_text(key)
        with get_context("spawn").Pool(par) as p:
            p.map(_draw, [(str(j.dir), k, i, par) for i in range(par)])
        finish(j, k)
        shutil.rmtree(o)


def finish(j, k):
    a, b = j.span(k)
    o, w, N = j.work / "out" / k, j.work / f"voice/{k}.wav", b - a
    if len(list(o.glob("[0-9]" * 5 + ".png"))) != N:
        die(f"{k}번 그림 수가 맞지 않습니다")
    lim = ",alimiter=limit=0.84:level=false:attack=3:release=60"
    st = ",pan=stereo|c0=c0|c1=c0"
    base = f"atempo={SPEED}"
    g = -14 - loud(w, base)[0]
    for _ in range(3):
        g += -14 - loud(w, f"{base},volume={g:.2f}dB{lim}{st}")[0]
    f = j.file(k)
    t = f.with_suffix(".part.mp4")
    r = run(
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-framerate", j.fast, "-i", o / "%05d.png", "-i", w,
        "-filter_complex", f"[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]{base},volume={g:.2f}dB{lim}{st},aresample=48000[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", 15, "-preset", "medium", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-colorspace", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "320k", "-ar", 48000, "-movflags", "+faststart", t,
    )  # fmt: skip
    if r.returncode:
        die(r.stderr[-400:])
    t.rename(f)
    A = a / j.fps
    Q = [f"{i + 1}\n{stamp((p - A) / SPEED)} --> {stamp((min(q, b / j.fps) - A) / SPEED)}\n{s}" for i, (p, q, s) in enumerate(j.lines(k))]
    j.file(k, "srt").write_text("\n\n".join(Q) + "\n", "utf-8")
    print(f"{k}번 완성: {f}", flush=True)


def check(j, ids):
    bad = 0

    def one(k):
        f = j.file(k)
        if not f.exists():
            return k, ["완성 영상이 없습니다"], ""
        a, b = j.span(k)
        want = (b - a) / j.fps / SPEED
        v = json.loads(run("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,duration,color_space", "-of", "json", f).stdout)["streams"]
        V = next(s for s in v if s["codec_type"] == "video")
        A = next(s for s in v if s["codec_type"] == "audio")
        W_ = []
        if (V["width"], V["height"]) != (1080, 1920):
            W_.append("화면 크기가 1080×1920이 아닙니다")
        if V.get("color_space") != "bt709":
            W_.append("색 정보가 bt709가 아닙니다")
        for n, s in (("영상", V), ("소리", A)):
            if abs(float(s["duration"]) - want) > 0.12:
                W_.append(f"{n} 길이 {float(s['duration']):.2f}초, 예상 {want:.2f}초")
        I, P = loud(f, "anull")
        if abs(I + 14) > 0.5 or P > -0.5:
            W_.append(f"음량 {I} LUFS, 최고 {P} dB")
        r = eyes(f, j.work / f"eye/{k}", "eq(n,0)")
        if not r or r[0][1] < 0.24:
            W_.append("첫 화면에서 눈을 감았거나 반쯤 떴습니다. 시작을 조금 옮기거나 표지를 따로 고르세요")
        return k, W_, f"{want:.1f}초 · {I} LUFS"

    with ThreadPoolExecutor(4) as p:
        for k, w, s in p.map(one, j.ids(ids)):
            print(f"{k}번 {s}", "정상" if not w else "")
            for x in w:
                print("   -", x)
            bad += len(w)
    return bad


# ---------- 표지 ----------
def eyes(f, d, select):
    """[(프레임, 눈 뜬 정도, 시선, 고개)]"""
    b = CACHE / "eye"
    s = HERE / "eye.swift"
    if not b.exists() or b.stat().st_mtime < s.stat().st_mtime:
        CACHE.mkdir(parents=True, exist_ok=True)
        r = run("swiftc", "-O", s, "-o", b)
        if r.returncode:
            die(r.stderr[-500:])
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f, "-vf", f"select='{select}',crop=1080:{VIDEO_H}:0:{VIDEO_Y}", "-fps_mode", "passthrough", "-frame_pts", 1, "-q:v", 2, d / "%06d.jpg")
    q = [x.split() for x in run(b, d).stdout.splitlines()]
    return [(int(n[:6]), *map(float, v)) for n, *v in q]


def cover(j, a):
    if not a:
        die("번호를 적으세요")
    k = j.ids(a[:1])[0]
    f = j.file(k)
    C = j.out / "표지"
    C.mkdir(parents=True, exist_ok=True)
    c = C / f"{k}.jpg"
    if len(a) > 1:
        V = "scale=in_color_matrix=bt709:out_color_matrix=bt601:in_range=tv:out_range=pc:flags=accurate_rnd,format=yuvj420p"
        r = run("ffmpeg", "-nostdin", "-v", "error", "-y", "-i", f, "-vf", f"select='eq(n,{int(a[1])})',{V}", "-frames:v", 1, "-q:v", 2, c)
        if r.returncode or not c.exists():
            die(r.stderr[-300:])
        return print("표지:", c)
    E = [e for e in eyes(f, j.work / f"eye/{k}", "not(mod(n,3))") if e[1] > 0]
    if not E:
        die("얼굴이 나오는 장면이 없습니다")
    top = np.percentile([e[1] for e in E], 95)
    # 눈을 크게 뜨고 정면을 보는 장면만 남기고, 앞에서부터 겹치지 않게 고른다
    good = [e for e in E if e[1] >= max(0.27, 0.86 * top) and abs(e[3]) < 0.2]
    pick = []
    for e in good:
        if all(abs(e[0] - p[0]) > 12 for p in pick):
            pick.append(e)
    P = [next((e for e in E if e[0] == 0), E[0])] + [e for e in pick if e[0]][:11]
    I = [(f"{e[0]}  눈 {e[1]:.2f}", Image.open(j.work / f"eye/{k}/{e[0]:06d}.jpg").crop((200, 90, 980, 530))) for e in P]
    sheet_of(I, j.work / f"표지 후보 {k}.png", 4, (455, 257))
    print("첫 칸은 0초 화면입니다. 정면을 보고 눈을 또렷하게 뜬 칸 가운데 가장 앞의 것을 고릅니다.")


def main():
    a = sys.argv[1:]
    F = dict(plan=plan, titles=titles, prepare=prepare, sheet=sheet, lint=lint, render=render, check=check, cover=cover)
    if len(a) < 2 or a[0] not in F:
        sys.exit(__doc__)
    j = open_job(a[1], a[0] in ("sheet", "lint", "render"))
    j.work.mkdir(parents=True, exist_ok=True)
    if F[a[0]](j, a[2:]):
        sys.exit(1)


if __name__ == "__main__":
    main()

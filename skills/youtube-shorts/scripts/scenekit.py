"""혼자 말하는 영상에 넣는 인포그래픽 장면 도구.

장면 파일(scenes.py)은 `from scenekit import *`로 시작하고 @scene으로 장면을 등록한다.
실행은 같은 폴더의 kit.sh를 쓴다. 필요한 패키지를 uv가 알아서 준비한다.

    bash kit.sh prepare job.json              촬영 영상을 그림으로 푼다
    bash kit.sh sheet job.json 판.jpg [초 …]   장면 확인용 한 판(초를 안 쓰면 장면마다 3장)
    bash kit.sh lint job.json                 글자 겹침, 작은 글자, 짧은 장면, 같은 형태 반복을 찾는다
    bash kit.sh render job.json [--from 초 --to 초]   영상을 만든다(중단돼도 이어서)
    bash kit.sh check job.json 완성.mp4        길이, 소리, 멈춘 화면, 밝기 튐을 검사한다
"""

import ast
import colorsys
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess as sp
import sys
import unicodedata
from pathlib import Path

import cv2
import numpy as np
import skia
from PIL import Image
from scipy.ndimage import gaussian_filter as gf

cv2.setNumThreads(1)

# ---------- 화면과 색 (사용자가 확정한 값) ----------
W, H = 1920, 1080
FD = os.path.expanduser("~/Library/Fonts/Paperlogy-")
NM = {1: "1Thin", 2: "2ExtraLight", 3: "3Light", 4: "4Regular", 5: "5Medium", 6: "6SemiBold", 7: "7Bold", 8: "8ExtraBold"}
TF = {k: skia.Typeface.MakeFromFile(FD + v + ".ttf") for k, v in NM.items()}
TF["s"] = skia.Typeface.MakeFromFile("/System/Library/Fonts/Supplemental/AppleMyungjo.ttf")  # 책 속 문장
if not all(TF.values()):
    sys.exit("Paperlogy 글꼴이 없습니다. ~/Library/Fonts에 설치한 뒤 다시 실행하세요.")
h = lambda s: np.array([int(s[i : i + 2], 16) for i in (0, 2, 4)], float)
A, B = h("19212F"), h("0B1018")  # 배경: 가운데 먹남색에서 바깥 짙은 남색
TX, SUB, LN = h("FFFFFF"), h("9AA5B7"), h("56637A")  # 큰 글씨 순백, 설명 회색, 가는 선
OR_, HI, AC, HOTC = h("F07A3C"), h("F58B52"), h("D9693A"), h("FFC09A")  # 강조는 주황 한 가지
NV, CAP = h("24304A"), h("16203A")  # 상자 바탕, 자막 상자
y, x = np.mgrid[0:H, 0:W].astype("f4")
GR = (np.random.default_rng(3).normal(0, 1, (H, W)) * 1.6)[..., None]
sin, cos, pi = math.sin, math.cos, math.pi

# ---------- 시간 ----------
ss = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))
u = lambda t, a, d: float(ss((t - a) / d))  # a초부터 d초 동안 0에서 1로
W_ = lambda t, a, b, d=0.3: u(t, a, d) * (1 - u(t, b, d))  # a에 나타나 b에 사라짐
wob = lambda t, f=1.0, p=0: 0.5 + 0.5 * sin(t * f + p)  # 계속 천천히 흔들림
R = lambda s: np.random.default_rng(s)


def pop(t, a, d=0.45):
    """빠르게 들어와 부드럽게 멈춘다."""
    return 1 - (1 - min(max((t - a) / d, 0), 1)) ** 3


def lerp(a, b, k):
    return a + (b - a) * k


# ---------- 그리기 바탕 ----------
def bg(cx=0.55, cy=0.42):
    d = np.clip(np.hypot((x / W - cx) * 1.1, (y / H - cy) * 0.9) / 0.8, 0, 1)[..., None]
    return A * (1 - d) + B * d


class G:
    """그림 한 겹. 글자를 그릴 때마다 위치를 LOG에 남겨 lint가 겹침을 찾는다."""

    LOG = None
    SHAPES = 0  # lint가 센 그림(글자가 아닌 것)
    COLORS = set()

    def __init__(s):
        s.s = skia.Surface(W, H)
        s.c = s.s.getCanvas()
        s.c.clear(0)

    def p(s, col, a=1, w=0, cap=True, blur=0, sh=None):
        if G.LOG is not None:
            G.SHAPES += 1
            if a > 0.3:
                G.COLORS.add((False, *(min(255, int(v)) for v in col)))
        q = skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*[float(v) / 255 for v in col], float(a)))
        if w:
            q.setStyle(skia.Paint.kStroke_Style)
            q.setStrokeWidth(w)
            q.setStrokeJoin(skia.Paint.kRound_Join)
        if w and cap:
            q.setStrokeCap(skia.Paint.kRound_Cap)
        if blur:
            q.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
        return q

    def _path(s, pts):
        P = skia.Path()
        P.moveTo(*map(float, pts[0]))
        for a, b in pts[1:]:
            P.lineTo(float(a), float(b))
        return P

    def l(s, pts, col, w=2, a=1, **k):
        """선"""
        s.c.drawPath(s._path(pts), s.p(col, a, w, **k))

    def poly(s, pts, col, a=1):
        P = s._path(pts)
        P.close()
        s.c.drawPath(P, s.p(col, a))

    def o(s, cx, cy, r, col, a=1, w=0):
        """원. w를 주면 테두리만"""
        s.c.drawCircle(float(cx), float(cy), float(r), s.p(col, a, w))

    def arc(s, cx, cy, r, a0, sw, col, w=2, a=1, cap=True):
        s.c.drawArc(skia.Rect.MakeLTRB(cx - r, cy - r, cx + r, cy + r), a0, sw, False, s.p(col, a, w, cap))

    def rr(s, x0, y0, x1, y1, r, col, a=1, w=0, **k):
        """둥근 네모"""
        s.c.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), r, r, s.p(col, a, w, **k))

    def tw(s, t, w, z):
        return skia.Font(TF[w], z).measureText(t)

    def t(s, X, Y, t, w, z, col=TX, al="l", a=1, blur=0, sp=0):
        """글자. w는 굵기(1~8), z는 크기, al은 l·m·r"""
        f = skia.Font(TF[w], z)
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kAntiAlias)
        n = f.measureText(t) + sp * (len(t) - 1)
        X -= n / 2 if al == "m" else n if al == "r" else 0
        if G.LOG is not None and a > 0.6 and t.strip():
            q = s.c.getTotalMatrix().mapRect(skia.Rect.MakeLTRB(X, Y - z * 0.42, X + n, Y + z * 0.42))
            if z >= 50:
                G.COLORS.add((True, *(min(255, int(v)) for v in col)))
            G.LOG.append((t, z, q.left(), q.top(), q.right(), q.bottom()))
        G.SHAPES -= len(t) if sp else 1
        for ch in [t] if not sp else t:
            s.c.drawString(ch, X, Y + z * 0.36, f, s.p(col, a, blur=blur))
            X += f.measureText(ch) + sp

    def arr(s):
        q = s.s.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).astype(float)
        return q[..., :3], q[..., 3:] / 255


def put(im, g, a=1.0, mask=None, hot=0.0):
    """글자와 선은 제 색 그대로 두고, 빛은 테두리에만 붙인다. a는 빛의 세기(0.3~0.9)."""
    if G.LOG is not None:  # lint는 글자 위치만 보므로 그림을 만들지 않는다
        return im
    c, m = g.arr()
    base = im * (1 - m) + c * m
    if a > 0:
        L = (c * m).astype("f4")
        b = 0
        for sg, w in ((3, 0.72), (11, 0.58), (27, 0.17)):
            k = 1 if sg < 6 else 2 if sg < 16 else 4
            q = cv2.resize(L, (W // k, H // k), interpolation=cv2.INTER_AREA) if k > 1 else L
            q = cv2.GaussianBlur(q, (0, 0), sg / k)
            b = b + (cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR) if k > 1 else q) * w * a
        y_ = b.mean(-1, keepdims=True)
        b = np.clip(y_ + (b - y_) * 1.35, 0, None) * (1 - m)
        base = base + b * (1 - np.clip(base, 0, 255) / 255)
    if hot > 0:  # 획 가운데가 살짝 더 밝다
        k = np.clip((cv2.GaussianBlur(m[..., 0].astype("f4"), (0, 0), 8) - 0.72) / 0.28, 0, 1)[..., None] * m * hot
        base = base * (1 - k) + HOTC * k
    return base


def word(g, X, Y, t, w, z, a, col=TX, al="m", k=1.0, sp=0):
    """아래에서 올라오며 나타나는 글자. k에 pop()을 넣는다."""
    if a > 0:
        g.t(X, Y + (1 - k) * 46, t, w, z, col, al, a, sp=sp)


# ---------- 촬영 화면 ----------
def load(n):
    """n번째 프레임의 촬영 화면"""
    if G.LOG is not None:
        return np.zeros((H, W, 3), "f4")
    n = min(max(int(n), 0), JOB["frames"] - 1)
    a = cv2.imread(f"{JOB['frames_dir']}/{n:06d}.jpg")
    if a is None:
        if JOB.get("blank"):
            return np.full((H, W, 3), 80, "f4")
        sys.exit(f"{n}번 프레임 그림이 없습니다. 먼저 prepare를 실행하세요.")
    return a[..., ::-1].astype("f4")


def move(t, a, b):
    """얼굴 옆 장면의 들어오기·나가기. a는 시작, b는 끝나기 0.6초쯤 전."""
    e = min(np.clip((t - a) / 0.8, 0, 1), 1 - np.clip((t - b) / 0.65, 0, 1))
    return float(ss(e / 0.7)), float(ss((e - 0.3) / 0.7))


def beside(n, mk, sh, left=True):
    """촬영 화면을 옆으로 밀고 빈쪽을 배경색으로 스며들게 한다. 사람을 오려내지 않는다."""
    a = load(n)
    z = np.zeros_like(a)
    d = int(round(abs(sh)))
    if left:
        z[:, : W - d] = a[:, d:]
        z[:, W - d :] = a[:, -1:]
        m = 1 - ss((x - (700 + (1 - mk) * 1300)) / 470)
    else:
        z[:, d:] = a[:, : W - d]
        z[:, :d] = a[:, :1]
        m = ss((x - (640 - (1 - mk) * 1300)) / 440)
    z = z * (1 - mk * 0.30 * ss((y - 700) / 380))[..., None]
    b = bg(0.75 if left else 0.25, 0.45)
    return b * (1 - m[..., None]) + z * m[..., None]


# ---------- 다시 쓰는 그림 ----------
def gear(g, cx, cy, r, ph_, col, a):
    pts = []
    for i in range(10):
        c = ph_ + i * math.tau / 10
        for d, rr in ((-0.2, r), (-0.13, r * 1.2), (0.13, r * 1.2), (0.2, r)):
            pts.append((cx + math.cos(c + d) * rr, cy + math.sin(c + d) * rr))
    g.l(pts + pts[:2], col, 6, a)
    g.o(cx, cy, r * 0.42, col, a, 6)


def part(P, k):
    """선을 앞에서부터 k만큼만"""
    m = max(2, int(round(len(P) * k)))
    return P[:m]


def bez(p0, p1, p2, p3, n=60):
    q = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = [np.array(p, float) for p in (p0, p1, p2, p3)]
    return list(((1 - q) ** 3) * p0 + 3 * ((1 - q) ** 2) * q * p1 + 3 * (1 - q) * q * q * p2 + q**3 * p3)


def dash(g, P, col, w, a, on=6, off=5):
    for i in range(0, len(P) - 1, on + off):
        g.l(P[i : i + on + 1], col, w, a)


def person(g, X, Y, z, col, a, w=6):
    if a <= 0:
        return
    g.o(X, Y - 62 * z, 38 * z, col, a, w)
    P = skia.Path()
    P.moveTo(X - 78 * z, Y + 62 * z)
    P.cubicTo(X - 78 * z, Y - 24 * z, X + 78 * z, Y - 24 * z, X + 78 * z, Y + 62 * z)
    g.c.drawPath(P, g.p(col, a, w))


def wheel(g, cx, cy, r, ang, a=1, col=SUB, grip=0.0, w=None):
    w = w or r * 0.10
    if a <= 0:
        return
    g.arc(cx, cy, r, 0, 360, col, 2.4, a)
    g.arc(cx, cy, r - w * 1.9, 0, 360, col, 2.4, a * 0.8)
    for k in range(60):
        th = k * math.tau / 60 + ang
        g.l(
            [(cx + (r - w * 1.55) * cos(th), cy + (r - w * 1.55) * sin(th)), (cx + (r - w * 0.35) * cos(th + 0.05), cy + (r - w * 0.35) * sin(th + 0.05))],
            col,
            1.3,
            a * 0.35,
        )
    ri = r - w * 1.9
    hb = r * 0.30
    for b in (0, pi / 2, pi):
        for s in (-1, 1):
            q = 0.17 if b != pi / 2 else 0.20
            g.l(
                [
                    (cx + hb * cos(ang + b + s * q * 1.6), cy + hb * sin(ang + b + s * q * 1.6)),
                    (cx + ri * cos(ang + b + s * q * 0.62), cy + ri * sin(ang + b + s * q * 0.62)),
                ],
                col,
                2.2,
                a * 0.9,
            )
    g.o(cx, cy, hb, B, a * 0.7)
    g.o(cx, cy, hb, col, a, 2.4)
    if grip > 0:
        for c in (-150, -30):
            g.arc(cx, cy, r - w * 0.95, c - 15 * grip + math.degrees(ang), 30 * grip, OR_, w * 1.5, grip * a, False)


def pc(g, X, Y, z, col, a, w=5):
    g.rr(X - 125 * z, Y - 95 * z, X + 125 * z, Y + 62 * z, 14 * z, col, a, w)
    g.l([(X, Y + 62 * z), (X, Y + 98 * z)], col, w, a)
    g.l([(X - 52 * z, Y + 100 * z), (X + 52 * z, Y + 100 * z)], col, w, a)


def agent(g, X, Y, z, a, t, col=OR_):
    if a <= 0:
        return
    r = 86 * z
    g.o(X, Y, r, col, 0.10 * a)
    g.o(X, Y, r, col, a, 5)
    P = []
    for i in range(48):
        c = i * math.tau / 48
        P.append((X + r * 0.66 * math.copysign(abs(cos(c)) ** 3, cos(c)), Y + r * 0.66 * math.copysign(abs(sin(c)) ** 3, sin(c))))
    g.poly(P, TX, a)
    for i in range(3):
        g.arc(X, Y, r + 18 * z, t * 70 + i * 120, 52, col, 2.4, a * 0.65)


def flow(g, P, t, a, rev=False, n=4, col=HI, sp=0.42):
    g.l(P, LN, 2, 0.8 * a)
    L = len(P) - 1
    for i in range(n):
        q = (t * sp + i / n) % 1
        q = 1 - q if rev else q
        p = P[int(q * L)]
        g.o(*p, 6.5, col, a * min(1, 6 * q * (1 - q)))


def gauge(im, cx, cy, r, v, a=1.0, big=True, g=None):
    own = g is None
    g = g or G()
    n = 121 if big else 41
    A0, SW = 165, 210
    for i in range(n):
        q = i / (n - 1)
        th = math.radians(A0 + SW * q)
        hot = q >= 0.765
        M = i % 10 == 0 if big else i % 5 == 0
        L = (0.093 if M else 0.046) * r * (1 if big else 1.6)
        c = SUB if not hot else OR_
        al = (0.35 + 0.5 * q if not hot else 1) * a
        g.l([(cx + (r - L) * cos(th), cy + (r - L) * sin(th)), (cx + r * cos(th), cy + r * sin(th))], c, (4 if M else 2) * (1 if big else 0.8), al)
    g.arc(cx, cy, r * 1.04, A0, SW * 0.765, LN, 1.5, 0.8 * a)
    g.arc(cx, cy, r * 1.04, A0 + SW * 0.765, SW * 0.235, OR_, 5 if big else 3, a)
    if big:
        for k in range(26):
            th = math.radians(A0 + SW * v - k * 2.2)
            if A0 + SW * v - k * 2.2 < A0:
                break
            g.poly(
                [(cx, cy), (cx + r * 0.77 * cos(th), cy + r * 0.77 * sin(th)), (cx + r * 0.77 * cos(th - 0.04), cy + r * 0.77 * sin(th - 0.04))],
                AC,
                0.15 * (1 - k / 26) * a,
            )
    th = math.radians(A0 + SW * v)
    w = r * 0.017 if big else r * 0.03
    g.poly([(cx + w * sin(th), cy - w * cos(th)), (cx + r * 0.84 * cos(th), cy + r * 0.84 * sin(th)), (cx - w * sin(th), cy + w * cos(th))], HI, a)
    k = r * 0.054 if big else r * 0.08
    g.o(cx, cy, k, B, a)
    g.o(cx, cy, k, OR_, a, 3)
    return g


def rows(g, x0, y0, w, n, gap, col, a, seed, hh=7, f=lambda i: 1.0):
    r = R(seed)
    for i in range(n):
        X = x0
        e = x0 + w * (1 if i % 6 != 5 else 0.55)
        while X < e - 20:
            L = min(r.uniform(26, 96), e - X)
            q = f(i)
            if q > 0:
                g.rr(X, y0 + i * gap, X + L, y0 + i * gap + hh, hh / 2, col, a * q)
            X += L + 12


def chip(g, X, Y, t, z, a, hot=1.0, al="l", k=1.0, wt=6):
    if a <= 0:
        return 0
    n = g.tw(t, wt, z)
    wd = n + z * 1.5
    x0 = X if al == "l" else X - wd / 2 if al == "m" else X - wd
    hh = z * 0.95
    s = 0.92 + 0.08 * k
    cx = x0 + wd / 2
    g.c.save()
    g.c.translate(cx, Y)
    g.c.scale(s, s)
    g.c.translate(-cx, -Y)
    g.rr(x0, Y - hh, x0 + wd, Y + hh, 18, NV * (1 - hot) + AC * hot, a * 0.96)
    g.rr(x0, Y - hh, x0 + wd, Y + hh, 18, SUB * (1 - hot) + HI * hot, a * 0.6, 1.6)
    g.t(x0 + wd / 2, Y, t, wt, z, TX, "m", a)
    g.c.restore()
    return wd


def moon(g, X, Y, r, k, side_, col, a):
    g.o(X, Y, r, SUB, 0.05 * a)
    g.o(X, Y, r, SUB, 0.8 * a, 2.4)
    if k > -0.985:
        q = np.linspace(-1, 1, 90)
        lim = [(X - side_ * r * math.sqrt(max(0, 1 - v * v)), Y + r * v) for v in q]
        te = [(X + side_ * k * r * math.sqrt(max(0, 1 - v * v)), Y + r * v) for v in q[::-1]]
        g.poly(lim + te, col, a)


def sq(g, X, Y, z, d, col, a, leg=0.0):
    w = 13 * z
    P = lambda p: (X + p[0] * z, Y + p[1] * z)
    K = (20 * d + 2, -46 - 20 * (1 - d))
    Hp = (-34 * d, -56 - 70 * (1 - d))
    Sh = (4 * d, -118 - 76 * (1 - d))
    c2 = col * (1 - leg) + OR_ * leg
    g.l([P((0, 0)), P(K), P(Hp)], c2, w * (1 + 0.75 * leg), a)
    g.l([P(Hp), P(Sh)], col, w, a)
    g.l([P((0, 0)), P((16, 0))], c2, w * 0.8, a)
    el = (26, Sh[1] + 26)
    g.l([P(Sh), P(el), P((0, Sh[1] - 2))], col, w * 0.66, a)
    g.o(*P((Sh[0] + 18, Sh[1] - 36)), 17 * z, col, a)
    b = P((Sh[0] - 18, Sh[1] - 4))
    g.o(*b, 22 * z, HI, a * 0.95, 4 * z)
    g.o(*b, 5 * z, HI, a)


def me(g, X, Y, z, col, a, cl, t):
    P = lambda *p: [(X + u_ * z, Y + v * z) for u_, v in p]
    w = 13 * z
    g.l(P((-13, 0), (-9, -66), (0, -72), (9, -66), (13, 0)), col, w, a)
    g.l(P((0, -72), (0, -134)), col, w * 1.35, a)
    o = abs(sin(t * 9)) * 22 * cl + (1 - cl) * 0
    if cl > 0:
        g.l(P((0, -128), (-30, -104), (-4 - o, -116)), col, w * 0.72, a)
        g.l(P((0, -128), (30, -104), (4 + o, -116)), col, w * 0.72, a)
        for s in (-1, 1):
            for k in range(3):
                g.arc(X, Y - 112 * z, (52 + k * 17) * z, (-28 if s > 0 else 152), 56, HI, 3, cl * (0.8 - 0.22 * k) * (1 - o / 26))
    else:
        g.l(P((0, -128), (-22, -96), (-20, -66)), col, w * 0.72, a)
        g.l(P((0, -128), (22, -96), (20, -66)), col, w * 0.72, a)
    g.o(X, Y - 168 * z, 18 * z, col, a)


def muscle(g, cx, cy, w, hh, k, a=1.0, n=110, seed=5, t=0.0):
    r = R(seed)
    q = np.linspace(0, 1, 50)
    s_ = np.sin(pi * q)
    for i in range(n):
        o = float(np.clip(r.normal(0, 0.42), -1, 1))
        j = r.uniform(-5, 5)
        if i / n > max(k, 0.12):
            continue
        Y = cy + (o * hh * k * s_**1.25 + o * 12 * (0.4 + 0.6 * k)) + j * np.sin(q * 14 + i + t * 1.5) * 0.5 * k
        g.l(list(zip(cx - w / 2 + w * q, Y)), AC * (abs(o) ** 0.5) + HI * (1 - abs(o) ** 0.5), 1.8, 0.46 * a)


def book(g, X, Y, z, col, a, w=4, lines=3):
    if a <= 0:
        return
    for s in (-1, 1):
        T_ = bez((X, Y - 60 * z), (X + s * 35 * z, Y - 84 * z), (X + s * 75 * z, Y - 80 * z), (X + s * 110 * z, Y - 68 * z), 24)
        B_ = [(p[0], p[1] + 120 * z) for p in T_]
        g.poly(T_ + B_[::-1], NV, 0.55 * a)
        g.l(T_ + B_[::-1] + T_[:1], col, w, a)
        for j in range(lines):
            g.l([(p[0], p[1] + (30 + j * 28) * z) for p in T_[5:20]], col, w * 0.7, 0.6 * a)


def bell(g, X, Y, z, col, a, t):
    g.c.save()
    g.c.translate(X, Y - 70 * z)
    g.c.rotate(9 * sin(t * 16) * max(0, sin(t * 2.2)))
    g.c.translate(-X, -(Y - 70 * z))
    P = skia.Path()
    P.moveTo(X - 70 * z, Y + 46 * z)
    P.cubicTo(X - 46 * z, Y + 20 * z, X - 56 * z, Y - 66 * z, X, Y - 66 * z)
    P.cubicTo(X + 56 * z, Y - 66 * z, X + 46 * z, Y + 20 * z, X + 70 * z, Y + 46 * z)
    P.close()
    g.c.drawPath(P, g.p(col, a, 6))
    g.arc(X, Y + 52 * z, 17 * z, 10, 160, col, 6, a)
    g.o(X, Y - 76 * z, 8 * z, col, a)
    g.c.restore()


def rf(g, x0, y0, w, n, gap, col, a, seed, hh=9, upto=99.0, hot=None):
    rows(g, x0, y0, w, n, gap, col, a, seed, hh, lambda i: float(np.clip(upto - i, 0, 1)))


def barbell(g, X, Y, w, pl, a, bend=0.0, col=TX):
    q = np.linspace(-1, 1, 60)
    yy = lambda v: Y + bend * v * v
    g.l([(X + w / 2 * v, yy(v)) for v in q], col, 9, a)
    for s in (-1, 1):
        for i in range(4):
            k = min(max(pl - i, 0), 1)
            if k > 0:
                v = 0.72 + i * 0.066
                x_ = X + s * w / 2 * v
                h_ = (150 - i * 22) * k
                g.rr(x_ - w * 0.013, yy(v) - h_, x_ + w * 0.013, yy(v) + h_, 8, OR_ if i < 2 else HI, a * k)


def bars(g, x0, y0, w, n, gap, col, a, s, hh=3, fade=None):
    r = R(s)
    for i in range(n):
        X = x0
        end = x0 + w * (1 if i % 6 != 5 else 0.55)
        while X < end - 16:
            L = min(r.uniform(18, 70), end - X)
            g.rr(X, y0 + i * gap, X + L, y0 + i * gap + hh, hh / 2, col, a if fade is None else a * fade(i / n))
            X += L + 9


_PB = [None]


def paper():
    if _PB[0] is None:
        d = np.clip(np.hypot((x / W - 0.42), (y / H - 0.38)) / 0.9, 0, 1)[..., None]
        im = h("DCD5C8") * (1 - d) + h("A79D8C") * d
        f = np.exp(-(((x - 1640) / 60) ** 2)) * 0.30 + ss((x - 1640) / 300) * 0.12
        im = im * (1 - f[..., None])
        _PB[0] = (im + (gf(R(4).normal(0, 1, (H, W)), 1.3) * 7)[..., None]).astype("f4")
    return _PB[0]


_CT = [None]


def contour():
    if _CT[0] is None:
        f = gf(R(33).normal(0, 1, (H // 4 + 80, W // 4 + 80)), 34)
        f = np.asarray(Image.fromarray(f[40:-40, 40:-40].astype("f4")).resize((W, H), Image.BICUBIC))
        f = (f - f.min()) / (f.max() - f.min())
        q = f * 26
        gy, gx = np.gradient(q)
        d = np.abs(q - np.round(q)) / (np.hypot(gx, gy) + 1e-4)
        _CT[0] = (np.clip(1.25 - d, 0, 1) * (0.26 + 0.3 * (np.round(q) % 5 == 0))).astype("f4")[..., None]
    return _CT[0]


def curve(g, X0, X1, Y0, Y1, f, e=1.0, fill=0.24, col=OR_, w=6):
    """0~1을 받는 함수 f를 곡선으로 그린다. 뜻에 맞는 모양을 고른다.

    점점 어려워짐: LOG(처음에 빨리 오르고 끝에서 평평) / 점점 빨라짐: EXP
    """
    P = [(X0 + (X1 - X0) * v, Y0 - (Y0 - Y1) * f(v)) for v in np.linspace(0, max(e, 0.004), 240)]
    c = lambda q: skia.Color4f(*[v / 255 for v in col], q).toColor()
    if fill:
        pa = g._path([(X0, Y0)] + P + [(P[-1][0], Y0)])
        pa.close()
        sh = skia.GradientShader.MakeLinear([skia.Point(0, Y1), skia.Point(0, Y0)], [c(fill), c(0.0)])
        g.c.drawPath(pa, skia.Paint(AntiAlias=True, Shader=sh))
    g.l(P, col, w)
    g.o(*P[-1], 24, col, 0.3)
    g.o(*P[-1], 11, TX)
    return P


LOG = lambda v: math.log(1 + 400 * v) / math.log(401)
LOGK = lambda k: lambda v: math.log(1 + k * v) / math.log(1 + k)  # k가 작을수록 완만하다. 가로축에 기간이나 개수를 적을 때 15쯤
EXP = lambda v: v**2.6


# ---------- 자막 시각 ----------
_key = lambda s: re.sub(r"[^0-9a-z가-힣]", "", unicodedata.normalize("NFC", s).lower())


def read_srt(f):
    q = []
    for b in re.split(r"\n\s*\n", Path(f).read_text("utf-8-sig").replace("\r", "").strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)\n(.*)", b, re.S)
        if m:
            v = [int(k) for k in m.groups()[:8]]
            q.append((v[0] * 3600 + v[1] * 60 + v[2] + v[3] / 1000, v[4] * 3600 + v[5] * 60 + v[6] + v[7] / 1000, " ".join(m[9].split())))
    return q


def cue(text, after=0.0, nth=0, end=False):
    """그 말이 시작되는 시각(초). 자막 중간의 말은 글자 수로 나눠 잡는다. 컷이 바뀌면 따라간다."""
    k = _key(text)
    S = ""
    M = []  # 글자마다 (시작, 끝)
    for a, b, s in JOB["cues"]:
        q = _key(s)
        for i, ch in enumerate(q):
            M.append((a + (b - a) * i / len(q), a + (b - a) * (i + 1) / len(q)))
        S += q
    p = [m.start() for m in re.finditer(re.escape(k), S) if M[m.start()][0] >= after - 0.02]
    if not k or len(p) <= nth:
        sys.exit(f"자막에 없는 말입니다: {text!r} (after={after}, nth={nth})")
    return M[p[nth] + len(k) - 1][1] if end else M[p[nth]][0]


# ---------- 장면 등록과 이어 붙이기 ----------
JOB = {"cues": [], "frames": 1, "frames_dir": ".", "fps": 24000 / 1001, "blank": True}
SCENES = []
XF = 0.26  # 전체 화면 장면이 겹치며 바뀌는 시간


def scene(start, end, form, face=False, fill=False, cut=False):
    """장면 등록.

    form  형태 이름. lint가 같은 형태의 연속을 찾는다.
    face  얼굴 옆 장면이면 True. 들어오고 나가는 움직임은 move()와 beside()로 그린다.
    fill  화면 끝까지 그림이 차서 소제목 자리만큼 줄이면 안 되는 장면이면 True.
    cut   끝에서 겹치지 않고 바로 촬영 화면으로 넘어가면 True.
    """

    def deco(f):
        SCENES.append(dict(a=float(start), b=float(end), f=f, form=form, face=face, fill=fill, cut=cut))
        SCENES.sort(key=lambda s: s["a"])
        return f

    return deco


def _who(t):
    return next((s for s in reversed(SCENES) if s["a"] <= t < s["b"]), None)


def _raw(s, n, t):
    if s is None:
        return load(n)
    im = s["f"](n, t)
    if s["face"] or s["fill"] or t < JOB.get("label_from", 1e9):
        return im
    M = np.float32([[0.9, 0, 960 * 0.1], [0, 0.9, 940 * 0.1]])  # 왼쪽 위 소제목 자리를 비운다
    return cv2.warpAffine(im.astype("f4"), M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def base(n, t):
    s = _who(t)
    im = _raw(s, n, t)
    if s is not None:
        p = _who(s["a"] - 0.03)
        if t < s["a"] + XF and (not s["face"] or (p is not None and not p["face"])):
            q = u(t + 0.02, s["a"], XF)
            if q < 1:
                im = _raw(p, n, t) * (1 - q) + im * q
    else:
        p = _who(t - XF)
        if p is not None and not p["face"] and not p["cut"]:
            q = u(t + 0.02, p["b"], XF)
            if q < 1:
                im = _raw(p, n, t) * (1 - q) + im * q
    return im


def frame(n):
    return np.clip(base(n, n / JOB["fps"]) + GR * 0.5, 0, 255).astype("u1")


# ---------- 실행 ----------
def open_job(f, need_scenes=True):
    f = Path(f).resolve()
    j = json.loads(f.read_text("utf-8"))
    d = f.parent
    P = lambda k: str((d / os.path.expanduser(j[k])).resolve())
    if not Path(P("video")).is_file():
        sys.exit("촬영 영상이 없습니다: " + P("video"))
    r = json.loads(
        sp.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames", "-of", "json", P("video")],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )["streams"][0]
    if (r["width"], r["height"]) != (W, H):
        sys.exit(f"1920×1080 영상만 됩니다. 지금은 {r['width']}×{r['height']}입니다.")
    a, b = map(int, r["r_frame_rate"].split("/"))
    work = Path(P("work")) if "work" in j else d / "work"
    JOB.update(
        j,
        video=P("video"),
        fps=a / b,
        rate=r["r_frame_rate"],
        scale=a,
        frames=int(r["nb_frames"]),
        work=str(work),
        frames_dir=str(work / "frames"),
        cues=read_srt(P("srt")),
        blank=False,
    )
    if need_scenes:
        sys.path.insert(0, str(Path(__file__).parent))
        sys.modules["scenekit"] = sys.modules[__name__]  # 장면 파일이 이 도구와 같은 목록을 쓴다
        sc = P("scenes") if "scenes" in j else str(d / "scenes.py")
        m = importlib.util.spec_from_file_location("scenes", sc)
        JOB["scenes_file"] = sc
        q = importlib.util.module_from_spec(m)
        m.loader.exec_module(q)
        if not SCENES:
            sys.exit("등록된 장면이 없습니다: " + sc)


def prepare(par=8):
    D = Path(JOB["frames_dir"])
    D.mkdir(parents=True, exist_ok=True)
    N, F = JOB["frames"], JOB["fps"]
    free = os.statvfs(D)
    need = N * 0.6e6
    if free.f_bavail * free.f_frsize < need * 1.2:
        sys.exit(f"저장 공간이 모자랍니다. 약 {need / 1e9:.0f}GB가 필요합니다.")
    n = math.ceil(N / par)
    ps = [
        sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-ss",
                f"{max(a - 0.5, 0) / F:.5f}",
                "-i",
                JOB["video"],
                "-frames:v",
                str(min(n, N - a)),
                "-fps_mode",
                "passthrough",
                "-q:v",
                "1",
                "-start_number",
                str(a),
                f"{D}/%06d.jpg",
            ]
        )
        for a in range(0, N, n)
    ]
    bad = [p.wait() for p in ps if p.wait()]
    k = sum(1 for _ in D.glob("*.jpg"))
    print(f"프레임 {k}/{N}", "통과" if k == N and not bad else "실패")
    sys.exit(0 if k == N and not bad else 1)


def _mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def _small(t):
    f = cv2.resize(frame(int(round(t * JOB["fps"]))), (800, 450), interpolation=cv2.INTER_AREA).copy()
    cv2.putText(f, _mmss(t), (8, 438), 0, 0.8, (255, 230, 0), 2)
    return f


def sheet(out, ts, pool):
    ts = ts or [t for s in SCENES for t in (s["a"] + min(0.9, (s["b"] - s["a"]) / 3), (s["a"] + s["b"]) / 2, s["b"] - 0.9)]
    fs = pool.map(_small, ts, 1)
    c = 3 if len(ts) % 3 == 0 else 4
    fs += [fs[0] * 0] * (-len(fs) % c)
    for k in range(0, len(fs), c * 8):  # 한 판에 여덟 줄까지
        p = Path(out) if len(fs) <= c * 8 else Path(out).with_stem(f"{Path(out).stem}_{k // (c * 8) + 1}")
        q = fs[k : k + c * 8]
        cv2.imwrite(str(p), np.vstack([np.hstack(q[i : i + c]) for i in range(0, len(q), c)])[..., ::-1], [1, 90])
        print(p)


def _texts(t):
    G.LOG, G.SHAPES, G.COLORS = [], 0, set()
    n = int(round(t * JOB["fps"]))
    _who(t)["f"](n, n / JOB["fps"])
    q, G.LOG = G.LOG, None
    return t, q, G.SHAPES, G.COLORS


def _odd(c):
    """정한 색이 아니면 이유를 돌려준다."""
    big, *c = c
    hue, sat, val = colorsys.rgb_to_hsv(*[v / 255 for v in c])
    if val > 0.55 and sat > 0.45 and not 8 / 360 <= hue <= 36 / 360:
        return "강조색은 주황 한 가지다"
    if big and val > 0.88 and 0.04 < sat < 0.3 and 20 / 360 < hue < 70 / 360:
        return "큰 글씨는 크림색이 아니라 순백이다"


def lint(pool):
    """눈으로 놓치기 쉬운 것을 찾는다. 통과해도 판을 직접 본다."""
    bad, note = [], []
    lab = JOB.get("label_from", 1e9)
    for s in SCENES:
        if s["b"] - s["a"] < 2:
            bad.append(f"{_mmss(s['a'])} {s['form']}: {s['b'] - s['a']:.1f}초. 최소 2초를 보여 준다")
    for p, s in zip(SCENES, SCENES[1:]):
        if s["a"] < p["b"] - 0.2:
            bad.append(f"{_mmss(s['a'])} {s['form']}: 앞 장면과 시간이 겹친다")
        if s["form"] == p["form"] and s["f"] is not p["f"]:
            bad.append(f"{_mmss(s['a'])} {s['form']}: 같은 형태가 이어진다. 형태를 바꾼다")
    STEP = 0.25
    ts = sorted({round(t, 2) for s in SCENES for t in np.arange(s["a"] + 0.35, s["b"] - 0.3, STEP)})
    seen = set()
    show = {}  # (장면, 글자)마다 또렷하게 보인 횟수

    def add(L, t, s, msg):
        if (s["form"], msg) not in seen:
            seen.add((s["form"], msg))
            L.append(f"{_mmss(t)} {s['form']}: {msg}")

    draw = {}
    for t, q, shapes, cols in pool.imap(_texts, ts, 8):
        s = _who(t)
        draw[s["a"]] = max(draw.get(s["a"], 0), shapes)
        for c in cols:
            if _odd(c):
                add(bad, t, s, f"{'%02X%02X%02X' % c[1:]}: {_odd(c)}")
        k = 1 if s["face"] or s["fill"] or t < lab else 0.9
        q = [(w, z * k, *(v * k + o for v, o in zip(r, (96, 94, 96, 94) if k < 1 else (0,) * 4))) for w, z, *r in q]
        for w in {w for w, *_ in q}:
            show.setdefault((s["a"], w), [t, s, 0])[2] += 1
        for i, (w, z, x0, y0, x1, y1) in enumerate(q):
            if z < 38 and len(w) > 2:
                add(bad if z < 30 else note, t, s, f"'{w}' 글자가 작다({z:.0f}px). 38px 이상이 기준")
            if x0 < 20 or x1 > W - 20 or y0 < 10:
                add(bad, t, s, f"'{w}' 화면 밖으로 나간다")
            if y1 > 940:
                add(bad, t, s, f"'{w}' 자막 자리(아래 y 940)를 침범한다")
            if t >= lab and x0 < 1000 and y0 < 104 and not s["face"]:
                add(note, t, s, f"'{w}' 소제목 자리와 겹칠 수 있다. 판에서 확인")
            for w2, z2, a0, b0, a1, b1 in q[i + 1 :]:
                ox, oy = min(x1, a1) - max(x0, a0), min(y1, b1) - max(y0, b0)
                if w != w2 and ox > 6 and oy > 6:
                    add(bad, t, s, f"'{w}'와 '{w2}'가 겹친다")
    for (_, w), (t, s, k) in show.items():
        if len(_key(w)) > 1 and not re.search(r"\d", w) and k * STEP < 1:  # 올라가는 숫자는 세지 않는다
            add(note, t, s, f"'{w}' 약 {k * STEP:.1f}초만 또렷하다. 먼저 띄우거나 장면을 늘린다")
    for s in SCENES:
        if draw.get(s["a"], 9) < 4:
            bad.append(f"{_mmss(s['a'])} {s['form']}: 글자와 줄만 있다. 뜻을 보여 주는 그림을 넣는다")
    end = JOB["frames"] / JOB["fps"]
    gap = [(p, q) for p, q in zip([0] + [s["b"] for s in SCENES], [s["a"] for s in SCENES] + [end]) if q - p > 20]
    note += [f"{_mmss(p)}~{_mmss(q)}: {q - p:.0f}초 동안 그림이 없다. 일부러 비운 곳인지 확인" for p, q in gap]
    forms = {s["form"] for s in SCENES}
    print(
        f"장면 {len(SCENES)}개, 형태 {len(forms)}가지, 얼굴 옆 {sum(s['face'] for s in SCENES)}개, 그림이 있는 시간 {sum(s['b'] - s['a'] for s in SCENES) / end:.0%}"
    )
    for k in note:
        print("확인", k)
    for k in bad:
        print("고침", k)
    print("고칠 것", len(bad))
    return 1 if bad else 0


V709 = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
C709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def _stamp(a, b):
    """이 묶음의 그림을 정하는 것(도구, 자막, 장면 밖 코드, 겹치는 장면)의 지문. 바뀐 묶음만 다시 만든다."""
    src = Path(JOB["scenes_file"]).read_text("utf-8")
    F = JOB["fps"]
    hit = {s["f"].__name__ for s in SCENES if s["a"] < b / F + XF and s["b"] > a / F - XF}
    all_ = {s["f"].__name__ for s in SCENES}
    part = [ast.get_source_segment(src, n) for n in ast.parse(src).body if not (isinstance(n, ast.FunctionDef) and n.name in all_ - hit)]
    when = [(s["a"], s["b"], s["form"], s["face"], s["fill"], s["cut"]) for s in SCENES if s["f"].__name__ in hit]
    v = os.stat(JOB["video"])
    q = [Path(__file__).read_text("utf-8"), part, when, JOB["cues"], v.st_size, v.st_mtime, JOB.get("label_from"), a, b]
    return hashlib.sha256(json.dumps(q, ensure_ascii=False).encode()).hexdigest()[:16]


def render(a, b, out, pool, seg=400):
    D = Path(JOB["work"]) / f"seg_{a}_{b}"
    D.mkdir(parents=True, exist_ok=True)
    L = []
    for i in range(a, b, seg):
        e = min(i + seg, b)
        f = D / f"{i:06d}_{_stamp(i, e)}.mp4"
        L.append(f)
        if f.exists():
            continue
        tmp = D / f"_{i:06d}.mp4"
        o = sp.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{W}x{H}",
                "-r",
                JOB["rate"],
                "-i",
                "-",
                "-vf",
                V709,
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-preset",
                "medium",
                "-x264-params",
                "open-gop=0",
                *C709,
                "-video_track_timescale",
                str(JOB["scale"]),
                str(tmp),
            ],
            stdin=sp.PIPE,
        )
        for q in pool.imap(frame, range(i, e), chunksize=4):
            o.stdin.write(q.tobytes())
        o.stdin.close()
        if o.wait():
            sys.exit(f"{i}번 프레임 묶음에서 실패했습니다.")
        tmp.replace(f)
        print(f"{e - a}/{b - a}", flush=True)
    t = D / "list.txt"
    t.write_text("".join(f"file '{f}'\n" for f in L))
    F = JOB["fps"]
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(t),
            "-ss",
            f"{a / F:.6f}",
            "-t",
            f"{(b - a) / F:.6f}",
            "-i",
            JOB["video"],
            "-map",
            "0:v",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-video_track_timescale",
            str(JOB["scale"]),
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )
    print(out)


def check(f, a=0, b=None):
    """완성 영상과 촬영본을 대조한다. a, b는 render에 준 구간의 프레임."""
    b = b or JOB["frames"]
    F = JOB["fps"]
    q = json.loads(
        sp.run(
            ["ffprobe", "-v", "error", "-count_packets", "-show_entries", "stream=codec_type,nb_read_packets,width,height,color_space", "-of", "json", f],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )["streams"]
    v = next(s for s in q if s["codec_type"] == "video")
    n = int(v["nb_read_packets"])
    bad = []
    print("프레임", n, "/", b - a, v["width"], v["height"], v.get("color_space"))
    if n != b - a:
        bad.append("프레임 수가 다르다")
    rd = lambda p, *k: np.frombuffer(
        sp.run(["ffmpeg", "-v", "error", *k, "-i", p, "-t", f"{(b - a) / F:.5f}", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout,
        "<i2",
    ).astype(float)
    s0, s1 = rd(JOB["video"], "-ss", f"{a / F:.6f}"), rd(f)
    m = min(len(s0), len(s1))
    c = float(np.corrcoef(s0[:m], s1[:m])[0, 1]) if m and s0[:m].std() and s1[:m].std() else 0
    print(f"소리 닮은 정도 {c:.3f} (1이 같음)")
    if c < 0.98:
        bad.append("소리가 촬영본과 다르거나 밀렸다")
    p = sp.Popen(["ffmpeg", "-v", "error", "-i", f, "-vf", "scale=192:108:flags=area,format=gray", "-f", "rawvideo", "-"], stdout=sp.PIPE)
    pre, mean, still, z = None, [], [], 0
    for i in range(n):
        r = p.stdout.read(192 * 108)
        if len(r) < 192 * 108:
            break
        r = np.frombuffer(r, "u1").astype("f4")
        z = z + 1 if pre is not None and np.abs(r - pre).mean() < 0.02 else 0
        if z == int(2 * F):
            still.append(_mmss((a + i) / F))
        mean.append(float(r.mean()))
        pre = r
    d = np.abs(np.diff(mean))
    if min(mean) < 3:
        bad.append("검은 화면이 있다: " + _mmss((a + int(np.argmin(mean))) / F))
    print("2초 넘게 멈춘 곳", still or "없음")
    edge = [v for s in SCENES for v in (s["a"], s["b"])]
    hop = [(a + i + 1) / F for i in np.where(d > 9)[0]]
    hop = [v for v in hop if not any(-0.7 < v - e < 0.7 for e in edge)]
    hop = [v for i, v in enumerate(hop) if i == 0 or v - hop[i - 1] > 0.3]
    print("장면 사이가 아닌데 밝기가 갑자기 바뀐 곳(컷이 아니면 확인)", [_mmss(v) for v in hop] or "없음")
    if still:
        bad.append("멈춘 화면이 있다")
    for k in bad:
        print("고침", k)
    print("고칠 것", len(bad))
    return 1 if bad else 0


def main():
    import argparse
    from multiprocessing import get_context

    ap = argparse.ArgumentParser(description="혼자 말하는 영상의 인포그래픽 장면 도구")
    ap.add_argument("cmd", choices=["prepare", "sheet", "lint", "render", "check"])
    ap.add_argument("job")
    ap.add_argument("rest", nargs="*")
    ap.add_argument("--from", dest="a", type=float, default=0)
    ap.add_argument("--to", dest="b", type=float)
    ap.add_argument("--out")
    z = ap.parse_args()
    open_job(z.job, z.cmd != "prepare")
    F = JOB["fps"]
    a, b = round(z.a * F), min(round(z.b * F), JOB["frames"]) if z.b else JOB["frames"]
    if z.cmd == "prepare":
        prepare()
    if z.cmd == "check":
        sys.exit(check(z.rest[0], a, b))
    # macOS에서는 fork로 나누면 멈춘다
    with get_context("spawn").Pool(min(10, max(2, (os.cpu_count() or 4) - 2)), open_job, (z.job,)) as pool:  # 컴퓨터가 버벅이지 않게 코어를 남긴다
        if z.cmd == "sheet":
            sheet(z.rest[0], [float(v) for v in z.rest[1:]], pool)
        elif z.cmd == "lint":
            sys.exit(lint(pool))
        else:
            render(a, b, z.out or str(Path(JOB["work"]) / "완성.mp4"), pool)


if __name__ == "__main__":
    main()

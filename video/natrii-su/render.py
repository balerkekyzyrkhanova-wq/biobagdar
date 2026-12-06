#!/usr/bin/env python3
"""«Натрийдің сумен әрекеттесуі» — 40 секундтық оқу бейнеролигі (16:9).

Кадрларды pycairo арқылы салып, ffmpeg-ке жібереді.
Қолданылуы:  python3 render.py [--4k] [--out natrii-su.mp4]
Қажет: pip install pycairo numpy ; ffmpeg
"""
import argparse
import math
import random
import subprocess
import wave

import cairo
import numpy as np

W, H = 1920, 1080          # логикалық координаттар
FPS = 30
FONT = "DejaVu Sans"

# Көріністердің уақыт шекаралары (секунд)
SCENES = [  # (басталуы, аяқталуы, функция аты)
    (0.0, 6.0, "s1"),
    (6.0, 14.0, "s2"),
    (14.0, 21.0, "s3"),
    (21.0, 28.0, "s4"),
    (28.0, 33.5, "s5"),
    (33.5, 40.0, "s6"),
]
TOTAL = 40.0
XFADE = 0.5

# Диктор мәтіні (экрандағы субтитр ретінде де көрсетіледі)
NARRATION = [
    (0.6, 5.6, "Натрий — химиялық белсенді сілтілік металл."),
    (6.6, 13.6, "Сумен әрекеттескен кезде натрий гидроксиді мен сутек газы түзіледі."),
    (14.6, 20.6, "Реакция барысында жылу бөлінеді."),
    (21.6, 27.6, "Фенолфталеиннің таңқурай түске боялуы сілтілік ортаның түзілгенін дәлелдейді."),
]

RASPBERRY = (0.86, 0.10, 0.42)
SILVER = (0.80, 0.82, 0.86)


# ---------------------------------------------------------------- көмекшілер
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def fade(t, t0, dur=0.5, t1=None, out=0.5):
    """t0-де пайда болып, t1-де жоғалатын мөлдірлік."""
    a = ease((t - t0) / dur)
    if t1 is not None:
        a *= 1 - ease((t - t1) / out)
    return a


def text(ctx, s, x, y, size, rgb=(1, 1, 1), alpha=1.0, align="center", bold=False, shadow=True):
    if alpha <= 0.001:
        return 0
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    if align == "center":
        x0 = x - ext.x_advance / 2
    elif align == "right":
        x0 = x - ext.x_advance
    else:
        x0 = x
    if shadow:
        ctx.set_source_rgba(0, 0, 0, 0.55 * alpha)
        ctx.move_to(x0 + 2, y + 3)
        ctx.show_text(s)
    ctx.set_source_rgba(*rgb, alpha)
    ctx.move_to(x0, y)
    ctx.show_text(s)
    return ext.x_advance


def text_width(ctx, s, size, bold=False):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    return ctx.text_extents(s).x_advance


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def pill(ctx, x, y, w, h, fill=(0, 0, 0), a=0.5, stroke=None):
    rrect(ctx, x, y, w, h, h / 2)
    ctx.set_source_rgba(*fill, a)
    if stroke:
        ctx.fill_preserve()
        ctx.set_source_rgba(*stroke)
        ctx.set_line_width(2)
        ctx.stroke()
    else:
        ctx.fill()


def label(ctx, s, x, y, tx, ty, alpha, size=34, color=(1, 1, 1)):
    """Нұсқағышы бар жазу: (x,y) — жазу, (tx,ty) — көрсетілетін нүкте."""
    if alpha <= 0.001:
        return
    w = text_width(ctx, s, size, bold=True) + 44
    h = size + 26
    x = clamp(x, w / 2 + 24, W - w / 2 - 24)
    bx, by = x - w / 2, y - h / 2
    ctx.set_line_width(3)
    ctx.set_source_rgba(1, 1, 1, 0.8 * alpha)
    ctx.move_to(x if abs(tx - x) < w / 2 else (bx + w if tx > x else bx), y)
    ctx.line_to(tx, ty)
    ctx.stroke()
    ctx.arc(tx, ty, 6, 0, 2 * math.pi)
    ctx.fill()
    rrect(ctx, bx, by, w, h, 14)
    ctx.set_source_rgba(0.10, 0.04, 0.20, 0.78 * alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.80, 0.62, 1.0, 0.9 * alpha)
    ctx.set_line_width(2)
    ctx.stroke()
    text(ctx, s, x, y + size * 0.36, size, color, alpha, bold=True, shadow=False)


# ---------------------------------------------------------------- фон
def lab_background(ctx, blur_shift=0.0, bench=True):
    g = cairo.RadialGradient(W * 0.5, H * 0.42, 50, W * 0.5, H * 0.5, W * 0.75)
    g.add_color_stop_rgb(0, 0.30, 0.13, 0.48)
    g.add_color_stop_rgb(0.55, 0.14, 0.05, 0.27)
    g.add_color_stop_rgb(1, 0.04, 0.01, 0.09)
    ctx.set_source(g)
    ctx.paint()
    # Бұлыңғыр (боке) зертхана ыдыстары мен жарық дақтары
    rnd = random.Random(7)
    for _ in range(26):
        x = rnd.uniform(0, W) + blur_shift
        y = rnd.uniform(80, 700)
        r = rnd.uniform(20, 90)
        a = rnd.uniform(0.03, 0.09)
        hue = rnd.choice([(0.75, 0.55, 1.0), (0.55, 0.75, 1.0), (1.0, 0.7, 0.95)])
        g = cairo.RadialGradient(x, y, 0, x, y, r)
        g.add_color_stop_rgba(0, *hue, a)
        g.add_color_stop_rgba(1, *hue, 0)
        ctx.set_source(g)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()
    # Сөрелердегі колбалардың силуэттері
    for i, (x, s) in enumerate([(170, 1.0), (330, 0.7), (1590, 0.9), (1760, 1.2), (1450, 0.6)]):
        x += blur_shift * 0.6
        ctx.save()
        ctx.translate(x, 700)
        ctx.scale(s, s)
        ctx.move_to(-18, -260)
        ctx.line_to(-18, -170)
        ctx.line_to(-90, 0)
        ctx.line_to(90, 0)
        ctx.line_to(18, -170)
        ctx.line_to(18, -260)
        ctx.close_path()
        ctx.restore()
        ctx.set_source_rgba(0.75, 0.6, 1.0, 0.07)
        ctx.fill()
    # сөре
    ctx.rectangle(0, 700, W, 8)
    ctx.set_source_rgba(0.7, 0.55, 0.95, 0.10)
    ctx.fill()
    if bench:
        g = cairo.LinearGradient(0, 860, 0, H)
        g.add_color_stop_rgb(0, 0.12, 0.08, 0.18)
        g.add_color_stop_rgb(1, 0.03, 0.02, 0.05)
        ctx.rectangle(0, 860, W, H - 860)
        ctx.set_source(g)
        ctx.fill()
        ctx.rectangle(0, 858, W, 3)
        ctx.set_source_rgba(0.85, 0.7, 1.0, 0.25)
        ctx.fill()


def vignette(ctx):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.45, W / 2, H / 2, W * 0.7)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    ctx.set_source(g)
    ctx.paint()


# ---------------------------------------------------------------- нысандар
def beaker_path(ctx, cx, base, w, h):
    x0, x1, top = cx - w / 2, cx + w / 2, base - h
    r = 40
    ctx.move_to(x0 - 14, top - 6)
    ctx.line_to(x0, top + 10)
    ctx.line_to(x0, base - r)
    ctx.arc_negative(x0 + r, base - r, r, math.pi, math.pi / 2)
    ctx.line_to(x1 - r, base)
    ctx.arc_negative(x1 - r, base - r, r, math.pi / 2, 0)
    ctx.line_to(x1, top + 10)
    ctx.line_to(x1 + 6, top)


def water_clip(ctx, cx, base, w, surf):
    x0, x1 = cx - w / 2 + 5, cx + w / 2 - 5
    r = 36
    ctx.move_to(x0, surf)
    ctx.line_to(x0, base - r - 5)
    ctx.arc_negative(x0 + r, base - r - 5, r, math.pi, math.pi / 2)
    ctx.line_to(x1 - r, base - 5)
    ctx.arc_negative(x1 - r, base - r - 5, r, math.pi / 2, 0)
    ctx.line_to(x1, surf)
    ctx.close_path()


def draw_water(ctx, cx, base, w, surf, tint=None, tint_a=0.0, wobble=0.0, t=0.0):
    ctx.save()
    water_clip(ctx, cx, base, w, surf)
    ctx.clip()
    g = cairo.LinearGradient(0, surf, 0, base)
    g.add_color_stop_rgba(0, 0.62, 0.78, 1.0, 0.22)
    g.add_color_stop_rgba(1, 0.40, 0.50, 0.95, 0.32)
    ctx.set_source(g)
    ctx.paint()
    if tint is not None and tint_a > 0:
        g = cairo.LinearGradient(0, surf, 0, base)
        g.add_color_stop_rgba(0, *tint, 0.75 * tint_a)
        g.add_color_stop_rgba(1, tint[0] * 0.8, tint[1] * 0.8, tint[2] * 0.9, 0.92 * tint_a)
        ctx.set_source(g)
        ctx.paint()
    ctx.restore()
    # беткі қабат
    ctx.save()
    ctx.translate(cx, surf)
    ctx.scale(w / 2 - 5, 14)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    if tint is not None and tint_a > 0:
        ctx.set_source_rgba(min(1, tint[0] + 0.1), tint[1] + 0.15, tint[2] + 0.2, 0.35 + 0.4 * tint_a)
    else:
        ctx.set_source_rgba(0.80, 0.90, 1.0, 0.30)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.45)
    ctx.set_line_width(2)
    ctx.stroke()


def draw_glass(ctx, cx, base, w, h):
    # шыны қабырғасы
    beaker_path(ctx, cx, base, w, h)
    ctx.set_source_rgba(0.9, 0.92, 1.0, 0.55)
    ctx.set_line_width(5)
    ctx.stroke()
    # жарқылдар
    top = base - h
    g = cairo.LinearGradient(cx - w / 2, 0, cx - w / 2 + 60, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.0)
    g.add_color_stop_rgba(0.4, 1, 1, 1, 0.22)
    g.add_color_stop_rgba(1, 1, 1, 1, 0.0)
    ctx.rectangle(cx - w / 2 + 12, top + 40, 60, h - 110)
    ctx.set_source(g)
    ctx.fill()
    ctx.rectangle(cx + w / 2 - 40, top + 60, 10, h - 150)
    ctx.set_source_rgba(1, 1, 1, 0.12)
    ctx.fill()
    # шкала белгілері
    for i in range(1, 5):
        y = base - i * h / 5.5
        ctx.move_to(cx + w / 2 - 70, y)
        ctx.line_to(cx + w / 2 - 30, y)
        ctx.set_source_rgba(1, 1, 1, 0.35)
        ctx.set_line_width(2)
        ctx.stroke()
    # үстелдегі шағылыс/көлеңке
    ctx.save()
    ctx.translate(cx, base + 4)
    ctx.scale(w / 2 + 30, 18)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(0, 0, 0, 0.35)
    ctx.fill()


def draw_sodium(ctx, x, y, size, morph, glow=0.0, rot=0.0):
    """morph=0 — кесек (текше), morph=1 — балқыған шар."""
    r_corner = size * (0.12 + 0.38 * morph)
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot * (1 - morph))
    if glow > 0:
        g = cairo.RadialGradient(0, 0, size * 0.3, 0, 0, size * 1.6)
        g.add_color_stop_rgba(0, 1.0, 0.75, 0.35, 0.35 * glow)
        g.add_color_stop_rgba(1, 1.0, 0.55, 0.2, 0)
        ctx.set_source(g)
        ctx.arc(0, 0, size * 1.6, 0, 2 * math.pi)
        ctx.fill()
    rrect(ctx, -size / 2, -size / 2, size, size, r_corner)
    g = cairo.LinearGradient(-size / 2, -size / 2, size / 2, size / 2)
    dull = (0.62, 0.63, 0.66)
    shiny = SILVER
    c0 = tuple(d + (s - d) * morph for d, s in zip(dull, shiny))
    g.add_color_stop_rgb(0, min(1, c0[0] + 0.15), min(1, c0[1] + 0.15), min(1, c0[2] + 0.15))
    g.add_color_stop_rgb(0.5, *c0)
    g.add_color_stop_rgb(1, c0[0] * 0.55, c0[1] * 0.55, c0[2] * 0.6)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.25, 0.25, 0.3, 0.6)
    ctx.set_line_width(1.5)
    ctx.stroke()
    # тотық қабатының дақтары (кесекте ғана)
    if morph < 1:
        rnd = random.Random(3)
        for _ in range(7):
            ctx.arc(rnd.uniform(-0.35, 0.35) * size, rnd.uniform(-0.35, 0.35) * size,
                    rnd.uniform(0.03, 0.08) * size, 0, 2 * math.pi)
            ctx.set_source_rgba(0.45, 0.45, 0.42, 0.45 * (1 - morph))
            ctx.fill()
    # металдық жылтыр
    g = cairo.RadialGradient(-size * 0.18, -size * 0.2, 0, -size * 0.18, -size * 0.2, size * 0.35)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.5 + 0.4 * morph)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g)
    ctx.arc(-size * 0.18, -size * 0.2, size * 0.35, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def bubble(ctx, x, y, r, a):
    if a <= 0.01 or r <= 0.3:
        return
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source_rgba(0.85, 0.93, 1.0, 0.18 * a)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.75 * a)
    ctx.set_line_width(max(1.0, r * 0.12))
    ctx.stroke()
    ctx.arc(x - r * 0.35, y - r * 0.35, r * 0.22, 0, 2 * math.pi)
    ctx.set_source_rgba(1, 1, 1, 0.9 * a)
    ctx.fill()


def vapor(ctx, x, y, r, a):
    if a <= 0.01:
        return
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, 0.95, 0.95, 1.0, 0.16 * a)
    g.add_color_stop_rgba(1, 0.95, 0.95, 1.0, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def safety_badge(ctx, a=1.0):
    if a <= 0:
        return
    s = "Кәсіби зертханалық демонстрация · Қайталауға болмайды!"
    w = text_width(ctx, s, 24, bold=True) + 90
    pill(ctx, 40, 34, w, 50, (0.45, 0.05, 0.10), 0.75 * a, (1, 0.75, 0.3, 0.9 * a))
    warn_icon(ctx, 74, 59, 17, a)
    text(ctx, s, 102, 67, 24, (1, 0.95, 0.85), a, align="left", bold=True, shadow=False)


def warn_icon(ctx, x, y, r, a):
    ctx.move_to(x, y - r)
    ctx.line_to(x + r * 1.1, y + r * 0.85)
    ctx.line_to(x - r * 1.1, y + r * 0.85)
    ctx.close_path()
    ctx.set_source_rgba(1, 0.78, 0.15, a)
    ctx.fill()
    text(ctx, "!", x, y + r * 0.65, r * 1.3, (0.2, 0.05, 0.05), a, bold=True, shadow=False)


def slowmo_badge(ctx, a):
    if a <= 0:
        return
    s = "Баяулатылған кадр  ×0,25"
    w = text_width(ctx, s, 26, bold=True) + 80
    pill(ctx, W - w - 40, 34, w, 52, (0.05, 0.05, 0.12), 0.7 * a, (0.8, 0.62, 1.0, 0.9 * a))
    # ▶▶ белгісі
    x0 = W - w - 40 + 26
    for k in range(2):
        ctx.move_to(x0 + k * 14, 48)
        ctx.line_to(x0 + k * 14 + 14, 60)
        ctx.line_to(x0 + k * 14, 72)
        ctx.close_path()
    ctx.set_source_rgba(0.85, 0.7, 1.0, a)
    ctx.fill()
    text(ctx, s, W - w - 40 + 66, 70, 26, (1, 1, 1), a, align="left", bold=True, shadow=False)


def subtitles(ctx, t):
    for t0, t1, s in NARRATION:
        a = fade(t, t0, 0.35, t1, 0.35)
        if a <= 0:
            continue
        size = 38
        # ұзын жолды екіге бөлу
        lines = [s]
        if text_width(ctx, s, size) > W - 260:
            words = s.split()
            best = None
            for i in range(1, len(words)):
                l1, l2 = " ".join(words[:i]), " ".join(words[i:])
                m = max(text_width(ctx, l1, size), text_width(ctx, l2, size))
                if best is None or m < best[0]:
                    best = (m, [l1, l2])
            lines = best[1]
        lw = max(text_width(ctx, l, size) for l in lines) + 70
        lh = len(lines) * 52 + 26
        y0 = H - 50 - lh
        rrect(ctx, W / 2 - lw / 2, y0, lw, lh, 18)
        ctx.set_source_rgba(0.05, 0.02, 0.10, 0.70 * a)
        ctx.fill()
        for i, l in enumerate(lines):
            text(ctx, l, W / 2, y0 + 52 + i * 52, size, (1, 1, 1), a, shadow=False)


# ---------------------------------------------------------------- көріністер
def s1(ctx, t):
    lab_background(ctx, blur_shift=-t * 6)
    # Мөлдір ыдыстағы су
    cx, base, w, h = 1140, 860, 420, 430
    surf = base - h * 0.62
    draw_water(ctx, cx, base, w, surf)
    draw_glass(ctx, cx, base, w, h)
    # Сағат әйнегіндегі натрий кесегі
    ctx.save()
    ctx.translate(690, 846)
    ctx.scale(150, 22)
    ctx.arc(0, 0, 1, 0, math.pi)
    ctx.restore()
    ctx.set_source_rgba(0.85, 0.9, 1.0, 0.35)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.5)
    ctx.set_line_width(2)
    ctx.stroke()
    bob = math.sin(t * 1.3) * 2
    draw_sodium(ctx, 690, 812 + bob, 64, 0.0, rot=-0.15)
    draw_sodium(ctx, 610, 828, 34, 0.0, rot=0.3)
    # Тақырып
    text(ctx, "Натрийдің сумен әрекеттесуі", W / 2, 190, 64, (1, 1, 1), fade(t, 0.2, 0.8), bold=True)
    text(ctx, "Химия · ғылыми-танымдық бейнеролик", W / 2, 250, 30, (0.85, 0.75, 1.0), fade(t, 0.5, 0.8))
    label(ctx, "Натрий (Na)", 560, 640, 680, 790, fade(t, 1.4), size=38)
    label(ctx, "Су (H₂O)", 1450, 480, cx + 60, surf + 80, fade(t, 2.2), size=38)
    vignette(ctx)
    safety_badge(ctx, fade(t, 0.0, 0.6))
    subtitles(ctx, t)


def s2_state(tt):
    """Натрийдің екінші көріністегі орны мен күйі."""
    cx, surf = 960, 520
    if tt < 1.2:
        return cx, 300, 0.0, 0.0
    if tt < 1.6:
        k = (tt - 1.2) / 0.4
        return cx, 300 + (surf - 18 - 300) * k * k, 0.0, 0.0
    u = tt - 1.6
    amp = clamp(u / 0.8)
    x = cx + amp * (150 * math.sin(1.9 * u) + 55 * math.sin(4.7 * u + 1.0))
    y = surf - 18 + 2 * math.sin(9 * u)
    morph = ease((tt - 2.6) / 2.0)
    return x, y, morph, u


S2_BUBBLES = [(random.Random(i).uniform(1.6, 8.0), random.Random(i * 7 + 1).uniform(0, 2 * math.pi),
               random.Random(i * 13 + 5).uniform(4, 11)) for i in range(220)]


def s2(ctx, t):
    lab_background(ctx, blur_shift=t * 4)
    cx, base, w, h = 960, 900, 600, 540
    surf = 520
    draw_water(ctx, cx, base, w, surf)
    x, y, morph, u = s2_state(t)
    # Түсу кезіндегі толқындар
    if t > 1.6:
        for k in range(3):
            rr = (t - 1.6 - k * 0.15) * 260
            if 0 < rr < 280:
                ctx.save()
                ctx.translate(cx, surf)
                ctx.scale(rr, rr * 0.08)
                ctx.arc(0, 0, 1, 0, 2 * math.pi)
                ctx.restore()
                ctx.set_source_rgba(1, 1, 1, 0.5 * (1 - rr / 280))
                ctx.set_line_width(2)
                ctx.stroke()
    # Натрийдің артындағы із және көпіршіктер
    if t > 1.6:
        for t0, ang, r in S2_BUBBLES:
            age = t - t0
            if age < 0 or age > 0.9:
                continue
            bx0, by0, _, _ = s2_state(t0)
            d = 26 + age * 70
            bx = bx0 + math.cos(ang) * d
            by = surf + 4 + math.sin(ang) * d * 0.22 - age * 10
            bubble(ctx, bx, by, r * (0.5 + age), 1 - age / 0.9)
        # су буы
        for k in range(10):
            ph = (t * 0.7 + k / 10) % 1.0
            vx = x + math.sin(k * 2.3 + t) * 30
            vapor(ctx, vx, y - 30 - ph * 160, 30 + ph * 60, (1 - ph) * clamp((t - 2) / 1))
    size = 70 - 10 * morph
    draw_sodium(ctx, x, y, size, morph, glow=0.6 * morph, rot=0.2)
    # Пинцет
    if t < 2.2:
        a = 1 - ease((t - 1.3) / 0.6)
        lift = 0 if t < 1.2 else (t - 1.2) * 200
        ctx.set_line_width(10)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for side in (-1, 1):
            gap = 40 if t < 1.2 else 40 + (t - 1.2) * 60
            ctx.move_to(cx + side * 12, -20 - lift)
            ctx.line_to(cx + side * gap * 0.9, 260 - lift)
            ctx.set_source_rgba(0.75, 0.77, 0.82, a)
            ctx.stroke()
        ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    draw_glass(ctx, cx, base, w, h)
    # Қорғаныш экраны (алдыңғы жоспар)
    sx0, sy0, sx1, sy1 = 520, 150, 1400, 980
    ctx.rectangle(sx0, sy0, sx1 - sx0, sy1 - sy0)
    ctx.set_source_rgba(0.75, 0.85, 1.0, 0.07)
    ctx.fill()
    for k, off in enumerate((0, 140)):
        ctx.move_to(sx0 + 120 + off, sy0)
        ctx.line_to(sx0 + 360 + off, sy0)
        ctx.line_to(sx0 + 40 + off, sy1)
        ctx.line_to(sx0 - 200 + off, sy1)
        ctx.close_path()
        ctx.set_source_rgba(1, 1, 1, 0.05 - k * 0.02)
        ctx.fill()
    ctx.rectangle(sx0, sy0, sx1 - sx0, sy1 - sy0)
    ctx.set_source_rgba(0.85, 0.85, 0.95, 0.55)
    ctx.set_line_width(14)
    ctx.stroke()
    pill(ctx, sx0 + 20, sy0 + 22, 300, 44, (0.1, 0.1, 0.15), 0.7)
    text(ctx, "Қорғаныш экраны", sx0 + 170, sy0 + 53, 24, (0.95, 0.95, 1.0), bold=True, shadow=False)
    label(ctx, "Натрий су бетінде қалқиды", 1650, 330, x + 30, y - 30, fade(t, 2.0, 0.5, 4.6), size=32)
    label(ctx, "Газ көпіршіктері", 1640, 420, x + 60, surf + 8, fade(t, 3.0, 0.5, 6.0), size=32)
    label(ctx, "Жылудан балқып, шарға айналады", 1600, 330, x + 25, y - 25, fade(t, 4.8, 0.5), size=32)
    vignette(ctx)
    safety_badge(ctx)
    subtitles(ctx, t + 6.0)


S3_RND = random.Random(42)
S3_BUBBLES = [(S3_RND.uniform(0, 7.5), S3_RND.uniform(0.15, 0.85) * math.pi, S3_RND.uniform(6, 22),
               S3_RND.uniform(-1, 1)) for _ in range(260)]
S3_PUFFS = [(S3_RND.uniform(0, 7.5), S3_RND.uniform(-1, 1), S3_RND.uniform(40, 110)) for _ in range(70)]


def s3(ctx, t):
    # Макротүсірілім: өте жақын план, баяу қозғалыс
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.22, 0.08, 0.36)
    g.add_color_stop_rgb(1, 0.06, 0.02, 0.12)
    ctx.set_source(g)
    ctx.paint()
    rnd = random.Random(11)
    for _ in range(18):
        x = rnd.uniform(0, W) - t * 10
        yb = rnd.uniform(60, 500)
        r = rnd.uniform(40, 140)
        gg = cairo.RadialGradient(x, yb, 0, x, yb, r)
        gg.add_color_stop_rgba(0, 0.8, 0.6, 1.0, 0.07)
        gg.add_color_stop_rgba(1, 0.8, 0.6, 1.0, 0)
        ctx.set_source(gg)
        ctx.arc(x, yb, r, 0, 2 * math.pi)
        ctx.fill()
    surf = 640
    R = 120
    sx = 820 + t * 40 + 18 * math.sin(t * 0.9)
    sy = surf - 30 + 3 * math.sin(t * 2.1)
    # Жылу (Q) — шар айналасындағы жылы жарқыл
    gg = cairo.RadialGradient(sx, sy + 20, R * 0.8, sx, sy + 20, R * 2.0)
    gg.add_color_stop_rgba(0, 1.0, 0.6, 0.25, 0.22)
    gg.add_color_stop_rgba(1, 1.0, 0.5, 0.2, 0)
    ctx.set_source(gg)
    ctx.paint()
    # Газдың шығуы (H₂ түссіз; көрінетіні — су буы мен ауаның дірілі)
    for t0, dx, r0 in S3_PUFFS:
        age = (t - t0) % 7.5
        if age > 3.0:
            continue
        k = age / 3.0
        px = sx + dx * (R + 20) + math.sin(age * 2 + dx * 5) * 25
        py = surf - 20 - age * 140
        vapor(ctx, px, py, r0 * (0.6 + k), (1 - k) * 0.9)
    draw_sodium(ctx, sx, sy, 2 * R, 1.0, glow=0.0)
    # Көпіршіктер: шардың су астындағы бетінде түзіліп, жоғары сырғиды
    for t0, ang, r, drift in S3_BUBBLES:
        age = (t - t0) % 7.5
        life = 1.4
        if age > life:
            continue
        k = age / life
        # шар бетімен жоғары қарай сырғу
        bx = sx + math.cos(ang) * (R + r * 0.9)
        by = sy + math.sin(ang) * (R + r * 0.9) - k * 70
        bx += math.copysign(k * 40, math.cos(ang)) + drift * 6 * k
        if by < surf + 4:
            continue
        bubble(ctx, bx, by, r * (0.4 + 0.8 * k), 1.0)
    # Су қабаты (шардың су астындағы бөлігін бояу)
    ctx.rectangle(0, surf, W, H - surf)
    g = cairo.LinearGradient(0, surf, 0, H)
    g.add_color_stop_rgba(0, 0.55, 0.65, 1.0, 0.30)
    g.add_color_stop_rgba(1, 0.20, 0.15, 0.55, 0.65)
    ctx.set_source(g)
    ctx.fill()
    # Беткі толқындар
    for k in range(5):
        ph = (t * 0.35 + k / 5) % 1.0
        rr = R + ph * 520
        ctx.save()
        ctx.translate(sx, surf)
        ctx.scale(rr, 16 + ph * 10)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - ph))
        ctx.set_line_width(2)
        ctx.stroke()
    ctx.rectangle(0, surf - 1, W, 3)
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.fill()
    label(ctx, "H₂↑ — сутек газы (түссіз)", 560, 220, sx - 30, surf - 170, fade(t, 0.8), size=34)
    label(ctx, "Q — жылу бөлінеді", 1500, 300, sx + R * 0.8, sy - 40, fade(t, 2.2), size=34)
    label(ctx, "Сутек көпіршіктері", 1500, 860, sx + R * 0.7, surf + 70, fade(t, 3.4), size=34)
    vignette(ctx)
    safety_badge(ctx)
    slowmo_badge(ctx, fade(t, 0.0, 0.4))
    subtitles(ctx, t + 14.0)


S4_DROPS = [1.3, 1.95, 2.6]


def s4(ctx, t):
    lab_background(ctx, blur_shift=-t * 4)
    cx, base, w, h = 960, 900, 600, 540
    surf = 520
    drop_x = [cx - 40, cx + 20, cx - 10]
    # Таңқурай түстің таралуы
    tint_a = ease((t - 2.2) / 2.6)
    draw_water(ctx, cx, base, w, surf, RASPBERRY, tint_a)
    ctx.save()
    water_clip(ctx, cx, base, w, surf)
    ctx.clip()
    for i, td in enumerate(S4_DROPS):
        age = t - td - 0.35
        if age <= 0:
            continue
        rr = 40 + 330 * ease(age / 2.2)
        # ағын тәрізді «бұлт»
        for j in range(6):
            ox = math.sin(i * 3 + j * 1.7) * rr * 0.35
            oy = 40 + j * rr * 0.12
            g = cairo.RadialGradient(drop_x[i] + ox, surf + oy, 0, drop_x[i] + ox, surf + oy, rr * 0.7)
            g.add_color_stop_rgba(0, *RASPBERRY, 0.55 * (1 - 0.5 * tint_a))
            g.add_color_stop_rgba(1, *RASPBERRY, 0)
            ctx.set_source(g)
            ctx.paint()
    ctx.restore()
    # Тамшуыр
    enter = ease(t / 0.9)
    dy = -400 * (1 - enter) - 700 * ease((t - 4.2) / 0.8)
    tip = 410 + dy
    ctx.rectangle(cx - 12, tip - 260, 24, 260)
    ctx.set_source_rgba(0.9, 0.95, 1.0, 0.35)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 1, 1, 0.7)
    ctx.set_line_width(2)
    ctx.stroke()
    rrect(ctx, cx - 26, tip - 360, 52, 110, 24)
    ctx.set_source_rgb(0.42, 0.08, 0.14)
    ctx.fill()
    ctx.rectangle(cx - 9, tip - 150, 18, 145)
    ctx.set_source_rgba(0.95, 0.95, 1.0, 0.5)
    ctx.fill()
    # Тамшылар
    for i, td in enumerate(S4_DROPS):
        age = t - td
        if 0 <= age < 0.35:
            yy = 410 + (surf - 410) * (age / 0.35) ** 2
            ctx.save()
            ctx.translate(cx + (drop_x[i] - cx) * 0.0, yy)
            ctx.scale(9, 12)
            ctx.arc(0, 0, 1, 0, 2 * math.pi)
            ctx.restore()
            ctx.set_source_rgba(0.95, 0.97, 1.0, 0.85)
            ctx.fill()
    draw_glass(ctx, cx, base, w, h)
    label(ctx, "Фенолфталеин", 520, 260, cx - 26, tip - 300, fade(t, 0.6, 0.5, 4.2), size=36)
    label(ctx, "Таңқурай-қызғылт түс", 1520, 640, cx + 200, 700, fade(t, 3.6), size=36)
    label(ctx, "NaOH → сілтілік орта", 1520, 470, cx + 150, 600, fade(t, 4.6), size=36,
          color=(1, 0.85, 0.95))
    vignette(ctx)
    safety_badge(ctx)
    subtitles(ctx, t + 21.0)


EQ = [("2Na", (0.85, 0.88, 0.95)), (" + ", (1, 1, 1)), ("2H₂O", (0.6, 0.8, 1.0)), (" → ", (1, 1, 1)),
      ("2NaOH", (1.0, 0.45, 0.7)), (" + ", (1, 1, 1)), ("H₂↑", (0.75, 1.0, 0.8)), (" + ", (1, 1, 1)),
      ("Q", (1.0, 0.75, 0.35))]


def s5(ctx, t):
    lab_background(ctx, blur_shift=t * 3, bench=False)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source_rgba(0.05, 0.02, 0.10, 0.45)
    ctx.fill()
    text(ctx, "Реакция теңдеуі", W / 2, 200, 48, (0.85, 0.75, 1.0), fade(t, 0.1), bold=True)
    size = 84
    total = sum(text_width(ctx, s, size, bold=True) for s, _ in EQ)
    x = W / 2 - total / 2
    for i, (s, c) in enumerate(EQ):
        a = fade(t, 0.3 + i * 0.12, 0.35)
        text(ctx, s, x, 380 + 12 * (1 - a), size, c, a, align="left", bold=True)
        x += text_width(ctx, s, size, bold=True)
    text(ctx, "Реакция өнімдері:", 560, 530, 42, (1, 1, 1), fade(t, 1.8), align="left", bold=True)
    items = [("NaOH", "Натрий гидроксиді", (1.0, 0.45, 0.7)),
             ("H₂", "Сутек газы", (0.75, 1.0, 0.8)),
             ("Q", "Жылу энергиясы", (1.0, 0.75, 0.35))]
    for i, (f, name, c) in enumerate(items):
        a = fade(t, 2.3 + i * 0.5, 0.4)
        y = 620 + i * 100
        pill(ctx, 560, y - 50, 800, 76, (0.12, 0.05, 0.22), 0.75 * a, (*c, 0.8 * a))
        ctx.arc(610, y - 12, 14, 0, 2 * math.pi)
        ctx.set_source_rgba(*c, a)
        ctx.fill()
        text(ctx, name, 650, y, 38, (1, 1, 1), a, align="left", shadow=False)
        text(ctx, f, 1320, y, 38, c, a, align="right", bold=True, shadow=False)
    vignette(ctx)


def s6(ctx, t):
    lab_background(ctx, blur_shift=t * 3, bench=False)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source_rgba(0.05, 0.02, 0.10, 0.5)
    ctx.fill()
    text(ctx, "Ойланып көріңдер!", W / 2, 180, 60, (1, 1, 1), fade(t, 0.1), bold=True)
    qs = ["Қандай реакция белгілерін байқадыңдар?",
          "Қандай газ бөлінді?",
          "Ерітінді неліктен түсін өзгертті?"]
    for i, q in enumerate(qs):
        a = fade(t, 0.5 + i * 0.6, 0.4)
        y = 320 + i * 120
        ctx.arc(470, y - 14, 34, 0, 2 * math.pi)
        ctx.set_source_rgba(0.62, 0.38, 0.95, a)
        ctx.fill()
        text(ctx, str(i + 1), 470, y, 38, (1, 1, 1), a, bold=True, shadow=False)
        text(ctx, q, 530, y, 46, (1, 1, 1), a, align="left")
    a = fade(t, 2.6, 0.5)
    bw, bh = 1640, 150
    bx, by = W / 2 - bw / 2, 730
    rrect(ctx, bx, by, bw, bh, 26)
    ctx.set_source_rgba(0.45, 0.04, 0.10, 0.85 * a)
    ctx.fill_preserve()
    ctx.set_source_rgba(1, 0.78, 0.2, 0.95 * a)
    ctx.set_line_width(4)
    ctx.stroke()
    warn_icon(ctx, bx + 80, by + bh / 2, 40, a)
    text(ctx, "Ескерту! Бұл тәжірибені өз беттеріңше қайталауға болмайды.", bx + 150, by + 66, 34,
         (1, 0.95, 0.85), a, align="left", bold=True, shadow=False)
    text(ctx, "Натриймен тек мұғалім кәсіби зертханада, қорғаныш құралдарымен жұмыс істейді.",
         bx + 150, by + 112, 27, (1, 0.88, 0.8), a, align="left", shadow=False)
    vignette(ctx)


SCENE_FN = {"s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5, "s6": s6}


def render_scene(name, t_local, scale):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(W * scale), int(H * scale))
    ctx = cairo.Context(surf)
    ctx.scale(scale, scale)
    SCENE_FN[name](ctx, t_local)
    return surf


def frame(t, scale):
    cur = [s for s in SCENES if s[0] <= t < s[1]] or [SCENES[-1]]
    t0, t1, name = cur[0]
    surf = render_scene(name, t - t0, scale)
    idx = SCENES.index(cur[0])
    # кіру кезіндегі жұмсақ ауысу (crossfade)
    if idx > 0 and t - t0 < XFADE:
        p0, p1, pname = SCENES[idx - 1]
        prev = render_scene(pname, t - p0, scale)
        ctx = cairo.Context(prev)
        ctx.set_source_surface(surf)
        ctx.paint_with_alpha(ease((t - t0) / XFADE))
        surf = prev
    # басы мен соңындағы қараңғылау
    a = max(1 - ease(t / 0.6), ease((t - (TOTAL - 0.8)) / 0.8))
    if a > 0:
        ctx = cairo.Context(surf)
        ctx.set_source_rgba(0, 0, 0, a)
        ctx.paint()
    surf.flush()
    return surf


def make_audio(path):
    """Жұмсақ фондық дыбыс + реакция кезіндегі ысылдау (диктор жазбасы бөлек қосылады)."""
    sr = 48000
    n = int(TOTAL * sr)
    tt = np.arange(n) / sr
    pad = 0.05 * (np.sin(2 * np.pi * 110 * tt) + 0.6 * np.sin(2 * np.pi * 164.8 * tt)
                  + 0.4 * np.sin(2 * np.pi * 220 * tt))
    pad *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.1 * tt)
    rng = np.random.default_rng(1)
    noise = rng.standard_normal(n)
    hp = noise - np.convolve(noise, np.ones(8) / 8, mode="same")    # жоғары жиілікті ысылдау
    env = np.clip((tt - 7.6) / 0.3, 0, 1) * np.clip((21.0 - tt) / 0.8, 0, 1)
    env *= 0.7 + 0.3 * np.abs(np.sin(2 * np.pi * 3.1 * tt))
    env[(tt >= 14) & (tt < 21)] *= 0.55                               # баяулатылған бөлікте тынышырақ
    fiz = 0.10 * hp * env
    master = np.clip((tt) / 1.0, 0, 1) * np.clip((TOTAL - tt) / 1.5, 0, 1)
    y = (pad + fiz) * master
    y = np.int16(np.clip(y, -1, 1) * 32767)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(y.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--4k", dest="uhd", action="store_true", help="3840×2160 шығару")
    ap.add_argument("--out", default="natrii-su.mp4")
    ap.add_argument("--still", type=float, help="тек бір кадрды PNG ретінде сақтау")
    args = ap.parse_args()
    scale = 2.0 if args.uhd else 1.0
    if args.still is not None:
        frame(args.still, scale).write_to_png(args.out)
        return
    wav = args.out + ".wav"
    make_audio(wav)
    w, h = int(W * scale), int(H * scale)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
           "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", args.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    nframes = int(TOTAL * FPS)
    for i in range(nframes):
        p.stdin.write(bytes(frame(i / FPS, scale).get_data()))
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    main()

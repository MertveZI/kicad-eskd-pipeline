#!/usr/bin/env python3
"""Headless-генерация перечня элементов по ЕСКД: CSV → SVG → PDF.

Рамка и основная надпись — из геометрии ГОСТ .kicad_wks (mirror, как в
eskd_pdf.py); таблица — графы ГОСТ 2.701. SVG можно открыть в браузере и
править руками; PDF печатается cairosvg'ом (шрифт OpenGost из системы).

Использование:
  python3 eskd_svg.py перечень.csv -o out.pdf [--wks path] [--svg out.svg]
      [--paper A4|A3] [--title ...] [--org ...] [--desig ...]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eskd_pdf import (COLS, WEIGHTS, PAPERS, MM, find_font, find_wks,
                      parse_wks, load_rows, substitute)

FONT_FAMILY = "OpenGost Type B TT"
FALLBACK_FAMILY = "DejaVu Sans"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def svg_page(items, rows, pw_mm, ph_mm, args, sheet, total):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" '
           f'width="{pw_mm}mm" height="{ph_mm}mm" '
           f'viewBox="0 0 {pw_mm} {ph_mm}">',
           f'<rect x="0" y="0" width="{pw_mm}" height="{ph_mm}" fill="white"/>']

    def line(x1, y1, x2, y2, w=0.35):
        out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" '
                   f'y2="{y2:.2f}" stroke="black" stroke-width="{w}"/>')

    def text(x, y, s, size=3.5, anchor="start"):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" '
                   f'font-family="{FONT_FAMILY}, {FALLBACK_FAMILY}" '
                   f'text-anchor="{anchor}" fill="black">{esc(s)}</text>')

    # рамка из wks (с развёрткой repeat/incx/incy)
    expanded = []
    for it in items:
        opt = it[-1]
        if opt == "notonpage1" and sheet == 1:
            continue
        if opt == "page1only" and sheet > 1:
            continue
        rep, incx, incy = it[-4], it[-3], it[-2]
        for k in range(rep):
            dx, dy = incx * k, incy * k
            if it[0] in ("rect", "line"):
                (x1, y1), (x2, y2) = it[1], it[2]
                expanded.append((it[0], (x1 + dx, y1 + dy),
                                 (x2 + dx, y2 + dy), it[3]))
            elif it[0] == "polyline":
                expanded.append((it[0], [(x + dx, y + dy) for x, y in it[1]],
                                 it[2]))
            else:
                expanded.append((it[0], it[1], it[2] + dx, it[3] + dy,
                                 it[4], it[5]))
    for it in expanded:
        kind = it[0]
        if kind in ("rect", "line"):
            _, (x1, y1), (x2, y2), lw = it[:4]
            if kind == "rect":
                out.append(f'<rect x="{min(x1, x2):.2f}" y="{min(y1, y2):.2f}" '
                           f'width="{abs(x2 - x1):.2f}" height="{abs(y2 - y1):.2f}" '
                           f'fill="none" stroke="black" stroke-width="{lw}"/>')
            else:
                line(x1, ph_mm - y1, x2, ph_mm - y2, lw)
        elif kind == "polyline":
            pts = " ".join(f"{x:.2f},{ph_mm - y:.2f}" for x, y in it[1])
            out.append(f'<polyline points="{pts}" fill="none" '
                       f'stroke="black" stroke-width="{it[2]}"/>')
        else:  # tbtext
            s, x, y, size, justify = it[1], it[2], it[3], it[4], it[5]
            s = substitute(s, args, sheet, total)
            anchor = "middle" if justify == "center" else "start"
            text(x, ph_mm - y + size * 0.35, s, size, anchor)
            if s in ("Обозначение", "N°докум.", "N° документ.") and args.desig:
                # значение в графе обозначения (в wks плейсхолдера нет)
                text(x + 2, ph_mm - (y - 6), args.desig, 3.5)

    # таблица
    inner_w = pw_mm - 5 - 2 - 22  # левое поле 20 + поля
    x0, y0 = 22, 10
    widths = [w / sum(WEIGHTS) * inner_w for w in WEIGHTS]
    row_h = 7
    x = x0
    for name, w in zip(COLS, widths):
        text(x + 1, y0 + 4.5, name, 3.2)
        x += w
    line(x0, y0 + row_h, x0 + inner_w, y0 + row_h, 0.5)
    y = y0 + row_h
    for r in rows:
        x = x0
        for col, w in zip(COLS, widths):
            text(x + 1, y + 4.5, r.get(col, "") or "—", 3.0)
            x += w
        y += row_h
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--output", default="pe3.pdf")
    ap.add_argument("--svg", help="сохранить SVG (первая страница)")
    ap.add_argument("--wks")
    ap.add_argument("--paper", choices=list(PAPERS), default="A4")
    ap.add_argument("--title", default="Перечень элементов")
    ap.add_argument("--org", default="")
    ap.add_argument("--desig", default="")
    a = ap.parse_args()

    rows = load_rows(a.csv)
    pw_mm, ph_mm = PAPERS[a.paper]
    wks = find_wks(a.wks)
    items = parse_wks(wks) if wks else []
    if not items:
        sys.exit("wks не найден — укажите --wks путь к .kicad_wks")

    top, bottom = 10, ph_mm - 5 - 55 - 4
    per_page = max(1, int((bottom - top - 7) / 7))
    total = max(1, -(-len(rows) // per_page)) if rows else 1

    import cairosvg
    import pymupdf
    doc = pymupdf.open()
    for i in range(total):
        svg = svg_page(items, rows[i * per_page:(i + 1) * per_page],
                       pw_mm, ph_mm, a, i + 1, total)
        if a.svg and i == 0:
            with open(a.svg, "w", encoding="utf-8") as fh:
                fh.write(svg)
        pdf_bytes = cairosvg.svg2pdf(bytestring=svg.encode("utf-8"))
        doc.insert_pdf(pymupdf.open(stream=pdf_bytes, filetype="pdf"))
    doc.save(a.output)
    print(f"{len(rows)} строк -> {a.output} ({total} л.) + "
          f"{a.svg or '(svg не сохранён)'}")


if __name__ == "__main__":
    main()
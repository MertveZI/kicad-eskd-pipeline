#!/usr/bin/env python3
"""Перечень элементов (CSV, формат eskd_bom.py) -> PDF по ЕСКД.

Рамка и основная надпись по ГОСТ 2.104 (поля упрощены, состав графов полный),
таблица по ГОСТ 2.701. Шрифт OpenGost Type B TT (системный или из repos).

Использование:
  python3 bom_to_pdf.py перечень.csv -o out.pdf [--paper A4|A3]
      [--title "..."] [--org "..."] [--desig "..."]
"""
import argparse
import csv
import os
import sys

try:
    import pymupdf
except ImportError:  # pragma: no cover
    import fitz as pymupdf

MM = 72.0 / 25.4
PAPERS = {"A4": (210, 297), "A3": (297, 420)}
FONT_CANDIDATES = [
    os.path.expanduser("~/.local/share/fonts/OpenGost Type B TT.ttf"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "..", "gost", "OpenGost Type B TT.ttf"),
]
FONT_NAME = "gost"
COLS = ["Зап", "Форма", "Наименование", "Обозначение", "КБДИ",
        "Исполнение", "Примечание"]
WEIGHTS = [8, 20, 45, 32, 45, 16, 19]


def find_font():
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def load_rows(path):
    with open(path, encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def fit(text, width_mm, size=3.0):
    cap = max(4, int(width_mm / (size * 0.62)))
    return text if len(text) <= cap else text[:cap - 1] + "…"


def draw_frame(page, pw, ph, args, sheet, total):
    black = (0, 0, 0)
    # внешняя рамка + левая линия 20 мм (ГОСТ 2.104)
    page.draw_rect(pymupdf.Rect(5 * MM, 5 * MM, pw - 5 * MM, ph - 5 * MM),
                   color=black, width=0.5)
    page.draw_line(pymupdf.Point(20 * MM, 5 * MM),
                   pymupdf.Point(20 * MM, ph - 5 * MM), color=black, width=0.5)
    # основная надпись 185x55 справа снизу
    x0, y0 = pw - 5 * MM - 185 * MM, ph - 5 * MM - 55 * MM
    page.draw_rect(pymupdf.Rect(x0, y0, x0 + 185 * MM, y0 + 55 * MM),
                   color=black, width=0.7)
    rows_y = [y0 + 14 * MM, y0 + 28 * MM, y0 + 40 * MM, y0 + 47 * MM]
    for y in rows_y:
        page.draw_line(pymupdf.Point(x0, y), pymupdf.Point(x0 + 185 * MM, y),
                       color=black, width=0.35)
    cols_x = [x0 + 60 * MM, x0 + 120 * MM, x0 + 155 * MM]
    for x in cols_x:
        page.draw_line(pymupdf.Point(x, y0), pymupdf.Point(x, y0 + 40 * MM),
                       color=black, width=0.35)

    def cell(x, y, label, value, w):
        page.insert_text(pymupdf.Point(x + 1.5 * MM, y + 4 * MM), label,
                         fontname=FONT_NAME, fontsize=2.2)
        page.insert_text(pymupdf.Point(x + 1.5 * MM, y + 10 * MM),
                         fit(value, w - 3), fontname=FONT_NAME, fontsize=3.0)

    cell(x0, y0, "Организация", args.org, 60)
    cell(x0 + 60 * MM, y0, "Подразделение", "", 60)
    cell(x0 + 120 * MM, y0, "Литера", "", 35)
    cell(x0, rows_y[0], "Обозначение", args.desig, 60)
    cell(x0 + 60 * MM, rows_y[0], "Наименование", args.title, 60)
    cell(x0 + 120 * MM, rows_y[0], "Масса", "", 35)
    cell(x0, rows_y[1], "Формат", args.paper, 60)
    cell(x0 + 60 * MM, rows_y[1], "Масштаб", "1:1", 60)
    cell(x0 + 120 * MM, rows_y[1], "Лист", str(sheet), 20)
    cell(x0 + 140 * MM, rows_y[1], "Листов", str(total), 15)
    # строка подписей
    sig = ["Разраб.", "Пров.", "Т.контр.", "Н.контр.", "Утв."]
    for i, name in enumerate(sig):
        x = x0 + i * 37 * MM
        page.insert_text(pymupdf.Point(x + 1.5 * MM, rows_y[2] + 4 * MM), name,
                         fontname=FONT_NAME, fontsize=2.2)
        page.insert_text(pymupdf.Point(x + 1.5 * MM, rows_y[3] + 4 * MM),
                         "Подп. / дата", fontname=FONT_NAME, fontsize=2.2)
    page.insert_text(pymupdf.Point(x0 + 1.5 * MM, rows_y[3] + 4 * MM),
                     "", fontname=FONT_NAME, fontsize=2.2)


def draw_table(page, rows, pw, ph, x_start, y_start, header=True):
    black = (0, 0, 0)
    inner_w = pw - 5 * MM - x_start - 2 * MM
    widths = [w / sum(WEIGHTS) * inner_w for w in WEIGHTS]
    row_h = 7 * MM
    y = y_start
    if header:
        x = x_start
        for name, w in zip(COLS, widths):
            page.insert_text(pymupdf.Point(x + 1 * MM, y + 4.5 * MM), name,
                             fontname=FONT_NAME, fontsize=3.2)
            x += w
        page.draw_line(pymupdf.Point(x_start, y + row_h),
                       pymupdf.Point(x_start + inner_w, y + row_h),
                       color=black, width=0.5)
        y += row_h
    for r in rows:
        x = x_start
        for col, w in zip(COLS, widths):
            page.insert_text(pymupdf.Point(x + 1 * MM, y + 4.5 * MM),
                             fit(r.get(col, ""), w - 2), fontname=FONT_NAME,
                             fontsize=3.0)
            x += w
        y += row_h
    return y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--output", default="perchen.pdf")
    ap.add_argument("--paper", choices=list(PAPERS), default="A4")
    ap.add_argument("--title", default="Перечень элементов")
    ap.add_argument("--org", default="")
    ap.add_argument("--desig", default="")
    a = ap.parse_args()

    rows = load_rows(a.csv)
    pw_mm, ph_mm = PAPERS[a.paper]
    pw, ph = pw_mm * MM, ph_mm * MM
    font = find_font()

    doc = pymupdf.open()
    # ёмкость страницы: строки от 12 мм до начала основной надписи
    top = 10 * MM
    bottom = ph - 5 * MM - 55 * MM - 4 * MM
    per_page = max(1, int((bottom - top - 7 * MM) / (7 * MM)))
    total = max(1, -(-len(rows) // per_page)) if rows else 1

    for i in range(total):
        page = doc.new_page(width=pw, height=ph)
        global FONT_NAME
        if font:
            page.insert_font(fontname="gost", fontfile=font)
            FONT_NAME = "gost"
        else:
            FONT_NAME = "helv"
        draw_frame(page, pw, ph, a, i + 1, total)
        if i > 0:
            page.insert_text(pymupdf.Point(22 * MM, 9 * MM),
                             "(Продолжение)", fontname=FONT_NAME, fontsize=3.5)
        draw_table(page, rows[i * per_page:(i + 1) * per_page], pw, ph,
                   22 * MM, top)
    doc.save(a.output)
    print(f"{len(rows)} строк -> {a.output} ({total} л.)")


if __name__ == "__main__":
    main()
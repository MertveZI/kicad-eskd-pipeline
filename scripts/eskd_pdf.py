#!/usr/bin/env python3
"""Перечень элементов (CSV, формат eskd_bom.py) -> PDF по ЕСКД.

Рамка и основная надпись рисуются из геометрии ГОСТ .kicad_wks (JarFox форма,
проверена против ГОСТ 2.104): rect/line/polyline/tbtext переносим 1-в-1
(координаты wks: origin слева-снизу, y вверх; в PDF y вниз -> инверсия).
Если wks не найден — резервная рисовка рамки 2.104. Шрифт OpenGost.

Использование:
  python3 bom_to_pdf.py перечень.csv -o out.pdf [--paper A4|A3]
      [--wks path] [--title "..."] [--org "..."] [--desig "..."]
"""
import argparse
import csv
import os
import re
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
WKS_CANDIDATES = [
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "..", "gost", "template", "Форма чертежа.kicad_wks"),
    os.path.expanduser("~/kicad-gost/gost/template/Форма чертежа.kicad_wks"),
]
# ГОСТ 2.701-2008: рис. 4 (графы/ширины мм) + рис. 5 (графa "Зона");
# сумма 185, голова таблицы 15 мм
COLS = ["Зона", "Поз. обозначение", "Наименование", "Кол.", "Примечание"]
WEIGHTS = [8, 20, 110, 10, 37]
HEADER_H = 15

SECTIONS = {
    "R": "Резисторы", "C": "Конденсаторы", "VD": "Диоды", "VS": "Тиристоры",
    "VT": "Транзисторы", "DA": "Микросхемы", "DD": "Микросхемы",
    "L": "Катушки индуктивности", "XS": "Разъёмы", "XP": "Разъёмы",
    "GB": "Источники питания", "EL": "Лампы", "HL": "Лампы",
    "FA": "Предохранители", "SA": "Переключатели", "SB": "Кнопки",
    "M": "Двигатели", "P": "Приборы",
}


def std_rows(rows):
    """CSV-строки -> строки таблицы ГОСТ 2.701-2008 (рис. 4/5): заголовки
    разделов + строки; колонки: Зона | Поз.обозначение | Наименование |
    Кол. | Примечание."""
    out = []
    prev = None
    for r in rows:
        ref = r.get("Форма", "")
        m = re.match(r"([A-Za-zА-Яа-я]+)", ref or "")
        code = m.group(1).upper() if m else ""
        if code != prev:
            out.append(("S", SECTIONS.get(code, "Прочие изделия")))
            prev = code
        name = r.get("Наименование", "")
        desig = r.get("Обозначение", "")
        note = r.get("КБДИ", "")
        if r.get("Исполнение"):
            note = (note + " " + r["Исполнение"]).strip()
        m2 = re.search(r"Кол-во:\s*(\d+)", r.get("Примечание", "") or "")
        qty = m2.group(1) if m2 else "1"
        out.append(("R", ["", ref,
                          (name + " " + desig).strip() if desig and desig != "—" else name,
                          qty, note or "—"]))
    return out


def find_font():
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def find_wks(user_path=None):
    if user_path and os.path.exists(user_path):
        return user_path
    for p in WKS_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def load_rows(path):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            first = fh.readline()
            delim = ";" if ";" in first else ","
            fh.seek(0)
            return list(csv.DictReader(fh, delimiter=delim))
    except OSError as exc:
        sys.exit(f"не могу прочитать CSV: {exc}")


def parse_wks(path):
    """→ список items: (kind, data)."""
    text = open(path, encoding="utf-8").read()
    items = []
    for m in re.finditer(r'\n\t\((rect|line|polyline|tbtext)\b(.*?)\n\t\)',
                         text, re.S):
        kind, body = m.group(1), m.group(2)
        lw = re.search(r'\(linewidth ([\d.]+)\)', body)
        lw = float(lw.group(1)) if lw else 0.35
        rep = re.search(r'\(repeat (\d+)\)', body)
        rep = int(rep.group(1)) if rep else 1
        inc = re.search(r'\(incry ([\d.\-]+)\)', body)
        incy = float(inc.group(1)) if inc else 0.0
        incx = re.search(r'\(incx ([\d.\-]+)\)', body)
        incx = float(incx.group(1)) if incx else 0.0
        opt = re.search(r'\(option (page1only|notonpage1)\)', body)
        opt = opt.group(1) if opt else ""
        if kind in ("rect", "line"):
            s = re.search(r'\(start ([\d.\-]+) ([\d.\-]+)', body)
            e = re.search(r'\(end ([\d.\-]+) ([\d.\-]+)', body)
            if s and e:
                items.append((kind, (float(s.group(1)), float(s.group(2))),
                              (float(e.group(1)), float(e.group(2))), lw,
                              rep, incx, incy, opt))
        elif kind == "polyline":
            pts = [(float(a), float(b)) for a, b in
                   re.findall(r'\(xy ([\d.\-]+) ([\d.\-]+)\)', body)]
            if pts:
                items.append((kind, pts, lw, rep, incx, incy, opt))
        else:  # tbtext
            content = re.search(r'\(tbtext "([^"]*)"', text[m.start():m.end()])
            pos = re.search(r'\(pos ([\d.\-]+) ([\d.\-]+)\)', body)
            size = re.search(r'\(size ([\d.]+)', body)
            if content and pos:
                items.append((kind, content.group(1),
                              float(pos.group(1)), float(pos.group(2)),
                              float(size.group(1)) if size else 3.5,
                              "center" if "justify center" in body else "left",
                              rep, incx, incy, opt))
    return items


def substitute(s, args, sheet, total):
    s = (s.replace("${TITLE}", args.title)
          .replace("${COMPANY}", args.org)
          .replace("${PAPER}", args.paper)
          .replace("${##}", str(sheet))
          .replace("${#}", str(total)))
    return re.sub(r"\$\{COMMENT\d+\}", "", s)


def draw_wks_frame(page, items, ph_mm, args, sheet, total):
    for item in items:
        opt = item[-1]
        if opt == "page1only" and sheet > 1:
            continue
        if opt == "notonpage1" and sheet == 1:
            continue
        # rect/line: (kind, s, e, lw, rep, incx, incy, opt);
        # polyline: (kind, pts, lw, rep, incx, incy, opt);
        # tbtext:   (kind, s, x, y, size, justify, rep, incx, incy, opt)
        n = len(item)
        if n == 8:
            rep, incx, incy = item[4], item[5], item[6]
        elif n == 7:
            rep, incx, incy = item[3], item[4], item[5]
        else:
            rep, incx, incy = item[6], item[7], item[8]
        for k in range(rep):
            _draw_item(page, item, ph_mm, args, sheet, total,
                       incx * k, incy * k)


def _draw_item(page, item, ph_mm, args, sheet, total, dx, dy):
    black = (0, 0, 0)
    kind = item[0]
    if kind in ("rect", "line"):
        x1, y1 = item[1][0] + dx, item[1][1] + dy
        x2, y2 = item[2][0] + dx, item[2][1] + dy
        lw = item[3]
        a = pymupdf.Point(x1 * MM, (ph_mm - y1) * MM)
        b = pymupdf.Point(x2 * MM, (ph_mm - y2) * MM)
        if kind == "line":
            page.draw_line(a, b, color=black, width=lw)
        else:
            page.draw_rect(pymupdf.Rect(a.x, a.y, b.x, b.y),
                           color=black, width=lw)
    elif kind == "polyline":
        pts = [(x + dx, y + dy) for x, y in item[1]]
        page.draw_polyline([pymupdf.Point(x * MM, (ph_mm - y) * MM)
                            for x, y in pts], color=black, width=item[2])
    else:
        s, x, y, size, justify = item[1], item[2], item[3], item[4], item[5]
        s = substitute(s, args, sheet, total)
        px = (x + dx) * MM
        if justify == "center":
            px -= len(s) * size * MM * 0.30
        page.insert_text(pymupdf.Point(px, (ph_mm - (y + dy)) * MM), s,
                         fontname=FONT_NAME, fontsize=size)
        if s in ("Обозначение", "N°докум.", "N° документ.") and args.desig:
            # значение в графе обозначения (в wks плейсхолдера нет)
            page.insert_text(pymupdf.Point((x + 2) * MM,
                                           (ph_mm - (y + dy - 7)) * MM),
                             args.desig, fontname=FONT_NAME, fontsize=5)


def draw_fallback_frame(page, pw, ph, args, sheet, total):
    black = (0, 0, 0)
    page.draw_rect(pymupdf.Rect(5 * MM, 5 * MM, pw - 5 * MM, ph - 5 * MM),
                   color=black, width=0.5)
    page.draw_line(pymupdf.Point(20 * MM, 5 * MM),
                   pymupdf.Point(20 * MM, ph - 5 * MM), color=black, width=0.5)
    x0, y0 = pw - 5 * MM - 185 * MM, ph - 5 * MM - 55 * MM
    page.draw_rect(pymupdf.Rect(x0, y0, x0 + 185 * MM, y0 + 55 * MM),
                   color=black, width=0.7)
    rows_y = [y0 + 14 * MM, y0 + 28 * MM, y0 + 40 * MM, y0 + 47 * MM]
    for y in rows_y:
        page.draw_line(pymupdf.Point(x0, y), pymupdf.Point(x0 + 185 * MM, y),
                       color=black, width=0.35)
    for x in (x0 + 60 * MM, x0 + 120 * MM, x0 + 155 * MM):
        page.draw_line(pymupdf.Point(x, y0), pymupdf.Point(x, y0 + 40 * MM),
                       color=black, width=0.35)

    def cell(x, y, label, value, w):
        page.insert_text(pymupdf.Point(x + 1.5 * MM, y + 4 * MM), label,
                         fontname=FONT_NAME, fontsize=2.2)
        page.insert_text(pymupdf.Point(x + 1.5 * MM, y + 10 * MM),
                         fit(value, w - 3), fontname=FONT_NAME, fontsize=3.0)

    cell(x0, y0, "Организация", args.org, 60)
    cell(x0, rows_y[0], "Обозначение", args.desig, 60)
    cell(x0 + 60 * MM, rows_y[0], "Наименование", args.title, 60)
    cell(x0, rows_y[1], "Формат", args.paper, 60)
    cell(x0 + 60 * MM, rows_y[1], "Масштаб", "1:1", 60)
    cell(x0 + 120 * MM, rows_y[1], "Лист", str(sheet), 20)
    cell(x0 + 140 * MM, rows_y[1], "Листов", str(total), 15)
    for i, name in enumerate(["Разраб.", "Пров.", "Т.контр.", "Н.контр.",
                              "Утв."]):
        x = x0 + i * 37 * MM
        page.insert_text(pymupdf.Point(x + 1.5 * MM, rows_y[2] + 4 * MM), name,
                         fontname=FONT_NAME, fontsize=2.2)


def fit(text, width_mm, size=3.0):
    cap = max(4, int(width_mm / (size * 0.62)))
    return text if len(text) <= cap else text[:cap - 1] + "…"


def draw_table(page, rows, pw, x_start, y_start):
    black = (0, 0, 0)
    inner_w = 185 * MM
    widths = [w / sum(WEIGHTS) * inner_w for w in WEIGHTS]
    row_h = 7 * MM
    y = y_start
    x = x_start
    for name, w in zip(COLS, widths):
        page.insert_text(pymupdf.Point(x + 1 * MM, y + 4.5 * MM), name,
                         fontname=FONT_NAME, fontsize=3.0)
        x += w
    page.draw_line(pymupdf.Point(x_start, y + HEADER_H * MM),
                   pymupdf.Point(x_start + inner_w, y + HEADER_H * MM),
                   color=black, width=0.5)
    y += HEADER_H * MM
    for kind, val in std_rows(rows):
        x = x_start
        if kind == "S":
            tw = len(val) * 3.0 * 0.62 * MM
            cx = x_start + widths[0] + widths[1] + (widths[2] - tw) / 2
            page.insert_text(pymupdf.Point(cx, y + 4.5 * MM), val,
                             fontname=FONT_NAME, fontsize=3.0)
            page.draw_line(pymupdf.Point(cx, y + 5.5 * MM),
                           pymupdf.Point(cx + tw, y + 5.5 * MM),
                           color=black, width=0.35)
        else:
            for v, w in zip(val, widths):
                page.insert_text(pymupdf.Point(x + 1 * MM, y + 4.5 * MM),
                                 v or "—", fontname=FONT_NAME, fontsize=3.0)
                x += w
        y += row_h
        page.draw_line(pymupdf.Point(x_start, y),
                       pymupdf.Point(x_start + inner_w, y),
                       color=black, width=0.35)
    acc = x_start
    for w in widths[:-1]:
        acc += w
        page.draw_line(pymupdf.Point(acc, y_start),
                       pymupdf.Point(acc, y), color=black, width=0.35)
    return y


def main():
    global FONT_NAME
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--output", default="perchen.pdf")
    ap.add_argument("--paper", choices=list(PAPERS), default="A4")
    ap.add_argument("--wks")
    ap.add_argument("--title", default="Перечень элементов")
    ap.add_argument("--org", default="")
    ap.add_argument("--desig", default="")
    a = ap.parse_args()

    rows = load_rows(a.csv)
    pw_mm, ph_mm = PAPERS[a.paper]
    pw, ph = pw_mm * MM, ph_mm * MM
    font = find_font()
    items = parse_wks(a.wks) if a.wks else []

    doc = pymupdf.open()
    top = 10 * MM
    bottom = ph - 5 * MM - 55 * MM - 4 * MM
    per_page = max(1, int((bottom - top - 7 * MM) / (7 * MM)))
    total = max(1, -(-len(rows) // per_page)) if rows else 1

    for i in range(total):
        page = doc.new_page(width=pw, height=ph)
        if font:
            page.insert_font(fontname="gost", fontfile=font)
            FONT_NAME = "gost"
        else:
            FONT_NAME = "helv"
        if items:
            draw_wks_frame(page, items, ph_mm, a, i + 1, total)
        else:
            draw_fallback_frame(page, pw, ph, a, i + 1, total)
        if i > 0:
            page.insert_text(pymupdf.Point(22 * MM, 9 * MM),
                             "(Продолжение)", fontname=FONT_NAME, fontsize=3.5)
        draw_table(page, rows[i * per_page:(i + 1) * per_page], pw,
                   22 * MM, top)
    doc.save(a.output)
    print(f"{len(rows)} строк -> {a.output} ({total} л.), рамка: "
          f"{'wks' if items else 'fallback'}")


if __name__ == "__main__":
    main()
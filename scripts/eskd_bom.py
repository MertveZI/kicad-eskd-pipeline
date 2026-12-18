#!/usr/bin/env python3
"""Генерация Перечня элементов по ЕСКД (ГОСТ 2.701) из схемы KiCad.

Использование: python3 eskd_bom.py проект.kicad_sch [-o вывод]
Выход: CSV всегда; XLSX если установлен openpyxl.
"""
import argparse, csv, os, re, shutil, subprocess, sys, tempfile

# ГОСТ 2.701-2008: буквенный код формы -> наименование
NAMES = {
    "R": "Резистор", "RP": "Резистор", "RK": "Терморезистор", "RU": "Варистор",
    "C": "Ёмкость (конденсатор)", "VD": "Диод", "VS": "Тиристор",
    "VT": "Транзистор", "DA": "Микросхема", "DD": "Микросхема",
    "XS": "Разъём (розетка)", "XP": "Разъём (вилка)", "XK": "Разъём",
    "GB": "Батарея", "GND": "Земля", "EL": "Лампа", "HL": "Лампа",
    "FA": "Предохранитель", "SA": "Переключатель", "SB": "Кнопка",
    "M": "Двигатель", "PA": "Амметр", "PV": "Вольтметр", "PR": "Омметр",
    "PW": "Ваттметр", "PF": "Частотомер", "P": "Прибор", "ZQ": "Кварц",
    "BA": "Датчик", "BH": "Датчик", "BM": "Микрофон", "EK": "Нагреватель",
    "HA": "Зуммер", "L": "Катушка индуктивности", "U": "Микросхема",
}

def name_for(ref: str, value: str) -> str:
    m = re.match(r"([A-ZА-Я]+)", ref)
    code = m.group(1) if m else ""
    if code in NAMES:
        return NAMES[code]
    return value or code or "—"

def read_bom(sch: str, variant: str = "") -> list:
    kicad_cli = shutil.which("kicad-cli") or os.path.expanduser("~/.local/bin/kicad-cli")
    if not os.path.exists(kicad_cli):
        sys.exit("kicad-cli не найден — установите KiCad 10 или укажите путь")
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        tmp = f.name
    try:
        cmd = [kicad_cli, "sch", "export", "bom", sch, "-o", tmp]
        if variant:
            cmd += ["--variant", variant]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"kicad-cli sch export bom: {r.stderr.strip()}")
        with open(tmp, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    finally:
        os.unlink(tmp)


def nat_key(s):
    """Естественная сортировка: R2 < R10."""
    return [int(t) if t.isdigit() else t.lower()
            for t in re.split(r"(\d+)", s or "")]


def code_of(ref):
    """Буквенный код формы (ГОСТ 2.710): R, C, VD, ..."""
    m = re.match(r"([A-Za-zА-Яа-я]+)", ref or "")
    return (m.group(1) if m else "").upper()

def group(rows: list) -> list:
    groups = {}
    for r in rows:
        key = (r.get("Value", ""), r.get("Footprint", ""))
        g = groups.setdefault(key, {"refs": [], "row": r})
        g["refs"].append(r.get("Refs", ""))
    out = []
    ordered = sorted(groups.items(), key=lambda kv: (
        code_of(kv[1]["refs"][0]),
        nat_key(kv[1]["refs"][0]), kv[0][0]))
    for i, (key, g) in enumerate(ordered, 1):
        row = g["row"]
        ref = g["refs"][0]
        out.append({
            "Зап": str(i),
            "Форма": ", ".join(sorted(g["refs"], key=nat_key)),
            "Наименование": name_for(ref, row.get("Value", "")),
            "Обозначение": row.get("Value", "") or "—",
            "КБДИ": row.get("Footprint", "") or "—",
            "Исполнение": "",
            "Примечание": f"Кол-во: {len(g['refs'])}",
        })
    return out

def write_csv(rows: list, path: str):
    cols = ["Зап", "Форма", "Наименование", "Обозначение", "КБДИ", "Исполнение", "Примечание"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter=";")
        w.writeheader()
        w.writerows(rows)

def write_xlsx(rows: list, path: str) -> bool:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
    except ImportError:
        return False
    wb = Workbook()
    ws = wb.active
    ws.title = "Перечень элементов"
    ws.append(["Перечень элементов (ГОСТ 2.701)", "", "", "", "", "", ""])
    cols = ["Зап", "Форма", "Наименование", "Обозначение", "КБДИ", "Исполнение", "Примечание"]
    ws.append(cols)
    for c in ws[2]:
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r[c] for c in cols])
    widths = [6, 18, 28, 22, 30, 12, 14]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[chr(64 + i)].width = w
    wb.save(path)
    return True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("schematic")
    ap.add_argument("-o", "--output", help="базовое имя файла (без расширения)")
    ap.add_argument("--variant", default="",
                    help="исполнение KiCad (variant) для экспорта BOM")
    a = ap.parse_args()
    rows = group(read_bom(a.schematic, a.variant))
    base = a.output or os.path.splitext(a.schematic)[0] + "_перечень_элементов"
    write_csv(rows, base + ".csv")
    ok = write_xlsx(rows, base + ".xlsx")
    print(f"{len(rows)} групп -> {base}.csv" + (f", {base}.xlsx" if ok else " (xlsx: pip install openpyxl)"))

if __name__ == "__main__":
    main()
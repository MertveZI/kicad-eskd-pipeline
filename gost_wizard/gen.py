#!/usr/bin/env python3
"""Генератор символа в стиле ГОСТ-библиотек (JarFox/KiCad-RU).

Стиль повторяет Library conventions: шрифт OpenGost Type B TT 3.5 italic,
обводка 0.5, pin_names offset 0.5, сетка 2.5 мм.

CLI:  python3 gen.py --name "R my resistor" --ref R --value "1к" \
        --pins 1,A 2,K [--fp "Resistor_SMD:*"] [-o my_gost.kicad_sym]
"""
import argparse

FONT = "(face \"OpenGost Type B TT\")"
STROKE = "(stroke\n\t\t\t\t\t(width 0.5)\n\t\t\t\t\t(type default)\n\t\t\t\t\t(color 0 0 0 1)\n\t\t\t\t)"


def prop(name, value, at, hide=False, gost=False):
    font = f"(font\n\t\t\t\t\t{FONT}\n\t\t\t\t\t(size 3.5 3.5)\n\t\t\t\t\t(italic yes)\n\t\t\t\t\t(color 0 0 0 1)\n\t\t\t\t)" if gost else "(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)"
    hid = "\n\t\t\t\t(hide yes)" if hide else ""
    return f'\t\t(property "{name}" "{value}"\n\t\t\t(at {at})\n\t\t\t(effects\n\t\t\t\t{font}{hid}\n\t\t\t)\n\t\t)'


def pin(num, name, x, y, angle):
    return f"""(pin passive line
\t\t\t\t(at {x} {y} {angle})
\t\t\t\t(length 5)
\t\t\t\t(name "{name}"
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 0 0)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t\t(number "{num}"
\t\t\t\t\t(effects
\t\t\t\t\t\t(font
\t\t\t\t\t\t\t(size 0 0)
\t\t\t\t\t\t)
\t\t\t\t\t)
\t\t\t\t)
\t\t\t)"""


def build_symbol(name, ref, value, pins, fp_filter=""):
    """pins: список (number, name); размещаются по 2.5 мм слева/справа."""
    n = max(len(pins), 2)
    half = (n - 1) / 2.0
    top = round((half + 0.5) * 2.5, 1)
    bot = round(-(half + 0.5) * 2.5, 1)
    syms = [f'\t(symbol "{name}"',
            "\t\t(pin_names\n\t\t\t(offset 0.5)\n\t\t)",
            "\t\t(exclude_from_sim no)",
            "\t\t(in_bom yes)",
            "\t\t(on_board yes)",
            prop("Reference", ref, f"0 {round(top+2.5,1)} 0", gost=True),
            prop("Value", value, f"0 {round(bot-2.5,1)} 0", gost=True),
            prop("Footprint", "", "0 0 0", hide=True),
            prop("Datasheet", "", "0 0 0", hide=True),
            prop("Description", "", "0 0 0", hide=True),
            prop("ki_keywords", f"{ref} {name}", "0 0 0", hide=True),
            prop("ki_fp_filters", fp_filter, "0 0 0", hide=True)]
    unit = [f'\t\t(symbol "{name}_1_1"',
            f"""\t\t\t(rectangle
\t\t\t\t(start -5 {round(top+1.25,1)})
\t\t\t\t(end 5 {round(bot-1.25,1)})
\t\t\t\t{STROKE}
\t\t\t\t(fill
\t\t\t\t\t(type none)
\t\t\t\t)
\t\t\t)"""]
    y = top
    for i, (num, pname) in enumerate(pins):
        side = -1 if i % 2 == 0 else 1
        unit.append(pin(num, pname, side * 10, round(y, 1), 0 if side == -1 else 180))
        unit.append(f"""\t\t\t(polyline
\t\t\t\t(pts
\t\t\t\t\t(xy {side*10} {round(y,1)}) (xy {side*5} {round(y,1)})
\t\t\t\t)
\t\t\t\t{STROKE}
\t\t\t\t(fill
\t\t\t\t\t(type none)
\t\t\t\t)
\t\t\t)""")
        y -= 2.5
    unit.append("\t\t)")
    syms += unit + ["\t)"]
    return "\n".join(syms) + "\n"


LIB_HEADER = "(kicad_symbol_lib\n\t(version 20220914)\n\t(generator \"kicad_symbol_editor\")\n"


def ensure_lib(path):
    import os
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            f.write(LIB_HEADER)
        return True
    return False


def append_symbol(path, block):
    with open(path, encoding="utf-8") as f:
        text = f.read().rstrip()
    depth = 0
    cut = None
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                cut = i  # закрывающая скобка библиотеки
    if cut is not None:
        text = text[:cut].rstrip()
    text += "\n" + block + ")\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--ref", default="R")
    ap.add_argument("--value", default="")
    ap.add_argument("--pins", nargs="*", default=["1", "2"],
                    help="пары number,name или только number")
    ap.add_argument("--fp", default="")
    ap.add_argument("-o", "--output", default="my_gost.kicad_sym")
    a = ap.parse_args()
    pins = []
    for p in a.pins:
        parts = p.split(",")
        pins.append((parts[0], parts[1] if len(parts) > 1 else ""))
    new = ensure_lib(a.output)
    append_symbol(a.output, build_symbol(a.name, a.ref, a.value, pins, a.fp))
    print(f"{'создана' if new else 'дополнена'} {a.output}: {a.name}")


if __name__ == "__main__":
    main()
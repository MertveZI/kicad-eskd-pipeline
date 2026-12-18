#!/usr/bin/env python3
"""Конвертер перечня элементов (CSV eskd_bom.py) в YAML для eskd-spec-generator.

Маппинг граф ГОСТ 2.701 → состав по ГОСТ 2.106:
  Обозначение (value/MPN) -> designation
  Наименование            -> name
  Кол-во из Примечания    -> quantity
  КБДИ (footprint)        -> note
  секция по умолчанию     -> «Прочие изделия» (--section)

Использование:
  python3 csv_to_eskd_yaml.py перечень.csv -o product.yaml \
      --designation РДКТ.469597.001 --name «Плата контрольная» \
      --org «ООО Тест» [--section Прочие изделия]
"""
import argparse
import csv
import re


def parse_qty(note):
    m = re.search(r"Кол-во:\s*(\d+)", note or "")
    return int(m.group(1)) if m else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--output", default="product.yaml")
    ap.add_argument("--designation", default="")
    ap.add_argument("--name", default="Перечень элементов")
    ap.add_argument("--org", default="")
    ap.add_argument("--dev", default="")
    ap.add_argument("--checker", default="")
    ap.add_argument("--approver", default="")
    ap.add_argument("--section", default="Прочие изделия")
    a = ap.parse_args()

    with open(a.csv, encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh, delimiter=";"))

    lines = ["designation: " + (a.designation or '""'),
             "name: " + a.name]
    if a.org:
        lines.append("organisation: " + a.org)
    if a.dev:
        lines.append("developer: " + a.dev)
    if a.checker:
        lines.append("checker: " + a.checker)
    if a.approver:
        lines.append("approver: " + a.approver)
    lines.append("")
    lines.append("items:")
    for r in rows:
        desig = (r.get("Обозначение") or r.get("Наименование") or "").strip()
        name = (r.get("Наименование") or "").strip()
        qty = parse_qty(r.get("Примечание"))
        note = (r.get("КБДИ") or "").strip()
        item = f"  - {{section: {a.section}, designation: {desig}, name: {name}, quantity: {qty}"
        if note:
            item += f", note: {note}"
        item += "}"
        lines.append(item)
    with open(a.output, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"{len(rows)} позиций -> {a.output}")


if __name__ == "__main__":
    main()
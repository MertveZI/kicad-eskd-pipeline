#!/usr/bin/env python3
"""Перечень элементов по ЕСКД через kutelev/gost_forms (headless).

Цепочка (как в document_builder.py проекта, но pdftk заменён на pymupdf):
  CSV → data.kxg + form.kxg → listofelgen (C++) → Sheet_NN.svg
        → formgen -p N → form Sheet_NN.svg → cairosvg → PDF
        → наложение штампа на лист (pymupdf вместо pdftk stamp) → склейка.

Использование:
  python3 eskd_gostforms.py перечень.csv -o out.pdf \
      [--repo путь_к_gost_forms] [--title ...] [--org ...] [--desig ...] \
      [--dev ...] [--checker ...] [--tcontr ...] [--utv ...]
"""
import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile

SECTIONS = {
    "R": "Резисторы", "C": "Конденсаторы", "VD": "Диоды", "VS": "Тиристоры",
    "VT": "Транзисторы", "DA": "Микросхемы", "DD": "Микросхемы",
    "L": "Дроссели", "XS": "Разъёмы", "XP": "Разъёмы",
    "GB": "Источники питания", "EL": "Лампы", "HL": "Лампы",
    "FA": "Предохранители", "SA": "Переключатели", "SB": "Кнопки",
    "M": "Двигатели", "P": "Приборы",
}


def load_rows(path):
    with open(path, encoding="utf-8-sig") as fh:
        first = fh.readline()
        delim = ";" if ";" in first else ","
        fh.seek(0)
        return list(csv.DictReader(fh, delimiter=delim))


def make_data_kxg(rows):
    lines = []
    prev = None
    for r in rows:
        ref = r.get("Форма", "")
        m = re.match(r"([A-Za-zА-Яа-я]+)", ref or "")
        code = m.group(1).upper() if m else ""
        if code != prev:
            lines.append(f"H\t{SECTIONS.get(code, 'Прочие изделия')}")
            prev = code
        name = r.get("Наименование", "")
        desig = r.get("Обозначение", "")
        full = (name + " " + desig).strip() if desig and desig != "—" else name
        m2 = re.search(r"Кол-во:\s*(\d+)", r.get("Примечание", "") or "")
        qty = m2.group(1) if m2 else "1"
        lines.append(f"L\t{ref}\t{full}\t{qty}")
    # listofelgen падает (double free) на финальном \n — не добавляем
    return "\n".join(lines)


def make_form_kxg(args):
    lines = [f"Text\tA4",
             f"1\t0\t{args.title}",
             f"1\t1\tПеречень элементов",
             f"2\t0\t{args.desig}"]
    if args.dev:
        lines.append(f"11\t0\t{args.dev}")
    if args.checker:
        lines.append(f"11\t1\t{args.checker}")
    if args.tcontr:
        lines.append(f"11\t2\t{args.tcontr}")
    if args.utv:
        lines.append(f"11\t4\t{args.utv}")
    return "\n".join(lines)


def build_tools(repo):
    apps = os.path.join(repo, "tools", "apps")
    tools = ["listofelgen", "formgen"]
    if all(os.path.exists(os.path.join(apps, t, t)) for t in tools):
        return
    tmp = os.path.join(repo, "tmp_build")
    os.makedirs(tmp, exist_ok=True)
    subprocess.run(["cmake", repo], cwd=tmp, check=True,
                   capture_output=True)
    subprocess.run(["cmake", "-DCMAKE_BUILD_TYPE=Release", repo], cwd=tmp,
                   check=True, capture_output=True)
    subprocess.run(["cmake", "--build", ".", "--config", "Release"],
                   cwd=tmp, check=True, capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("-o", "--output", default="pe3.pdf")
    ap.add_argument("--repo", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "..", "KiCad", "gost_forms"))
    ap.add_argument("--title", default="Перечень элементов")
    ap.add_argument("--org", default="")
    ap.add_argument("--desig", default="ЭАВГ.123456.001")
    ap.add_argument("--dev", default="")
    ap.add_argument("--checker", default="")
    ap.add_argument("--tcontr", default="")
    ap.add_argument("--utv", default="")
    a = ap.parse_args()

    repo = os.path.abspath(a.repo)
    if not os.path.isdir(os.path.join(repo, "tools", "apps")):
        sys.exit(f"repo gost_forms не найден: {repo}")
    build_tools(repo)
    apps = os.path.join(repo, "tools", "apps")

    rows = load_rows(a.csv)
    work = tempfile.mkdtemp(prefix="gostforms_")
    proj = re.sub(r"[^А-Яа-яA-Za-z0-9.\-]", "", a.desig) or "ЭАВГ.123456.001"
    pdir = os.path.join(work, f"{proj} ({a.title[:20]})")
    ddir = os.path.join(pdir, f"{proj} ПЭ3 ({a.title[:20]})")
    os.makedirs(ddir)
    with open(os.path.join(ddir, "data.kxg"), "w", encoding="utf-8") as fh:
        fh.write(make_data_kxg(rows))
    with open(os.path.join(ddir, "form.kxg"), "w", encoding="utf-8") as fh:
        fh.write(make_form_kxg(a))

    data_dir = os.path.join(ddir, "data")
    form_dir = os.path.join(ddir, "form")
    os.makedirs(data_dir)
    os.makedirs(form_dir)

    subprocess.run([os.path.join(apps, "listofelgen", "listofelgen"),
                    "-i", os.path.join(ddir, "data.kxg")],
                   cwd=data_dir, check=True, capture_output=True)
    sheets = sorted(f for f in os.listdir(data_dir) if f.endswith(".svg"))
    n = len(sheets)
    if not n:
        sys.exit("listofelgen не сгенерировал ни одного листа")
    subprocess.run([os.path.join(apps, "formgen", "formgen"),
                    "-i", os.path.join(ddir, "form.kxg"), "-p", str(n)],
                   cwd=form_dir, check=True, capture_output=True)

    import cairosvg
    import pymupdf
    for sub in (data_dir, form_dir):
        for f in os.listdir(sub):
            if f.endswith(".svg"):
                cairosvg.svg2pdf(
                    url=os.path.join(sub, f),
                    write_to=os.path.join(sub, f[:-4] + ".pdf"))

    doc = pymupdf.open()
    for i in range(1, n + 1):
        data_pdf = os.path.join(data_dir, f"Sheet_{i:02}.pdf")
        form_pdf = os.path.join(form_dir, f"Sheet_{i:02}.pdf")
        d = pymupdf.open(data_pdf)
        f = pymupdf.open(form_pdf)
        doc.insert_pdf(d)
        if f.page_count:
            # штамп формы поверх листа данных (аналог pdftk stamp)
            doc[-1].show_pdf_page(doc[-1].rect, f, 0)
        d.close()
        f.close()
    doc.save(a.output)
    print(f"{len(rows)} строк -> {a.output} ({n} л.), формы: gost_forms")


if __name__ == "__main__":
    main()
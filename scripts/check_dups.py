#!/usr/bin/env python3
"""Проверка ГОСТ-библиотек на дубли: одинаковые имена символов
внутри и между .kicad_sym / .lib. Печатаем группы дублей, если есть.

Использование: python3 check_dups.py <каталог с библиотеками> [...]
"""
import re, glob, sys, collections

paths = sys.argv[1:] or [".", ".."]
files = []
for p in paths:
    files += glob.glob(p + "/**/*.kicad_sym", recursive=True)
    files += glob.glob(p + "/**/*.lib", recursive=True)

names = collections.defaultdict(list)
for f in files:
    text = open(f, encoding="utf-8").read()
    if f.endswith(".kicad_sym"):
        found = re.findall(r'\n\t\(symbol "([^"]+)"', text)
    else:
        found = re.findall(r'^DEF\s+(\S+)\s', text, re.M)
    for n in found:
        names[n].append(f)

dups = {n: fs for n, fs in names.items() if len(fs) > 1}
print(f"файлов: {len(files)}, символов: {len(names)}, дублей: {len(dups)}")
for n, fs in sorted(dups.items()):
    print("DUP:", n, fs)
sys.exit(1 if dups else 0)
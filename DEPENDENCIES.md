# Зависимости пайплайна (внешние репозитории)

Код/артефакты из внешних репозиториев в репо НЕ вендорятся; клонировать по путям:

| Репо | Что даёт | Куда клонировать |
|---|---|---|
| [kutelev/gost_forms](https://github.com/kutelev/gost_forms) | генераторы listofelgen/formgen + форма ПЭ3 (form.kxg) | `KiCad/gost_forms` (рядом с репо) |
| [JarFox-technology/GOST-kicad](https://github.com/JarFox-technology/GOST-kicad) | ГОСТ-библиотеки .kicad_sym, рамка .kicad_wks, шрифт OpenGost, тема ГОСТ.json | `KiCad/gost/libraries`, `KiCad/gost/template` |

```bash
git clone --depth 1 https://github.com/kutelev/gost_forms ../gost_forms
git clone --depth 1 https://github.com/JarFox-technology/GOST-kicad gost-jarfox
```

Python-зависимости: pymupdf, cairosvg, openpyxl (pip). Сборка listofelgen/formgen:
cmake + g++ (автоматически в `eskd_gostforms.py`).

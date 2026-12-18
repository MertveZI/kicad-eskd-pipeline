# Зависимости пайплайна (внешние репозитории)

Код/артефакты из внешних репозиториев в репо НЕ вендорятся; клонировать по путям:

| Репо | Что даёт | Куда клонировать |
|---|---|---|
| [kutelev/gost_forms](https://github.com/kutelev/gost_forms) | генераторы listofelgen/formgen + форма ПЭ3 (form.kxg) | `KiCad/gost_forms` (рядом с репо) |
| [JarFox-technology/GOST-kicad](https://github.com/JarFox-technology/GOST-kicad) | ГОСТ-библиотеки .kicad_sym, рамка .kicad_wks, шрифт OpenGost, тема ГОСТ.json | `KiCad/gost/libraries`, `KiCad/gost/template` |
| [KiCad-RU/kicad-symbols-gost](https://github.com/KiCad-RU/kicad-symbols-gost) | legacy-библиотеки .lib (Device/Diode/Transistor/…) | `KiCad/gost/kicad-ru` |

```bash
git clone --depth 1 https://github.com/kutelev/gost_forms ../gost_forms
git clone --depth 1 https://github.com/JarFox-technology/GOST-kicad gost-jarfox
git clone --depth 1 https://github.com/KiCad-RU/kicad-symbols-gost gost-kicad-ru
```

Python-зависимости: pymupdf, cairosvg, openpyxl (pip). Сборка listofelgen/formgen:
cmake + g++ (автоматически в `eskd_gostforms.py`).

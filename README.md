# kicad-eskd-pipeline

Воспроизводимый пайплайн **KiCad 10 + ЕСКД/ГОСТ + MCP** для Windows и Linux:
чистая установка, плагины, ГОСТ-библиотеки с проверкой дублей, ЕСКД-оформление
(шрифт, тема, рамка, шаблон проекта), утилиты, автоматический Перечень элементов
по ГОСТ 2.701 и MCP-сервер для AI-клиентов.

Пошаговое руководство — [INSTRUCTION.md](INSTRUCTION.md).

## Состав репозитория

| Путь | Что |
|---|---|
| [INSTRUCTION.md](INSTRUCTION.md) | полная инструкция (Windows/Linux), чек-лист приёмки |
| [scripts/eskd_bom.py](scripts/eskd_bom.py) | генератор Перечня элементов по ГОСТ 2.701 (CSV+XLSX) из `.kicad_sch` |
| [scripts/check_dups.py](scripts/check_dups.py) | проверка ГОСТ-библиотек на дубли символов |
| [gost/template/](gost/template/) | шаблон проекта `gost-eskd`: `.kicad_pro` + `.kicad_sch` + ГОСТ-рамка `Форма чертежа.kicad_wks` |
| [gost/eskd-test/](gost/eskd-test/) | тестовая схема из ГОСТ-символов и пример сгенерированного перечня (CSV/XLSX) |
| [dsh-kicad-mcp/](dsh-kicad-mcp/) | config-only бандл DSH для подключения KiCad MCP-сервера |

## Источники (все компоненты)

### KiCad
- [KiCad 10 downloads](https://www.kicad.org/download/) — установщики Windows / AppImage Linux

### Плагины (ставятся в plugins-каталог KiCad или через PCM)
- [InteractiveHtmlBom](https://github.com/openscopeproject/InteractiveHtmlBom) — интерактивный BOM
- [Arc Teardrops](https://github.com/sevmeyer/kicad-arc-teardrops) — капли-дуги на переходах дорожек
- [ViaStitcher](https://github.com/weirdgyn/viastitcher) — ряды via по зоне
- [Fillet Rectangles](https://github.com/Monacrylic/Fillet_Rectangles_KiCAD) — скругления контура

### ГОСТ-библиотеки и ЕСКД
- [JarFox-technology/GOST-kicad](https://github.com/JarFox-technology/GOST-kicad) — 3 `.kicad_sym` библиотеки, ГОСТ-рамка `.kicad_wks`, тема `ГОСТ.json`, шрифт OpenGost Type B TT
- [KiCad-RU/kicad-symbols-gost](https://github.com/KiCad-RU/kicad-symbols-gost) — 25 legacy-библиотек `.lib` (Device, Diode, Transistor, power, Interface, MCU и т.д.)
- [RadioPizza/kicad-gost-forms](https://github.com/RadioPizza/kicad-gost-forms) — рамка ЕСКД (альтернатива, на момент сборки была пустой)

### Внешние утилиты
- [KiKit](https://github.com/KiKit/kikit) (`pip install kikit`) — панелизация, фрезеровка контура
- [kicad-tools](https://pypi.org/project/kicad-tools/) — парсеры `.kicad_pcb`/`.kicad_sch`
- [Freerouting 2.6](https://github.com/freerouting/freerouting/releases) — автоroute (нужна Java 21+)
- [image2footprint](https://github.com/erichVK5/image2footprint) — image → footprint/artwork (аналог «image2pad»)

### ЕСКД-документы

### ЕСКД-документы
- [sfilippov-dev/eskd-spec-generator](https://github.com/sfilippov-dev/eskd-spec-generator) — спецификация ГОСТ 2.106: YAML → PDF/DOCX с рамкой и нормоконтролем

- [scripts/eskd_svg.py](scripts/eskd_svg.py) — headless CSV → SVG → PDF перечня elements (cairosvg, рамка из wks)
- [scripts/eskd_gostforms.py](scripts/eskd_gostforms.py) — основной ПЭ3-PDF через kutelev/gost_forms (listofelgen/formgen → SVG → PDF)
### MCP
- [mixelpixx/KiCAD-MCP-Server](https://github.com/mixelpixx/KiCAD-MCP-Server) — 260 tools, stdio, KiCad 9/10
- [Seeed-Studio/kicad-mcp-server](https://github.com/Seeed-Studio/kicad-mcp-server) — альтернатива (file-based)

## Быстрый старт

```bash
# 1. KiCad 10 (Linux, AppImage) — см. INSTRUCTION.md §1
# 2. Библиотеки
git clone --depth 1 https://github.com/JarFox-technology/GOST-kicad jarfox
git clone --depth 1 https://github.com/KiCad-RU/kicad-symbols-gost kicad-ru
# 3. Проверка дублей (ожидаем 0)
python3 scripts/check_dups.py jarfox kicad-ru
# 4. Перечень элементов из схемы
pip3 install --user openpyxl
python3 scripts/eskd_bom.py gost/eskd-test/eskd-test.kicad_sch
# 5. MCP
git clone --branch stable https://github.com/mixelpixx/KiCAD-MCP-Server.git
cd KiCAD-MCP-Server && npm install && npm run build
```

Полный чек-лист приёмки — в конце [INSTRUCTION.md](INSTRUCTION.md).
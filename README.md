# kicad-eskd-pipeline

Пайплайн ЕСКД-документации для KiCad: перечнь элементов (ПЭ3) по ГОСТ 2.701-2008,
спецификация по ГОСТ 2.106, проверка ГОСТ-библиотек на дубли, MCP-интеграция с DSH.
PDF-документы выпускаются через [kutelev/gost_forms](https://github.com/kutelev/gost_forms)
(форма и генераторы — из внешнего репозитория, см. [DEPENDENCIES.md](DEPENDENCIES.md)).

## Возможности

- **ПЭ3 → PDF**: CSV перечня → форма gost_forms (рамка/штамп ГОСТ 2.104, таблица
  по рис. 4/5 ГОСТ 2.701) → headless PDF (listofelgen/formgen → SVG → cairosvg,
  наложение штампа pymupdf)
- **Спецификация → PDF/DOCX**: CSV → YAML → eskd-spec-generator (нормоконтроль
  ГОСТ 2.201, рамка и основная надпись форма 1)
- **Перечнь элементов CSV/XLSX**: из `.kicad_sch` через `kicad-cli sch export bom`
- **Проверка библиотек**: дубли символов по имени и содержимому
- **MCP**: бандл DSH для подключения KiCad-инструментов к агенту

## Быстрый старт

```bash
# зависимости (см. DEPENDENCIES.md)
git clone --depth 1 https://github.com/kutelev/gost_forms ../gost_forms
pip3 install --user pymupdf cairosvg openpyxl

# ПЭ3 PDF из CSV перечня
python3 scripts/eskd_gostforms.py перечень.csv -o pe3.pdf \
    --desig ЭАВГ.469597.001 --title "Плата" --dev Иванов --checker Сидоров

# спецификация PDF/DOCX
python3 scripts/csv_to_eskd_yaml.py перечень.csv -o spec.yaml --desig ЭАВГ.469597.001
eskd check spec.yaml && eskd build spec.yaml --pdf spec.pdf --docx spec.docx

# перечнь элементов CSV/XLSX из схемы KiCad
python3 scripts/eskd_bom.py проект.kicad_sch -o перечнь

# проверка ГОСТ-библиотек на дубли
python3 scripts/check_dups.py gost/libraries gost/kicad-ru
```

## Структура

| Путь | Назначение |
|---|---|
| `scripts/eskd_gostforms.py` | основной ПЭ3-PDF через gost_forms (headless) |
| `scripts/eskd_bom.py` | перечнь элементов CSV/XLSX из `.kicad_sch` |
| `scripts/csv_to_eskd_yaml.py` | CSV перечня → YAML состава для eskd-spec-generator |
| `scripts/check_dups.py` | дубли символов в ГОСТ-библиотеках |
| `gost/template/` | стартовый проект с ГОСТ-рамкой (`.kicad_wks` клонируется, см. DEPENDENCIES) |
| `dsh-kicad-mcp/` | бандл DSH (MCP-клиент для KiCad-инструментов) |
| `DEPENDENCIES.md` | внешние репозитории и пути клонирования |
| `INSTRUCTION.md` | полное руководство (Windows/Linux) |

## Зависимости

Python: `pymupdf`, `cairosvg`, `openpyxl`; сборка генераторов gost_forms: `cmake`, `g++`.
Внешние репозитории: `kutelev/gost_forms`, `JarFox-technology/GOST-kicad`,
`KiCad-RU/kicad-symbols-gost` (см. DEPENDENCIES.md).

## Лицензия

MIT — см. [LICENSE](LICENSE).
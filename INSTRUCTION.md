# Пайплайн KiCad 10 + ЕСКД + MCP: полное руководство (Windows / Linux)

Инструкция воспроизводит пайплайн, собранный на Ubuntu 24.04 с KiCad 10.0.9.
Все команды даны для Linux (bash) и Windows (PowerShell/cmd, где отличается — отдельной строкой).

**Целевое состояние:**

| Компонент | Версия / источник |
|---|---|
| KiCad | 10.0.9 (официальный установщик / AppImage) |
| Плагины | InteractiveHtmlBom, Arc Teardrops, ViaStitcher, Fillet Rectangles |
| ГОСТ-библиотеки | JarFox-technology/GOST-kicad (3 .kicad_sym) + KiCad-RU/kicad-symbols-gost (25 .lib), 320 символов, 0 дублей |
| ЕСКД-оформление | шрифт OpenGost Type B TT, тема ГОСТ.json, дефолты eeschema, шаблон проекта с ГОСТ-рамкой (.kicad_wks) |
| Утилиты | KiKit 1.8.1, kicad-tools 0.30.0, Freerouting 2.6.0, image2footprint |
| BOM по ЕСКД | скрипт `eskd_bom.py` (Перечень элементов, ГОСТ 2.701) |
| MCP | mixelpixx/KiCAD-MCP-Server (stable, 260 tools), 260 инструментов, подключение к DSH/любому MCP-клиенту |

Актуальные стандарты ЕСКД (проверено по реестрам, статус active):

| Стандарт | Тема | Где в пайплайне |
|---|---|---|
| ГОСТ Р 2.104-2023 | Основные надписи (заменяет 2.104-2006) | ГОСТ-рамка `.kicad_wks` |
| ГОСТ 2.701-2008 | Виды и правила выполнения схем | Перечень элементов (`eskd_bom.py`) |
| ГОСТ 2.702-2011 | Правила выполнения схем | схемы Э3/Э4 |
| ГОСТ 2.710-81 | Буквенно-цифровые обозначения | коды форм в библиотеках и мастере |

---

## 0. Очистка от старой установки (опционально)

Если стоят остатки KiCad 7/9/10 (конфиги, AppImage, битые ярлыки):

**Linux**
```bash
sudo apt remove --purge kicad kicad-demos          # apt-версия
rm -rf ~/.config/kicad ~/.cache/kicad ~/.local/share/kicad   # пользовательские данные
rm -f ~/.local/share/applications/kicad*.desktop    # битые ярлыки
rm -rf ~/Applications/AppDir ~/Applications/*.AppImage*  # старые AppImage
```

**Windows**
```powershell
# Удаление через "Параметры → Приложения" (KiCad <версия>)
Remove-Item "$env:APPDATA\kicad" -Recurse -Force      # конфиги
Remove-Item "$env:LOCALAPPDATA\kicad" -Recurse -Force # плагины/шаблоны
```

> В сетке приложений не должно быть «пустых» ярлыков: .desktop-файл без валидного `Icon` и существующего `Exec` — мусор.

---

## 1. Установка KiCad 10

**Windows:** официальный установщик с https://www.kicad.org/download/ (`.exe`), ставить в `C:\Program Files\KiCad\10.0`.

**Linux (AppImage, без root):**
```bash
mkdir -p ~/Applications && cd ~/Applications
curl -LO https://github.com/KiCad/kicad-source-mirror/releases/download/10.0.9/kicad-10.0.9-x86_64.AppImage.tar
tar -xf kicad-10.0.9-x86_64.AppImage.tar && rm kicad-10.0.9-x86_64.AppImage.tar
# распакованное дерево AppDir работает без FUSE; AppImage-файл можно удалить
./squashfs-root/usr/bin/kicad-cli --version   # -> 10.0.9
mkdir -p ~/.local/bin && for b in kicad kicad-cli eeschema pcbnew gerbview bitmap2component pcb_calculator; do ln -sf ~/Applications/AppDir/usr/bin/$b ~/.local/bin/$b; done
```

Ярлык (Linux):
```bash
cp ~/Applications/AppDir/usr/share/icons/hicolor/scalable/apps/kicad.svg ~/.local/share/icons/hicolor/scalable/apps/kicad10.svg
cat > ~/.local/share/applications/kicad10.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=KiCad 10
Exec=/home/<USER>/Applications/AppDir/AppRun %f
Icon=kicad10
Terminal=false
Categories=Science;Electronics;
MimeType=application/x-kicad-project;
EOF
update-desktop-database ~/.local/share/applications
```

Проверка: `kicad-cli --version` → 10.x.

---

## 2. Плагины

Каталог пользовательских плагинов (KiCad 10):

| ОС | Путь |
|---|---|
| Linux | `~/.local/share/kicad/10.0/plugins/` |
| Windows | `%LOCALAPPDATA%\kicad\10.0\plugins\` |

(Точный путь KiCad показывает в Tools → Plugin and Content Manager, вкладка Installed.)

Ручная установка (клонировать и скопировать папки):

```bash
P=~/.local/share/kicad/10.0/plugins   # Windows: %LOCALAPPDATA%\kicad\10.0\plugins
git clone --depth 1 https://github.com/openscopeproject/InteractiveHtmlBom /tmp/ihbom
git clone --depth 1 https://github.com/sevmeyer/kicad-arc-teardrops /tmp/td
git clone --depth 1 https://github.com/weirdgyn/viastitcher /tmp/vs
git clone --depth 1 https://github.com/Monacrylic/Fillet_Rectangles_KiCAD /tmp/fr
cp -r /tmp/ihbom/InteractiveHtmlBom $P/
cp -r /tmp/td/arc_teardrops $P/
cp -r /tmp/vs $P/viastitcher
cp -r /tmp/fr $P/fillet_rectangles
```

Альтернатива: Tools → Plugin and Content Manager → поиск и установка (InteractiveHtmlBom там есть как PCM-плагин).
После установки перезапустить KiCad; плагины видны в меню Tools.

Проверка InteractiveHtmlBom из CLI:
```bash
python3 $P/InteractiveHtmlBom/generate_interactive_bom.py --dest-dir . --no-browser проект.kicad_pcb
# -> ibom.html (самодостаточный HTML)
```

---

## 3. ГОСТ-библиотеки

```bash
mkdir -p ~/kicad-gost && cd ~/kicad-gost
git clone --depth 1 https://github.com/JarFox-technology/GOST-kicad jarfox
git clone --depth 1 https://github.com/KiCad-RU/kicad-symbols-gost kicad-ru
```

Состав: `jarfox/libraries/*.kicad_sym` (Analog/Connectors/Digital, 124 символа) и
`kicad-ru/*.lib` (25 legacy-библиотек, KiCad читает их нативно).

### 3.1 Удаление дублей

Проверка дублей (имена + идентичное содержимое) между всеми библиотеками:

```python
# check_dups.py — печатает группы дублей, если есть
import re, glob, collections, hashlib
names = collections.defaultdict(list)
for f in glob.glob("jarfox/libraries/*.kicad_sym"):
    for n in re.findall(r'\n\t\(symbol "([^"]+)"', open(f, encoding="utf-8").read()):
        names[n].append(f)
for f in glob.glob("kicad-ru/*.lib"):
    for n in re.findall(r'^DEF\s+(\S+)\s', open(f, encoding="utf-8").read(), re.M):
        names[n].append(f)
for n, fs in names.items():
    if len(fs) > 1:
        print("DUP:", n, fs)
```

В собранном наборе найден **один** дубль: `GND` (есть и в JarFox Analog, и в KiCad-RU `power_GOST.lib`).
Удалить из `power_GOST.lib` блок `DEF GND ... ENDDEF` (в нашей ревизии это строки 577–587):

```bash
sed -i '/^DEF GND #PWR/,/^ENDDEF/d' kicad-ru/power_GOST.lib
```

Повторный запуск `check_dups.py` → пусто (0 дублей, 320 символов).

### 3.2 Регистрация в KiCad

Глобальная таблица библиотек `sym-lib-table`:

| ОС | Путь |
|---|---|
| Linux | `~/.config/kicad/10.0/sym-lib-table` |
| Windows | `%APPDATA%\kicad\10.0\sym-lib-table` |

Формат (28 записей; `KiCad` для .kicad_sym, `Legacy` для .lib):

```
(sym_lib_table
  (lib (name "Analog components GOST v1.1.1")(type "KiCad")(uri "/home/<USER>/kicad-gost/jarfox/libraries/Analog components GOST v1.1.1.kicad_sym")(options "")(descr ""))
  (lib (name "Diode_GOST")(type "Legacy")(uri "/home/<USER>/kicad-gost/kicad-ru/Diode_GOST.lib")(options "")(descr ""))
  ...
)
```

Сгенерировать записи можно скриптом:

```bash
python3 - <<'EOF'
import glob, os
libs = []
for f in sorted(glob.glob(os.path.expanduser("~/kicad-gost/jarfox/libraries/*.kicad_sym"))):
    libs.append((os.path.splitext(os.path.basename(f))[0], "KiCad", f))
for f in sorted(glob.glob(os.path.expanduser("~/kicad-gost/kicad-ru/*.lib"))):
    libs.append((os.path.splitext(os.path.basename(f))[0], "Legacy", f))
lines = ["(sym_lib_table"] + [
    f'  (lib (name "{n}")(type "{t}")(uri "{u}")(options "")(descr ""))' for n, t, u in libs] + [")"]
print("\n".join(lines))
EOF
```

(Либо GUI: Preferences → Manage Symbol Libraries → добавить по одной.)

---

## 4. ЕСКД-оформление

### 4.1 Шрифт OpenGost Type B TT

- **Linux:** `cp jarfox/OpenGost\ Type\ B\ TT.ttf ~/.local/share/fonts/ && fc-cache -f`
- **Windows:** правой кнопкой по `.ttf` → «Установить».

Проверка: `fc-list | grep -i gost` (Linux).

### 4.2 Тема цветов ГОСТ

Скопировать `jarfox/ГОСТ.json` в каталог цветов:
Linux `~/.config/kicad/10.0/colors/`, Windows `%APPDATA%\kicad\10.0\colors\`.
Выбрать: Preferences → Schematic Editor → Colors → тема «ГОСТ» (или в `eeschema.json` ключ `appearance.color_theme = "ГОСТ"`).

### 4.3 Дефолты редактора схем (`eeschema.json`, там же)

```json
"appearance": { "default_font": "OpenGost Type B TT", "color_theme": "ГОСТ" },
"window": { "grid": { "user_grid_x": "2.5 mm", "user_grid_y": "2.5 mm" } },
"drawing": { "default_wire_thickness": 5, "default_bus_thickness": 10,
             "default_sheet_border_color": "rgba(0, 0, 0, 1.000)" }
```

(Thickness в 0.1 мм: 5 = 0.5 мм провод, 10 = 1 мм шина.) Альтернативная сетка 1 мм — только через GUI (Grid Settings).

### 4.4 ГОСТ-рамка (title block) и шаблон проекта

Файл рамки: `jarfox/template/Форма чертежа.kicad_wks`.

- В существующем проекте: Edit → Setup Settings → Title Block → выбрать `.kicad_wks`; для платы Board Editor → Page Settings.
- Либо шаблон проекта «gost-eskd» (появится в New Project):

```bash
T=~/.local/share/kicad/10.0/template/gost-eskd   # Windows: %LOCALAPPDATA%\kicad\10.0\template\gost-eskd
mkdir -p $T
```

`$T/eskd-starter.kicad_sch`:
```
(kicad_sch (version 20230121) (generator eeschema)
  (uuid 6f1a2c3e-1111-2222-3333-444455556666)
  (paper "A4")
  (title_block (title "ESKD") (date "") (rev "A"))
  (lib_symbols)
)
```

`$T/eskd-starter.kicad_pro` (фрагмент, важны два поля `page_layout_descr_file`):
```json
{
  "schematic": { "page_layout_descr_file": "<ПУТЬ>/Форма чертежа.kicad_wks" },
  "pcbnew":     { "page_layout_descr_file": "<ПУТЬ>/Форма чертежа.kicad_wks" }
}
```

Проверка шаблона: `kicad-cli sch export netlist $T/eskd-starter.kicad_sch -o /tmp/t.net` (без ошибок).

---

## 5. Внешние утилиты

```bash
pip3 install --user kicad-tools kikit openpyxl     # Windows: pip install --user ...
kikit --version                                     # -> kikit, version 1.8.1
```

Freerouting: скачать `freerouting-2.6.0.jar` с https://github.com/freerouting/freerouting/releases
и подключить в KiCad: Tools → External Footprint Plugins → External Plugin (путь к jar).
Java: freerouting 2.6 требует Java 21+.

Image2Pad-аналог: точного репозитория `image2pad` на GitHub нет; используется
https://github.com/erichVK5/image2footprint (image → footprint/layout artwork, Java).

---

## 6. Перечень элементов по ЕСКД (автоматически)

Скрипт `eskd_bom.py` (полный текст — в Приложении А; в репозитории: `gost/eskd_bom.py`).

```bash
python3 eskd_bom.py проект.kicad_sch [-o имя]
# -> проект_перечень_элементов.csv (; , utf-8-sig) и .xlsx
```

Пайплайн: `kicad-cli sch export bom` → группировка по Value+Footprint →
таблица ГОСТ 2.701 `Зап | Форма | Наименование | Обозначение | КБДИ | Исполнение | Примечание`;
наименование выводится из буквенного кода формы (R→Резистор, C→Ёмкость, VD→Диод, VT→Транзистор, XS/XP→Разъём …),
одинаковые компоненты склеиваются с количеством.

Спецификация PDF/DOCX по ГОСТ 2.106 — [sfilippov-dev/eskd-spec-generator](https://github.com/sfilippov-dev/eskd-spec-generator)
(pip install git+https://github.com/sfilippov-dev/eskd-spec-generator.git):
конвертер `scripts/csv_to_eskd_yaml.py` (CSV перечня → YAML состава), затем
`eskd check product.yaml` (нормоконтроль: ГОСТ 2.201, дубли, стандартные изделия)
и `eskd build product.yaml --pdf spec.pdf --docx spec.docx`; при ошибках документ
не выпускается (обход — `--force`). Работает headless, рамка и основная надпись
форма 1 по ГОСТ 2.106.

Геометрия документов — по ГОСТ 2.701-2008: таблица перечня по рис. 4
(графы «Поз. обозначение | Наименование | Кол. | Примечание», ширины
20/110/10/остаток, сумма 185, голова 15 мм) и рис. 5 (доп. графа «Зона»
8 мм слева); заголовки разделов — по центру графы «Наименование» с
подчёркиванием; перечнь над основной надписью, зазор ≥12 мм; поля листа
20/5/5/5, штамп 185×55 справа снизу. Mirror `.kicad_wks` — только через
`--wks` (legacy, поля JarFox отличаются от ГОСТ).

Основной генератор ПЭ3 — через [kutelev/gost_forms](https://github.com/kutelev/gost_forms)
(C++ listofelgen/formgen → SVG → cairosvg → наложение штампа pymupdf вместо pdftk):
`scripts/eskd_gostforms.py перечень.csv -o out.pdf [--repo ...] [--title/--desig/
--dev/--checker/--tcontr/--utv]`. Репозиторий клонируется рядом (`KiCad/gost_forms`),
инструменты собираются cmake/g++ автоматически. Графы/рамка/штамп — форма проекта
(ГОСТ 2.104/2.701). Особенности: data.kxg НЕ должен заканчиваться переводом строки
(listofelgen иначе падает double-free); xelatex/inkscape не нужны (только для РЭ/tex).

SVG-first генерация (headless, CSV → SVG → PDF через cairosvg):
`scripts/eskd_svg.py перечень.csv -o out.pdf [--svg out.svg] [--wks path]
[--paper A4|A3] [--title/--org/--desig]`. SVG открывается в браузере и правится
вручную; PDF печатается cairosvg'ом, шрифт OpenGost из системы. Рамка/основная
надпись — mirror геометрии `.kicad_wks` с развёрткой repeat/incx и фильтрацией
option page1only/notonpage1.

Свой генератор PDF перечня (рамка из геометрии ГОСТ `.kicad_wks`, шрифт OpenGost,
многостраничность с «(Продолжение)»): `scripts/eskd_pdf.py перечень.csv -o out.pdf
[--wks path] [--paper A4|A3] [--title ...] [--org ...] [--desig ...]`.

Пример выхода (тестовая схема `gost/eskd-test/`):

| Зап | Форма | Наименование | Обозначение | Примечание |
|---|---|---|---|---|
| 3 | R1, R2 | Резистор | 10k | Кол-во: 2 |
| 4 | VD1 | Диод | 1N4148 | Кол-во: 1 |

---

## 7. Мастер компонента в стиле ГОСТ

Отдельный репозиторий плагина: https://github.com/MertveZI/kicad-gost-wizard

Генерирует символы ровно в том же стиле, что и ГОСТ-библиотеки: шрифт OpenGost Type B TT 3.5 italic,
обводка 0.5, `pin_names (offset 0.5)`, выводы на сетке 2.5 мм, свойства Reference/Value/Footprint/ki_*.

**GUI-плагин** (KiCad → Tools → GOST component wizard): линейный многошаговый мастер
как обычный визард (« Назад / Далее » / Готово / Отмена, «Шаг N из M»):
1) Компонент — имя/код формы/Value; 2) Выводы; 3) Свойства — ki_fp_filters/путь библиотеки.
Стиль (GOST/generic) и язык (ru/en) — в мастере, сохраняются в `defaults.json`;
CLI: `gen.py --style gost|generic`. Локализация — gettext (`locale/ru`, `locale/en`).
Создаёт `my_gost.kicad_sym` и сам прописывает его в глобальный `sym-lib-table`.
Установка — как у остальных плагинов (§2): скопировать каталог `gost_wizard/` в plugins-каталог KiCad.

**CLI:**
```bash
python3 gost_wizard/gen.py --name "R my resistor" --ref R --value "1к" \
    --pins 1,A 2,K --fp "Resistor_SMD:*" -o ~/kicad-gost/my_gost.kicad_sym
# повторный запуск с другим --name дополняет ту же библиотеку
```

Сгенерированный символ парится тем же парсером, что и библиотеки JarFox (проверено sexpdata'ом);
библиотека валидна для KiCad 10.

---

## 8. MCP-сервер для KiCad (опционально, для AI-клиентов)

### 7.1 Установка сервера

```bash
cd ~/Applications
git clone --branch stable https://github.com/mixelpixx/KiCAD-MCP-Server.git
cd KiCAD-MCP-Server
npm install && npm run build          # Node.js 20+
```

Python-зависимости сервера должны стоять в том python, на который указывает `KICAD_PYTHON`:

- **Windows:** `KICAD_PYTHON = C:\Program Files\KiCad\10.0\bin\python.exe`;
  `"C:\Program Files\KiCad\10.0\bin\python.exe" -m pip install -r requirements.txt`
- **Linux (KiCad из AppDir, своего pip нет):** venv с системными site-packages:
  ```bash
  ~/Applications/AppDir/usr/bin/python3.11 -m venv --system-site-packages ~/Applications/kicad-mcp-venv
  ~/Applications/kicad-mcp-venv/bin/pip install -r requirements.txt
  KICAD_PYTHON=~/Applications/kicad-mcp-venv/bin/python
  ```
- **Linux (KiCad из apt/PPA):** системный python уже имеет `pcbnew`; просто `pip3 install -r requirements.txt`.

### 7.2 Проверка сервера

```bash
KICAD_PYTHON=<тот же путь> node dist/index.js
# ожидаемо: "✓ pcbnew module validated successfully" ... "KiCAD MCP server started and ready"
```

Без `KICAD_PYTHON` сервер валидирует `import pcbnew` через системный python и падает
(`ModuleNotFoundError: No module named 'pcbnew'`) — это частая ошибка после удаления apt-KiCad.

### 7.3 Подключение к DSH (или любому MCP-клиенту)

Бандл `dsh-kicad-mcp` (config-only bundle):

`package.json`:
```json
{
  "name": "@local/kicad-mcp",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "files": ["cordis.patch.yml"],
  "dsh": { "bundle": { "patch": "./cordis.patch.yml" } }
}
```

`cordis.patch.yml`:
```yaml
- insert:
    - id: kicad-mcp
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: kicad
        transport: stdio
        command: node
        args:
          - /home/<USER>/Applications/KiCAD-MCP-Server/dist/index.js
        cwd: /home/<USER>/Applications/KiCAD-MCP-Server
        env:
          KICAD_PYTHON: /home/<USER>/Applications/kicad-mcp-venv/bin/python
        failOnStartupError: true
```

Установка: в DSH Web GUI — Plugins → Add plugin → выбрать каталог бандла (или `plugin_manager install_bundle <dir>`).
Для любого другого MCP-клиента: transport `stdio`, command `node`, args — путь к `dist/index.js`, env — `KICAD_PYTHON`.

После переустановки бандла и перезапуска сессии доступны инструменты `mcp__kicad__*` (260 tools:
`search_tools`, `create_project`, `open_board`, …).

---

## 9. Критерии приёмки

- [ ] `kicad-cli --version` → 10.x; в сетке приложений KiCad с валидной иконкой
- [ ] Плагины видны в Tools (InteractiveHtmlBom генерирует HTML из тестового проекта)
- [ ] `check_dups.py` не печатает дублей; 28 библиотек в sym-lib-table видны в Symbol Editor
- [ ] `fc-list | grep -i gost` не пуст; тема ГОСТ и шрифт OpenGost выбраны
- [ ] ГОСТ-рамка отображается на схеме (шаблон gost-eskd или Setup Settings → Title Block)
- [ ] `kikit --version` выводит версию; Freerouting подключён как External Plugin
- [ ] `python3 eskd_bom.py <схема>` создаёт CSV+XLSX перечня элементов
- [ ] MCP-сервер: `KiCAD MCP server started and ready`; инструменты `mcp__kicad__*` доступны клиенту

---

## Приложение А. eskd_bom.py

```python
#!/usr/bin/env python3
"""Генерация Перечня элементов по ЕСКД (ГОСТ 2.701) из схемы KiCad."""
import argparse, csv, os, re, shutil, subprocess, sys, tempfile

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
    return NAMES.get(code, value or code or "—")

def read_bom(sch: str) -> list:
    kicad_cli = shutil.which("kicad-cli") or os.path.expanduser("~/.local/bin/kicad-cli")
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as f:
        tmp = f.name
    try:
        r = subprocess.run([kicad_cli, "sch", "export", "bom", sch, "-o", tmp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"kicad-cli sch export bom: {r.stderr.strip()}")
        with open(tmp, encoding="utf-8") as fh:
            return list(csv.DictReader(fh))
    finally:
        os.unlink(tmp)

def group(rows: list) -> list:
    groups = {}
    for r in rows:
        key = (r.get("Value", ""), r.get("Footprint", ""))
        g = groups.setdefault(key, {"refs": [], "row": r})
        g["refs"].append(r.get("Refs", ""))
    out = []
    for i, (key, g) in enumerate(sorted(groups.items()), 1):
        row = g["row"]
        out.append({
            "Зап": str(i),
            "Форма": ", ".join(sorted(g["refs"], key=lambda s: (len(s), s))),
            "Наименование": name_for(g["refs"][0], row.get("Value", "")),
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
        w.writeheader(); w.writerows(rows)

def write_xlsx(rows: list, path: str) -> bool:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font
    except ImportError:
        return False
    wb = Workbook(); ws = wb.active; ws.title = "Перечень элементов"
    cols = ["Зап", "Форма", "Наименование", "Обозначение", "КБДИ", "Исполнение", "Примечание"]
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True); c.alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r[c] for c in cols])
    for i, w in enumerate([6, 18, 28, 22, 30, 12, 14], 1):
        ws.column_dimensions[chr(64 + i)].width = w
    wb.save(path); return True

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("schematic"); ap.add_argument("-o", "--output")
    a = ap.parse_args()
    rows = group(read_bom(a.schematic))
    base = a.output or os.path.splitext(a.schematic)[0] + "_перечень_элементов"
    write_csv(rows, base + ".csv")
    ok = write_xlsx(rows, base + ".xlsx")
    print(f"{len(rows)} групп -> {base}.csv" + (f", {base}.xlsx" if ok else " (xlsx: pip install openpyxl)"))

if __name__ == "__main__":
    main()
```
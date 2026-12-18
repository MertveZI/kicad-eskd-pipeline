# GOST component wizard для KiCad 10
# Генерирует символ в стиле ГОСТ-библиотек (OpenGost, обводка 0.5, сетка 2.5).
import os
import sys
import pcbnew
import wx

from . import gen


class Plugin(pcbnew.ActionPlugin):

    def defaults(self):
        self.name = "GOST component wizard"
        self.description = "Create a symbol in GOST library style"
        self.show_toolbar_button = True

    def Run(self):
        parent = wx.GetApp().GetTopWindow()
        with WizardDialog(parent) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            name, ref, value, fp, pins, out = dlg.values()
            new = gen.ensure_lib(out)
            gen.append_symbol(out, gen.build_symbol(name, ref, value, pins, fp))
            _register_in_table(out)
            wx.MessageBox(f"Символ «{name}» -> {out}" +
                          (" (библиотека создана)" if new else ""),
                          "GOST wizard", parent=parent)


def _lib_table_path():
    if sys.platform.startswith("win"):
        base = os.path.join(os.environ.get("APPDATA", ""), "kicad", "10.0")
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "kicad", "10.0")
    return os.path.join(base, "sym-lib-table")


def _register_in_table(lib_path):
    path = _lib_table_path()
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        text = f.read()
    nick = os.path.splitext(os.path.basename(lib_path))[0]
    if f'(name "{nick}")' in text:
        return
    entry = (f'  (lib (name "{nick}")(type "KiCad")'
             f'(uri "{lib_path}")(options "")(descr ""))\n')
    text = text.rstrip()
    text = text[:-1].rstrip() + "\n" + entry + ")\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class WizardDialog(wx.Dialog):

    def __init__(self, parent):
        wx.Dialog.__init__(self, parent, title="GOST component wizard")
        grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
        self.fields = {}
        default_out = os.path.join(os.path.expanduser("~"), "kicad-gost", "my_gost.kicad_sym")
        rows = [
            ("name", "Имя символа", "R my resistor"),
            ("ref", "Код формы (ГОСТ 2.710)", "R"),
            ("value", "Value", "1к"),
            ("fp", "ki_fp_filters", "Resistor_SMD:*"),
            ("pins", "Выводы (number,name через ;)", "1,A;2,K"),
            ("out", "Библиотека (.kicad_sym)", default_out),
        ]
        for key, label, default in rows:
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            self.fields[key] = wx.TextCtrl(self, value=default)
            grid.Add(self.fields[key], 1, wx.EXPAND)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(grid, 1, wx.EXPAND | wx.ALL, 8)
        outer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 4)
        self.SetSizerAndFit(outer)

    def values(self):
        pins = []
        for part in self.fields["pins"].GetValue().split(";"):
            part = part.strip()
            if not part:
                continue
            nums = part.split(",")
            pins.append((nums[0], nums[1] if len(nums) > 1 else ""))
        return (self.fields["name"].GetValue(), self.fields["ref"].GetValue(),
                self.fields["value"].GetValue(), self.fields["fp"].GetValue(),
                pins, self.fields["out"].GetValue())
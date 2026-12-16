"""Calculator."""
import pygame
from apps.base import App
from lang import T
from system import ui


def fmt(v):
    if isinstance(v, str):
        return v
    if v != v or v in (float("inf"), float("-inf")):
        return T("calc_error")
    if abs(v) >= 1e15 or (abs(v) < 1e-9 and v != 0):
        return f"{v:.6e}"
    s = f"{v:.10f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class CalculatorApp(App):
    app_id = "calculator"
    size = (340, 520)
    min_size = (300, 460)

    KEYS = [["%", "CE", "C", "←"],
            ["1/x", "x²", "√", "÷"],
            ["7", "8", "9", "×"],
            ["4", "5", "6", "−"],
            ["1", "2", "3", "+"],
            ["±", "0", ",", "="]]

    def __init__(self, shell, **kw):
        super().__init__(shell)
        self.cur = "0"
        self.acc = None
        self.op = None
        self.expr = ""
        self.fresh = True
        self.error = False

    @staticmethod
    def sep():
        import lang
        return "," if lang.current() == "tr" else "."

    def loc(self, txt):
        if self.error or "e" in txt:
            return txt
        return txt.replace(".", self.sep()) if self.sep() == "," else txt

    def value(self):
        try:
            return float(self.cur)
        except ValueError:
            return 0.0

    def set_value(self, v):
        self.cur = fmt(v)
        self.error = self.cur == T("calc_error")
        self.fresh = True

    def apply(self, a, op, b):
        if op == "+":
            return a + b
        if op == "−":
            return a - b
        if op == "×":
            return a * b
        if op == "÷":
            return float("inf") if b == 0 else a / b
        return b

    def press(self, k):
        if self.error and k not in ("C", "CE"):
            self.press("C")
        if k.isdigit():
            if self.fresh or self.cur == "0":
                self.cur = k
            elif len(self.cur) < 16:
                self.cur += k
            self.fresh = False
        elif k == ",":
            if self.fresh:
                self.cur = "0."
                self.fresh = False
            elif "." not in self.cur:
                self.cur += "."
        elif k == "C":
            self.cur, self.acc, self.op, self.expr, self.fresh, self.error = "0", None, None, "", True, False
        elif k == "CE":
            self.cur = "0"
            self.fresh = True
            self.error = False
        elif k == "←":
            if not self.fresh:
                self.cur = self.cur[:-1] or "0"
                if self.cur == "-":
                    self.cur = "0"
        elif k == "±":
            if self.cur != "0":
                self.cur = self.cur[1:] if self.cur.startswith("-") else "-" + self.cur
        elif k == "%":
            base = self.acc if self.acc is not None else 1
            self.set_value(base * self.value() / 100)
        elif k == "1/x":
            v = self.value()
            self.expr = f"1/({fmt(v)})"
            self.set_value(T("calc_error") if v == 0 else 1 / v)
        elif k == "x²":
            v = self.value()
            self.expr = f"sqr({fmt(v)})"
            self.set_value(v * v)
        elif k == "√":
            v = self.value()
            self.expr = f"√({fmt(v)})"
            self.set_value(T("calc_error") if v < 0 else v ** 0.5)
        elif k in ("+", "−", "×", "÷"):
            if self.op and not self.fresh:
                self.acc = self.apply(self.acc, self.op, self.value())
                self.set_value(self.acc)
            elif self.acc is None or not self.op:
                self.acc = self.value()
            self.op = k
            self.expr = f"{fmt(self.acc)} {k}"
            self.fresh = True
        elif k == "=":
            from system import ownerpack as _op
            _op.event(self.shell, "use:calc")
            if self.op:
                b = self.value()
                res = self.apply(self.acc, self.op, b)
                self.expr = f"{fmt(self.acc)} {self.op} {fmt(b)} ="
                self.set_value(res)
                self.acc = None
                self.op = None

    def on_event(self, ev):
        if ev.type == pygame.TEXTINPUT:
            m = {"+": "+", "-": "−", "*": "×", "/": "÷", ",": ",", ".": ",", "%": "%", "=": "="}
            ch = ev.text
            if ch.isdigit():
                self.press(ch)
            elif ch in m:
                self.press(m[ch])
        elif ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.press("=")
            elif ev.key == pygame.K_BACKSPACE:
                self.press("←")
            elif ev.key == pygame.K_ESCAPE:
                self.press("C")
            elif ev.key == pygame.K_DELETE:
                self.press("CE")

    def draw(self, s):
        C = ui.C
        w, h = self.w, self.h
        s.fill(C["bg"])
        sep = self.sep()
        ui.text(s, self.loc(self.expr), (w - 18, 20), 14, C["sub"], anchor="topright", maxw=w - 30)
        shown = self.loc(self.cur)
        size = 46
        while ui.text_w(shown, size, True) > w - 30 and size > 18:
            size -= 2
        ui.text(s, shown, (w - 18, 44), size, bold=True, anchor="topright")
        top = 110
        rows, cols = len(self.KEYS), 4
        gap = 3
        bw = (w - 8 - gap * (cols - 1)) // cols
        bh = (h - top - 8 - gap * (rows - 1)) // rows
        for j, row in enumerate(self.KEYS):
            for i, k in enumerate(row):
                r = pygame.Rect(4 + i * (bw + gap), top + j * (bh + gap), bw, bh)
                hov = r.collidepoint(self.mouse)
                if k == "=":
                    bg = C["accent_hover"] if hov else C["accent"]
                    fg = C["accent_text"]
                elif k.isdigit() or k in (",", "±"):
                    bg = C["hover"] if hov else C["panel"]
                    fg = C["text"]
                else:
                    bg = C["press"] if hov else C["win"]
                    fg = C["text"]
                ui.rrect(s, bg, r, 5)
                ui.text(s, sep if k == "," else k, r.center, 20 if k.isdigit() else 17, fg, k.isdigit(), "center")
                self.hits.add(r, lambda x=k: self.press(x))

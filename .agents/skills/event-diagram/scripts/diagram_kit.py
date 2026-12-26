"""draw.io の図を組み立てる部品。使い方は example.py を参照。

座標の単位は px。text() の y は文字の下端の目安（ベースライン）です。
"""
import pathlib
import unicodedata
from xml.sax.saxutils import quoteattr

INK, SUB, WARN = "#1f2937", "#4b5563", "#b45309"  # 本文 / 補足 / 未定
P1, P2 = "#0e7490", "#be185d"                      # 選手1 / 選手2
STAFF, WAIT = "#6d28d9", "#64748b"                 # スタッフ / 控え
DESK, DESK_EDGE = "#e7c08a", "#92400e"
OPEN_WORDS = ("未定", "会場に確認", "未確認")       # 表の中で自動的に強調する言葉


def text_width(s, size):
    """文字列の幅の見積もり。全角を1文字分、半角を0.62文字分とする。"""
    return sum(1 if unicodedata.east_asian_width(c) in "WFA" else 0.62 for c in s) * size


class Diagram:
    def __init__(self, title, subtitle, width, height):
        self.name, self.width, self.height = title, width, height
        self.cells, self._id = [], 1
        self.rect(0, 0, width, height, "#ffffff")
        self.text(40, 56, title, 34, bold=True)
        self.text(40, 92, subtitle, 20, SUB)

    def _new_id(self):
        self._id += 1
        return f"c{self._id}"

    def _vertex(self, style, x, y, w, h, value=""):
        self.cells.append(
            f'<mxCell id="{self._new_id()}" value={quoteattr(value)} style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>')

    def text(self, x, y, s, size=20, color=INK, bold=False, center=False):
        w = text_width(s, size) * 1.08 + 8
        left = x - w / 2 if center else x
        if left < 0 or left + w > self.width + 8:
            raise ValueError(f"文字が図の外に出ます: {s}")
        if y + size * 0.25 > self.height:
            raise ValueError(f"文字が図の下に出ます（高さ {self.height}）: {s}")
        self._vertex(
            "text;html=0;whiteSpace=nowrap;strokeColor=none;fillColor=none;spacing=0;"
            f"align={'center' if center else 'left'};verticalAlign=middle;fontSize={size};"
            f"fontColor={color};fontStyle={int(bold)};fontFamily=Hiragino Sans;",
            left, y - size * 0.95, w, size * 1.2, s)

    def heading(self, x, y, s):
        self.text(x, y, s, 24, bold=True)

    def rect(self, x, y, w, h, fill="#ffffff", stroke="none", line=2, radius=0, dashed=False):
        if x + w > self.width or y + h > self.height:
            raise ValueError(f"四角が図の外に出ます: x={x}, y={y}, w={w}, h={h}")
        self._vertex(
            f"rounded={int(radius > 0)};absoluteArcSize=1;arcSize={radius * 2};html=0;"
            f"fillColor={fill};strokeColor={stroke};strokeWidth={line};"
            + ("dashed=1;dashPattern=4 3;" if dashed else ""), x, y, w, h)

    def box(self, x, y, w, h, s, fill, size=17):
        """色付きの箱に白い文字。機器を表す。"""
        if text_width(s, size) > w - 6:
            raise ValueError(f"箱に文字が入りません: {s}")
        self.rect(x, y, w, h, fill, "#ffffff", 1.5, 3)
        self.text(x + w / 2, y + h / 2 + size * 0.35, s, size, "#ffffff", True, True)

    def person(self, cx, cy, s, color, d=52):
        """人を表す丸。中の文字は3文字まで。"""
        size = 17 if text_width(s, 17) <= d else 15
        if text_width(s, size) > d:
            raise ValueError(f"丸に文字が入りません: {s}")
        self._vertex(f"ellipse;html=0;fillColor={color};strokeColor=#ffffff;strokeWidth=2;",
                     cx - d / 2, cy - d / 2, d, d)
        self.text(cx, cy + size * 0.35, s, size, "#ffffff", True, True)

    def number(self, cx, cy, n):
        """図と説明を結ぶ番号。"""
        self._vertex(f"ellipse;html=0;fillColor=#ffffff;strokeColor={INK};strokeWidth=2;",
                     cx - 14, cy - 14, 28, 28)
        self.text(cx, cy + 6, str(n), 17, INK, True, True)

    def line(self, x1, y1, x2, y2, color=INK, dashed=False, arrow=True):
        self.cells.append(
            f'<mxCell id="{self._new_id()}" value="" style="html=0;rounded=0;strokeColor={color};strokeWidth=4;'
            f'endArrow={"block" if arrow else "none"};endFill=1;endSize=5;'
            + ("dashed=1;dashPattern=3 2;" if dashed else "")
            + '" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{x1}" y="{y1}" as="sourcePoint"/><mxPoint x="{x2}" y="{y2}" as="targetPoint"/>'
            '</mxGeometry></mxCell>')

    def table(self, x, y, widths, head, rows, size=18, row_h=36):
        """表を描き、下端の y を返す。欄に入らない文字があれば止まる。"""
        def write(yy, cells, color, bold):
            if len(cells) != len(widths):
                raise ValueError(f"列の数が合いません: {cells}")
            xx = x
            for s, w in zip(cells, widths):
                if text_width(s, size) > w - 16:
                    raise ValueError(f"欄に文字が入りません（幅 {w}）: {s}")
                open_item = s in OPEN_WORDS
                if s:
                    self.text(xx + 10, yy + row_h / 2 + size * 0.35, s, size,
                              WARN if open_item else color, bold or open_item)
                xx += w
        self.rect(x, y, sum(widths), row_h, INK)
        write(y, head, "#ffffff", True)
        for i, row in enumerate(rows, 1):
            yy = y + row_h * i
            self.rect(x, yy, sum(widths), row_h, "#ffffff" if i % 2 else "#f1f5f9", "#cbd5e1", 1)
            write(yy, row, INK, False)
        return y + row_h * (len(rows) + 1)

    def save(self, path):
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f'<mxfile host="app.diagrams.net"><diagram id="p1" name={quoteattr(self.name)}>'
            '<mxGraphModel adaptiveColors="none" dx="1200" dy="800" grid="1" gridSize="10" guides="1" page="1" '
            f'pageWidth="{self.width}" pageHeight="{self.height}" background="#ffffff" math="0" shadow="0">'
            '<root><mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells)
            + "</root></mxGraphModel></diagram></mxfile>", encoding="utf-8")
        print(path)

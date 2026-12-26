"""diagram_kit の見本。表、配置図の部品、線の凡例を1枚に描く。

使い方: python3 example.py 出力先.drawio
"""
import sys
from diagram_kit import DESK, DESK_EDGE, INK, P1, P2, STAFF, WARN, Diagram

d = Diagram("見本（案）", "数と場所は仮の値です", 1200, 480)

d.heading(40, 146, "備品")
bottom = d.table(40, 162, [70, 260, 120, 130], ["番号", "品名", "数", "持ち主"], [
    ["V01", "ATEM Mini Pro", "1", "運営A"],
    ["V02", "手元カメラ", "2＋予備1", "未定"],
])
d.text(40, bottom + 34, "予備の数は、持ち主が決まってから見直す", 18)

d.heading(680, 146, "配置")
d.rect(680, 162, 460, 200, "#f8fafc", INK, 5)
d.person(800, 205, "選手1", P1)
d.person(920, 205, "選手2", P2)
d.rect(750, 240, 220, 60, DESK, DESK_EDGE, 2, 4)
d.box(765, 252, 90, 36, "カメラ1", P1, 15)
d.box(865, 252, 90, 36, "カメラ2", P2, 15)
d.person(1060, 270, "配信", STAFF)
d.number(730, 205, 1)

d.line(680, 400, 730, 400, arrow=False)
d.text(744, 407, "決まった接続", 18)
d.line(900, 400, 950, 400, dashed=True, arrow=False)
d.text(964, 407, "未定の接続", 18, WARN, True)

d.save(sys.argv[1])

"""draw.io ファイルを、同じ場所の同じ名前の SVG に書き出して検査する。

使い方: python3 export.py 図.drawio [...] [--preview 確認用PNGの出力先フォルダ]
必要なもの: Python 3、Google Chrome（または Chromium）、インターネット接続
Chrome が見つからないときは、環境変数 CHROME に実行ファイルの場所を入れる。
"""
import argparse
import base64
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

VIEWER = "https://viewer.diagrams.net/js/viewer-static.min.js"  # draw.io 公式の表示用スクリプト


def find_chrome():
    names = [os.environ.get("CHROME"),
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]
    for name in filter(None, names):
        found = shutil.which(name)
        if found:
            return found
    raise SystemExit("Chrome が見つかりません。環境変数 CHROME に場所を入れてください。")


def run_chrome(chrome, tmp, *args):
    return subprocess.run(
        [chrome, "--headless", "--disable-gpu", f"--user-data-dir={tmp}/profile", *args],
        capture_output=True, text=True, encoding="utf-8", timeout=90)


def check_source(path):
    root = ET.parse(path).getroot()
    model = root.find(".//mxGraphModel")
    if model is None:
        raise SystemExit(f"{path}: 圧縮された形式です。draw.io で「圧縮」をオフにして保存し直してください。")
    if any(c.get("value") and "html=1" in (c.get("style") or "") for c in root.iter("mxCell")):
        raise SystemExit(f"{path}: html=1 の文字があります。「書式付きテキスト」をオフにしてください。")


def export(chrome, tmp, path):
    check_source(path)
    config = html.escape(json.dumps(
        {"xml": path.read_text(encoding="utf-8"), "toolbar": "", "nav": False, "resize": False}), quote=True)
    page = pathlib.Path(tmp) / "page.html"
    page.write_text(f"""<meta charset="utf-8"><div id="g" data-mxgraph="{config}"></div><pre id="out"></pre>
<script src="{VIEWER}"></script><script>
GraphViewer.createViewerForElement(document.getElementById("g"), function (v) {{
  var s = new XMLSerializer().serializeToString(v.graph.getSvg("#ffffff", 1, 0, false, null, true));
  document.getElementById("out").textContent = "SVGSTART" + btoa(unescape(encodeURIComponent(s))) + "SVGEND";
}});</script>""", encoding="utf-8")
    dom = run_chrome(chrome, tmp, "--virtual-time-budget=15000", "--dump-dom", page.as_uri()).stdout
    found = re.search("SVGSTART([A-Za-z0-9+/=]+)SVGEND", dom)
    if not found:
        raise SystemExit(f"{path}: SVG を取り出せませんでした。インターネット接続を確認してください。")
    svg = base64.b64decode(found[1]).decode("utf-8")
    # 明暗の自動切り替え色は、取り込み先で色が消えることがあるので、明るいほうに固定する
    color = r"(rgb\([^)]*\)|#\w+)"
    svg = re.sub(rf"light-dark\({color}, {color}\)", r"\1", svg)
    ET.fromstring(svg)
    for bad in ("light-dark", "foreignObject"):
        if bad in svg:
            raise SystemExit(f"{path}: SVG に {bad} が残っています。ほかのツールで表示が崩れます。")
    out = path.with_suffix(".svg")
    out.write_text(svg, encoding="utf-8")
    print(out)
    return out


def preview(chrome, tmp, svg, folder):
    root = ET.parse(svg).getroot()
    size = [int(float(re.match(r"[\d.]+", root.get(k))[0])) + 20 for k in ("width", "height")]
    png = folder.resolve() / f"{svg.stem}.png"
    run_chrome(chrome, tmp, "--hide-scrollbars", f"--window-size={size[0]},{size[1]}",
               f"--screenshot={png}", svg.resolve().as_uri())
    if not png.exists():
        raise SystemExit(f"{svg}: 確認用の PNG を作れませんでした。")
    print(png)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=pathlib.Path)
    ap.add_argument("--preview", type=pathlib.Path)
    a = ap.parse_args()
    chrome = find_chrome()
    if a.preview:
        a.preview.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        for f in a.files:
            svg = export(chrome, tmp, f)
            if a.preview:
                preview(chrome, tmp, svg, a.preview)

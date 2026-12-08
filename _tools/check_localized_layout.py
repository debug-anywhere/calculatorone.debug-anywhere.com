#!/usr/bin/env python3
"""Measure locale layouts and exercise the language picker in headless Chrome."""

import functools
import http.server
import json
import os
import pathlib
import re
import subprocess
import tempfile
import threading
from xml.etree import ElementTree

from render_locales import LOCALES

root = pathlib.Path(__file__).resolve().parents[1]
paths = [node.text.split(".com",1)[1] for node in ElementTree.parse(root / "sitemap.xml").findall(".//{*}loc") if not node.text.endswith(".html")]
chrome = os.environ.get("PRIVELA_CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
script = """
<script>
window.addEventListener('load', () => {
 const rows = [];
 for (const frame of document.querySelectorAll('iframe')) {
   const doc = frame.contentDocument;
   const h = doc.querySelector('h1');
   const summary = doc.querySelector('.locale-picker summary');
   const picker = summary.parentElement;
   const actions = doc.querySelector('.hero .actions');
   const nav = doc.querySelector('.site-header');
   const view = frame.contentWindow;
   const bounds = node => node.getBoundingClientRect();
   const closed = !picker.open;
   summary.click();
   const options = picker.querySelector('nav');
   rows.push({
     path: frame.getAttribute('src'), width: frame.clientWidth,
     expectedHeight: frame.clientHeight, actual: view.innerWidth,
     direction: view.getComputedStyle(doc.body).direction,
     overflow: doc.documentElement.scrollWidth - doc.documentElement.clientWidth,
     headingLeft: bounds(h).left, headingRight: bounds(h).right,
     actionBottom: actions ? bounds(actions).bottom : 0,
     heroBottom: actions ? bounds(doc.querySelector('.hero')).bottom : 0,
     headerHeight: bounds(nav).height,
     pickerLeft: bounds(options).left, pickerRight: bounds(options).right,
     pickerHeight: bounds(options).height, toggleHeight: bounds(summary).height,
     menuLinks: options.querySelectorAll('a').length,
     menuBehavior: closed && picker.open
   });
   summary.click();
   rows.at(-1).menuBehavior &&= !picker.open;
 }
 document.querySelector('#metrics').textContent = JSON.stringify(rows);
});
</script>"""
with tempfile.TemporaryDirectory(prefix="privela-site-locales-qa-") as folder:
    qa = pathlib.Path(folder)
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def translate_path(self, path):
            if path.split("?", 1)[0] == "/locale-qa":
                return str(qa / "test.html")
            return super().translate_path(path)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(root))) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        failures = []
        for width, height in [(320, 700), (390, 844), (768, 1024), (1024, 768), (1280, 800)]:
            frames = [f'<iframe src="{path}" style="width:{width}px;height:{height}px;border:0"></iframe>' for path in paths]
            (qa / "test.html").write_text("<!doctype html><pre id='metrics'></pre>" + "".join(frames) + script)
            dom = subprocess.run([chrome, "--headless", "--no-first-run", "--disable-background-networking", "--disable-gpu", f"--user-data-dir={qa / 'profile'}", "--virtual-time-budget=8000", "--dump-dom", f"http://127.0.0.1:{server.server_port}/locale-qa?viewport={width}x{height}"], capture_output=True, text=True, check=True, timeout=35).stdout
            rows = json.loads(re.search(r'<pre id="metrics">(.*?)</pre>', dom).group(1))
            assert len(rows) == len(paths)
            assert all(row["width"] == width and row["expectedHeight"] == height for row in rows), (width, height)
            for row in rows:
                rtl = row["path"].startswith(("/ar-eg/", "/ar-sa/"))
                checks = {
                    "direction": row["direction"] == ("rtl" if rtl else "ltr"),
                    "horizontal fit": row["overflow"] == 0 and row["actual"] == width and 0 <= row["headingLeft"] < row["headingRight"] <= width,
                    "header": row["headerHeight"] <= 76,
                    "picker": row["menuBehavior"] and row["menuLinks"] == len(LOCALES) and 0 <= row["pickerLeft"] < row["pickerRight"] <= width and row["pickerHeight"] >= 220 and row["toggleHeight"] >= 44,
                    "hero": row["actionBottom"] == 0 or row["actionBottom"] < row["heroBottom"] + 1,
                }
                failed = [name for name, passed in checks.items() if not passed]
                if failed:
                    failures.append((failed, row))
            print(f"{width}×{height}: {len(rows)} layouts checked")
        for failure in failures[:15]:
            print(failure)
        assert not failures, f"{len(failures)} layouts failed"

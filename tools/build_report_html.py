"""Build a print-ready HTML for FINAL_REPORT.md, styled like the original report PDF.

Usage: py build_html2.py <FINAL_REPORT.md> <out.html> <stamp> <stamp_long>
"""
import html
import re
import sys
from pathlib import Path

from markdown_it import MarkdownIt

source, output, stamp, stamp_long = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
docs = source.parent
text = source.read_text(encoding="utf-8")

title = f"Note Sharing App — Final Report {stamp}"
if "# Note Sharing App\n" not in text or "### Semester project report\n" not in text:
    sys.exit("Report heading not found; update build_html2.py")
text = text.replace("# Note Sharing App\n", "# Note Sharing App\n", 1)
text = text.replace(
    "### Semester project report\n",
    f'<p class="subtitle">Semester project report — Final Report {stamp}</p>\n\n'
    f'<p class="version">Report version <strong>{stamp}</strong> — generated {stamp_long}.</p>\n',
    1,
)

body = MarkdownIt("commonmark", {"html": True}).enable("table").render(text)

# Usable figure box on A4 with the margins below (mm).
BOX_W, BOX_H = 178.0, 180.0
PX_TO_MM = 25.4 / 96


def inline_svg(match):
    svg = (docs / match.group(1)).read_text(encoding="utf-8")
    w, h = (float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    scale = min(BOX_W / (w * PX_TO_MM), BOX_H / (h * PX_TO_MM), 1.6)
    width_mm, height_mm = w * PX_TO_MM * scale, h * PX_TO_MM * scale
    svg = re.sub(r'\s(width|height)="[^"]*"', "", svg, count=2)
    svg = re.sub(r'style="width:[^;"]*;height:[^;"]*;', 'style="', svg, count=1)
    svg = svg.replace("<svg ", f'<svg width="{width_mm:.1f}mm" height="{height_mm:.1f}mm" ', 1)
    return f"<figure>{svg}</figure>"


body = re.sub(r'<p><img src="([^"]+\.svg)" alt="[^"]*" ?/?></p>', inline_svg, body)
# Figure headings get their own class so each diagram starts on a fresh page.
body = re.sub(r"<h3>(Figure \d+\.)", r'<h3 class="figure">\1', body)

TEAL = "#17695a"
NAVY = "#15283a"
page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>
@page {{
  size: A4;
  margin: 22mm 16mm 20mm 16mm;
  @top-left {{
    content: "SOFTWARE ENGINEERING  /  SEMESTER TEAM PROJECT";
    font: 700 7.5pt Arial, Helvetica, sans-serif; letter-spacing: .04em; color: #4a5866;
    vertical-align: bottom; padding-bottom: 3mm; border-bottom: .6pt solid {TEAL};
  }}
  @top-right {{ content: ""; border-bottom: .6pt solid {TEAL}; vertical-align: bottom; padding-bottom: 3mm; }}
  @bottom-left {{
    content: "Note Sharing App  /  Final Report {stamp}";
    font: 7.5pt Arial, Helvetica, sans-serif; color: #4a5866; vertical-align: top; padding-top: 4mm;
  }}
  @bottom-right {{
    content: counter(page);
    font: 7.5pt Arial, Helvetica, sans-serif; color: #4a5866; vertical-align: top; padding-top: 4mm;
  }}
}}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 9.6pt; line-height: 1.45; color: #1f2a33; margin: 0; }}
h1 {{ font-size: 32pt; line-height: 1.1; color: {NAVY}; margin: 2mm 0 3mm; font-weight: 700; }}
.subtitle {{ font-size: 11.5pt; font-weight: 700; color: {TEAL}; margin: 0 0 1.5mm; }}
.version {{ margin: 0 0 2mm; color: #4a5866; }}
h2 {{ font-size: 17pt; color: {NAVY}; margin: 7mm 0 2.5mm; font-weight: 700; break-after: avoid; }}
h3 {{ font-size: 11pt; color: {TEAL}; margin: 5mm 0 2mm; font-weight: 700; break-after: avoid; }}
h3.figure {{ break-before: page; font-size: 12pt; }}
h2 + h3.figure {{ break-before: auto; }}
h2.uml, h2.arch {{ break-before: page; margin-top: 0; }}
p {{ margin: 0 0 2.6mm; }}
ul, ol {{ margin: 0 0 2.6mm; padding-left: 6mm; }}
li {{ margin-bottom: 1mm; }}
table {{ border-collapse: collapse; width: 100%; margin: 2mm 0 4mm; font-size: 8.2pt; line-height: 1.35; }}
th {{ background: {TEAL}; color: #fff; font-weight: 700; text-align: left; padding: 2.2mm 2.4mm; }}
td {{ padding: 2mm 2.4mm; vertical-align: top; border: 0; }}
tbody tr:nth-child(odd) td {{ background: #edf4f2; }}
tr {{ break-inside: avoid; }}
code {{ font-family: Consolas, "Courier New", monospace; font-size: 8.4pt; color: #1c3d52; }}
th code {{ color: #fff; }}
strong {{ color: {NAVY}; }}
em {{ color: #34495a; }}
figure {{ margin: 3mm 0 4mm; text-align: center; break-inside: avoid; }}
figure + p {{ color: #3c5566; }}
</style></head><body>
{body}
</body></html>"""
page = page.replace("<h2>4. UML models</h2>", '<h2 class="uml">4. UML models</h2>', 1)
page = page.replace("<h2>5. Architecture", '<h2 class="arch">5. Architecture', 1)
output.write_text(page, encoding="utf-8")
print(f"wrote {output} ({len(page)} chars)")

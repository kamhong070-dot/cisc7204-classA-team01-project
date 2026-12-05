"""Build the Proposal-aligned, fully offline interactive HTML dashboard."""
from pathlib import Path
import base64
import re
import plotly

ROOT = Path(__file__).resolve().parent
template = (ROOT / "standalone_template.html").read_text(encoding="utf-8")
plotly_js = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
parts = {
    "__STYLE__": (ROOT / "standalone.css").read_text(encoding="utf-8"),
    "__PLOTLY__": plotly_js.read_text(encoding="utf-8"),
    "__DATA__": (ROOT / "data" / "dashboard.json").read_text(encoding="utf-8"),
    "__APP__": (ROOT / "standalone_app.js").read_text(encoding="utf-8"),
}
for marker, content in parts.items():
    template = template.replace(marker, content.replace("</script", "<\\/script"))
embedded = 0
def inline_figure(match):
    global embedded
    figure = ROOT / match.group(1)
    embedded += 1
    return 'src="data:image/png;base64,' + base64.b64encode(figure.read_bytes()).decode("ascii") + '"'
template = re.sub(r'src="(model_figures/[^" ]+\.png)"', inline_figure, template)
assert embedded == 8, f"Expected 8 modeling figures, got {embedded}"
output = ROOT / "dashboard.html"
output.write_text(template, encoding="utf-8")
print(f"Wrote {output} ({output.stat().st_size:,} bytes)")

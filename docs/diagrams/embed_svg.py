"""Inline every local <image xlink:href="/abs/path.png"> in a Graphviz SVG as a
base64 data URI, so the SVG is self-contained (GitHub Pages / Docusaurus serve it
with no local-path leak). Idempotent. Run as the last build step.

    python embed_svg.py ../../website/static/img/architecture/ktayl_is_container.svg
"""

import base64
import mimetypes
import re
import sys
from pathlib import Path


def embed(svg_path: Path) -> int:
    text = svg_path.read_text()
    pattern = re.compile(r'xlink:href="(/[^"]+\.(?:png|jpg|jpeg))"')

    def repl(m: re.Match) -> str:
        p = Path(m.group(1))
        if not p.exists():
            return m.group(0)
        mime = mimetypes.guess_type(str(p))[0] or "image/png"
        data = base64.b64encode(p.read_bytes()).decode("ascii")
        return f'xlink:href="data:{mime};base64,{data}"'

    new, n = pattern.subn(repl, text)
    svg_path.write_text(new)
    return n


if __name__ == "__main__":
    target = Path(sys.argv[1])
    count = embed(target)
    leaks = target.read_text().count("/Users/")
    print(f"embedded {count} images; remaining local-path leaks: {leaks}")
    sys.exit(1 if leaks else 0)

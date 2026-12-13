"""Compile a self-contained route explorer from the local data files."""
import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from .graph import build, rows, ROOT, STYLE
from .retrieve import Request, search


def cases(graph, styles):
    # Row numbers are one-based CSV data records, excluding the header.
    if styles[339]["input"] != styles[612]["input"]:
        raise ValueError("The selected conference and beach profiles no longer match.")
    specs = [(613, "beach", "sandals", "brown"), (405, "conference", "sandals", "brown"),
             (340, "conference", "oxfords", "black")]
    result = []
    for row, event, kind, color in specs:
        match = search(graph, Request(event, kind, color), 1)[0]
        if match["source"][0] != row:
            raise ValueError("Trace no longer matches the selected CSV record.")
        result.append(match)
    if result[0]["product"] != result[1]["product"]:
        raise ValueError("The two paths should converge on the same catalog entry.")
    return result


def artwork(traces):
    """Vector schematic. The first hop of A is an invalid transfer, shown dashed."""
    red, blue, green = "#bf361f", "#1848c1", "#00755a"
    parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 516" width="1120" height="516" role="img" aria-labelledby="mt md">
<title id="mt">Three paths through a fashion knowledge graph</title>
<desc id="md">A shared description takes a conference request to a beach passage. An independent conference request supports the same sandals. A third route leads to Oxfords.</desc>
<defs><pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="4" cy="4" r="1.05" fill="#d6d8d3"/></pattern></defs>
<rect width="1120" height="516" fill="#fafaf5"/>
<rect y="95" width="1120" height="360" fill="url(#dots)"/>
<g font-family="Arial, sans-serif" fill="#171c22">
<rect x="28" y="21" width="49" height="49" rx="24.5" fill="#171c22"/>
<path d="M41 36H64M53 36V56" stroke="white" stroke-width="6" fill="none"/>
<text x="91" y="54" font-size="31" font-weight="bold" letter-spacing="-1">Threadline</text>
<text x="1090" y="52" text-anchor="end" font-size="18" letter-spacing="2" font-weight="bold">FASHION GRAPH   /   01</text>
<path d="M0 89H1120M0 455H1120" stroke="#171c22" stroke-width="2"/>
<g font-weight="bold" fill="#4b5359" font-size="15" letter-spacing="1.8"><text x="30" y="122">OCCASION</text><text x="325" y="122">JOIN</text><text x="580" y="122">SOURCE</text><text x="880" y="122">CATALOG MATCH</text></g>
''']
    def text(x,y,s,size=19,fill="#171c22",weight=700,anchor="middle"):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>')
    def stop(x,y,color):
        parts.append(f'<circle cx="{x}" cy="{y}" r="10" stroke="{color}" stroke-width="6" fill="#fff"/>')
    def line(path,color,dash=""):
        parts.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{dash or "none"}"/>')
    routes = [
        ("A", red, 190, "Shared profile", "Beach · 613", "M106 289H162Q180 289 192 273L250 206Q264 190 282 190H345", "M345 190H735Q753 190 765 202L790 227Q802 239 820 239H852"),
        ("B", blue, 289, "Request 405", "Conference · 405", "M106 289H345","M345 289H735Q753 289 765 277L790 251Q802 239 820 239H852"),
        ("C", green, 389, "Request 340", "Conference · 340", "M106 289H162Q180 289 192 305L250 373Q264 389 282 389H345", "M345 389H852")]
    for letter,color,y,join,source,left,right in routes:
        parts.append(f'<g data-route="{letter}">')
        line(left,color)
        line(right,color,"9 12" if letter=="A" else "")
        stop(345,y,color)
        stop(620,y,color)
        text(345,y-20,join,20)
        text(620,y-20,source,20)
        parts.append(f'<circle cx="481" cy="{y}" r="17" fill="{color}"/>')
        text(481,y+6,letter,18,"#fff")
        parts.append('</g>')
    text(106,255,"Conference",22)
    stop(106,289,"#171c22")
    for y,label,item in [(239,"Brown sandals",traces[1]),(389,"Black oxfords",traces[2])]:
        stop(852,y,"#171c22")
        text(880,y-4,label,23,anchor="start")
        text(880,y+23,"ID "+item["product"]["id"],17,"#485364",400,"start")
    for x,color,desc in [(30,red,"A  Crossed context"),(282,blue,"B  Same product, valid source"),(655,green,"C  Original request")]:
        text(x,493,desc,17,color,700,"start")
    text(1088,493,"MP Aghababa, PhD",16,"#485364",400,"end")
    parts.append('</g></svg>')
    return ''.join(parts)


def export(src, out):
    graph, stats = build(src)
    samples = cases(graph, rows(src / STYLE))
    out.mkdir(parents=True, exist_ok=True)
    diagram = artwork(samples)
    (out / "routes.svg").write_text(diagram, encoding="utf-8")
    (out / "audit.json").write_text(json.dumps(stats, indent=2)+"\n", encoding="utf-8")
    # Each typed edge has a count for ordering and the first source row for display.
    for edges in graph["events"].values():
        for edge in edges:
            ev = edge.pop("evidence")
            edge.update(supports=len(ev), source=ev[0])
    graph["cases"] = samples
    payload = json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    page = (ROOT / "design/layout.html").read_text(encoding="utf-8")
    code = (ROOT / "design/routes.js").read_text(encoding="utf-8")
    (out/"threadline.html").write_text(page.replace("__MAP__", diagram).replace("__JS__",code)
                                      .replace("__GRAPH__",payload), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--src", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=ROOT)
    args = parser.parse_args()
    export(args.src, args.out)

import datetime
import html
import json
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path

XML_ROOT = Path("laws-lois-xml/eng")
if not XML_ROOT.exists():
    XML_ROOT = Path("laws-lois-xml")

DIST = Path("dist")
LAWS_DIR = DIST / "laws"


def slugify(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-").lower()
    return s or "statute"


def get_text(elem) -> str:
    if elem is None:
        return ""
    return " ".join("".join(elem.itertext()).split())


def find_first_text(root, tags) -> str:
    for tag in tags:
        el = root.find(f".//{tag}")
        if el is not None:
            txt = get_text(el)
            if txt:
                return txt
    return ""


def parse_xml_file(path: Path, kind: str):
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except Exception:
        return None

    short_title = find_first_text(root, ["ShortTitle", "TitleText"]) or path.stem
    long_title = find_first_text(root, ["LongTitle"])
    citation = find_first_text(root, ["ConsolidatedNumber", "Chapter", "InstrumentNumber"])
    current_to = root.attrib.get("lims:inforce-start-date", "") or find_first_text(
        root, ["ConsolidationDate"]
    )
    last_amended = find_first_text(root, ["LastAmendedDate"])

    sections = []
    for sec in root.findall(".//Section"):
        label = find_first_text(sec, ["Label"])
        marginal = find_first_text(sec, ["MarginalNote"])
        body_parts = []
        for child in sec:
            tag = child.tag.split("}")[-1]
            if tag in ("Label", "MarginalNote", "HistoricalNote"):
                continue
            txt = get_text(child)
            if txt:
                body_parts.append(txt)
        body = "\n".join(body_parts).strip()
        if label or marginal or body:
            sections.append(
                {
                    "label": label or "—",
                    "marginal": marginal,
                    "body": body,
                }
            )

    if not sections:
        full_text = get_text(root)
        if full_text:
            sections.append({"label": "Full Text", "marginal": "", "body": full_text[:20000]})

    return {
        "id": slugify(f"{kind}-{path.stem}"),
        "kind": kind,
        "title": short_title,
        "long_title": long_title,
        "citation": citation or path.stem,
        "current_to": current_to or "See Justice Canada",
        "last_amended": last_amended or "—",
        "sections": sections,
    }


def render_law_page(law: dict) -> str:
    sections_html = []
    for sec in law["sections"]:
        sec_id = slugify(f"sec-{sec['label']}")
        marginal_html = (
            f'<h3 class="text-base font-semibold text-slate-900">{html.escape(sec["marginal"])}</h3>'
            if sec["marginal"]
            else ""
        )
        paragraphs = "".join(
            f'<p class="text-sm text-slate-700 leading-relaxed mt-2">{html.escape(p)}</p>'
            for p in sec["body"].split("\n")
            if p.strip()
        )
        sections_html.append(
            f"""
            <article id="{sec_id}" class="py-5 border-b border-slate-200">
              <div class="flex items-center gap-2.5 flex-wrap">
                <span class="px-2 py-0.5 rounded bg-slate-900 text-white text-xs font-mono font-bold">s. {html.escape(sec["label"])}</span>
                {marginal_html}
              </div>
              {paragraphs}
            </article>"""
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(law["title"])} — Canada Statute Explorer</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen">
  <header class="bg-slate-900 text-white border-b border-slate-800">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between gap-3">
      <a href="../index.html" class="text-sm font-semibold text-slate-200 hover:text-white">&larr; Back to All Statutes</a>
      <span class="text-xs px-2.5 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700">{html.escape(law["kind"])}</span>
    </div>
  </header>
  <main class="max-w-4xl mx-auto px-4 sm:px-6 py-8" data-pagefind-body>
    <div class="bg-white rounded-xl border border-slate-200 shadow-sm p-6 sm:p-8">
      <p class="text-xs font-mono text-red-700 font-semibold" data-pagefind-meta="citation">{html.escape(law["citation"])}</p>
      <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 mt-1" data-pagefind-meta="title">{html.escape(law["title"])}</h1>
      <p class="text-sm text-slate-500 mt-1">{html.escape(law["long_title"])}</p>
      <div class="mt-4 flex flex-wrap gap-4 text-xs text-slate-600 pb-5 border-b border-slate-200">
        <span><strong>Current to:</strong> {html.escape(law["current_to"])}</span>
        <span><strong>Last amended:</strong> {html.escape(law["last_amended"])}</span>
        <span><strong>Sections:</strong> {len(law["sections"])}</span>
      </div>
      <div>
        {"".join(sections_html)}
      </div>
    </div>
  </main>
</body>
</html>"""


def render_index(laws: list, built_at: str) -> str:
    laws_json = json.dumps(
        [
            {
                "id": l["id"],
                "kind": l["kind"],
                "title": l["title"],
                "citation": l["citation"],
                "current_to": l["current_to"],
                "last_amended": l["last_amended"],
                "sections": len(l["sections"]),
            }
            for l in laws
        ]
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Canadian Federal Statute Law</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <link href="./pagefind/pagefind-ui.css" rel="stylesheet" />
  <script src="./pagefind/pagefind-ui.js"></script>
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen">
  <header class="bg-slate-900 text-white border-b border-slate-800">
    <div class="max-w-5xl mx-auto px-4 sm:px-6 py-6 flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">Canadian Federal Statute Law</h1>
        <p class="text-xs text-slate-400 mt-1">Consolidated Acts &amp; Regulations sourced from Justice Canada · Last built {html.escape(built_at)}</p>
      </div>
      <span class="text-xs font-medium px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
        {len(laws)} Consolidated Instruments
      </span>
    </div>
  </header>

  <main class="max-w-5xl mx-auto px-4 sm:px-6 py-6 space-y-6">
    <section class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
      <h2 class="text-sm font-semibold text-slate-800 mb-2">Full-Text Search Across All Statutes</h2>
      <div id="search"></div>
    </section>

    <section class="space-y-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <input id="titleFilter" type="search" placeholder="Filter directory by title or citation..."
          class="flex-1 min-w-[220px] px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-red-500" />
        <select id="kindFilter" class="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm">
          <option value="All">All Types</option>
          <option value="Act">Acts Only</option>
          <option value="Regulation">Regulations Only</option>
        </select>
      </div>
      <div id="directory" class="grid grid-cols-1 md:grid-cols-2 gap-3"></div>
    </section>
  </main>

  <script>
    window.addEventListener('DOMContentLoaded', () => {{
      if (window.PagefindUI) {{
        new PagefindUI({{ element: '#search', showSubResults: true }});
      }}
    }});

    const LAWS = {laws_json};
    const dirEl = document.getElementById('directory');
    const titleInput = document.getElementById('titleFilter');
    const kindSelect = document.getElementById('kindFilter');

    function renderDirectory() {{
      const q = titleInput.value.trim().toLowerCase();
      const kind = kindSelect.value;
      const filtered = LAWS.filter(l => {{
        if (kind !== 'All' && l.kind !== kind) return false;
        if (!q) return true;
        return l.title.toLowerCase().includes(q) || l.citation.toLowerCase().includes(q);
      }}).slice(0, 120);

      dirEl.innerHTML = filtered.map(l => `
        <a href="./laws/${{l.id}}.html" class="block p-4 bg-white rounded-xl border border-slate-200 hover:border-red-500 transition shadow-sm">
          <div class="flex items-start justify-between gap-2">
            <h3 class="text-sm font-bold text-slate-900">${{l.title}}</h3>
            <span class="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 shrink-0">${{l.kind}}</span>
          </div>
          <p class="text-xs font-mono text-slate-500 mt-1">${{l.citation}}</p>
          <p class="text-[11px] text-slate-500 mt-2">Current to: ${{l.current_to}} · ${{l.sections}} sections</p>
        </a>
      `).join('');
    }}

    titleInput.addEventListener('input', renderDirectory);
    kindSelect.addEventListener('change', renderDirectory);
    renderDirectory();
  </script>
</body>
</html>"""


def main():
    LAWS_DIR.mkdir(parents=True, exist_ok=True)
    laws = []
    limit = int(os.environ.get("LIMIT_ACTS", "0"))

    for kind, folder in [("Act", "acts"), ("Regulation", "regulations")]:
        search_dir = XML_ROOT / folder
        if not search_dir.exists():
            continue
        for xml_file in sorted(search_dir.glob("*.xml")):
            parsed = parse_xml_file(xml_file, kind)
            if parsed:
                laws.append(parsed)
                (LAWS_DIR / f"{parsed['id']}.html").write_text(
                    render_law_page(parsed), encoding="utf-8"
                )
            if limit and len(laws) >= limit:
                break
        if limit and len(laws) >= limit:
            break

    built_at = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    (DIST / "index.html").write_text(render_index(laws, built_at), encoding="utf-8")
    print(f"Generated {len(laws)} statutory pages in {DIST}")


if __name__ == "__main__":
    main()

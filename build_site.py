import datetime
import html
import json
import os
import re
from pathlib import Path

DIST = Path("dist")
LAWS_DIR = DIST / "laws"

JURISDICTION_NAMES = {
    "FED": "Federal (Canada)",
    "AB": "Alberta",
    "BC": "British Columbia",
    "MB": "Manitoba",
    "NB": "New Brunswick",
    "NL": "Newfoundland and Labrador",
    "NS": "Nova Scotia",
    "NT": "Northwest Territories",
    "NU": "Nunavut",
    "ON": "Ontario",
    "PE": "Prince Edward Island",
    "QC": "Quebec",
    "SK": "Saskatchewan",
    "YT": "Yukon",
}


def slugify(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip()).strip("-").lower()
    return s[:90] or "statute"


def pick_first(row: dict, keys: tuple, default: str = "") -> str:
    for k in keys:
        val = row.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return default


def parse_dataset_code(code: str):
    parts = (code or "").upper().split("-")
    kind = "Regulation" if "REGULATION" in (code or "").upper() else "Act"
    jur_code = parts[-1] if len(parts) > 1 else "FED"
    jur_name = JURISDICTION_NAMES.get(jur_code, jur_code)
    return kind, jur_code, jur_name


# Pagefind holds the whole search index in memory while building it. Indexing the
# full text of every statute (~1 GB) exhausts the build machine's memory, so only
# the first INDEX_CHARS characters of each statute are made searchable. Every page
# still displays its complete text. Set INDEX_CHARS=0 to index everything.
INDEX_CHARS = int(os.environ.get("INDEX_CHARS", "1000"))


def render_law_page(item: dict, body_text: str) -> str:
    parts = []
    budget = INDEX_CHARS if INDEX_CHARS > 0 else None
    for p in body_text.split("\n\n"):
        if not p.strip():
            continue
        if budget is None or len(p) <= budget:
            inner = html.escape(p)
            if budget is not None:
                budget -= len(p)
        elif budget == 0:
            inner = f'<span data-pagefind-ignore="all">{html.escape(p)}</span>'
        else:
            # Split mid-paragraph at the nearest whitespace so a word isn't cut in half.
            cut = p.rfind(" ", 0, budget)
            cut = cut if cut > 0 else budget
            inner = f'{html.escape(p[:cut])}<span data-pagefind-ignore="all">{html.escape(p[cut:])}</span>'
            budget = 0
        parts.append(
            f'<p class="text-sm text-slate-700 leading-relaxed mt-2.5 whitespace-pre-line">{inner}</p>'
        )
    paragraphs = "".join(parts)
    source_link = (
        f'<a href="{html.escape(item["source_url"])}" target="_blank" rel="noopener noreferrer" '
        f'class="inline-flex items-center gap-1 text-xs font-semibold text-red-600 hover:text-red-700">Official Source &nearr;</a>'
        if item["source_url"]
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(item["title"])} — Canadian Statute Law</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen">
  <header class="bg-slate-900 text-white border-b border-slate-800">
    <div class="max-w-4xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between gap-3">
      <a href="../index.html" class="text-sm font-semibold text-slate-200 hover:text-white">&larr; Back to All Statutes</a>
      <div class="flex items-center gap-2">
        <span class="text-xs px-2.5 py-1 rounded-full bg-slate-800 text-slate-300 border border-slate-700" data-pagefind-filter="jurisdiction">{html.escape(item["jurisdiction"])}</span>
        <span class="text-xs px-2.5 py-1 rounded-full bg-red-600/20 text-red-200 border border-red-500/30" data-pagefind-filter="type">{html.escape(item["kind"])}</span>
      </div>
    </div>
  </header>
  <main class="max-w-4xl mx-auto px-4 sm:px-6 py-8" data-pagefind-body>
    <article class="bg-white rounded-xl border border-slate-200 shadow-sm p-6 sm:p-8">
      <p class="text-xs font-mono text-red-700 font-semibold" data-pagefind-meta="citation">{html.escape(item["citation"])}</p>
      <h1 class="text-2xl sm:text-3xl font-bold text-slate-900 mt-1" data-pagefind-meta="title">{html.escape(item["title"])}</h1>
      <div class="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600 pb-5 border-b border-slate-200">
        <span><strong>Jurisdiction:</strong> {html.escape(item["jurisdiction"])} · <strong>Type:</strong> {html.escape(item["kind"])}</span>
        {source_link}
      </div>
      <div class="mt-4">
        {paragraphs}
      </div>
    </article>
  </main>
</body>
</html>"""


def render_index(items: list, jurisdictions: list, built_at: str) -> str:
    items_json = json.dumps(items)
    jur_options = "".join(
        f'<option value="{html.escape(j)}">{html.escape(j)}</option>'
        for j in sorted(jurisdictions)
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Canadian Statute Law — Federal, Provincial &amp; Territorial</title>
  <script src="https://cdn.tailwindcss.com/3.4.17"></script>
  <link href="./pagefind/pagefind-ui.css" rel="stylesheet" />
  <script src="./pagefind/pagefind-ui.js"></script>
</head>
<body class="bg-slate-50 text-slate-900 min-h-screen">
  <header class="bg-slate-900 text-white border-b border-slate-800">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 py-6 flex flex-wrap items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">Canadian Statute Law</h1>
        <p class="text-xs text-slate-400 mt-1">Federal, Provincial &amp; Territorial Acts &amp; Regulations (A2AJ Open Corpus) · Last built {html.escape(built_at)}</p>
      </div>
      <span class="text-xs font-medium px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
        {len(items):,} Laws &amp; Regulations
      </span>
    </div>
  </header>

  <main class="max-w-6xl mx-auto px-4 sm:px-6 py-6 space-y-6">
    <section class="bg-white rounded-xl border border-slate-200 p-4 sm:p-5 shadow-sm">
      <h2 class="text-sm font-semibold text-slate-800 mb-2">Full-Text Search Across All Statutes</h2>
      <div id="search"></div>
    </section>

    <section class="space-y-3">
      <div class="flex flex-wrap items-center gap-3">
        <input id="titleFilter" type="search" placeholder="Filter directory by title or citation..."
          class="flex-1 min-w-[220px] px-3.5 py-2 rounded-lg border border-slate-300 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-red-500" />
        <select id="jurFilter" class="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm">
          <option value="All">All Jurisdictions</option>
          {jur_options}
        </select>
        <select id="kindFilter" class="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm">
          <option value="All">All Types</option>
          <option value="Act">Acts Only</option>
          <option value="Regulation">Regulations Only</option>
        </select>
      </div>
      <p id="dirCount" class="text-xs text-slate-500"></p>
      <div id="directory" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3"></div>
    </section>
  </main>

  <script>
    window.addEventListener('DOMContentLoaded', () => {{
      if (window.PagefindUI) {{
        new PagefindUI({{ element: '#search', showSubResults: true }});
      }}
    }});

    const LAWS = {items_json};
    const dirEl = document.getElementById('directory');
    const countEl = document.getElementById('dirCount');
    const titleInput = document.getElementById('titleFilter');
    const jurSelect = document.getElementById('jurFilter');
    const kindSelect = document.getElementById('kindFilter');

    function renderDirectory() {{
      const q = titleInput.value.trim().toLowerCase();
      const jur = jurSelect.value;
      const kind = kindSelect.value;
      const filtered = LAWS.filter(l => {{
        if (jur !== 'All' && l.jurisdiction !== jur) return false;
        if (kind !== 'All' && l.kind !== kind) return false;
        if (!q) return true;
        return l.title.toLowerCase().includes(q) || l.citation.toLowerCase().includes(q);
      }});
      const shown = filtered.slice(0, 120);
      countEl.textContent = `Showing ${{shown.length}} of ${{filtered.length.toLocaleString()}} matching instruments`;

      dirEl.innerHTML = shown.map(l => `
        <a href="./laws/${{l.id}}.html" class="block p-4 bg-white rounded-xl border border-slate-200 hover:border-red-500 transition shadow-sm">
          <div class="flex items-start justify-between gap-2">
            <h3 class="text-sm font-bold text-slate-900 line-clamp-2">${{l.title}}</h3>
            <span class="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 shrink-0">${{l.kind}}</span>
          </div>
          <p class="text-xs font-mono text-slate-500 mt-1 truncate">${{l.citation}}</p>
          <p class="text-[11px] text-slate-500 mt-2">${{l.jurisdiction}}</p>
        </a>
      `).join('');
    }}

    titleInput.addEventListener('input', renderDirectory);
    jurSelect.addEventListener('change', renderDirectory);
    kindSelect.addEventListener('change', renderDirectory);
    renderDirectory();
  </script>
</body>
</html>"""


def iter_rows():
    if os.environ.get("MOCK_JSONL"):
        with open(os.environ["MOCK_JSONL"], encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    yield json.loads(line)
        return

    from datasets import load_dataset
    from huggingface_hub import HfApi

    api = HfApi()
    repo_files = api.list_repo_files("a2aj/canadian-laws", repo_type="dataset")
    data_dirs = sorted(
        {
            f.split("/")[0]
            for f in repo_files
            if "/" in f and f.endswith(".parquet") and ("LEGISLATION-" in f or "REGULATIONS-" in f)
        }
    )
    print(f"Found {len(data_dirs)} jurisdiction folders: {', '.join(data_dirs)}")

    for data_dir in data_dirs:
        print(f"Loading {data_dir}...")
        ds = load_dataset("a2aj/canadian-laws", data_dir=data_dir, split="train", streaming=True)
        for row in ds:
            yield row


def main():
    LAWS_DIR.mkdir(parents=True, exist_ok=True)
    items = []
    jurisdictions = set()
    seen_ids = set()
    limit = int(os.environ.get("LIMIT_LAWS", "0"))

    for idx, row in enumerate(iter_rows()):
        dataset_code = pick_first(row, ("dataset",), "LEGISLATION-FED")
        kind, jur_code, jur_name = parse_dataset_code(dataset_code)
        title = pick_first(row, ("name_en", "title_en", "name_fr", "title_fr", "citation_en"), f"Statute {idx+1}")
        citation = pick_first(row, ("citation_en", "citation_fr", "citation"), dataset_code)
        body = pick_first(
            row,
            ("unofficial_text_en", "text_en", "full_text_en", "unofficial_text_fr", "text_fr", "text"),
            "",
        )
        if not body:
            continue

        source_url = pick_first(row, ("upstream_url_en", "url_en", "upstream_url_fr", "url"), "")
        base_id = slugify(f"{jur_code}-{citation}-{title[:40]}")
        law_id = base_id
        suffix = 1
        while law_id in seen_ids:
            suffix += 1
            law_id = f"{base_id}-{suffix}"
        seen_ids.add(law_id)

        item = {
            "id": law_id,
            "kind": kind,
            "jurisdiction": jur_name,
            "title": title,
            "citation": citation,
            "source_url": source_url,
        }
        items.append(item)
        jurisdictions.add(jur_name)
        (LAWS_DIR / f"{law_id}.html").write_text(render_law_page(item, body), encoding="utf-8")

        if limit and len(items) >= limit:
            break

    built_at = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    (DIST / "index.html").write_text(render_index(items, list(jurisdictions), built_at), encoding="utf-8")
    print(f"Generated {len(items)} statutory pages across {len(jurisdictions)} jurisdictions.")


if __name__ == "__main__":
    main()

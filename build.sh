#!/usr/bin/env bash
set -euo pipefail

echo "1/3 Fetching official consolidated federal XML from Justice Canada..."
rm -rf laws-lois-xml dist
git clone --depth 1 https://github.com/justicecanada/laws-lois-xml.git laws-lois-xml

echo "2/3 Building static HTML pages..."
python3 build_site.py

echo "3/3 Building Pagefind full-text search index..."
npx -y pagefind --site dist

echo "Build complete!"

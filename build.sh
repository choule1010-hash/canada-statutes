#!/usr/bin/env bash
set -euo pipefail

echo "1/3 Installing Python dependencies..."
pip install --quiet -r requirements.txt

echo "2/3 Downloading & building all Canadian federal, provincial & territorial statutes..."
rm -rf dist
python3 build_site.py

echo "3/3 Building Pagefind full-text search index..."
npx -y pagefind --site dist

echo "Build complete!"

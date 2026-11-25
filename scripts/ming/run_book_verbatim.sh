#!/usr/bin/env bash
# Launch the book-verbatim web app on the Ming books (data/ming/books).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
TOOL="$ROOT/tools/ming/book-verbatim"
cd "$TOOL"
BOOKS_DIR="$ROOT/data/ming/books" exec "$TOOL/.venv/bin/python" server.py

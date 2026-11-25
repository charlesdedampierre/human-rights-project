#!/usr/bin/env bash
# Install the Ming requirements into the repo's .venv and execute the Ming notebooks inside it.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$HERE/../.."
[ -d "$ROOT/.venv" ] || python3 -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/pip" install -q -r "$ROOT/requirements.txt"
"$ROOT/.venv/bin/python" -m ipykernel install --user --name ming --display-name "ming (.venv)" >/dev/null
cd "$ROOT/notebooks/ming"
for nb in rights_from_data.ipynb criteria_ranking.ipynb study1_criteria_propagation.ipynb study2_bounds.ipynb study3_tendency_imputation.ipynb study4_pyramid_test.ipynb study4_materiality.ipynb; do "$ROOT/.venv/bin/jupyter" nbconvert --to notebook --execute --inplace "$nb"; done

# Finding a downloadable version of each Ming primary work

For each work in `data/ming/works/works_to_find.json` (row in the Work sheet, work_id, key, English title,
Chinese title, date), find the text that can be downloaded, download it, and record it as a WorkVersion
(`scripts/datamodel.py`).

## Which version

1. **An English translation** if one can be downloaded in full text (en.wikisource, archive.org with a text file,
   other open sites). Most Ming works have none: do not spend more than two searches on it.
2. Otherwise **the Chinese text** in its original language (Classical Chinese, `lzh`), from zh.wikisource first,
   then archive.org items that carry an OCR text file (`*_djvu.txt`). Check the OCR is real Chinese text, not empty
   or garbage, by looking at a sample.
3. ctext.org: its full texts need a paid key, so do not download from it; if the text is only there, record the
   version with its ctext URL and no file.
4. If nothing can be found, record that (no version).

The Chinese titles in the list were supplied from memory for some works: verify them (Wikisource search, ctext
search `https://api.ctext.org/searchtexts?title=...`, Wikidata) and correct them in your notes.

## How

- Download with the helper, which writes `data/ming/works/texts/<key>__<source>.txt` and prints the file path,
  URL, text length and word count:
  - `.venv/bin/python scripts/ming/download_work_versions.py wikisource zh "<page title>" <key>`
  - `.venv/bin/python scripts/ming/download_work_versions.py archive <identifier> <key>`
  (run from the repo root; for Wikisource search use
  `https://zh.wikisource.org/w/api.php?action=query&list=search&srsearch=<title>&format=json`; for archive.org
  `https://archive.org/advancedsearch.php?q=title:(<title>)&fl[]=identifier&fl[]=title&rows=20&output=json`)
- A huge work (Ming shilu, Ming shi, Da Ming huidian…): if the Wikisource version has more than ~600 subpages,
  download only the parts the articles cite (e.g. 明太祖實錄, 明宣宗實錄, 明神宗實錄) as separate versions and mark
  `coverage` "partial".
- A work that survives only inside a larger one (a letter in collected works, an essay in an anthology): the
  version is the larger work, `coverage` "complete" for the larger text, and say in `edition` which part holds it.
- Stay polite to the servers: no more than ~8 parallel requests.

## Output

One file per work, `data/ming/works/versions/<key>.json`:

```json
{"work_id": "...", "key": "...", "chinese_title_checked": "大明律", "versions": [ {WorkVersion fields} ],
 "chosen_version_id": "<version_id or null>", "notes": "what was searched, why this version"}
```

WorkVersion fields: version_id ("<work_id> | <source>"), work_id, title, language (lzh / zho / eng), script
(traditional / simplified / latin), is_translation, translators ([{"name":..,"role":"translator"}]), edition,
publication_date ({"year":..,"precision":"year"} or null), publisher, source (zh.wikisource / en.wikisource / ctext
/ archive.org / gutenberg / other), url, licence, file_path, coverage (complete / partial / excerpt), text_length,
word_count, retrieved_on ("2026-11-25"). Use the helper's printed numbers for file_path, url, text_length,
word_count. Fill edition / publisher / date from the source page (Wikisource header, archive.org metadata); leave
null rather than guess.

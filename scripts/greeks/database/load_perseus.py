import csv
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import duckdb
from lxml import etree
from tqdm import tqdm

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "greeks")]

from shared.schema import create_table, insert_rows
from database.datamodel_raw import Perseus, PrintedSource, Revision

PERSEUS_DIR = ROOT / "data" / "greeks" / "canonical-greekLit" / "data"
PUBLIC_DOMAIN_TSV = ROOT / "data" / "greeks" / "clean" / "perseus" / "public_domain_translations.tsv"
DB_PATH = ROOT / "data" / "greeks" / "database" / "human_rights.duckdb"
N_WORKERS = 8

HEADER_PATHS_READ = (
    "fileDesc/titleStmt/title",
    "fileDesc/titleStmt/author",
    "fileDesc/titleStmt/editor",
    "fileDesc/titleStmt/sponsor",
    "fileDesc/titleStmt/funder",
    "fileDesc/titleStmt/principal",
    "fileDesc/titleStmt/respStmt",
    "fileDesc/publicationStmt/publisher",
    "fileDesc/publicationStmt/pubPlace",
    "fileDesc/publicationStmt/authority",
    "fileDesc/publicationStmt/idno",
    "fileDesc/publicationStmt/date",
    "fileDesc/publicationStmt/availability",
    "fileDesc/sourceDesc/biblStruct",
    "fileDesc/sourceDesc/listBibl",
    "fileDesc/sourceDesc/bibl",
    "fileDesc/notesStmt",
    "fileDesc/extent",
    "profileDesc/langUsage/language",
    "encodingDesc/refsDecl/cRefPattern",
    "encodingDesc/refsDecl/refState",
    "encodingDesc/p",
    "profileDesc/creation",
    "fileDesc/editionStmt",
    "encodingDesc/editorialDecl",
    "profileDesc/particDesc",
    "profileDesc/textClass/keywords",
    "revisionDesc/change",
)


def local(tag) -> str | None:
    return etree.QName(tag).localname if isinstance(tag, str) else None


def text_of(element) -> str | None:
    if element is None:
        return None
    value = " ".join("".join(element.itertext()).split())
    return value or None


def first(parent, path: str):
    return parent.find("{*}" + path.replace("/", "/{*}")) if parent is not None else None


def every(parent, path: str) -> list:
    return parent.findall("{*}" + path.replace("/", "/{*}")) if parent is not None else []


def read_catalogue() -> dict[str, dict]:
    groupnames = {}
    for cts in PERSEUS_DIR.glob("*/__cts__.xml"):
        root = etree.parse(str(cts)).getroot()
        groupnames[cts.parent.name] = text_of(first(root, "groupname"))
    catalogue = {}
    for cts in PERSEUS_DIR.glob("*/*/__cts__.xml"):
        work = etree.parse(str(cts)).getroot()
        for version in work:
            if local(version.tag) not in ("edition", "translation"):
                continue
            file_id = version.get("urn").split(":")[-1]
            catalogue[file_id] = {
                "work_urn": work.get("urn"),
                "groupname": groupnames.get(cts.parent.parent.name),
                "work_title": text_of(first(work, "title")),
                "work_lang": work.get("{http://www.w3.org/XML/1998/namespace}lang"),
                "version_urn": version.get("urn"),
                "kind": local(version.tag),
                "version_lang": version.get("{http://www.w3.org/XML/1998/namespace}lang"),
                "version_label": text_of(first(version, "label")),
                "version_description": text_of(first(version, "description")),
            }
    return catalogue


def read_printed_source(bibl_struct) -> PrintedSource:
    monogr = first(bibl_struct, "monogr")
    editors = every(monogr, "editor")
    ref = first(bibl_struct, "ref")
    return PrintedSource(
        title=text_of(first(monogr, "title")),
        authors=tuple(filter(None, (text_of(a) for a in every(monogr, "author")))),
        editors=tuple(text_of(e) or "" for e in editors),
        editor_roles=tuple(e.get("role") for e in editors),
        edition=text_of(first(monogr, "edition")),
        publisher=text_of(first(monogr, "imprint/publisher")),
        pub_place=text_of(first(monogr, "imprint/pubPlace")),
        date=text_of(first(monogr, "imprint/date")),
        scope=tuple(" ".join(filter(None, (s.get("unit"), text_of(s)))) for s in every(monogr, "biblScope") + every(monogr, "imprint/biblScope")),
        series=text_of(first(bibl_struct, "series/title")),
        url=ref.get("target") if ref is not None else None,
        url_label=text_of(ref),
    )


def header_path(element, header) -> str:
    names = []
    while element is not header:
        names.append(local(element.tag))
        element = element.getparent()
    return "/".join(reversed(names))


def header_elements(header) -> list:
    return [e for e in header.iter() if e is not header and isinstance(e.tag, str)]


def is_read(path: str) -> bool:
    return any(path == r or path.startswith(r + "/") or r.startswith(path + "/") for r in HEADER_PATHS_READ)


def other_elements(header) -> tuple[str, ...]:
    found = []
    for element in header_elements(header):
        path = header_path(element, header)
        parent = path.rpartition("/")[0]
        if not is_read(path) and (not parent or is_read(parent)):
            attributes = " ".join(f"{local(k)}={v}" for k, v in element.attrib.items())
            found.append(f"{path}: " + " ".join(filter(None, (text_of(element), f"[{attributes}]" if attributes else None))))
    return tuple(found)


def citation_scheme(header) -> tuple[str, ...]:
    patterns = tuple(c.get("n") for c in every(header, "encodingDesc/refsDecl/cRefPattern") if c.get("n"))
    return patterns or tuple(r.get("unit") for r in every(header, "encodingDesc/refsDecl/refState") if r.get("unit"))


def read_perseus_file(args: tuple[Path, dict]) -> tuple[dict, list[str]]:
    xml_path, catalogue_entry = args
    root = etree.parse(str(xml_path), etree.XMLParser(huge_tree=True)).getroot()
    header = first(root, "teiHeader")
    body = next((e for e in root.iter() if local(e.tag) == "body"), None)
    text = "".join((body if body is not None else root).itertext()).strip()
    title_stmt = first(header, "fileDesc/titleStmt")
    publication = first(header, "fileDesc/publicationStmt")
    release = first(publication, "date")
    licence = first(publication, "availability/licence")
    editors = every(title_stmt, "editor")
    source_desc = first(header, "fileDesc/sourceDesc")
    author_code, work_code = xml_path.parent.parent.name, xml_path.parent.name
    row = Perseus(
        file_id=xml_path.stem,
        perseus_id=f"{author_code}.{work_code}",
        author_code=author_code,
        work_code=work_code,
        **catalogue_entry,
        title=text_of(first(title_stmt, "title")),
        author=text_of(first(title_stmt, "author")),
        editors=tuple(text_of(e) or "" for e in editors),
        editor_roles=tuple(e.get("role") for e in editors),
        sponsor=text_of(first(title_stmt, "sponsor")),
        funder=text_of(first(title_stmt, "funder")),
        principal=text_of(first(title_stmt, "principal")),
        responsibilities=tuple(
            f"{text_of(first(r, 'resp')) or ''}: " + "; ".join(filter(None, (text_of(n) for n in r if local(n.tag) != "resp")))
            for r in every(title_stmt, "respStmt")
        ),
        publisher=text_of(first(publication, "publisher")),
        pub_place=text_of(first(publication, "pubPlace")),
        authority=text_of(first(publication, "authority")),
        idno=text_of(first(publication, "idno")),
        release_date=text_of(release),
        release_date_when=release.get("when") if release is not None else None,
        licence=text_of(licence) or text_of(first(publication, "availability")),
        licence_url=licence.get("target") if licence is not None else None,
        printed_sources=tuple(read_printed_source(b) for b in every(source_desc, "biblStruct") + every(source_desc, "listBibl/biblStruct")),
        source_bibl=text_of(first(source_desc, "bibl")),
        notes=tuple(filter(None, (text_of(n) for n in every(header, "fileDesc/notesStmt/note")))),
        extent=text_of(first(header, "fileDesc/extent")),
        languages=tuple(l.get("ident") for l in every(header, "profileDesc/langUsage/language") if l.get("ident")),
        citation_scheme=citation_scheme(header),
        encoding_description=" ".join(filter(None, (text_of(e) for e in every(header, "encodingDesc/p")))) or None,
        creation_date=text_of(first(header, "profileDesc/creation")),
        edition_statement=text_of(first(header, "fileDesc/editionStmt")),
        editorial_declaration=text_of(first(header, "encodingDesc/editorialDecl")),
        speakers=tuple(filter(None, (text_of(p) for p in every(header, "profileDesc/particDesc/person")))),
        keywords=tuple(filter(None, (text_of(t) for t in every(header, "profileDesc/textClass/keywords/term")))),
        other_header_elements=other_elements(header),
        revisions=tuple(Revision(when=c.get("when"), who=c.get("who"), change=text_of(c)) for c in every(header, "revisionDesc/change")),
        file_path=str(xml_path.relative_to(ROOT)),
        text=text,
        text_length=len(text),
        word_count=len(text.split()),
    )
    paths = {header_path(e, header) for e in header_elements(header)}
    unread = sorted(p for p in paths if not is_read(p))
    return row.model_dump(), unread


def read_public_domain() -> list[Perseus]:
    rows = []
    with PUBLIC_DOMAIN_TSV.open() as f:
        for entry in csv.DictReader(f, delimiter="\t"):
            lines = (ROOT / entry["file_path"]).read_text(encoding="utf-8").splitlines(keepends=True)
            while lines and (lines[0].startswith("#") or not lines[0].strip()):
                lines.pop(0)
            text = "".join(lines).strip()
            author_code, work_code, _ = entry["file_id"].split(".", 2)
            rows.append(Perseus(
                file_id=entry["file_id"],
                perseus_id=f"{author_code}.{work_code}",
                author_code=author_code,
                work_code=work_code,
                text_source=entry["site"],
                public_domain_label=entry["label"],
                public_domain_urls=tuple(entry["urls"].split("|")),
                public_domain_reason=entry["reason"],
                file_path=entry["file_path"],
                text=text,
                text_length=len(text),
                word_count=len(text.split()),
            ))
    return rows


def main() -> None:
    catalogue = read_catalogue()
    xml_files = sorted(f for f in PERSEUS_DIR.rglob("*.xml") if f.name != "__cts__.xml")
    missing_from_catalogue = [f.stem for f in xml_files if f.stem not in catalogue]
    assert not missing_from_catalogue, missing_from_catalogue

    with Pool(N_WORKERS) as pool:
        results = list(tqdm(pool.imap(read_perseus_file, [(f, catalogue[f.stem]) for f in xml_files], chunksize=8), total=len(xml_files), desc="Perseus XML"))
    rows = [Perseus(**r) for r, _ in results] + read_public_domain()
    unread = Counter(p for _, paths in results for p in paths)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))
    create_table(con, "perseus", Perseus)
    insert_rows(con, "perseus", rows)
    n_rows = con.execute("SELECT count(*) FROM perseus").fetchone()[0]
    con.close()

    print(f"perseus: {n_rows} rows ({len(xml_files)} XML files + {n_rows - len(xml_files)} public-domain texts) -> {DB_PATH.relative_to(ROOT)}")
    print("TEI header elements kept only in other_header_elements (files containing):")
    for path, count in unread.most_common():
        print(f"  {count:5d}  {path}")


if __name__ == "__main__":
    main()

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class AIAnswer(BaseModel):
    """Which model gave a value, with which prompt and why, e.g. google/gemini-3-flash-preview on prompt_polity_time.md."""

    model_name: str | None = Field(None, description="The exact model id that answered, 'google/gemini-3-flash-preview', read from the run log of the classifier. The same prompt to another model gives other answers.")
    prompt_id: str | None = Field(None, description="The prompt that was sent, by its file in scripts/classification/prompt/, 'core_prompt_V1.md'. The file is the prompt in full.")
    reasoning: str | None = Field(None, description="Why the model gave this value, in its own words. Empty when the prompt asks for no justification — the group, resource and resource-type categories. One reasoning often covers several fields of a row, the whole extracted rule for instance, and is then repeated on each.")


class Provenance(BaseModel):
    """Where one value came from: the source read, the rule applied, or the model that judged it."""

    raw: tuple[str, ...] = Field((), description="Where the value was read, as 'file: key' — 'classifications/core_v1_random100/tlg0004.tlg001.perseus-eng2.json: extracted_rules[0].group', 'perseus/perseus_authors_cleaned.tsv: impact_date'. Paths are under data/clean/.")
    inputs: tuple[str, ...] = Field((), description="For a value computed from other fields of this database, those fields — the period from author_impact_date.")
    rule: str | None = Field(None, description="For a computed value, what was done, in one sentence.")
    ai_answer: AIAnswer | None = Field(None, description="Set when a language model produced the value — which model, which prompt, and why. A value with this is a judgement, not a lookup, and a rerun can change it.")
    retrieved_on: date | None = Field(None, description="The day the source was read, for sources that change.")


class PrintedSource(BaseModel):
    """The printed book a Perseus text was keyed from, e.g. Plutarch's Moralia, Loeb Classical Library, vol. 1, 1927."""

    title: str | None = Field(None, description="<monogr>/<title> of the printed book, 'Plutarch\'s Moralia'.")
    authors: tuple[str, ...] = Field((), description="Every <monogr>/<author>.")
    editors: tuple[str, ...] = Field((), description="Every <monogr>/<editor>, translators included.")
    editor_roles: tuple[str | None, ...] = Field((), description="The role attribute of each editor, in the same order — 'translator', 'editor', or None where the file does not say.")
    edition: str | None = Field(None, description="<monogr>/<edition>.")
    publisher: str | None = Field(None, description="<imprint>/<publisher>, 'Harvard University Press; William Heinemann Ltd.'.")
    pub_place: str | None = Field(None, description="<imprint>/<pubPlace>, 'Cambridge, MA; London'.")
    date: str | None = Field(None, description="<imprint>/<date>, the year the book was printed, '1936'. This, and not Perseus.release_date, is the date of the translation.")
    scope: tuple[str, ...] = Field((), description="Every <biblScope>, as 'unit value' — 'volume 3', 'pages 1-120'.")
    series: str | None = Field(None, description="<series>/<title>, 'Loeb Classical Library'.")
    url: str | None = Field(None, description="<ref> target: a scan of the book, 'https://archive.org/details/plutarchsmoralst01plutuoft'.")
    url_label: str | None = Field(None, description="<ref> text, 'The Internet Archive'.")

class Revision(BaseModel):
    """One change in the encoding history of a Perseus file, e.g. 'EpiDoc and CTS Conversion' by Lisa Cerrato, 2024-10-16."""

    when: str | None = Field(None, description="<change> when, '2024-10-16'.")
    who: str | None = Field(None, description="<change> who, 'Lisa Cerrato'.")
    change: str | None = Field(None, description="What was done, 'EpiDoc and CTS Conversion'.")

class Perseus(BaseModel):
    """One text file of the corpus, a Greek edition or a translation, e.g. tlg0003.tlg001.perseus-eng6 (Thucydides, History of the Peloponnesian War, Crawley 1914)."""

    file_id: str = Field(..., description="The text file, 'tlg0003.tlg001.perseus-eng6': the work id and the version id. The key every downstream table is joined on, one row per file.")
    perseus_id: str = Field(..., description="The work, 'tlg0003.tlg001': author_code and work_code joined by a dot. The file_id less its version, and the key Work is joined on.")
    author_code: str = Field(..., description="TLG code of the text group, 'tlg0003' — the author. The first folder of the path.")
    work_code: str = Field(..., description="TLG code of the work within its text group, 'tlg001'. The second folder of the path.")
    work_urn: str | None = Field(None, description="CTS URN of the work, 'urn:cts:greekLit:tlg0003.tlg001'. From the work's __cts__.xml.")
    groupname: str | None = Field(None, description="<ti:groupname> of the text group's __cts__.xml, 'Thucydides'. The one author name Perseus spells the same way on every file of an author.")
    work_title: str | None = Field(None, description="<ti:title> of the work in English, 'History of the Peloponnesian War'.")
    work_lang: str | None = Field(None, description="xml:lang of the work, the language it was written in — 'grc' for nearly all.")
    version_urn: str | None = Field(None, description="CTS URN of the edition or translation, 'urn:cts:greekLit:tlg0003.tlg001.perseus-eng6'.")
    kind: Literal["edition", "translation"] | None = Field(None, description="<ti:edition> is the text in the language it was written in, <ti:translation> is a translation of it.")
    version_lang: str | None = Field(None, description="xml:lang of the version, the language of the text itself: 'grc', 'eng', 'lat', 'ger', 'fre'.")
    version_label: str | None = Field(None, description="<ti:label>, the title of this version.")
    version_description: str | None = Field(None, description="<ti:description>, the bibliographic reference of the printed source: 'Thucydides. History of the Peloponnesian War. Crawley, Richard, translator. London: J. M. Dent, 1914.'")
    title: str | None = Field(None, description="TEI <titleStmt>/<title>, in the language of the text — 'Περί φυσικῶν δυνάμεων' for a Greek edition.")
    author: str | None = Field(None, description="TEI <titleStmt>/<author>, as typed by whoever encoded the file. Not normalised: 'Lucian of Samosata' and 'Lucian of Samosota' are the same man.")
    editors: tuple[str, ...] = Field((), description="Every TEI <titleStmt>/<editor>, in document order. Translators are encoded here too.")
    editor_roles: tuple[str | None, ...] = Field((), description="The role attribute of each editor, in the same order — 'translator', 'editor', or None where the file does not say, which is half the time.")
    sponsor: str | None = Field(None, description="TEI <sponsor>, 'Perseus Project, Tufts University'.")
    funder: str | None = Field(None, description="TEI <funder>, 'National Endowment for the Humanities'.")
    principal: str | None = Field(None, description="TEI <principal>, 'Gregory Crane'.")
    responsibilities: tuple[str, ...] = Field((), description="Every TEI <respStmt>, as 'resp: name; name' — 'Prepared under the supervision of: Lisa Cerrato; William Merrill'. Who digitised and encoded the text.")
    publisher: str | None = Field(None, description="TEI <publicationStmt>/<publisher> of the digital edition, 'Trustees of Tufts University'.")
    pub_place: str | None = Field(None, description="TEI <publicationStmt>/<pubPlace>, 'Medford, MA'.")
    authority: str | None = Field(None, description="TEI <publicationStmt>/<authority>, 'Perseus Project'.")
    idno: str | None = Field(None, description="TEI <publicationStmt>/<idno>, the file name as the encoder typed it, 'tlg0557.tlg001.perseus-eng3.xml'. On 983 files, and not always the file's own name: the same value recurs on up to 4 files, a header copied without being updated.")
    release_date: str | None = Field(None, description="TEI <publicationStmt>/<date> as written, 'Perseus 4.0', '1996', 'February 1, 2005': when the digital edition was released, not when the translation was printed — PrintedSource.date is that.")
    release_date_when: str | None = Field(None, description="The when attribute of that date, ISO, '2011-01-24'.")
    licence: str | None = Field(None, description="TEI <availability>/<licence> text, 'Available under a Creative Commons Attribution-ShareAlike 4.0 International License'.")
    licence_url: str | None = Field(None, description="The licence's target, 'http://creativecommons.org/licenses/by-sa/4.0/'.")
    printed_sources: tuple[PrintedSource, ...] = Field((), description="The printed books the digital text was keyed from, TEI <sourceDesc>/<biblStruct> or <listBibl>/<biblStruct>, in order. Usually one; a work gathered from several volumes lists several.")
    source_bibl: str | None = Field(None, description="TEI <sourceDesc>/<bibl>, the printed source as a single free-text reference. Used instead of a biblStruct by a few files.")
    notes: tuple[str, ...] = Field((), description="Every TEI <notesStmt>/<note>, 'Text was scanned at St. Olaf Spring, 1992.'.")
    extent: str | None = Field(None, description="TEI <extent>, 'about 680Kb'. Mostly empty.")
    languages: tuple[str, ...] = Field((), description="The ident of every TEI <language>, ('eng', 'grc'). A translation usually lists Greek too, so this is not the language of the text — version_lang is.")
    citation_scheme: tuple[str, ...] = Field((), description="The n of every TEI <cRefPattern>, deepest level first — ('section', 'chapter', 'book'). How a passage of this text is cited. For the 2 files whose patterns carry no n, the unit of every <refState> instead, outermost first.")
    encoding_description: str | None = Field(None, description="TEI <encodingDesc>/<p>, the encoding standard in prose, 'Text encoded in accordance with the latest EpiDoc standards'.")
    editorial_declaration: str | None = Field(None, description="TEI <editorialDecl>, as text: how the text was corrected and normalised, 'optical character recognition'.")
    creation_date: str | None = Field(None, description="TEI <profileDesc>/<creation>, when the work was composed, '5 c. B.C.'. On 3 files only.")
    edition_statement: str | None = Field(None, description="TEI <editionStmt>, 'Perseus edition contains books 1-10 only.'. On 2 files.")
    speakers: tuple[str, ...] = Field((), description="Every TEI <particDesc>/<person>, the speakers of a dialogue or a play, 'Echecrates'.")
    keywords: tuple[str, ...] = Field((), description="Every TEI <keywords>/<term>, 'Epideictic'. On 42 files only.")
    revisions: tuple[Revision, ...] = Field((), description="Every TEI <revisionDesc>/<change>, in document order: the encoding history of the file.")
    other_header_elements: tuple[str, ...] = Field((), description="Every other element of the TEI header, as 'path: text', so that nothing the header holds is lost — found on one or two files each: a project description, a TLG class code, a Perseus genre reference. Empty on nearly every file.")
    text_source: Literal["Perseus", "Wikisource", "Project Gutenberg"] = Field("Perseus", description="Where the text comes from. 15 English texts Perseus does not ship were fetched from Wikisource or Project Gutenberg and saved under Perseus' own file ids; for those the catalogue and TEI fields are empty and the three fields below are filled, from data/clean/perseus/public_domain_translations.tsv.")
    public_domain_label: str | None = Field(None, description="'Author, Title (Translator Year)', 'Aristotle, Athenian Constitution (Kenyon 1921)'. The only place the translator and the year of a fetched text are recorded.")
    public_domain_urls: tuple[str, ...] = Field((), description="The pages fetched, in order — several when Wikisource splits a work book by book.")
    public_domain_reason: Literal["copyrighted_in_perseus", "no_english_in_perseus"] | None = Field(None, description="Why the text was fetched: the Perseus English file is flagged copyrighted and not migrated (fetch_copyright_english.py, 12 texts), or Perseus has no English at all (fetch_english_not_in_perseus.py, 3 texts). Every one is US public domain.")
    file_path: str | None = Field(None, description="Path of the source file: the XML under canonical-greekLit/data, or the plain text under data/full-text-data/ for a fetched text.")
    text: str | None = Field(None, description="The text itself: every text node of the TEI <body>, line breaks kept, exactly as extract_perseus.py writes data/full-text-data/full_text — or the fetched file without its '#' header. What the rule extraction reads, and cuts into chunks on blank lines.")
    text_length: int | None = Field(None, description="Characters in `text`.")
    word_count: int | None = Field(None, description="Whitespace-separated tokens in `text`.")

class CulturaIndividual(BaseModel):
    """An author of the corpus: a person as Cultura records them, with what the project fixed by hand about them, e.g. Thucydides (Q41683, tlg0003), Plutarch (Q41523, tlg0007)."""

    wikidata_id: str | None = Field(None, description="The individual's qid, the key of every table read from cultura/cultura_database/data/humans_clean.duckdb. Empty for an author Cultura has no person for — the New Testament, the Homeric Hymns, the Church of Smyrna — who then carries only the project's fields below.")
    name_en: str | None = Field(None, description="English label. Table individuals.")
    description_en: str | None = Field(None, description="English one-line Wikidata description. Table individuals.")
    occupations_en: str | None = Field(None, description="English labels of P106, semicolon-joined, 'historian; writer'. Table individuals.")
    birthdate: str | None = Field(None, description="P569, as an ISO string, '-0460-01-01'. Table individuals.")
    birthdate_precision: int | None = Field(None, description="Wikidata precision of the birth date: 11 day, 10 month, 9 year, 8 decade, 7 century, 6 millennium.")
    deathdate: str | None = Field(None, description="P570, on the same terms. A blank node such as '_:bn1144746' is Wikidata's unknown value.")
    deathdate_precision: int | None = Field(None, description="Wikidata precision of the death date.")
    floruit_period_start: int | None = Field(None, description="First year Cultura takes the individual to have been active. Table individuals_floruit_period.")
    floruit_period_end: int | None = Field(None, description="Last year of that window.")
    floruit_method: str | None = Field(None, description="How the window was obtained, individuals_floruit_period.method: 'works_span' from the dates of their works, 'birth_death' from a life, and others.")
    polity_names: tuple[str, ...] = Field((), description="The Cliopatria polities Cultura matches the individual to, 'Peloponnesian League'. Table individuals_cliopatria, longest overlap first.")
    polity_ids: tuple[int, ...] = Field((), description="Cultura's Cliopatria id of each of those polities, in the same order.")
    polity_overlap_years: tuple[int, ...] = Field((), description="Years of the floruit window spent in each of those polities, in the same order.")
    enwiki_url: str | None = Field(None, description="The English Wikipedia article. Table wikimedia_links, site 'en.wikipedia.org'.")
    perseus_author_code: str | None = Field(None, description="The TLG code of the text group Perseus files the author under, 'tlg0003'. perseus_authors_cleaned.tsv, which matched each code to a qid and was checked by hand.")
    perseus_name: str | None = Field(None, description="The author's name as the project uses it, 'Thucydides': perseus_works_wikidata.tsv perseus_author, the TEI author, with notebook 05's corrections — tlg0062 is 'Lucian of Samosata', tlg0061 'Pseudo-Lucian'.")
    impact_date: int | None = Field(None, description="The year the author's works are dated to, checked by hand, -425 for Thucydides. perseus_authors_cleaned.tsv impact_date. Not Cultura's floruit. Empty for the three authors marked 'DEPENDS ON THE TEXT': the Old Testament, the Homeric Hymns, the Greek Anthology.")
    impact_date_precision: str | None = Field(None, description="How precisely that year is known: 'day', 'year', 'decade', 'century'. perseus_authors_cleaned.tsv.")
    cliopatria_polity: str | None = Field(None, description="The author's Cliopatria polity as the project fixed it, 'Roman Empire;(Roman Empire)' — the old Cultura export, corrected by hand where it was missing. perseus_authors_cleaned.tsv.")
    is_historian: bool | None = Field(None, description="True when the author writes as a historian or biographer — 12 authors. perseus_works_wikidata.tsv historian; the script that set it is not in the repository.")

class WikidataWork(BaseModel):
    """A work's item in Wikidata, e.g. Q639493 History of the Peloponnesian War, Q69539 Politics."""

    qid: str = Field(..., description="The work's Wikidata item, 'Q639493'.")
    label: str | None = Field(None, description="Its English label, 'History of the Peloponnesian War'. Falls back to the qid when the item has no English label.")
    instance_of: tuple[str, ...] = Field((), description="P31, English labels, 'historical non-fiction work', 'version, edition or translation'.")
    genre: tuple[str, ...] = Field((), description="P136, English labels, 'historiography', 'comedy'.")
    form_of_creative_work: tuple[str, ...] = Field((), description="P7937, English labels, 'play'.")
    authors: tuple[str, ...] = Field((), description="P50, the qids of the item's authors, 'Q41683'. Joins CulturaIndividual.wikidata_id, which is how Work.creator can be checked against Wikidata.")
    retrieved_on: date | None = Field(None, description="The day the item was read from the Wikidata SPARQL endpoint. Wikidata changes continuously.")

class Book(BaseModel):
    """A modern scholarly book on the polities of ancient Greece, e.g. Josiah Ober, Mass and Elite in Democratic Athens (1989). The 75 books were listed by Claude from memory, not found by a search: no keywords, catalogue or inclusion criteria, so the list is neither exhaustive nor reproducible. Open Library only enriched them afterwards."""

    title: str = Field(..., description="The title as the project lists it, 'Mass and Elite in Democratic Athens'. data/clean/books/books_seed.tsv, chosen by hand.")
    subtitle: str | None = Field(None, description="The subtitle, 'Rhetoric, Ideology, and the Power of the People'. Open Library.")
    authors: tuple[str, ...] = Field(..., description="Authors, or editors of a collective volume, in title-page order, 'Josiah Ober'. books_seed.tsv.")
    first_published: int = Field(..., description="Year of the first edition, 1989. books_seed.tsv, checked against Open Library's first_publish_year.")
    polities: tuple[str, ...] = Field(..., description="The polities the book is about, set by hand: 'Athens', 'Sparta', 'Boeotia', 'Messenia', 'Rome', or 'Greek poleis' for a book on the Greek city-states at large. A comparative book lists several.")
    period_start: int = Field(..., description="First year the book covers, negative for BC, -508 for Ober's Athenian Revolution. Set by hand, approximate.")
    period_end: int = Field(..., description="Last year the book covers, -322. Set by hand, approximate.")
    language: str = Field(..., description="Language the book was first written in, 'eng', 'ger'. books_seed.tsv.")
    publishers: tuple[str, ...] = Field((), description="Every publisher of every edition Open Library records, 'Princeton University Press'. Not only the first edition's, and the list carries cataloguing noise.")
    isbn_13: tuple[str, ...] = Field((), description="Every ISBN-13 Open Library holds for the work, across its editions and printings.")
    number_of_pages: int | None = Field(None, description="Median page count over the editions, 399. Open Library number_of_pages_median.")
    edition_count: int | None = Field(None, description="Number of editions Open Library records, a rough measure of the book's reach.")
    subjects: tuple[str, ...] = Field((), description="Open Library subject headings, 'Athens (Greece) -- Politics and government'. Library cataloguing, uneven from book to book.")
    openlibrary_work: str | None = Field(None, description="The Open Library work key, 'OL1824731W'; its page is https://openlibrary.org/works/OL1824731W. Empty when the book was not found.")
    openlibrary_match: Literal["pinned", "title_author", "free_text", "none"] = Field("none", description="How the Open Library work was found: 'pinned', set by hand in books_seed.tsv where the search lands on the wrong work — Sparta: New Perspectives; 'title_author', by title and one author's surname, the returned title checked against ours; 'free_text', by a free search on both, which can land on the work in its original language — Loraux's Invention d'Athènes; 'none', not found.")
    retrieved_on: date | None = Field(None, description="The day Open Library and OpenAlex were read.")
    openalex_citation_count: int | None = Field(None, description="Citations of the book in the academic literature, 1286 for Mass and Elite: cited_by_count summed over its OpenAlex records — those listing one of its authors, or no author but its full title — since OpenAlex splits a book across editions, reprints and translations. An undercount — OpenAlex misses many humanities citations — and uneven between books: a translation under another title is not summed. Empty when OpenAlex has no record of the book.")
    popularity_ranking: int | None = Field(None, description="Rank of openalex_citation_count among the books, 1 the most cited; ties share a rank. Empty when openalex_citation_count is.")
    link_to_file: str | None = Field(None, description="Path from the repository root to the book's full text, 'data/books/ober_1989_mass_and_elite_in_democratic_athens.pdf'. The name is built from the record: first author's surname, first_published, then the title, lowercased, accents dropped, words joined by '_' — so the year is the first edition's even when the file is a later printing (Ober's is the 2001 paperback). Set by load_books.py when that file exists in data/books/, empty otherwise. The files are not in git.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from. The list of books and the fields of books_seed.tsv — authors, year, polities, period, language — were written by Claude (claude-opus-5-5) from memory, at Charles de Dampierre's request, with no search and no inclusion criteria, and are a judgement, not a lookup; the Open Library fields were read from its search API.")

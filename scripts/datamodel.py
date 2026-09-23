"""
Data model of the corpus. The unit is the Work.

Two layers:
- Raw: the fields exactly as the Perseus canonical-greekLit repository gives them
  (CTS catalogue files __cts__.xml + TEI header of each XML text). Plain types, no provenance.
- Enriched: the Work as this project uses it — the raw fields plus everything added on top
  (Wikidata matching, author floruit and polity, derived periods, and the AI classifications).
  Every value is an Information that carries its own source.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


# =============================================================================
# RAW — the original Perseus data (canonical-greekLit)
# =============================================================================


class RawTeiHeader(BaseModel):
    title: str | None = Field(None, description="<title> of the TEI header, in the language of the text, e.g. 'Περί φυσικῶν δυνάμεων'.")
    author: str | None = Field(None, description="<author>. Not normalised: the same author can be spelled differently across files (Lucian of Samosata / Samosota).")
    editors: tuple[str, ...] = Field((), description="Every <editor>, in document order. Translators are recorded here too.")
    publisher: str | None = Field(None, description="<publisher> of the digital edition, e.g. 'Cultural Heritage Langauge Technologies'.")
    pub_place: str | None = Field(None, description="<pubPlace>.")
    pub_date: str | None = Field(None, description="First <date> of the header, free text: '1914', '1919-1923', 'November 1, 2005'.")
    source_bibl: str | None = Field(None, description="<bibl>: the printed edition the digital text was keyed from.")
    languages: tuple[str, ...] = Field((), description="The ident attribute of every <language>, e.g. ('eng', 'grc'). A translation often lists Greek too.")
    extent: str | None = Field(None, description="<extent>, e.g. 'about 680Kb'.")
    funder: str | None = Field(None, description="<funder>.")
    principal: str | None = Field(None, description="<principal>, e.g. 'Gregory Crane'.")


class RawVersion(BaseModel):
    urn: str = Field(..., description="CTS URN of the edition or translation, e.g. 'urn:cts:greekLit:tlg0003.tlg001.perseus-eng6'.")
    kind: Literal["edition", "translation"] = Field(..., description="<ti:edition> is the text in its original language, <ti:translation> a translation of it.")
    lang: str | None = Field(None, description="xml:lang of the version, e.g. 'grc', 'eng', 'lat', 'ger'.")
    label: str | None = Field(None, description="<ti:label>: the title of this version.")
    description: str | None = Field(None, description="<ti:description>: bibliographic reference of the printed source.")
    filename: str | None = Field(None, description="XML file of the version, e.g. 'tlg0003.tlg001.perseus-eng6.xml'. Empty when the catalogue lists a version whose file is not shipped.")
    file_path: str | None = Field(None, description="Path relative to canonical-greekLit/data, e.g. 'tlg0003/tlg001/tlg0003.tlg001.perseus-eng6.xml'.")
    tei_header: RawTeiHeader | None = Field(None, description="Header of the XML file.")
    text_length: int | None = Field(None, description="Number of characters in the <body>, computed at extraction.")
    word_count: int | None = Field(None, description="Number of whitespace-separated tokens in the <body>, computed at extraction.")


class RawWork(BaseModel):
    urn: str = Field(..., description="CTS URN of the work, e.g. 'urn:cts:greekLit:tlg0003.tlg001'.")
    author_code: str = Field(..., description="TLG code of the text group (the author), e.g. 'tlg0003'. First folder of the path.")
    work_code: str = Field(..., description="TLG code of the work inside its text group, e.g. 'tlg001'. Second folder of the path.")
    groupname: str | None = Field(None, description="<ti:groupname> of the text group, e.g. 'Thucydides'.")
    title: str | None = Field(None, description="<ti:title> of the work in English, e.g. 'History of the Peloponnesian War'.")
    lang: str | None = Field(None, description="xml:lang of the work: the language it was written in, usually 'grc'.")
    versions: tuple[RawVersion, ...] = Field((), description="Every edition and translation of the work listed in its __cts__.xml.")


# =============================================================================
# ENRICHED — the Work with every field added by this project
# =============================================================================


class Source(BaseModel):
    name: str = Field(..., description="Which kind of source this is: Perseus, Wikidata, Derived or AIAnswer.")
    date_of_extraction: date | None = Field(None, description="Day the value was obtained.")


class Perseus(Source):
    name: str = "Perseus"
    file_path: str | None = Field(None, description="File the value was read from, e.g. 'tlg0003/tlg001/__cts__.xml'.")
    element: str | None = Field(None, description="XML element the value was read from, e.g. 'editor'.")


class Wikidata(Source):
    name: str = "Wikidata"
    qid: str | None = Field(None, description="Item the value was read from, e.g. 'Q41683'.")
    pid: str | None = Field(None, description="Property the value was read from, e.g. 'P136' (genre).")


class Derived(Source):
    name: str = "Derived"
    derived_from: tuple[str, ...] = Field(..., min_length=1, description="Fields the value was computed from, as 'Model.field'.")
    rule: str = Field(..., description="The rule applied to those fields, in one sentence.")


class AIAnswer(Source):
    name: str = "AIAnswer"
    model: str = Field(..., description="Exact model id, e.g. 'google/gemini-3-flash-preview'.")
    prompt: str = Field(..., description="Exact prompt sent to the model, verbatim.")
    reasoning: str | None = Field(None, description="The justification the model returned with the value.")


class Information(BaseModel):
    value: str | int | float | bool | None = Field(None, description="The value itself. Multi-valued fields are pipe-joined in the source's order.")
    source: Perseus | Wikidata | Derived | AIAnswer = Field(..., description="Where the value came from.")


class Date(BaseModel):
    year: Information | None = Field(None, description="The year. Negative for BCE.")
    precision: Information | None = Field(None, description="How precisely the year is known: 'day', 'year', 'decade', 'century'.")


class Polity(BaseModel):
    name: Information = Field(..., description="Name of the polity, e.g. 'Classical Athens', 'Roman Empire'.")
    cliopatria_id: Information | None = Field(None, description="Identifier of the polity in Cliopatria. Empty when the name comes from an AI answer.")


class Author(BaseModel):
    id: Information = Field(..., description="TLG code of the author, e.g. 'tlg0003'. Joins RawWork.author_code.")
    name: Information = Field(..., description="Canonical author name. Perseus <author>, corrected where the TEI header is inconsistent (tlg0061 → 'Pseudo-Lucian').")
    wikidata_id: Information | None = Field(None, description="Wikidata qid of the author, matched by name against the Cultura humans database.")
    wikidata_name: Information | None = Field(None, description="English label of that item.")
    description: Information | None = Field(None, description="English Wikidata description.")
    match_score: Information | None = Field(None, description="Score of the name match. Authors above 120 are kept.")
    manual_check_wikidata_id: Information | None = Field(None, description="1 if the Wikidata match was confirmed by hand, 0 if it was rejected.")
    occupations: tuple[Information, ...] = Field((), description="Wikidata P106, one Information per occupation.")
    birth: Date | None = Field(None, description="Wikidata P569.")
    death: Date | None = Field(None, description="Wikidata P570.")
    impact_date: Date | None = Field(None, description="Floruit of the author: the year used to date every work. Filled by an LLM (enrich_authors.py) where the database had none.")
    manual_check_impact_date: Information | None = Field(None, description="1 if the impact date was confirmed by hand, 0 if it was rejected.")
    polities: tuple[Polity, ...] = Field((), description="Cliopatria polities of the author's life. Filled by an LLM (enrich_authors.py) where the database had none.")
    wikipedia_url: Information | None = Field(None, description="English Wikipedia article of the author.")


class Edition(BaseModel):
    id: Information = Field(..., description="The file id, e.g. 'tlg0003.tlg001.perseus-eng6'. This is the key rules are extracted on.")
    kind: Information | None = Field(None, description="'edition' or 'translation'. RawVersion.kind.")
    title: Information | None = Field(None, description="Title of this version. RawTeiHeader.title.")
    main_language: Information | None = Field(None, description="Language of the text itself: 'English', 'Greek', 'German'.")
    languages: tuple[Information, ...] = Field((), description="RawTeiHeader.languages.")
    editors: tuple[Information, ...] = Field((), description="RawTeiHeader.editors.")
    pub_date: Information | None = Field(None, description="RawTeiHeader.pub_date.")
    source_date: Information | None = Field(None, description="Year of the printed source the text was keyed from, e.g. 1914.")
    file_path: Information | None = Field(None, description="Path of the text. A path under 'full_text_copyrights_added/' is a public-domain translation fetched from Wikisource or Gutenberg because Perseus did not ship it.")
    n_characters: Information | None = Field(None, description="Characters in the text. RawVersion.text_length.")
    n_words: Information | None = Field(None, description="Words in the text. RawVersion.word_count.")
    n_pages: Information | None = Field(None, description="n_words / 250, rounded.")
    is_selected_english_translation: Information | None = Field(None, description="True for the single English translation kept for the work — the latest one. 581 of 614 works have one.")


class WikidataWork(BaseModel):
    id: Information = Field(..., description="Wikidata qid of the work, e.g. 'Q639493'.")
    label: Information | None = Field(None, description="English label of that item.")
    instance_of: tuple[Information, ...] = Field((), description="P31, e.g. 'historical non-fiction work'.")
    genre: tuple[Information, ...] = Field((), description="P136, e.g. 'historiography'.")
    form_of_creative_work: tuple[Information, ...] = Field((), description="P7937, e.g. 'play'.")
    match_confidence: Information | None = Field(None, description="Confidence of the title match, 0 to 100. 0 means no match was found.")


class Work(BaseModel):
    # Identity (Perseus)
    id: Information = Field(..., description="Perseus work id, author_code.work_code, e.g. 'tlg0003.tlg001'.")
    title: Information = Field(..., description="English title of the work. RawWork.title, else the label of its selected English translation.")
    author: Author = Field(..., description="The author of the work.")
    editions: tuple[Edition, ...] = Field((), description="Every edition and translation of the work held by the project, one per text file.")

    # Wikidata
    wikidata: WikidataWork | None = Field(None, description="The Wikidata item of the work. Empty when no match was found.")

    # Derived by rule
    year: Information | None = Field(None, description="Year the work is dated to: the author's impact date.")
    period: Information | None = Field(None, description="Period the year falls in: 'Classical (500–360 BCE)', 'Late Classical (354–165 BCE)', 'Hellenistic & Early Roman (165 BCE – 105 CE)', 'High Roman Empire (135–230 CE)'. Empty for a year outside the four windows.")
    historian: Information | None = Field(None, description="True when the author writes as a historian or biographer. 380 of 1 096 files. The script that set it is not in the repository.")
    is_scientific: Information | None = Field(None, description="True for a scientific or technical work (medicine, astronomy, mathematics). 37 of 1 096 files. The script that set it is not in the repository.")
    source_type: Information | None = Field(None, description="Kind of evidence the work is, assigned by hand-written rules on author, title and genre (classify_source_type.py): A_legal_constitutional, B_oration, C_historical, D_contemporary_treatise, E_entertainment, F_religious_scriptural.")
    polity_group: Information | None = Field(None, description="Cultural group of the polities the work documents: 'Greek', 'Greco-Roman', 'Roman', 'Persian', 'Ancient Near East'. Mapped from `mentioned_polities`; historians only.")
    keep_greek_focus: Information | None = Field(None, description="True when every polity the work documents is Greek or Greco-Roman. A historian's work failing it is dropped; historians only.")

    # AI answers
    factuality: Information | None = Field(None, description="How directly the work documents the social rules of its author's era, 1 to 5: 5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative. google/gemini-2.5-flash, classify_factuality_works.py.")
    is_mythological: Information | None = Field(None, description="True when the work is set in myth rather than in history.")
    mentioned_polities: tuple[Polity, ...] = Field((), description="Every polity the work documents — what it is about, not where it was written. google/gemini-3-flash-preview, prompt_work_polity_time.md; historians and pseudo-authors only.")
    mentioned_time_reference: Information | None = Field(None, description="Whether the work narrates its author's own time: 'contemporary', 'past' or 'mixed'. Same prompt.")
    mentioned_time_start: Date | None = Field(None, description="Earliest event the work narrates. Same prompt.")
    mentioned_time_end: Date | None = Field(None, description="Latest event the work narrates, equal to the start for a single-point subject. Same prompt.")

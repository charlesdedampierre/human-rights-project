from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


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


class AIAnswer(BaseModel):
    """Which model gave a value, with which prompt and why, e.g. google/gemini-3-flash-preview on prompt_polity_time.md."""

    model_name: str | None = Field(None, description="The exact model id that answered, 'google/gemini-3-flash-preview', read from the run log of the classifier. The same prompt to another model gives other answers.")
    prompt_id: str | None = Field(None, description="The prompt that was sent, by its file in scripts/classifiers/prompt/, 'core_prompt_V1.md'. The file is the prompt in full.")
    reasoning: str | None = Field(None, description="Why the model gave this value, in its own words. Empty when the prompt asks for no justification — the group, resource and resource-type categories. One reasoning often covers several fields of a row, the whole extracted rule for instance, and is then repeated on each.")


class Provenance(BaseModel):
    """Where one value came from: the source read, the rule applied, or the model that judged it."""

    raw: tuple[str, ...] = Field((), description="Where the value was read, as 'file: key' — 'classifications/core_v1_random100/tlg0004.tlg001.perseus-eng2.json: extracted_rules[0].group', 'perseus/perseus_authors_cleaned.tsv: impact_date'. Paths are under data/clean/.")
    inputs: tuple[str, ...] = Field((), description="For a value computed from other fields of this database, those fields — the period from author_impact_date.")
    rule: str | None = Field(None, description="For a computed value, what was done, in one sentence.")
    ai_answer: AIAnswer | None = Field(None, description="Set when a language model produced the value — which model, which prompt, and why. A value with this is a judgement, not a lookup, and a rerun can change it.")
    retrieved_on: date | None = Field(None, description="The day the source was read, for sources that change.")


class Date(BaseModel):
    """A date as precisely as its source knows it, e.g. -0460-01-01 known to the decade, the year 100, the 5th century BCE."""

    iso: str | None = Field(None, description="The date as an ISO string, '-0460-01-01'. A leading minus is a date before the common era. Empty when the source gives a bare year, and then `year` alone carries it.")
    year: int | None = Field(None, description="The year alone, read off `iso` where there is one and stated outright where there is not. Negative before the common era. What nearly every analysis uses.")
    precision: Literal["day", "month", "year", "decade", "century", "millennium"] | None = Field(None, description="How precisely the source states the date. A date known only to the century still reads as a full ISO string, so this is the only way to know it is not one.")


class Polity(BaseModel):
    """A state or political community, e.g. Classical Athens, Roman Empire, Achaemenid Empire, Mythological / legendary setting."""

    name: str = Field(..., description="The polity's name as the source spells it, 'Classical Athens', 'Peloponnesian League'. Cliopatria's spelling where it comes from Cultura; the model's own where a model named it, which need not match Cliopatria.")
    cliopatria_id: int | None = Field(None, description="The polity's id in Cliopatria, as Cultura numbers it, 204 for the Roman Empire. Read directly for a polity Cultura matched; for a polity a model named, found by exact name among Cliopatria's 1 604, and empty when the model's name is not one of them — 'Classical Athens' is not.")
    inception_date: Date | None = Field(None, description="The first year the polity held any territory, the earliest start of its periods in Cliopatria, -31 for the Roman Empire. Cliopatria states years, so the precision is 'year'.")
    dissolution_date: Date | None = Field(None, description="The last year it held any, the latest end of its periods, 394 for the Roman Empire. A polity that lasts to Cliopatria's last year has not been dissolved at all.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from: the name's source, and how the polity was found in Cliopatria.")


class CulturaIndividual(BaseModel):
    """A person as the Cultura database records them, e.g. Thucydides (Q41683), Plutarch (Q41523)."""

    wikidata_id: str = Field(..., description="The individual's qid. The key of every table read from cultura/cultura_database/data/humans_clean.duckdb.")
    name_en: str | None = Field(None, description="English label. Table individuals.")
    description_en: str | None = Field(None, description="English one-line Wikidata description. Table individuals.")
    occupations_en: str | None = Field(None, description="English labels of P106, semicolon-joined, 'historian; writer'. Table individuals.")
    birth_date: Date | None = Field(None, description="P569 with its precision, the Wikidata code turned into a word — 11 day, 10 month, 9 year, 8 decade, 7 century, 6 millennium. Table individuals, birthdate and birthdate_precision.")
    death_date: Date | None = Field(None, description="P570, on the same terms. Empty where Wikidata states the death as an unknown value, a blank node such as '_:bn1144746'.")
    floruit_period_start: int | None = Field(None, description="First year Cultura takes the individual to have been active. Table individuals_floruit_period.")
    floruit_period_end: int | None = Field(None, description="Last year of that window.")
    floruit_method: str | None = Field(None, description="How the window was obtained, individuals_floruit_period.method: 'works_span' from the dates of their works, 'birth_death' from a life, and others.")
    polities: tuple[Polity, ...] = Field((), description="The Cliopatria polities the individual is matched to, 'Peloponnesian League'. Table individuals_cliopatria, one row per polity, longest overlap first.")
    polity_ids: tuple[int, ...] = Field((), description="Cultura's integer id of each of those polities, in the same order.")
    polity_overlap_years: tuple[int, ...] = Field((), description="Years of the floruit window spent in each of those polities, in the same order.")
    enwiki_url: str | None = Field(None, description="The English Wikipedia article. Table wikimedia_links, site 'en.wikipedia.org'.")


class WikidataWork(BaseModel):
    """A work's item in Wikidata, e.g. Q639493 History of the Peloponnesian War, Q69539 Politics."""

    qid: str = Field(..., description="The work's Wikidata item, 'Q639493'.")
    label: str | None = Field(None, description="Its English label, 'History of the Peloponnesian War'. Falls back to the qid when the item has no English label.")
    instance_of: tuple[str, ...] = Field((), description="P31, English labels, 'historical non-fiction work', 'version, edition or translation'.")
    genre: tuple[str, ...] = Field((), description="P136, English labels, 'historiography', 'comedy'.")
    form_of_creative_work: tuple[str, ...] = Field((), description="P7937, English labels, 'play'.")
    authors: tuple[str, ...] = Field((), description="P50, the qids of the item's authors, 'Q41683'. Joins CulturaIndividual.wikidata_id, which is how Work.creator can be checked against Wikidata.")
    retrieved_on: date | None = Field(None, description="The day the item was read from the Wikidata SPARQL endpoint. Wikidata changes continuously.")


class Criterion(BaseModel):
    """A criterion that divides groups and the value it takes, e.g. Sex: male, Ownership status: enslaved, Ancestry: foreign."""

    name: str = Field(..., description="The criterion that draws a boundary between groups: 'Sex', 'Age', 'Ownership status', 'Ancestry', 'Residence', 'Wealth', 'Kinship role', 'Occupation'.")
    value: str | None = Field(None, description="The value the criterion takes, as prompt_group_criteria.md fixes them — for Sex: 'male', 'female', 'any', 'unspecified'. Free text for Occupation.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where this criterion value came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Group(BaseModel):
    """A social group defined by its criteria, e.g. Slaves, Metics, Citizens of Greek city-states, Poor citizen man."""

    name: str = Field(..., description="The group the rule applies to, in the text's own general terms, 'Slaves', 'Magi'.")
    emic_label: str | None = Field(None, description="The group's own-language name, 'Graeci', 'politai'.")
    canonical_groups: tuple[str, ...] = Field((), description="The canonical groups the group label falls under, one per axis — 'High-born men' gives ['Nobles', 'Men']. Answered once per distinct group label.")
    criteria: tuple[Criterion, ...] = Field((), description="The criterion values that define the group — the group is this list, an intersectional cell of the criteria. For an archetype, written by hand: 'Poor citizen man' is Ownership status free, Ancestry native, Residence resident, Sex male, Age adult; a slave only Residence resident; a criterion not listed is one whose positive value the group does not hold. For a rule's group, the eight criteria a model judged for the group label within its polity from background knowledge, the resource and verbatim withheld; notebooks 27 and 28 analyse these through rules_with_criteria.tsv. On 2 rules the model's answer differs from that file, whose group_criterion_vectors.tsv was edited after the run: Ancestry 'foreign' became 'native' for Athenians in Archaic Aegina and in Syracuse.")
    immutability: int | None = Field(None, description="How hard it is to leave the group, 1 easy to 5 impossible.")
    polity: Polity | None = Field(None, description="The polity the group is defined within: 'Classical Athens' for the archetypes, the rule polity for a rule's group — the criteria of 'Athenians' differ in Athens and in Syracuse.")
    requires_rights_definition: bool | None = Field(None, description="True when the group cannot be defined without naming a right — 'citizens' — which makes a rule about it circular.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class TargetedGroup(BaseModel):
    """The group a rule applies to and whether it gains or loses, e.g. Slaves LESS, Citizens MORE."""

    group: Group = Field(..., description="The group the rule applies to: its name, canonical groups, how hard it is to leave, and its criteria within the rule polity.")
    directionality: Literal["MORE", "LESS"] = Field(..., description="Whether the group gets more or less of the resource, in the direction the text states.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class MentionedPolityTime(BaseModel):
    """The polities and years a work documents, e.g. Classical Athens and Classical Sparta, -431 to -411."""

    file_id: str | None = Field(None, description="Perseus.file_id of the translation the polity and time answers were keyed on, 'tlg0003.tlg001.1st1K-eng1' — perseus_id plus the version. One per work.")
    polities: tuple[Polity, ...] = Field((), description="Every polity the work documents, what it is about rather than where it was written, ['Classical Athens', 'Classical Sparta and Peloponnesian League'] — the model's semicolon-joined answer, split.")
    time_reference: Literal["contemporary", "past", "mixed"] | None = Field(None, description="Whether the work narrates its author's own time.")
    time_start: Date | None = Field(None, description="Earliest year narrated, -431. The model gives a year, written as text.")
    time_end: Date | None = Field(None, description="Latest year narrated, -411.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Resource(BaseModel):
    """What a rule gives or withholds, e.g. Protection from arbitrary dismissal, Right to citizenship, Access to education."""

    name: str = Field(..., description="What the group gains or loses, 'Protection from arbitrary dismissal'.")
    canonical_resource: str | None = Field(None, description="The canonical resource the resource label falls under — one of 39, named 'Right to X', 'Protection from X', or a new one when none fits. Answered once per distinct resource label.")
    resource_types: tuple[str, ...] = Field((), description="The broad kinds of resource canonical_resource is, from a fixed set of eight — Bodily Autonomy, Legal Standing, Household Authority, Material Wealth, Education, Political Power, Honor, Religious Standing — or ['UNCLASSIFIABLE']. Answered once per canonical resource.")
    materiality: int | None = Field(None, description="How material the resource is, 1 symbolic to 5 material.")
    generality: int | None = Field(None, description="How much of life the resource spans, 1 narrow to 5 general.")
    persistence: int | None = Field(None, description="How lasting the resource is, 1 momentary to 5 permanent.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Right(BaseModel):
    """A specific right, finer than a resource's category, e.g. Voting in the assembly, Eligibility for public office, Right to a dowry."""

    name: str | None = Field(None, description="The right, at a finer grain than Resource.canonical_resource, 'Eligibility for public office'.")
    canonical_resource: str | None = Field(None, description="The canonical resource that right sits under.")
    is_new_right: bool | None = Field(None, description="True when the model coined the right rather than picking an existing one. Missing from 424 of 1 011 answers.")
    category: str | None = Field(None, description="Its category — 'Political', 'Legal', 'Economic', 'Religious & family' or 'Military' — for the 19 rights notebook 29 draws, from its RIGHTS_CATEGORIES; empty for any other right.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Rule(BaseModel):
    """A rule linking a group to a resource, extracted from a text, e.g. Slave dismissal at season end, Female exclusion from courts."""

    rule_id: str = Field(..., description="'<file_id>::<index>', the position of the rule in the extraction answer for its text. Every answer is joined on it, except the group and resource categories, joined on the label they classify, and the group criteria, joined on the pair of group label and rule polity.")
    perseus_id: str = Field(..., description="The work the rule comes from, Work.perseus_id, 'tlg0086.tlg035'.")
    file_id: str = Field(..., description="The text the rule was read from, Perseus.file_id — the one translation of the work that was sent to the model. It is cut into chunks of at most 15 pages of 1 000 characters, one call per chunk.")

    rule_name: str = Field(..., description="A 3-6 word label a lay reader understands, 'Slave dismissal at season end'.")
    rule_polity: Polity | None = Field(None, description="The polity whose rule it is, which is not always the author's: a Roman writer on 5th-century Athens gives 'Classical Athens'. 'Mythological / legendary setting' for a heroic-age narrative.")
    rule_date: Date | None = Field(None, description="The year the rule was in force, -500. The model gives a year.")
    rule_contemporarity: int | None = Field(None, description="0 or 1, as the prompt defines it: 0 when the rule is in force in the author's own lived society, 1 when it belongs to the past. Inverted relative to verbatim_contemporary, where 1 means the author's own time; notebook 14 flips it (1 - value) into rules_dataset_april_2026.tsv so that 1 means contemporary there. This column keeps the model's answer unflipped.")

    criteria: tuple[str, ...] = Field((), description="The boundaries the rule draws, from the prompt's fixed set: Gender, Citizenship, Occupation, Age, Lineage, Nobility, Wealth / Properties, Ethnicity, Education, Freedom, Religion, Health.")
    verbatim: tuple[str, ...] = Field((), description="The quotations that prove the rule, copied from the text. The prompt requires at least one, yet 5 answers come back without any.")
    verbatim_contemporary: int | None = Field(None, description="1 if the quotation is about the author's own time, 0 if about a distant past, empty if it cannot be told.")
    verbatim_factuality: int | None = Field(None, description="1 if the quotation states a fact, 0 an opinion, empty if it cannot be told.")
    rule_confidence: int | None = Field(None, description="1 to 10: how certain the model is of the whole extracted rule — criteria, group, resource, directionality and verbatim taken together, not any one of them. Missing on 8 answers.")

    targeted_group: TargetedGroup = Field(..., description="The group the rule applies to, paired with the direction the rule moves it in: a group alone says nothing without whether it gains or loses the resource.")

    resource: Resource = Field(..., description="Everything known about what the group gains or loses: its label from the extraction, its canonical resource and broad types, and how material, general and lasting it is.")

    right: Right | None = Field(None, description="The specific right the rule is about, finer than the resource's canonical category.")

    verbatim_opinion_vs_fact: int | None = Field(None, description="How factual the verbatim is, 1 opinion to 5 fact.")
    rule_tautology: int | None = Field(None, description="0 or 1: 1 if the rule holds by definition of the group — 'citizens have citizenship'.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Work(BaseModel):
    """A work of the corpus with its author and its texts, e.g. tlg0003.tlg001 History of the Peloponnesian War, tlg0086.tlg035 Politics."""

    perseus_id: str = Field(..., description="The work, 'tlg0003.tlg001': Perseus.perseus_id. One row per work in the perseus table.")
    title: str | None = Field(None, description="The work's English title as the project uses it, 'History of the Peloponnesian War': perseus_works_wikidata.tsv perseus_title of the selected English translation — the TEI title of that file, filled by hand for the public-domain texts Perseus does not ship.")
    author_name: str | None = Field(None, description="The author's name as the project uses it, 'Thucydides': perseus_works_wikidata.tsv perseus_author, the TEI author, with notebook 05's corrections — tlg0062 is 'Lucian of Samosata', tlg0061 'Pseudo-Lucian'.")
    author_impact_date: Date | None = Field(None, description="The date the work is dated to: the author's impact date, checked by hand in perseus_authors_cleaned.tsv, with its precision — 'year', 'century', 'day'. Not Cultura's floruit, which creator carries. Empty for the three authors marked 'DEPENDS ON THE TEXT': the Old Testament, the Homeric Hymns, the Greek Anthology.")
    author_cliopatria_polity: str | None = Field(None, description="The author's Cliopatria polity as the project fixed it, 'Roman Empire;(Roman Empire)'. perseus_authors_cleaned.tsv, the old Cultura export, corrected by hand where it was missing.")
    period: str | None = Field(None, description="The period author_impact_date.year falls in: 'Classical (500–360 BCE)', 'Late Classical (354–165 BCE)', 'Hellenistic & Early Roman (165 BCE – 105 CE)' or 'High Roman Empire (135–230 CE)', the windows of notebook 05. Empty for a year outside them.")
    is_historian: bool | None = Field(None, description="True when the author writes as a historian or biographer — 12 authors. perseus_works_wikidata.tsv historian; the script that set it is not in the repository.")
    is_scientific: bool | None = Field(None, description="True for a scientific or technical work. perseus_works_wikidata.tsv is_scientific; the script that set it is not in the repository.")
    polity_group: str | None = Field(None, description="Cultural group of the polities the work documents — 'Greek', 'Greco-Roman', 'Roman', 'Persian', 'Ancient Near East' — polity_mentioned mapped through POLITY_TO_GROUP. Historians only. perseus_works_wikidata.tsv.")
    keep_greek_focus: bool | None = Field(None, description="True when every polity the work documents is Greek or Greco-Roman. A historian's work failing it is left out of the final dataset. perseus_works_wikidata.tsv.")
    selected_file_id: str | None = Field(None, description="Perseus.file_id of the one English translation kept for the work, the latest: perseus_works_wikidata.tsv selected_english_translation. The text the rules were extracted from. 581 works have one.")
    in_final_dataset: bool = Field(False, description="True for the works of final_dataset_for_criteria.tsv, the corpus notebook 05 builds: a selected English translation, a dated author, not the New Testament, and for historians a Greek focus.")
    source_type: str | None = Field(None, description="Kind of evidence the work is — legal_constitutional, oration, historical, contemporary_treatise, entertainment, religious_scriptural — set by hand-written rules on author, title and genre in classify_source_type.py, applied here to every work. The rules were written for the authors of the final dataset; for other authors they fall back on genre.")
    source_type_description: str | None = Field(None, description="What that source type captures, in the words of classify_source_type.py.")
    creator: CulturaIndividual | None = Field(None, description="The author of the work, as Cultura records them. Matched from Perseus.author_code to a qid by match_authors_wikidata.py and checked by hand in perseus_authors_cleaned.tsv. Empty for an author with no person in Cultura — 'Anonymous', or the Didache, whose qid is a work.")
    wikidata_work: WikidataWork | None = Field(None, description="The work's Wikidata item. perseus_works_wikidata.tsv matches each file to an item; when the files of one work were matched to different items, the match with the highest confidence is kept, then the one most files share. Empty for a work no file was matched for.")
    rules_id: tuple[str, ...] = Field((), description="Rule.rule_id of every rule extracted from the work, in extraction order. The 1 011 final rules come from 122 works; every other work has none.")
    factuality: int | None = Field(None, description="How directly the work documents the social rules of its author's era: 5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative. 391 non-historian works. The model sees author, title and genre, not the text, as for is_mythological and polity_mentioned.")
    is_mythological: int | None = Field(None, description="0 or 1: 1 when the work is set in myth rather than history. 390 works. The script that produced it is not in the repository, so its model and prompt are unknown.")
    polity_mentioned: MentionedPolityTime | None = Field(None, description="The polities and the time the work documents, as a model judged them from author, title and genre, the text unseen. 181 works, historians and pseudo-authors only, so only 4 works carry both this and factuality.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")

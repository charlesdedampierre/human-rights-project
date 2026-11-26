"""The data model shared by every use case (greeks, ming).

Only what holds for any polity and any kind of source lives here. A use case extends these models with
its own fields in scripts/<use case>/database/datamodel.py — the Perseus file of a Greek rule, the
consolidated Greek groups — and never adds them here.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class AIAnswer(BaseModel):
    """Which model gave a value, with which prompt and why, e.g. google/gemini-3-flash-preview on prompt_polity_time.md."""

    model_name: str | None = Field(None, description="The exact model id that answered, 'google/gemini-3-flash-preview', read from the run log of the classifier. The same prompt to another model gives other answers.")
    prompt_id: str | None = Field(None, description="The prompt that was sent, by its file in scripts/<use case>/classification/prompt/, 'core_prompt_V1.md'. The file is the prompt in full.")
    reasoning: str | None = Field(None, description="Why the model gave this value, in its own words. Empty when the prompt asks for no justification. One reasoning often covers several fields of a row, the whole extracted rule for instance, and is then repeated on each.")


class Provenance(BaseModel):
    """Where one value came from: the source read, the rule applied, or the model that judged it."""

    raw: tuple[str, ...] = Field((), description="Where the value was read, as 'file: key' — 'classifications/core_v1_random100/tlg0004.tlg001.perseus-eng2.json: extracted_rules[0].group'. Paths are under data/<use case>/clean/ unless they name another place.")
    inputs: tuple[str, ...] = Field((), description="For a value computed from other fields of this database, those fields — the period from author_impact_date.")
    rule: str | None = Field(None, description="For a computed value, what was done, in one sentence.")
    ai_answer: AIAnswer | None = Field(None, description="Set when a language model produced the value — which model, which prompt, and why. A value with this is a judgement, not a lookup, and a rerun can change it.")
    retrieved_on: date | None = Field(None, description="The day the source was read, for sources that change.")


PROVENANCE = "Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave."


class Date(BaseModel):
    """A date as precisely as its source knows it, e.g. -0460-01-01 known to the decade, the year 1368, the 5th century BCE."""

    iso: str | None = Field(None, description="The date as an ISO string, '-0460-01-01'. A leading minus is a date before the common era. Empty when the source gives a bare year, and then `year` alone carries it.")
    year: int | None = Field(None, description="The year alone, read off `iso` where there is one and stated outright where there is not. Negative before the common era. What nearly every analysis uses.")
    precision: Literal["day", "month", "year", "decade", "century", "millennium"] | None = Field(None, description="How precisely the source states the date. A date known only to the century still reads as a full ISO string, so this is the only way to know it is not one.")


class Polity(BaseModel):
    """A state or political community, e.g. Classical Athens, Roman Empire, Ming dynasty."""

    name: str = Field(..., description="The polity's name as the source spells it, 'Classical Athens', 'Ming dynasty'. Cliopatria's spelling where it comes from Cultura; the model's own where a model named it, which need not match Cliopatria.")
    cliopatria_id: int | None = Field(None, description="The polity's id in Cliopatria, as Cultura numbers it, 204 for the Roman Empire. Found by exact name among Cliopatria's polities for a polity a model named, and empty when the name is not one of them.")
    inception_date: Date | None = Field(None, description="The first year the polity held any territory, the earliest start of its periods in Cliopatria, -31 for the Roman Empire. Cliopatria states years, so the precision is 'year'.")
    dissolution_date: Date | None = Field(None, description="The last year it held any, the latest end of its periods, 394 for the Roman Empire. A polity that lasts to Cliopatria's last year has not been dissolved at all.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from: the name's source, and how the polity was found in Cliopatria.")


class PopulationInPolity(BaseModel):
    """How many a group numbers within one polity, e.g. slaves in Classical Athens, 0.16 million."""

    polity: Polity = Field(..., description="The polity the number is for, 'Classical Athens'.")
    population_millions: float | None = Field(None, description="The group's population there, in millions.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where the number came from.")


class Criterion(BaseModel):
    """A criterion that divides groups and the value it takes, e.g. Sex: male, Ownership status: enslaved, Ancestry: foreign."""

    name: str = Field(..., description="The criterion that draws a boundary between groups: 'Sex', 'Age', 'Ownership status', 'Ancestry', 'Residence', 'Wealth', 'Kinship role', 'Occupation'.")
    value: str | None = Field(None, description="The value the criterion takes — for Sex: 'male', 'female', 'any', 'unspecified'. Free text for Occupation.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Group(BaseModel):
    """A social group defined by its criteria, e.g. Slaves, Metics, Women in Classical Athens, Mean people (jianmin) in Ming China."""

    name: str = Field(..., description="The group the rule applies to, in the text's own general terms, 'Slaves', 'Magi', 'Eunuchs'.")
    emic_label: str | None = Field(None, description="The group's own-language name, 'politai', 'jianmin'.")
    canonical_groups: tuple[str, ...] = Field((), description="The canonical groups the group label falls under, one per axis — 'High-born men' gives ['Nobles', 'Men']. Answered once per distinct group label.")
    criteria: tuple[Criterion, ...] = Field((), description="The criterion values that define the group — the group is this list, an intersectional cell of the criteria, judged for the group label within its polity.")
    immutability: int | None = Field(None, description="How hard it is to leave the group, 1 easy to 5 impossible.")
    polity: Polity | None = Field(None, description="The polity the group is defined within, the rule polity — the criteria of 'Athenians' differ in Athens and in Syracuse.")
    population_in_polity: tuple[PopulationInPolity, ...] = Field((), description="How many the group numbers, polity by polity.")
    requires_rights_definition: bool | None = Field(None, description="True when the group cannot be defined without naming a right — 'citizens' — which makes a rule about it circular.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class TargetedGroup(BaseModel):
    """The group a rule applies to and whether it gains or loses, e.g. Slaves LESS, Citizens MORE."""

    group: Group = Field(..., description="The group the rule applies to: its name, canonical groups, how hard it is to leave, and its criteria within the rule polity.")
    directionality: Literal["MORE", "LESS"] = Field(..., description="Whether the group gets more or less of the resource, in the direction the text states.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class MentionedPolityTime(BaseModel):
    """The polities and years a work documents, e.g. Classical Athens and Classical Sparta, -431 to -411."""

    polities: tuple[Polity, ...] = Field((), description="Every polity the work documents, what it is about rather than where it was written, ['Classical Athens', 'Classical Sparta and Peloponnesian League'].")
    time_reference: Literal["contemporary", "past", "mixed"] | None = Field(None, description="Whether the work narrates its author's own time.")
    time_start: Date | None = Field(None, description="Earliest year narrated, -431.")
    time_end: Date | None = Field(None, description="Latest year narrated, -411.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


MATERIALITY = "How concretely material the resource is, 1 immaterial (a voice before the throne) to 5 material (land, money, slaves)."
GENERALITY = "How broad or structural the resource is, 1 hyper-specific (one post, one privilege) to 5 structural (any office, the protection of the law). A resource at 1 or 2 is too narrow to compare groups on."
PERSISTENCE = "How long, in a member's life, the resource holds once gained or lost, 1 momentary (one audience, one gift) to 5 for life or inherited (a hereditary title). A resource at 1 or 2 is too fleeting to compare groups on."
MIN_SCORE = 3  # a right enters the comparison only with generality and persistence at MIN_SCORE or above


class Resource(BaseModel):
    """What a rule gives or withholds, e.g. Protection from arbitrary dismissal, Right to citizenship, Access to education."""

    name: str = Field(..., description="What the group gains or loses, 'Protection from arbitrary dismissal'.")
    canonical_resource: str | None = Field(None, description="The canonical resource the resource label falls under, named 'Right to X' or 'Protection from X'. Answered once per distinct resource label.")
    resource_types: tuple[str, ...] = Field((), description="The broad kinds of resource canonical_resource is, from the use case's fixed set — Bodily Autonomy, Legal Standing, Material Wealth, Education, Political Power, Honor, Religious Standing, … — or ['UNCLASSIFIABLE'].")
    materiality: int | None = Field(None, description=MATERIALITY)
    generality: int | None = Field(None, description=GENERALITY)
    persistence: int | None = Field(None, description=PERSISTENCE)
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Right(BaseModel):
    """A right to a resource, neither too specific nor too broad, e.g. Right to hold office, Right to a noble title, Right to a dowry.

    A right is kept for comparing groups only when its generality and persistence are both at MIN_SCORE or above:
    a hyper-specific or fleeting resource (a tribute mission, a promotion) says little about a group's standing.
    """

    name: str | None = Field(None, description="The right, named 'Right to X' after the resource it opens, at a finer grain than Resource.canonical_resource, 'Right to hold office', 'Right to a noble title'.")
    materiality: int | None = Field(None, description=MATERIALITY)
    generality: int | None = Field(None, description=GENERALITY)
    persistence: int | None = Field(None, description=PERSISTENCE)
    canonical_resource: str | None = Field(None, description="The canonical resource that right sits under.")
    is_new_right: bool | None = Field(None, description="True when the model coined the right rather than picking an existing one.")
    category: Literal["Political", "Legal", "Economic", "Religious & family", "Military"] | None = Field(None, description="The kind of right, one of five: voting or office is Political, standing before the law and protection of the body Legal, property and trade Economic, cult, marriage and household Religious & family, arms and service Military. Empty when none of the five fits or the right has not been classified.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Rule(BaseModel):
    """A rule linking a group to a resource, extracted from a text, e.g. Slave dismissal at season end, Female exclusion from courts."""

    rule_id: str = Field(..., description="The rule's id, unique within its use case.")
    work_id: str | None = Field(None, description="The primary work the rule was read from directly, Work.work_id — the Perseus text of a Greek rule. Empty for a rule read from an article.")
    article_id: str | None = Field(None, description="The article the rule was read from, Article.article_id, 'Zurndorfer 2023' — every Ming rule. Empty for a rule read from a primary work directly.")
    cited_work_ids: tuple[str, ...] = Field((), description="The primary works the article names as the source of the rule, by Work.work_id, 'Great Ming Code (1397)'. Empty when the rule is the reading work's own statement, or when it was read from the primary work itself.")
    cited_work_check: Literal["Named in the quote", "Named near the quote: check", "Not tied to this passage: unverified", "Checked by hand"] | None = Field(None, description="How firmly the article ties the verbatim to the cited work: named inside the quoted passage, named within 1,500 characters of it, named only elsewhere in the work, or checked by hand.")
    claim_type: Literal["stated rule", "practice", "interpretation"] | None = Field(None, description="What the verbatim reports: a rule the sources state, 'stated rule'; what people did whatever the rule, 'practice'; the modern author's own reading, 'interpretation'.")

    rule_name: str = Field(..., description="A 3-6 word label a lay reader understands, 'Slave dismissal at season end'.")
    period: Polity | None = Field(None, description="The period the rule is dated to, as a Polity with its start and end, 'High Roman Empire (135–205 CE)', 135 to 205.")
    rule_polity: Polity | None = Field(None, description="The polity whose rule it is, which is not always the author's: a Roman writer on 5th-century Athens gives 'Classical Athens'.")
    rule_date: Date | None = Field(None, description="The year the rule was in force, -500.")
    rule_contemporarity: int | None = Field(None, description="0 when the rule is in force in the author's own lived society, 1 when it belongs to the past.")

    criteria: tuple[str, ...] = Field((), description="The boundaries the rule draws, from a fixed set: Gender, Citizenship, Occupation, Age, Lineage, Nobility, Wealth / Properties, Ethnicity, Education, Freedom, Religion, Health.")
    verbatim: tuple[str, ...] = Field((), description="The quotations that prove the rule, copied from the text.")
    verbatim_english: tuple[str, ...] = Field((), description="An English translation of each verbatim, in the same order, for a verbatim in another language.")
    location_in_text: str | None = Field(None, description="Where the verbatim is in the work, as the text divides it: juan and section heading, '卷二十 刑律 鬥毆 奴婢毆家長'.")
    verbatim_contemporary: int | None = Field(None, description="1 if the quotation is about the author's own time, 0 if about a distant past, empty if it cannot be told.")
    verbatim_factuality: int | None = Field(None, description="1 if the quotation states a fact, 0 an opinion, empty if it cannot be told.")
    rule_confidence: int | None = Field(None, description="1 to 10: how certain the model is of the whole extracted rule — criteria, group, resource, directionality and verbatim taken together, not any one of them.")

    targeted_group: TargetedGroup = Field(..., description="The group the rule applies to, paired with the direction the rule moves it in: a group alone says nothing without whether it gains or loses the resource.")
    resource: Resource = Field(..., description="Everything known about what the group gains or loses: its label from the extraction, its canonical resource and broad types, and how material, general and lasting it is.")
    right: Right | None = Field(None, description="The specific right the rule is about, finer than the resource's canonical category.")

    verbatim_opinion_vs_fact: int | None = Field(None, description="How factual the verbatim is, 1 opinion to 5 fact.")
    rule_tautology: int | None = Field(None, description="0 or 1: 1 if the rule holds by definition of the group — 'citizens have citizenship'.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Author(BaseModel):
    """A person or body that wrote, compiled or issued a work, e.g. Huo Tao, Zhu Yuanzhang (Hongwu emperor), Harriet Zurndorfer."""

    name: str = Field(..., description="The name as the project writes it, 'Huo Tao', 'Zhu Yuanzhang (Hongwu emperor)', 'Harriet T. Zurndorfer'.")
    role: Literal["author", "compiler", "editor", "translator", "issuing authority"] | None = Field(None, description="What the person or body did for the work: wrote it, compiled it from other texts, edited it, translated it, or issued it in its name — an emperor for a code.")
    wikidata_id: str | None = Field(None, description="The person's Wikidata item, 'Q15903781' for Huo Tao. Empty when there is none or it was not looked up.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Article(BaseModel):
    """A modern scholarly publication rules are read from, e.g. Zurndorfer 2023, Human Trafficking and Piracy in Early Modern East Asia (Comparative Studies in Society and History)."""

    article_id: str = Field(..., description="The article's id, first author's surname and year as the rules cite it, 'Zurndorfer 2023'; a letter after the year tells two apart.")
    kind: Literal["journal article", "book chapter", "book", "dissertation", "working paper"] | None = Field(None, description="What sort of publication it is.")
    title: str = Field(..., description="The title as published, 'Human Trafficking and Piracy in Early Modern East Asia: Maritime Challenges to the Ming Dynasty Economy, 1370–1565'.")
    authors: tuple[Author, ...] = Field((), description="The authors, in the order the article gives them.")
    year: int | None = Field(None, description="The year of the issue it appeared in, which can follow its online date, 2023.")
    journal: str | None = Field(None, description="The journal, or for a chapter the book, or for a dissertation the university, 'Comparative Studies in Society and History'.")
    volume: str | None = Field(None, description="The volume, '65'.")
    issue: str | None = Field(None, description="The issue, '4'.")
    pages: str | None = Field(None, description="The page range, '1-30'.")
    publisher: str | None = Field(None, description="The publisher, 'Cambridge University Press'.")
    language: str | None = Field(None, description="The language it is written in, ISO 639-1, 'en'.")
    doi: str | None = Field(None, description="The DOI, lower case and without the resolver, '10.1017/s0010417523000270'.")
    url: str | None = Field(None, description="Where the full text was read, the open-access PDF or landing page.")
    licence: str | None = Field(None, description="The licence of that full text, 'cc-by', or empty when unknown.")
    openalex_id: str | None = Field(None, description="The article's OpenAlex work id, 'W4386418316'.")
    openalex_cited_by_count: int | None = Field(None, description="Citations of the article as OpenAlex counts them, read on `field_provenance['openalex_cited_by_count'].retrieved_on`. An undercount for the humanities.")
    rules: tuple[Rule, ...] = Field((), description="Every rule read from the article, in extraction order — the same rows as the rule table.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class WorkVersion(BaseModel):
    """One concrete text of a work that can be downloaded and read: the original edition or a translation, e.g. the Great Ming Code in the Chinese Wikisource transcription, Thucydides in Richard Crawley's 1874 English translation."""

    version_id: str = Field(..., description="The version's id, the work's id and where the text comes from, 'Great Ming Code (1397) | zh.wikisource'.")
    work_id: str = Field(..., description="The work this is a version of, Work.work_id.")
    title: str | None = Field(None, description="The title as the version gives it, '大明律', 'The Great Ming Code'.")
    language: str | None = Field(None, description="The language of the downloaded text, ISO 639-3: 'lzh' Classical Chinese, 'zho' modern Chinese, 'eng' English.")
    script: Literal["traditional", "simplified", "latin"] | None = Field(None, description="The script of the downloaded text.")
    is_translation: bool | None = Field(None, description="True for a translation, False for the text in the language the work was written in.")
    translators: tuple[Author, ...] = Field((), description="Who made the translation. Empty for an original-language text.")
    edition: str | None = Field(None, description="The printed edition the digital text was keyed or scanned from, as the source states it, '萬曆刊本', 'University of Washington Press'. Empty when the source does not say.")
    publication_date: Date | None = Field(None, description="When this version was published — the translation, or the printed edition the text was taken from.")
    publisher: str | None = Field(None, description="Who published that edition or translation.")
    source: Literal["zh.wikisource", "en.wikisource", "ctext", "archive.org", "gutenberg", "other"] | None = Field(None, description="Where the text was downloaded from.")
    url: str | None = Field(None, description="The page the text was downloaded from, 'https://zh.wikisource.org/wiki/大明律'.")
    licence: str | None = Field(None, description="The licence or copyright status the source states, 'public domain'.")
    file_path: str | None = Field(None, description="Path from the repository root to the downloaded plain text, 'data/ming/works/texts/great_ming_code_1397__zh.wikisource.txt'. Empty when the version is known but could not be downloaded.")
    coverage: Literal["complete", "partial", "excerpt"] | None = Field(None, description="How much of the work the downloaded text holds: all of it, part of it (some juan only), or only the passage the articles cite.")
    text_length: int | None = Field(None, description="Characters in the downloaded text, whitespace excluded — the measure that suits Chinese, which has no spaces between words.")
    word_count: int | None = Field(None, description="Whitespace-separated words, for a text in a language that separates them; empty for Chinese.")
    retrieved_on: date | None = Field(None, description="The day the text was downloaded.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Work(BaseModel):
    """A primary source: a text written in the period it documents or close to it, from which rules are read or which an article cites for them, e.g. tlg0003.tlg001 History of the Peloponnesian War, the Great Ming Code (1397)."""

    work_id: str = Field(..., description="The work's id, unique within its use case, 'tlg0003.tlg001', 'Great Ming Code (1397)'.")

    title: str | None = Field(None, description="The work's English title, 'History of the Peloponnesian War', 'Great Ming Code'.")
    original_title: str | None = Field(None, description="The title in the work's own language, romanised and in its script where known, 'Da Ming lü 大明律', 'Historiai'.")
    english_translation: str | None = Field(None, description="A published English translation of the work, as a short reference, 'Jiang Yonglin, The Great Ming Code (2005)'. Empty for a work written in English or with no translation known.")
    version: WorkVersion | None = Field(None, description="The version of the work the project reads: an English translation when one can be downloaded, otherwise the text in its original language. Empty when no version could be downloaded.")
    versions: tuple[WorkVersion, ...] = Field((), description="Every downloadable version found, the one in `version` among them.")
    kind: str | None = Field(None, description="What sort of text the work is, in a few words, 'Law code', 'Veritable records', 'Lineage instructions', 'Journal article', 'PhD dissertation'.")
    description: str | None = Field(None, description="What the work is and why it matters for the rules, in one to three sentences.")
    authors: tuple[Author, ...] = Field((), description="The authors, compilers or issuing authority, in the order the work gives them. Empty for an anonymous or collective work.")

    date: Date | None = Field(None, description="When the work came into being — composed, promulgated, compiled or published, as `date_type` says — 1397 for the Great Ming Code.")
    date_as_written: str | None = Field(None, description="The date as the source states it when one year does not say it all, '1509; rev. 1587', '1418–1630s', 'c. 1580s'.")
    date_type: str | None = Field(None, description="What the date marks, 'Promulgation of the final version', 'Compilation period', 'Publication', 'Composition (approximate)'.")
    period: str | None = Field(None, description="The period the work is dated to, by its creator's impact date.")
    period_covered: str | None = Field(None, description="The span the work documents and the rules it gives hold for, in words, '1368–1644: Ming law, in force from its final version (1397) to the end of the dynasty'. The years themselves are in polity_mentioned.")
    polity_mentioned: MentionedPolityTime | None = Field(None, description="The polities and the time the work documents.")


    wikidata_id: str | None = Field(None, description="The work's Wikidata item, 'Q1037282' for the Great Ming Code.")

    cited_in: tuple[str, ...] = Field((), description="The articles that cite the work for a rule, by Article.article_id, 'Chevaleyre 2023', 'Ha 2024'. The inverse of Rule.cited_work_ids.")
    cited_as: tuple[str, ...] = Field((), description="Every form under which those articles cite it, as they write it, 'Great Ming Code (1397)', 'Da Ming lü (1397)'. Several forms name one work.")

    source_type: str | None = Field(None, description="Kind of evidence the work is — legal_constitutional, oration, historical, contemporary_treatise, entertainment, religious_scriptural.")
    source_type_description: str | None = Field(None, description="What that source type captures.")
    factuality: int | None = Field(None, description="How directly the work documents the social rules of its author's era: 5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative.")
    rules: tuple[Rule, ...] = Field((), description="Every rule extracted from the work, in extraction order — the same rows as the rule table.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class FieldSource(BaseModel):
    """Where one field of the database comes from and when it was added, e.g. rule.rule_date: step 4, AI, prompt_polity_time.md."""

    step: int = Field(..., description="The order in which the data was added, as the use case numbers its sources. A field computed from others takes the step of its latest input.")
    source: str = Field(..., description="The source in words, 'Perseus canonical-greekLit', 'Gemini classifier'.")
    table_name: str = Field(..., description="The DuckDB table, 'rule'.")
    field: str = Field(..., description="The field, as a path through nested models, 'targeted_group.group.criteria[].value'. [] marks a list.")
    method: Literal["read", "computed", "AI"] = Field(..., description="'read' when the value is copied from its source, 'computed' when a rule derived it, 'AI' when a language model judged it.")
    origin: tuple[str, ...] = Field((), description="Where the values are read, generalised over rows, 'classifications/rule_polity_time*/_batch_*.json: scores[].rule_date'. Paths are under data/<use case>/clean/ unless they name another place.")
    inputs: tuple[str, ...] = Field((), description="For a computed field, the fields it is computed from.")
    rule: str | None = Field(None, description="For a computed field, how, in one sentence.")
    model_names: tuple[str, ...] = Field((), description="For an AI field, every model that produced its values.")
    prompt_ids: tuple[str, ...] = Field((), description="For an AI field, every prompt sent.")
    description: str | None = Field(None, description="The field's own description from the data model.")

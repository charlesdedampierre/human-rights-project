from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class PerseusTeiHeader(BaseModel):
    title: str | None = Field(None, description="<title>, in the language of the text — 'Περί φυσικῶν δυνάμεων' for a Greek edition, 'History of the Peloponnesian War' for a translation.")
    author: str | None = Field(None, description="<author>, as typed by whoever encoded the file. Not normalised: 'Lucian of Samosata' and 'Lucian of Samosota' are the same man.")
    editors: tuple[str, ...] = Field((), description="Every <editor>, in document order. Translators are encoded here too, so this is where the translator of an English version is.")
    publisher: str | None = Field(None, description="<publisher> of the digital edition, 'Cultural Heritage Langauge Technologies' — Perseus' own spelling.")
    pub_place: str | None = Field(None, description="<pubPlace>.")
    pub_date: str | None = Field(None, description="The first <date> in the header, free text: '1914', '1919-1923', 'November 1, 2005'. It is the printed source's date on most files and the encoding date on some, and nothing in the header says which.")
    source_bibl: str | None = Field(None, description="<bibl>, the printed book the digital text was keyed from.")
    languages: tuple[str, ...] = Field((), description="The ident attribute of every <language>, ('eng', 'grc'). A translation usually lists Greek too, so this is not the language of the text — PerseusVersion.lang is.")
    extent: str | None = Field(None, description="<extent>, 'about 680Kb'.")
    funder: str | None = Field(None, description="<funder>.")
    principal: str | None = Field(None, description="<principal>, 'Gregory Crane'.")


class PerseusVersion(BaseModel):
    urn: str = Field(..., description="CTS URN of the edition or translation, 'urn:cts:greekLit:tlg0003.tlg001.perseus-eng6'. Its last segment, with the work id before it, is the file id every downstream table is keyed on: 'tlg0003.tlg001.perseus-eng6'.")
    kind: Literal["edition", "translation"] = Field(..., description="<ti:edition> is the text in the language it was written in, <ti:translation> is a translation of it.")
    lang: str | None = Field(None, description="xml:lang of the version, 'grc', 'eng', 'lat', 'ger', 'fre'.")
    label: str | None = Field(None, description="<ti:label>, the title of this version.")
    description: str | None = Field(None, description="<ti:description>, the bibliographic reference of the printed source: 'Thucydides. History of the Peloponnesian War. Crawley, Richard, translator. London: J. M. Dent, 1914.'")
    file_path: str | None = Field(None, description="Path of the XML file under canonical-greekLit/data, 'tlg0003/tlg001/tlg0003.tlg001.perseus-eng6.xml'. Empty when the catalogue lists a version whose file is not shipped — the copyrighted translations PublicDomainTranslation replaces.")
    tei_header: PerseusTeiHeader | None = Field(None, description="The header of that file.")
    text_length: int | None = Field(None, description="Characters in the <body>, counted at extraction by extract_perseus.py.")
    word_count: int | None = Field(None, description="Whitespace-separated tokens in the <body>, counted at extraction.")


class PerseusWork(BaseModel):
    urn: str = Field(..., description="CTS URN of the work, 'urn:cts:greekLit:tlg0003.tlg001'. Read from the work's __cts__.xml.")
    author_code: str = Field(..., description="TLG code of the text group, 'tlg0003' — the author. The first folder of the path.")
    work_code: str = Field(..., description="TLG code of the work within its text group, 'tlg001'. The second folder of the path.")
    groupname: str | None = Field(None, description="<ti:groupname> of the text group's __cts__.xml, 'Thucydides'. The one author name Perseus spells the same way on every file of an author.")
    title: str | None = Field(None, description="<ti:title> in English, 'History of the Peloponnesian War'.")
    lang: str | None = Field(None, description="xml:lang of the work, the language it was written in — 'grc' for nearly all.")
    versions: tuple[PerseusVersion, ...] = Field((), description="Every edition and translation the work's __cts__.xml lists, in its order. 1 612 files across 100 authors.")


class PublicDomainTranslation(BaseModel):
    file_id: str = Field(..., description="The file id the text is saved under, in Perseus' own form, 'tlg0086.tlg003.perseus-eng1' — so it takes the place of the copyrighted Perseus version with the same id, or adds one for a work Perseus ships no English for.")
    author_code: str = Field(..., description="TLG code of the author, 'tlg0086'.")
    work_code: str = Field(..., description="TLG code of the work, 'tlg003'.")
    label: str = Field(..., description="'Author, Title (Translator Year)', 'Aristotle, Athenian Constitution (Kenyon 1921)'. The only place the translator and the year are recorded.")
    site: Literal["Wikisource", "Project Gutenberg"] = Field(..., description="Where the text was fetched.")
    urls: tuple[str, ...] = Field(..., min_length=1, description="The page or pages fetched, in order — several when Wikisource splits a work book by book.")
    reason: Literal["copyrighted_in_perseus", "no_english_in_perseus"] = Field(..., description="Why it was fetched: the Perseus English file is flagged copyrighted and not migrated (fetch_copyright_english.py, 13 texts), or Perseus has no English at all (fetch_english_not_in_perseus.py, 3 texts). Every translation is US public domain.")
    file_path: str = Field(..., description="Where the plain text was written, under data/full-text-data/.")
    text_length: int | None = Field(None, description="Characters in the saved text.")


class CulturaIndividual(BaseModel):
    wikidata_id: str = Field(..., description="The individual's qid. Table individuals of humans_clean.sqlite3.")
    name_en: str | None = Field(None, description="English label. What a Perseus author name is matched against, exactly, then with LIKE.")
    description_en: str | None = Field(None, description="English one-line Wikidata description.")
    occupations_en: str | None = Field(None, description="English labels of P106, joined.")
    birthdate: str | None = Field(None, description="P569, as an ISO string, '-0460-01-01'.")
    deathdate: str | None = Field(None, description="P570, on the same terms.")


class CulturaImpactDate(BaseModel):
    wikidata_id: str = Field(..., description="The individual's qid. Table individuals_impact_date.")
    impact_date: str | None = Field(None, description="The year Cultura takes the individual to have been active, as an ISO string.")
    precision_name: str | None = Field(None, description="How precisely that year is known: 'day', 'year', 'decade', 'century'.")


class CulturaCliopatriaMatch(BaseModel):
    wikidata_id: str = Field(..., description="The individual's qid. Table individuals_cliopatria; an individual has one row per polity.")
    polity_name: str | None = Field(None, description="The Cliopatria polity, as Cliopatria spells it, 'Ptolemaic Kingdom'.")
    polity_id: int | None = Field(None, description="Cultura's integer id for that polity.")
    impact_date: str | None = Field(None, description="The impact date the polity match was made on.")


class CulturaSitelink(BaseModel):
    wikidata_id: str = Field(..., description="The individual's qid. Table sitelinks.")
    site: str = Field(..., description="The Wikimedia edition, 'enwiki' — the only one read here.")
    url: str | None = Field(None, description="The article's URL.")


class WikidataWork(BaseModel):
    qid: str = Field(..., description="The work's Wikidata item, 'Q639493'.")
    label: str | None = Field(None, description="Its English label, 'History of the Peloponnesian War'.")
    instance_of: tuple[str, ...] = Field((), description="P31, English labels, 'historical non-fiction work', 'version, edition or translation'.")
    genre: tuple[str, ...] = Field((), description="P136, English labels, 'historiography', 'comedy'.")
    form_of_creative_work: tuple[str, ...] = Field((), description="P7937, English labels, 'play'.")


class ExtractedRule(BaseModel):
    criteria: tuple[str, ...] = Field(..., description="The boundaries the rule draws, from the prompt's fixed list: Gender, Citizenship, Occupation, Age, Lineage, Nobility, Wealth / Properties, Ethnicity, Education, Freedom, Religion, Health.")
    rule: str = Field(..., description="A 3-6 word label a lay reader understands, 'Slave dismissal at season end'.")
    group: str = Field(..., description="The group the rule applies to, in the text's own general terms, 'Slaves', 'Magi'.")
    resource: str = Field(..., description="What the group gains or loses, 'Protection from arbitrary dismissal'.")
    directionality: Literal["MORE", "LESS"] = Field(..., description="Whether the group gets more or less of the resource, in the direction the text states.")
    verbatim: tuple[str, ...] = Field((), description="The quotations that prove the rule, copied from the text. The prompt requires at least one, yet some answers come back without the key.")
    contemporary: Literal[0, 1] | None = Field(None, description="1 if the quotation is about the author's own time, 0 if about a distant past, None if it cannot be told.")
    factuality: Literal[0, 1] | None = Field(None, description="1 if the quotation states a fact, 0 an opinion, None if it cannot be told.")
    reasoning: str | None = Field(None, description="Why the model extracted the rule, grounded in the quotation.")
    confidence: int | None = Field(None, ge=1, le=10, description="The model's certainty in the extraction, 1 to 10.")


class RuleExtraction(BaseModel):
    file_id: str = Field(..., description="The text the rules were read from. Raw key '_file_id'. A rule is identified downstream as '<file_id>::<position in extracted_rules>'.")
    perseus_author: str | None = Field(None, description="Raw key '_perseus_author', given to the model as context.")
    perseus_title: str | None = Field(None, description="Raw key '_perseus_title', given to the model as context.")
    n_chunks: int | None = Field(None, description="Raw key '_n_chunks'. The text is cut into chunks of at most 15 pages of 1 000 characters, each chunk is one call, and the rules of all chunks are concatenated here.")
    input_tokens: int | None = Field(None, description="Raw key '_input_tokens', summed over chunks.")
    output_tokens: int | None = Field(None, description="Raw key '_output_tokens', summed over chunks.")
    model: str = Field(..., description="Raw key '_model', 'google/gemini-3-flash-preview'.")
    prompt: str = Field(..., description="Raw key '_prompt', the prompt file, 'core_prompt_V1.md'.")
    extracted_rules: tuple[ExtractedRule, ...] = Field((), description="Every rule the model found in the text, in chunk order.")


class RuleDimensionsAnswer(BaseModel):
    rule_uid: str = Field(..., description="The rule scored, '<file_id>::<index>'. Prompt dimension_prompt_V1.md, one call per batch of rules.")
    resource_materiality: int | None = Field(None, ge=1, le=5, description="How material the resource is, 1 symbolic to 5 material.")
    materiality_reasoning: str | None = None
    resource_generality: int | None = Field(None, ge=1, le=5, description="How much of life the resource spans, 1 narrow to 5 general.")
    generality_reasoning: str | None = None
    resource_persistence: int | None = Field(None, ge=1, le=5, description="How lasting the resource is, 1 momentary to 5 permanent.")
    persistence_reasoning: str | None = None
    group_immutability: int | None = Field(None, ge=1, le=5, description="How hard it is to leave the group, 1 easy to 5 impossible.")
    immutability_reasoning: str | None = None
    rule_contemporarity: Literal[0, 1] | None = Field(None, description="1 if the rule is contemporary to the author.")
    contemporarity_reasoning: str | None = None
    opinion_vs_fact: int | None = Field(None, ge=1, le=5, description="1 opinion to 5 fact.")
    opinion_vs_fact_reasoning: str | None = None
    tautology: Literal[0, 1] | None = Field(None, description="1 if the rule holds by definition of the group — 'citizens have citizenship'.")
    tautology_reasoning: str | None = None


class RulePolityTimeAnswer(BaseModel):
    rule_uid: str = Field(..., description="The rule located. Prompt prompt_polity_time.md.")
    rule_polity: str | None = Field(None, description="The polity whose rule it is, which is not always the author's: a Roman writer on 5th-century Athens gives 'Classical Athens'. 'Mythological / legendary setting' for a heroic-age narrative.")
    rule_polity_reasoning: str | None = None
    rule_date: int | None = Field(None, description="The year the rule was in force. Negative for BCE.")
    rule_time_reasoning: str | None = None


class GroupMetaAnswer(BaseModel):
    group: str = Field(..., description="A group label as ExtractedRule.group gives it, '60-year-old men'. Answered once per distinct label, not per rule. Prompt prompt_group_meta_V3.md.")
    group_meta: tuple[str, ...] = Field((), description="The canonical groups it falls under, one per axis it is defined on — 'High-born men' gives ('Nobles', 'Men').")


class ResourceMetaAnswer(BaseModel):
    resource: str = Field(..., description="A resource label as ExtractedRule.resource gives it. Answered once per distinct label. Prompt prompt_resource_meta_V3.md.")
    resource_meta: str | None = Field(None, description="The canonical resource it falls under, named 'Right to X', 'Protection from X' or similar — one of 39 canonicals, or a new one when none fits.")


class ResourceTypeAnswer(BaseModel):
    resource_meta: str = Field(..., description="A canonical resource, ResourceMetaAnswer.resource_meta. Prompt prompt_resource_type_V1.md.")
    resource_type: tuple[Literal["Bodily Autonomy", "Legal Standing", "Household Authority", "Material Wealth", "Education", "Political Power", "Honor", "Religious Standing", "UNCLASSIFIABLE"], ...] = Field((), description="The broad kinds of resource it is, from a fixed list of eight, or ('UNCLASSIFIABLE',) when none fits.")


class ResourceGranularAnswer(BaseModel):
    rule_id: str = Field(..., description="The rule. Prompt prompt_resource_granular.md.")
    right: str | None = Field(None, description="The right the rule is about, at a finer grain than resource_meta.")
    parent_meta: str | None = Field(None, description="The canonical resource it sits under.")
    is_new: bool | None = Field(None, description="True when the model coined the right rather than picking an existing one.")
    reasoning: str | None = None


class CriterionReading(BaseModel):
    value: str = Field(..., description="The value the criterion takes for the group, from the axis' vocabulary, or 'unspecified'.")
    evidence: Literal["stated", "implied", "unspecified"] = Field(..., description="'stated' when the words of the verbatim say it, 'implied' when their meaning forces it, 'unspecified' otherwise. Historical knowledge of the polity is not evidence.")


class RuleCriteriaAnswer(BaseModel):
    rule_id: str = Field(..., description="The rule. The model sees only the verbatim. Prompt prompt_rule_criteria_from_text.md.")
    c_sex: CriterionReading | None = Field(None, description="male, female, any, unspecified.")
    c_age: CriterionReading | None = Field(None, description="adult, minor, elder, any, unspecified.")
    c_ownership_status: CriterionReading | None = Field(None, description="free, enslaved, freed, any, unspecified.")
    c_ancestry: CriterionReading | None = Field(None, description="native, foreign, mixed, any, unspecified.")
    c_residence: CriterionReading | None = Field(None, description="resident, non_resident, any, unspecified.")
    c_wealth: CriterionReading | None = Field(None, description="high, middle, low, any, unspecified.")
    c_occupation: CriterionReading | str | None = Field(None, description="A free string, or unspecified. On 9 of 1 010 answers the model returned a bare string, 'Galles', instead of a value and an evidence.")
    emic_label_in_text: str | None = Field(None, description="The noun the verbatim itself uses for the group, 'citizens', 'metoikoi'.")
    criterion_reasoning: str | None = None


class WorkFactualityAnswer(BaseModel):
    perseus_id: str = Field(..., description="The work, 'tlg0627.tlg002'. The model sees the author, title and genre, not the text. google/gemini-2.5-flash, classify_factuality_works.py.")
    factuality: int | None = Field(None, ge=1, le=5, description="5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative.")
    reason: str | None = None


class WorkMythologicalAnswer(BaseModel):
    perseus_id: str = Field(..., description="The work. The script that produced it is not in the repository.")
    is_mythological: Literal[0, 1] | None = Field(None, description="1 when the work is set in myth rather than history.")
    reason: str | None = None


class WorkPolityTimeAnswer(BaseModel):
    file_id: str = Field(..., description="The text. The model sees title and author metadata, not the text. google/gemini-3-flash-preview, prompt_work_polity_time.md; historians and pseudo-authors only.")
    mentioned_polities_in_work: str | None = Field(None, description="Every polity the work documents, semicolon-joined, 'Classical Athens; Classical Sparta and Peloponnesian League'.")
    mentioned_polity_reasoning: str | None = None
    mentioned_time_reference: Literal["contemporary", "past", "mixed"] | None = None
    mentioned_time_start_in_work: str | None = Field(None, description="Earliest year narrated, as a string, '-431'.")
    mentioned_time_end_in_work: str | None = Field(None, description="Latest year narrated, '-411'.")
    mentioned_time_reasoning: str | None = None


class AIAnswer(BaseModel):
    model_name: str | None = Field(None, description="The exact model id that answered, 'google/gemini-3-flash-preview'. The same prompt to another model gives other answers.")
    prompt_id: str | None = Field(None, description="The prompt sent, by its file in scripts/classifiers/prompt/, 'core_prompt_V1'. The file is the prompt in full.")


class Provenance(BaseModel):
    raw: tuple[str, ...] = Field((), description="The raw fields this value was built from, as 'Model.field' — 'PerseusTeiHeader.editors', 'CulturaImpactDate.impact_date', 'ExtractedRule.group'.")
    inputs: tuple[str, ...] = Field((), description="For a value computed from another computed one, the fields of the united model it was built on — the period from the year.")
    rule: str | None = Field(None, description="For a computed value, what was done to the inputs, in one sentence.")
    ai_answer: AIAnswer | None = Field(None, description="Set when a language model produced the value. A value with this is a judgement, and a rerun can change it.")
    retrieved_on: date | None = Field(None, description="The day the source was read. Wikidata changes continuously.")


class Date(BaseModel):
    year: int | None = Field(None, description="The year. Negative before the common era.")
    precision: Literal["day", "month", "year", "decade", "century", "millennium"] | None = Field(None, description="How precisely the source states it.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where this one date came from.")


class Author(BaseModel):
    author_code: str = Field(..., description="TLG code, 'tlg0003'. Raw: PerseusWork.author_code.")
    name: str | None = Field(None, description="Canonical name. Raw: PerseusTeiHeader.author, corrected where Perseus is inconsistent — tlg0061 is 'Pseudo-Lucian', tlg0062 'Lucian of Samosata'.")
    wikidata_id: str | None = Field(None, description="The author's qid, matched by name. Raw: CulturaIndividual.wikidata_id.")
    wikidata_name: str | None = Field(None, description="Raw: CulturaIndividual.name_en.")
    description: str | None = Field(None, description="Raw: CulturaIndividual.description_en.")
    occupations: tuple[str, ...] = Field((), description="Raw: CulturaIndividual.occupations_en.")
    birth: Date | None = Field(None, description="Raw: CulturaIndividual.birthdate.")
    death: Date | None = Field(None, description="Raw: CulturaIndividual.deathdate.")
    impact_date: Date | None = Field(None, description="The year every work of the author is dated to. Raw: CulturaImpactDate; filled by hand in enrich_authors.py where Cultura had none.")
    polities: tuple[str, ...] = Field((), description="Cliopatria polities of the author. Raw: CulturaCliopatriaMatch.polity_name; filled by hand in enrich_authors.py where Cultura had none.")
    cliopatria_ids: tuple[int, ...] = Field((), description="Raw: CulturaCliopatriaMatch.polity_id, in the order of `polities`.")
    wikipedia_url: str | None = Field(None, description="Raw: CulturaSitelink.url.")
    match_score: int | None = Field(None, description="Score of the name match: +100 for an exact name, bonuses for a Greek or Roman description and plausible dates, penalties otherwise. Authors above 120 are kept.")
    is_wikidata_id_checked: bool | None = Field(None, description="True if the match was confirmed by hand, False if rejected.")
    is_impact_date_checked: bool | None = Field(None, description="True if the impact date was confirmed by hand, False if rejected.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from, keyed by field name.")


class Edition(BaseModel):
    file_id: str = Field(..., description="'tlg0003.tlg001.perseus-eng6', the key rules are extracted on. Raw: PerseusVersion.urn or PublicDomainTranslation.file_id.")
    kind: Literal["edition", "translation"] | None = Field(None, description="Raw: PerseusVersion.kind.")
    lang: str | None = Field(None, description="Language of the text itself. Raw: PerseusVersion.lang.")
    label: str | None = Field(None, description="Raw: PerseusVersion.label, else PublicDomainTranslation.label.")
    editors: tuple[str, ...] = Field((), description="Editors and translators. Raw: PerseusTeiHeader.editors.")
    publisher: str | None = Field(None, description="Raw: PerseusTeiHeader.publisher.")
    pub_date: str | None = Field(None, description="Raw: PerseusTeiHeader.pub_date.")
    source_bibl: str | None = Field(None, description="Raw: PerseusTeiHeader.source_bibl, else PerseusVersion.description.")
    languages: tuple[str, ...] = Field((), description="Raw: PerseusTeiHeader.languages.")
    text_source: Literal["Perseus", "Wikisource", "Project Gutenberg"] = Field(..., description="Where the text the model read comes from. Raw: PublicDomainTranslation.site for the 16 texts Perseus does not ship.")
    text_path: str | None = Field(None, description="The plain text under data/full-text-data/.")
    n_characters: int | None = Field(None, description="Raw: PerseusVersion.text_length or PublicDomainTranslation.text_length.")
    n_words: int | None = Field(None, description="Raw: PerseusVersion.word_count.")
    n_pages: int | None = Field(None, description="n_words / 250.")
    is_selected_english_translation: bool | None = Field(None, description="True for the one English translation of the work that is sent to the model — the latest. 581 of 614 works have one.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from, keyed by field name.")


class WorkWikidataMatch(BaseModel):
    qid: str = Field(..., description="Raw: WikidataWork.qid.")
    label: str | None = Field(None, description="Raw: WikidataWork.label.")
    instance_of: tuple[str, ...] = Field((), description="Raw: WikidataWork.instance_of.")
    genre: tuple[str, ...] = Field((), description="Raw: WikidataWork.genre.")
    form_of_creative_work: tuple[str, ...] = Field((), description="Raw: WikidataWork.form_of_creative_work.")
    match_confidence: int | None = Field(None, ge=0, le=100, description="Confidence of the title match between Perseus and Wikidata. 0 means no match; 365 of 1 096 files match at 100. The script that made it is not in the repository.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from, keyed by field name.")


class Score(BaseModel):
    value: int | None = Field(None, description="The score.")
    reasoning: str | None = Field(None, description="The model's justification for it.")


class Rule(BaseModel):
    rule_id: str = Field(..., description="'<file_id>::<index>', the position of the rule in RuleExtraction.extracted_rules.")
    file_id: str = Field(..., description="The Edition the rule was read from. Raw: RuleExtraction.file_id.")
    name: str = Field(..., description="Raw: ExtractedRule.rule.")
    criteria: tuple[str, ...] = Field((), description="Raw: ExtractedRule.criteria.")
    group: str = Field(..., description="Raw: ExtractedRule.group.")
    group_meta: tuple[str, ...] = Field((), description="Raw: GroupMetaAnswer.group_meta, joined on the group label.")
    resource: str = Field(..., description="Raw: ExtractedRule.resource.")
    resource_meta: str | None = Field(None, description="Raw: ResourceMetaAnswer.resource_meta, joined on the resource label.")
    resource_type: tuple[str, ...] = Field((), description="Raw: ResourceTypeAnswer.resource_type, joined on resource_meta.")
    resource_granular: str | None = Field(None, description="Raw: ResourceGranularAnswer.right.")
    directionality: Literal["MORE", "LESS"] = Field(..., description="Raw: ExtractedRule.directionality.")
    verbatim: tuple[str, ...] = Field((), description="Raw: ExtractedRule.verbatim.")
    reasoning: str | None = Field(None, description="Raw: ExtractedRule.reasoning.")
    confidence: int | None = Field(None, description="Raw: ExtractedRule.confidence.")
    is_contemporary: bool | None = Field(None, description="Raw: ExtractedRule.contemporary, from the extraction pass.")
    is_fact: bool | None = Field(None, description="Raw: ExtractedRule.factuality, from the extraction pass.")
    polity: str | None = Field(None, description="The polity whose rule it is. Raw: RulePolityTimeAnswer.rule_polity.")
    polity_reasoning: str | None = Field(None, description="Raw: RulePolityTimeAnswer.rule_polity_reasoning.")
    date: Score | None = Field(None, description="The year the rule was in force. Raw: RulePolityTimeAnswer.rule_date and .rule_time_reasoning.")
    resource_materiality: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.resource_materiality and .materiality_reasoning.")
    resource_generality: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.resource_generality and .generality_reasoning.")
    resource_persistence: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.resource_persistence and .persistence_reasoning.")
    group_immutability: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.group_immutability and .immutability_reasoning.")
    rule_contemporarity: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.rule_contemporarity and .contemporarity_reasoning. A second reading of what is_contemporary answers, made on the rule rather than the text; the two can disagree.")
    opinion_vs_fact: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.opinion_vs_fact and .opinion_vs_fact_reasoning.")
    tautology: Score | None = Field(None, description="Raw: RuleDimensionsAnswer.tautology and .tautology_reasoning.")
    criteria_from_text: RuleCriteriaAnswer | None = Field(None, description="The group's criterion vector as the verbatim alone states it. Raw: RuleCriteriaAnswer.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from, keyed by field name. Every field but rule_id and file_id carries an ai_answer.")


class Work(BaseModel):
    perseus_id: str = Field(..., description="'tlg0003.tlg001'. Raw: PerseusWork.author_code and .work_code.")
    urn: str | None = Field(None, description="Raw: PerseusWork.urn.")
    title: str | None = Field(None, description="English title. Raw: PerseusWork.title, else the label of the selected English translation.")
    original_language: str | None = Field(None, description="Raw: PerseusWork.lang.")
    author: Author = Field(..., description="The author.")
    editions: tuple[Edition, ...] = Field((), description="Every edition and translation held, one per text file.")
    wikidata: WorkWikidataMatch | None = Field(None, description="The work's Wikidata item. Empty when no match was found.")
    year: int | None = Field(None, description="The year the work is dated to: the author's impact date.")
    period: str | None = Field(None, description="'Classical (500–360 BCE)', 'Late Classical (354–165 BCE)', 'Hellenistic & Early Roman (165 BCE – 105 CE)' or 'High Roman Empire (135–230 CE)'. Empty for a year outside the four windows.")
    is_historian: bool | None = Field(None, description="True when the author writes as a historian or biographer. The script that set it is not in the repository.")
    is_scientific: bool | None = Field(None, description="True for a scientific or technical work. The script that set it is not in the repository.")
    source_type: str | None = Field(None, description="A_legal_constitutional, B_oration, C_historical, D_contemporary_treatise, E_entertainment or F_religious_scriptural, set by hand-written rules on author, title and genre in classify_source_type.py.")
    factuality: Score | None = Field(None, description="Raw: WorkFactualityAnswer.factuality and .reason.")
    is_mythological: Score | None = Field(None, description="Raw: WorkMythologicalAnswer.is_mythological and .reason.")
    mentioned_polities: tuple[str, ...] = Field((), description="Raw: WorkPolityTimeAnswer.mentioned_polities_in_work, split on ';'.")
    mentioned_polity_reasoning: str | None = Field(None, description="Raw: WorkPolityTimeAnswer.mentioned_polity_reasoning.")
    mentioned_time_reference: Literal["contemporary", "past", "mixed"] | None = Field(None, description="Raw: WorkPolityTimeAnswer.mentioned_time_reference.")
    mentioned_time_start: int | None = Field(None, description="Raw: WorkPolityTimeAnswer.mentioned_time_start_in_work.")
    mentioned_time_end: int | None = Field(None, description="Raw: WorkPolityTimeAnswer.mentioned_time_end_in_work.")
    mentioned_time_reasoning: str | None = Field(None, description="Raw: WorkPolityTimeAnswer.mentioned_time_reasoning.")
    polity_group: str | None = Field(None, description="'Greek', 'Greco-Roman', 'Roman', 'Persian', 'Ancient Near East' — mentioned_polities mapped through POLITY_TO_GROUP.")
    keep_greek_focus: bool | None = Field(None, description="True when every mentioned polity is Greek or Greco-Roman. A historian's work failing it is dropped.")
    rules: tuple[Rule, ...] = Field((), description="Every rule the model extracted from the selected English translation.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value came from, keyed by field name.")

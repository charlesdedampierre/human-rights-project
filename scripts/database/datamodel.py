from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from database.datamodel_raw import CulturaIndividual, WikidataWork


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


class PopulationInPolity(BaseModel):
    """How many a group numbers within one polity, e.g. slaves in Classical Athens, 0.16 million."""

    polity: Polity = Field(..., description="The polity the number is for, 'Classical Athens'.")
    population_millions: float | None = Field(None, description="The group's population there, in millions.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where the number came from.")


class Criterion(BaseModel):
    """A criterion that divides groups and the value it takes, e.g. Sex: male, Ownership status: enslaved, Ancestry: foreign."""

    name: str = Field(..., description="The criterion that draws a boundary between groups: 'Sex', 'Age', 'Ownership status', 'Ancestry', 'Residence', 'Wealth', 'Kinship role', 'Occupation'.")
    value: str | None = Field(None, description="The value the criterion takes, as prompt_group_criteria.md lets the model answer — for Sex: 'male', 'female', 'any', 'unspecified'. Free text for Occupation.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where this criterion value came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Group(BaseModel):
    """A social group defined by its criteria, e.g. Slaves, Metics, Citizens of Greek city-states, Women in Classical Athens."""

    name: str = Field(..., description="The group the rule applies to, in the text's own general terms, 'Slaves', 'Magi'.")
    emic_label: str | None = Field(None, description="The group's own-language name, 'Graeci', 'politai'.")
    canonical_groups: tuple[str, ...] = Field((), description="The canonical groups the group label falls under, one per axis — 'High-born men' gives ['Nobles', 'Men']. Answered once per distinct group label.")
    group_meta: Literal["Citizens", "Wealthy citizens", "Slaves", "Women", "Foreigners", "The poor", "Minors"] | None = Field(None, description="The group label's consolidated group, one of seven — the ten most cited labels merged, The wealthy, The rich and Wealthy citizens into Wealthy citizens, Metics and Foreigners into Foreigners — as a model classified it from the label alone. prompt_group_meta_consolidated.md, one answer per distinct label. Empty when none of the seven fits — an office, a profession, a label listing several groups — the model's reasoning then in field_provenance['group_meta']. Not the group_meta column of rules_dataset_april_2026.tsv, which is canonical_groups here.")
    criteria: tuple[Criterion, ...] = Field((), description="The criterion values that define the group — the group is this list, an intersectional cell of the criteria: the eight criteria a model judged for the group label within its polity from background knowledge, the resource and verbatim withheld. Notebooks 27 and 28 analyse these through rules_with_criteria.tsv. On 2 rules the model\'s answer differs from that file, whose group_criterion_vectors.tsv was edited after the run: Ancestry \'foreign\' became \'native\' for Athenians in Archaic Aegina and in Syracuse.")
    immutability: int | None = Field(None, description="How hard it is to leave the group, 1 easy to 5 impossible.")
    polity: Polity | None = Field(None, description="The polity the group is defined within, the rule polity — the criteria of 'Athenians' differ in Athens and in Syracuse.")
    population_in_polity: tuple[PopulationInPolity, ...] = Field((), description="How many the group numbers, polity by polity. Not filled yet: no source of the database gives it.")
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
    category: Literal["Political", "Legal", "Economic", "Religious & family", "Military"] | None = Field(None, description="The kind of right, one of five, as a model classified it from the right's name and canonical resource: voting or office is Political, standing before the law and protection of the body Legal, property and trade Economic, cult, marriage and household Religious & family, arms and service Military. prompt_right_category.md, one answer per distinct right. Empty either because none of the five fits — the model's answer and reasoning are then in field_provenance['category'] — or because the right has not been classified, with no field_provenance entry.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class Rule(BaseModel):
    """A rule linking a group to a resource, extracted from a text, e.g. Slave dismissal at season end, Female exclusion from courts."""

    rule_id: str = Field(..., description="'<file_id>::<index>', the position of the rule in the extraction answer for its text. Every answer is joined on it, except the group and resource categories, joined on the label they classify, and the group criteria, joined on the pair of group label and rule polity.")
    perseus_id: str = Field(..., description="The work the rule comes from, Work.perseus_id, 'tlg0086.tlg035'.")
    file_id: str = Field(..., description="The text the rule was read from, Perseus.file_id — the one translation of the work that was sent to the model. It is cut into chunks of at most 15 pages of 1 000 characters, one call per chunk.")

    rule_name: str = Field(..., description="A 3-6 word label a lay reader understands, 'Slave dismissal at season end'.")
    period: Polity | None = Field(None, description="The period the rule is dated to, as a Polity with its start and end — 'High Roman Empire (135–205 CE)', 135 to 205. The window the author's impact date falls in, among four arbitrary windows set by Charles de Dampierre; the rules whose author falls outside them, Diogenes Laërtius at 230 among them, have none. These are the periods of every rule analysis, notebooks 10 to 30.")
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
    period: str | None = Field(None, description="The period the creator's impact date falls in: 'Classical (500–360 BCE)', 'Late Classical (354–165 BCE)', 'Hellenistic & Early Roman (165 BCE – 105 CE)' or 'High Roman Empire (135–230 CE)', the windows of notebook 05. Empty for a year outside them.")
    is_scientific: bool | None = Field(None, description="True for a scientific or technical work. perseus_works_wikidata.tsv is_scientific; the script that set it is not in the repository.")
    polity_group: str | None = Field(None, description="Cultural group of the polities the work documents — 'Greek', 'Greco-Roman', 'Roman', 'Persian', 'Ancient Near East' — polity_mentioned mapped through POLITY_TO_GROUP. Historians only. perseus_works_wikidata.tsv.")
    keep_greek_focus: bool | None = Field(None, description="True when every polity the work documents is Greek or Greco-Roman. A historian's work failing it is left out of the final dataset. perseus_works_wikidata.tsv.")
    selected_file_id: str | None = Field(None, description="Perseus.file_id of the one English translation kept for the work, the latest: perseus_works_wikidata.tsv selected_english_translation. The text the rules were extracted from. 581 works have one.")
    in_final_dataset: bool = Field(False, description="True for the works of final_dataset_for_criteria.tsv, the corpus notebook 05 builds: a selected English translation, a dated author, not the New Testament, and for historians a Greek focus.")
    source_type: str | None = Field(None, description="Kind of evidence the work is — legal_constitutional, oration, historical, contemporary_treatise, entertainment, religious_scriptural — set by hand-written rules on author, title and genre in classify_source_type.py, applied here to every work. The rules were written for the authors of the final dataset; for other authors they fall back on genre.")
    source_type_description: str | None = Field(None, description="What that source type captures, in the words of classify_source_type.py.")
    creator: CulturaIndividual | None = Field(None, description="The author of the work, as Cultura records them. Matched from Perseus.author_code to a qid by match_authors_wikidata.py and checked by hand in perseus_authors_cleaned.tsv. Empty for an author with no person in Cultura — 'Anonymous', or the Didache, whose qid is a work.")
    wikidata_work: WikidataWork | None = Field(None, description="The work's Wikidata item. perseus_works_wikidata.tsv matches each file to an item; when the files of one work were matched to different items, the match with the highest confidence is kept, then the one most files share. Empty for a work no file was matched for.")
    rules: tuple[Rule, ...] = Field((), description="Every rule extracted from the work, in extraction order — the same rows as the rule table. The 1 011 final rules come from 122 works; every other work has none.")
    factuality: int | None = Field(None, description="How directly the work documents the social rules of its author's era: 5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative. 391 non-historian works. The model sees author, title and genre, not the text, as for is_mythological and polity_mentioned.")
    is_mythological: int | None = Field(None, description="0 or 1: 1 when the work is set in myth rather than history. 390 works. The script that produced it is not in the repository, so its model and prompt are unknown.")
    polity_mentioned: MentionedPolityTime | None = Field(None, description="The polities and the time the work documents, as a model judged them from author, title and genre, the text unseen. 181 works, historians and pseudo-authors only, so only 4 works carry both this and factuality.")
    field_provenance: dict[str, Provenance] = Field({}, description="Where each value on this row came from, keyed by field name — the raw answer or file it was read from, the rule that computed it, and for a value a language model produced, which model, which prompt and the reasoning it gave.")


class FieldSource(BaseModel):
    """Where one field of the database comes from and when it was added, e.g. rule.rule_date: step 4, AI, prompt_polity_time.md."""

    step: int = Field(..., description="The order in which the data was added: 1 Perseus, 2 Wikidata, 3 project curation, 4 AI, 5 hand-written definitions. A field computed from others takes the step of its latest input.")
    source: str = Field(..., description="The source in words, 'Perseus canonical-greekLit', 'Cultura (Wikidata, Cliopatria)', 'Gemini classifier'.")
    table_name: str = Field(..., description="The DuckDB table, 'rule'.")
    field: str = Field(..., description="The field, as a path through nested models, 'targeted_group.group.criteria[].value'. [] marks a list.")
    method: Literal["read", "computed", "AI"] = Field(..., description="'read' when the value is copied from its source, 'computed' when a rule derived it, 'AI' when a language model judged it.")
    origin: tuple[str, ...] = Field((), description="Where the values are read, generalised over rows, 'classifications/rule_polity_time*/_batch_*.json: scores[].rule_date'. Paths are under data/clean/ unless they name another place.")
    inputs: tuple[str, ...] = Field((), description="For a computed field, the fields it is computed from.")
    rule: str | None = Field(None, description="For a computed field, how, in one sentence.")
    model_names: tuple[str, ...] = Field((), description="For an AI field, every model that produced its values.")
    prompt_ids: tuple[str, ...] = Field((), description="For an AI field, every prompt sent.")
    description: str | None = Field(None, description="The field's own description from the data model.")

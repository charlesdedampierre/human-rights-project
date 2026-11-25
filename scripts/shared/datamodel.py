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


class Resource(BaseModel):
    """What a rule gives or withholds, e.g. Protection from arbitrary dismissal, Right to citizenship, Access to education."""

    name: str = Field(..., description="What the group gains or loses, 'Protection from arbitrary dismissal'.")
    canonical_resource: str | None = Field(None, description="The canonical resource the resource label falls under, named 'Right to X' or 'Protection from X'. Answered once per distinct resource label.")
    resource_types: tuple[str, ...] = Field((), description="The broad kinds of resource canonical_resource is, from the use case's fixed set — Bodily Autonomy, Legal Standing, Material Wealth, Education, Political Power, Honor, Religious Standing, … — or ['UNCLASSIFIABLE'].")
    materiality: int | None = Field(None, description="How material the resource is, 1 symbolic to 5 material.")
    generality: int | None = Field(None, description="How much of life the resource spans, 1 narrow to 5 general.")
    persistence: int | None = Field(None, description="How lasting the resource is, 1 momentary to 5 permanent.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Right(BaseModel):
    """A specific right, finer than a resource's category, e.g. Voting in the assembly, Eligibility for public office, Right to a dowry."""

    name: str | None = Field(None, description="The right, at a finer grain than Resource.canonical_resource, 'Eligibility for public office'.")
    canonical_resource: str | None = Field(None, description="The canonical resource that right sits under.")
    is_new_right: bool | None = Field(None, description="True when the model coined the right rather than picking an existing one.")
    category: Literal["Political", "Legal", "Economic", "Religious & family", "Military"] | None = Field(None, description="The kind of right, one of five: voting or office is Political, standing before the law and protection of the body Legal, property and trade Economic, cult, marriage and household Religious & family, arms and service Military. Empty when none of the five fits or the right has not been classified.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Rule(BaseModel):
    """A rule linking a group to a resource, extracted from a text, e.g. Slave dismissal at season end, Female exclusion from courts."""

    rule_id: str = Field(..., description="The rule's id, unique within its use case.")
    work_id: str = Field(..., description="The work the rule comes from, Work.work_id.")

    rule_name: str = Field(..., description="A 3-6 word label a lay reader understands, 'Slave dismissal at season end'.")
    period: Polity | None = Field(None, description="The period the rule is dated to, as a Polity with its start and end, 'High Roman Empire (135–205 CE)', 135 to 205.")
    rule_polity: Polity | None = Field(None, description="The polity whose rule it is, which is not always the author's: a Roman writer on 5th-century Athens gives 'Classical Athens'.")
    rule_date: Date | None = Field(None, description="The year the rule was in force, -500.")
    rule_contemporarity: int | None = Field(None, description="0 when the rule is in force in the author's own lived society, 1 when it belongs to the past.")

    criteria: tuple[str, ...] = Field((), description="The boundaries the rule draws, from a fixed set: Gender, Citizenship, Occupation, Age, Lineage, Nobility, Wealth / Properties, Ethnicity, Education, Freedom, Religion, Health.")
    verbatim: tuple[str, ...] = Field((), description="The quotations that prove the rule, copied from the text.")
    verbatim_contemporary: int | None = Field(None, description="1 if the quotation is about the author's own time, 0 if about a distant past, empty if it cannot be told.")
    verbatim_factuality: int | None = Field(None, description="1 if the quotation states a fact, 0 an opinion, empty if it cannot be told.")
    rule_confidence: int | None = Field(None, description="1 to 10: how certain the model is of the whole extracted rule — criteria, group, resource, directionality and verbatim taken together, not any one of them.")

    targeted_group: TargetedGroup = Field(..., description="The group the rule applies to, paired with the direction the rule moves it in: a group alone says nothing without whether it gains or loses the resource.")
    resource: Resource = Field(..., description="Everything known about what the group gains or loses: its label from the extraction, its canonical resource and broad types, and how material, general and lasting it is.")
    right: Right | None = Field(None, description="The specific right the rule is about, finer than the resource's canonical category.")

    verbatim_opinion_vs_fact: int | None = Field(None, description="How factual the verbatim is, 1 opinion to 5 fact.")
    rule_tautology: int | None = Field(None, description="0 or 1: 1 if the rule holds by definition of the group — 'citizens have citizenship'.")
    field_provenance: dict[str, Provenance] = Field({}, description=PROVENANCE)


class Work(BaseModel):
    """A work rules are extracted from, e.g. tlg0003.tlg001 History of the Peloponnesian War, a historian's book on Ming China."""

    work_id: str = Field(..., description="The work's id, unique within its use case, 'tlg0003.tlg001'.")
    title: str | None = Field(None, description="The work's English title, 'History of the Peloponnesian War'.")
    period: str | None = Field(None, description="The period the work is dated to, by its creator's impact date.")
    in_final_dataset: bool = Field(False, description="True for the works kept in the use case's final corpus.")
    source_type: str | None = Field(None, description="Kind of evidence the work is — legal_constitutional, oration, historical, contemporary_treatise, entertainment, religious_scriptural.")
    source_type_description: str | None = Field(None, description="What that source type captures.")
    rules: tuple[Rule, ...] = Field((), description="Every rule extracted from the work, in extraction order — the same rows as the rule table.")
    factuality: int | None = Field(None, description="How directly the work documents the social rules of its author's era: 5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative.")
    polity_mentioned: MentionedPolityTime | None = Field(None, description="The polities and the time the work documents.")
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

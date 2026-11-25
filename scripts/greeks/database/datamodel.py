"""The Greek extension of the shared data model (scripts/shared/datamodel.py).

Each Greek model adds the fields only the Perseus corpus has, and restates the description of a shared
field where the Greek corpus gives it a precise source or caveat.
"""

import sys
from pathlib import Path
from typing import Literal

from pydantic import Field

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from shared.datamodel import Criterion, Date, FieldSource, Group, MentionedPolityTime, Polity, Resource, Right, Rule, TargetedGroup, Work
from database.datamodel_raw import CulturaIndividual, WikidataWork


class GreekGroup(Group):
    """A social group of the Greek corpus, with its consolidated Greek group."""

    criteria: tuple[Criterion, ...] = Field((), description="The criterion values that define the group — the group is this list, an intersectional cell of the criteria: the eight criteria a model judged for the group label within its polity from background knowledge, the resource and verbatim withheld. Notebooks 27 and 28 analyse these through rules_with_criteria.tsv. On 2 rules the model\'s answer differs from that file, whose group_criterion_vectors.tsv was edited after the run: Ancestry \'foreign\' became \'native\' for Athenians in Archaic Aegina and in Syracuse.")
    group_meta: Literal["Citizens", "Wealthy citizens", "Slaves", "Women", "Foreigners", "The poor", "Minors"] | None = Field(None, description="The group label's consolidated group, one of seven — the ten most cited labels merged, The wealthy, The rich and Wealthy citizens into Wealthy citizens, Metics and Foreigners into Foreigners — as a model classified it from the label alone. prompt_group_meta_consolidated.md, one answer per distinct label. Empty when none of the seven fits — an office, a profession, a label listing several groups — the model's reasoning then in field_provenance['group_meta']. Not the group_meta column of rules_dataset_april_2026.tsv, which is canonical_groups here.")


class GreekTargetedGroup(TargetedGroup):
    """The Greek group a rule applies to and whether it gains or loses."""

    group: GreekGroup = Field(..., description="The group the rule applies to: its name, canonical groups, consolidated Greek group, how hard it is to leave, and its criteria within the rule polity.")


class GreekMentionedPolityTime(MentionedPolityTime):
    """The polities and years a Greek work documents, keyed on the Perseus translation the model was asked about."""

    polities: tuple[Polity, ...] = Field((), description="Every polity the work documents, what it is about rather than where it was written, ['Classical Athens', 'Classical Sparta and Peloponnesian League'] — the model's semicolon-joined answer, split.")
    time_start: Date | None = Field(None, description="Earliest year narrated, -431. The model gives a year, written as text.")
    file_id: str | None = Field(None, description="Perseus.file_id of the translation the polity and time answers were keyed on, 'tlg0003.tlg001.1st1K-eng1' — perseus_id plus the version. One per work.")


class GreekResource(Resource):
    """What a rule of the Greek corpus gives or withholds."""

    canonical_resource: str | None = Field(None, description="The canonical resource the resource label falls under — one of 39, named 'Right to X', 'Protection from X', or a new one when none fits. Answered once per distinct resource label.")
    resource_types: tuple[str, ...] = Field((), description="The broad kinds of resource canonical_resource is, from a fixed set of eight — Bodily Autonomy, Legal Standing, Household Authority, Material Wealth, Education, Political Power, Honor, Religious Standing — or ['UNCLASSIFIABLE']. Answered once per canonical resource.")


class GreekRight(Right):
    """A specific right of the Greek corpus."""

    is_new_right: bool | None = Field(None, description="True when the model coined the right rather than picking an existing one. Missing from 424 of 1 011 answers.")
    category: Literal["Political", "Legal", "Economic", "Religious & family", "Military"] | None = Field(None, description="The kind of right, one of five, as a model classified it from the right's name and canonical resource: voting or office is Political, standing before the law and protection of the body Legal, property and trade Economic, cult, marriage and household Religious & family, arms and service Military. prompt_right_category.md, one answer per distinct right. Empty either because none of the five fits — the model's answer and reasoning are then in field_provenance['category'] — or because the right has not been classified, with no field_provenance entry.")


class GreekRule(Rule):
    """A rule extracted from a Perseus text."""

    rule_id: str = Field(..., description="'<file_id>::<index>', the position of the rule in the extraction answer for its text. Every answer is joined on it, except the group and resource categories, joined on the label they classify, and the group criteria, joined on the pair of group label and rule polity.")
    work_id: str = Field(..., description="The work the rule comes from, GreekWork.work_id, the Perseus work id, 'tlg0086.tlg035'.")
    period: Polity | None = Field(None, description="The period the rule is dated to, as a Polity with its start and end — 'High Roman Empire (135–205 CE)', 135 to 205. The window the author's impact date falls in, among four arbitrary windows set by Charles de Dampierre; the rules whose author falls outside them, Diogenes Laërtius at 230 among them, have none. These are the periods of every rule analysis, notebooks 10 to 30.")
    rule_polity: Polity | None = Field(None, description="The polity whose rule it is, which is not always the author's: a Roman writer on 5th-century Athens gives 'Classical Athens'. 'Mythological / legendary setting' for a heroic-age narrative.")
    rule_date: Date | None = Field(None, description="The year the rule was in force, -500. The model gives a year.")
    rule_contemporarity: int | None = Field(None, description="0 or 1, as the prompt defines it: 0 when the rule is in force in the author's own lived society, 1 when it belongs to the past. Inverted relative to verbatim_contemporary, where 1 means the author's own time; notebook 14 flips it (1 - value) into rules_dataset_april_2026.tsv so that 1 means contemporary there. This column keeps the model's answer unflipped.")
    criteria: tuple[str, ...] = Field((), description="The boundaries the rule draws, from the prompt's fixed set: Gender, Citizenship, Occupation, Age, Lineage, Nobility, Wealth / Properties, Ethnicity, Education, Freedom, Religion, Health.")
    verbatim: tuple[str, ...] = Field((), description="The quotations that prove the rule, copied from the text. The prompt requires at least one, yet 5 answers come back without any.")
    rule_confidence: int | None = Field(None, description="1 to 10: how certain the model is of the whole extracted rule — criteria, group, resource, directionality and verbatim taken together, not any one of them. Missing on 8 answers.")
    targeted_group: GreekTargetedGroup = Field(..., description="The group the rule applies to, paired with the direction the rule moves it in: a group alone says nothing without whether it gains or loses the resource.")
    resource: GreekResource = Field(..., description="Everything known about what the group gains or loses: its label from the extraction, its canonical resource and broad types, and how material, general and lasting it is.")
    right: GreekRight | None = Field(None, description="The specific right the rule is about, finer than the resource's canonical category.")
    file_id: str = Field(..., description="The text the rule was read from, Perseus.file_id — the one translation of the work that was sent to the model. It is cut into chunks of at most 15 pages of 1 000 characters, one call per chunk.")


class GreekWork(Work):
    """A work of the Perseus corpus with its author and its texts, e.g. tlg0003.tlg001 History of the Peloponnesian War, tlg0086.tlg035 Politics."""

    work_id: str = Field(..., description="The work's Perseus id, 'tlg0003.tlg001': Perseus.perseus_id. One row per work in the perseus table.")
    title: str | None = Field(None, description="The work's English title as the project uses it, 'History of the Peloponnesian War': perseus_works_wikidata.tsv perseus_title of the selected English translation — the TEI title of that file, filled by hand for the public-domain texts Perseus does not ship.")
    period: str | None = Field(None, description="The period the creator's impact date falls in: 'Classical (500–360 BCE)', 'Late Classical (354–165 BCE)', 'Hellenistic & Early Roman (165 BCE – 105 CE)' or 'High Roman Empire (135–230 CE)', the windows of notebook 05. Empty for a year outside them.")
    in_final_dataset: bool = Field(False, description="True for the works of final_dataset_for_criteria.tsv, the corpus notebook 05 builds: a selected English translation, a dated author, not the New Testament, and for historians a Greek focus.")
    source_type: str | None = Field(None, description="Kind of evidence the work is — legal_constitutional, oration, historical, contemporary_treatise, entertainment, religious_scriptural — set by hand-written rules on author, title and genre in classify_source_type.py, applied here to every work. The rules were written for the authors of the final dataset; for other authors they fall back on genre.")
    source_type_description: str | None = Field(None, description="What that source type captures, in the words of classify_source_type.py.")
    rules: tuple[GreekRule, ...] = Field((), description="Every rule extracted from the work, in extraction order — the same rows as the rule table. The 1 011 final rules come from 122 works; every other work has none.")
    factuality: int | None = Field(None, description="How directly the work documents the social rules of its author's era: 5 legal text, 4 legal oration, 3 contemporary treatise, 2 indirect inference, 1 mythic or speculative. 391 non-historian works. The model sees author, title and genre, not the text, as for is_mythological and polity_mentioned.")
    polity_mentioned: GreekMentionedPolityTime | None = Field(None, description="The polities and the time the work documents, as a model judged them from author, title and genre, the text unseen. 181 works, historians and pseudo-authors only, so only 4 works carry both this and factuality.")
    is_scientific: bool | None = Field(None, description="True for a scientific or technical work. perseus_works_wikidata.tsv is_scientific; the script that set it is not in the repository.")
    polity_group: str | None = Field(None, description="Cultural group of the polities the work documents — 'Greek', 'Greco-Roman', 'Roman', 'Persian', 'Ancient Near East' — polity_mentioned mapped through POLITY_TO_GROUP. Historians only. perseus_works_wikidata.tsv.")
    keep_greek_focus: bool | None = Field(None, description="True when every polity the work documents is Greek or Greco-Roman. A historian's work failing it is left out of the final dataset. perseus_works_wikidata.tsv.")
    selected_file_id: str | None = Field(None, description="Perseus.file_id of the one English translation kept for the work, the latest: perseus_works_wikidata.tsv selected_english_translation. The text the rules were extracted from. 581 works have one.")
    creator: CulturaIndividual | None = Field(None, description="The author of the work, as Cultura records them. Matched from Perseus.author_code to a qid by match_authors_wikidata.py and checked by hand in perseus_authors_cleaned.tsv. Empty for an author with no person in Cultura — 'Anonymous', or the Didache, whose qid is a work.")
    wikidata_work: WikidataWork | None = Field(None, description="The work's Wikidata item. perseus_works_wikidata.tsv matches each file to an item; when the files of one work were matched to different items, the match with the highest confidence is kept, then the one most files share. Empty for a work no file was matched for.")
    is_mythological: int | None = Field(None, description="0 or 1: 1 when the work is set in myth rather than history. 390 works. The script that produced it is not in the repository, so its model and prompt are unknown.")


class GreekFieldSource(FieldSource):
    """Where one field of the Greek database comes from and when it was added."""

    step: int = Field(..., description="The order in which the data was added: 1 Perseus, 2 Wikidata, 3 project curation, 4 AI, 5 hand-written definitions. A field computed from others takes the step of its latest input.")

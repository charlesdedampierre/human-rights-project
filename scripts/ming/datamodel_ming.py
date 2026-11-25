"""The Ming extension of the shared data model (scripts/datamodel.py).

MingRule adds what only the Ming rules carry: whether a rule was read from a primary source or from a modern
article, how its verbatim was checked against the text, and, for the article rules, the columns of the first
Ming Dataset sheet that have no shared field.
"""

import sys
from pathlib import Path
from typing import Literal

from pydantic import Field

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datamodel import Rule  # noqa: E402


class MingRule(Rule):
    """A rule about Ming China, read from a primary source (DeepSeek) or from a modern article (the Ming Dataset sheet)."""

    read_from: Literal["primary source", "article"] = Field(..., description="'primary source' for a rule read from the downloaded text of a work by DeepSeek V4.1 Flash (extract_rules_primary.py); 'article' for a rule read from a modern article, the rows of the Ming Dataset sheet.")
    version_id: str | None = Field(None, description="For a primary-source rule, the WorkVersion the rule was read from, 'Great Ming Code (1397) | zh.wikisource'.")
    also_serves: tuple[str, ...] = Field((), description="Other works whose text is the same file, so the rule documents them too — the Ming Code file holds Gao Ju's commentary, the 1585 penal regulations and the 1588 sub-statute.")
    verified: bool | None = Field(None, description="True when the verbatim was found in the source text: for a primary-source rule by align_verbatim, for an article rule by verify.py.")
    verbatim_check: str | None = Field(None, description="How the verbatim was found: 'exact', 'exact after ignoring whitespace and Unicode variants', 'exact after ignoring punctuation' (the stored verbatim is then the exact span of the source), or 'not found'.")
    verbatim_offset: int | None = Field(None, description="Character offset of the verbatim in the downloaded text, for a primary-source rule found there.")
    verbatim_as_answered: str | None = Field(None, description="The verbatim as the model wrote it, when it differs from the exact source span stored in `verbatim`.")
    former_group: str | None = Field(None, description="For an article rule, the coarse group of the first Ming Dataset sheet ('Commoners', 'Officials', 'Slaves/bondservants'…), kept for comparison; not in the shared model.")
    cited_work_evidence: str | None = Field(None, description="For an article rule, the passage of the article where it names the cited work, as found by the source check.")

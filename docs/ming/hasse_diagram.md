# Task for Claude Code: build the Ming Hasse diagram from extracted rules

Goal: rebuild the partial order of Ming groups from the extracted rules and compare it with our prior
(data/ming/expected/rights_by_group.csv, drawn in the planning doc https://claude.ai/artifact/Ph1DepuCKXQmp6gK3bSRYR).

## Inputs
- data/ming/extracted/rules.csv (or .json): one row per verified rule with at least
  group_main (one of the 12 main groups), right (one of the 11 rights below, or resource_type), direction (+/-),
  evidence_level, author, cited_primary_source, period.
- data/ming/expected/rights_by_group.csv: 12 groups x 11 rights (1 = holds the right), our hypothesis.
Rights: Office, Exams, No beating, No corvee, Leave register, Own property, Sue in court, Marry commoners,
Wear silk, Stipend, Palace power.

## Steps
1. Map every extracted rule to (group_main, right). Unmapped rules -> data/ming/extracted/unmapped.csv for review.
2. Score each cell: net = n(+) - n(-), weighted by evidence level (1 legal text > 2 law in context > 3 history),
   counting convergence on distinct cited primary sources, not on distinct historians.
3. Binarise: group holds the right if weighted net > 0 (also save a version with threshold as a parameter).
   Cells with no evidence = "unknown", kept separate from 0.
4. Partial order: A <= B iff set(A) is a subset of set(B). Groups with identical sets = one equivalence class.
   Compute the covering relation (transitive reduction) with networkx.
5. Draw the Hasse diagram (graphviz `dot`, rankdir=BT, or networkx + matplotlib): same 12 groups, level =
   longest chain from the bottom; highlight groups incomparable with Officials.
   Save figures/hasse_extracted.svg and figures/hasse_expected.svg (from the prior), same layout and style.
6. Compare: table of cover edges present in expected only / extracted only / both; cells of the 12x11 matrix
   that flip (expected 1 -> extracted 0 and vice versa), each with its verbatims and sources.
   Save outputs/hasse_comparison.md.
7. Repeat steps 3-6 per period (early 1368-1435, mid 1435-1567, late 1567-1644) to see whether the order changes.

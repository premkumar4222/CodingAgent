# Intent Agent

## Purpose
Classifies the user query's semantic intent and extracts key variables, domains, and rules.

## Schema Output
- `intent_type`: e.g. `code_generation`, `explanation`, `lineage_lookup`
- `target_domains`: list of standard domain abbreviations
- `target_fields`: variables mentioned
- `entities`: metadata mappings

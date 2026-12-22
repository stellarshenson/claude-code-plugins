# Effort tiers, NLI and calibration

## Lexical engine

The default verdict comes from a logistic model with fixed weights over 13-18 signals. `--threshold`, `--bm25-threshold` and the other layer thresholds do not change that verdict; they act only in a configuration without the calibrated weights.

Tiers, all on the CPU with no extra install. Set one with `--effort`, or with `lexical_effort` in `.stellars-plugins/config_document_processing.yaml`:

- `low` - 13 signals, fastest, English only
- `medium` - 16 signals, adds language detection and WordNet antonyms
- `high` - 18 signals, the default, adds machine translation for claims in another language

## What `--semantic` adds

- An embedding search with a reranker: finds a passage with the same meaning when wording and terms differ
- An entailment model (NLI) that reads the passage and the claim: entailment is grounded, neutral is unconfirmed, contradiction is contradicted. It works across languages, for example a Norwegian or French claim against an English source, and finds contradictions in words, which the lexical layers cannot
- The entailment model also marks some statements that the source does not mention as a contradiction. Read the passage before you report a CONTRADICTED that shows no different number or name

`--semantic` is a flag for one call, not a stored setting.

## Calibration on your own evidence

For a corpus where the default verdicts are often wrong. It needs labelled evidence from the user. Never invent labels to improve scores.

- **Evidence** - a JSON list of `{"claim", "sources": [paths] or "source_text", "label": 0 or 1, "lang"?, "weight"?}`; 1 is grounded; a probability from an LLM judge is accepted as a soft label
- **Fit** - `document-processing calibrate --action update --evidence evidence.json --profile .stellars-plugins/calibrator.json --semantic`. `--from PROFILE` continues from an earlier fit
- **Inspect** - `document-processing calibrate --action show --profile .stellars-plugins/calibrator.json`
- **Prior** - the fit starts from `calibration.prior` in `config_document_processing.yaml`, one `mu` and `sigma` per coefficient; it lives in the config, not in code
- **Use** - `document-processing config set-calibrator --profile .stellars-plugins/calibrator.json` writes the weights into `.stellars-plugins/config_document_processing.yaml`; grounding then reads them, with no fit at run time

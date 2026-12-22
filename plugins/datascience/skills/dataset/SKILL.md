---
name: dataset
description: Use when outside data enters a project or its terms matter - a dataset, corpus, benchmark or public archive is downloaded, copied in, received under an agreement or fetched again by a script; its source, version, size or licence is recorded or corrected; somebody asks what data/external holds, what has no note, or whether a product may be trained on it. Files dataset-*.zip, dataset-*.md, fetch_*_datasets.py. For papers use datascience:papers; for other folder names use datascience:datascience.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, WebFetch
---

# Dataset acquisition

Every dataset a project acquires gets TWO artifacts in a task folder under the external data directory. A corpus present without its sidecar is a defect - nobody downstream can tell what it is, where it came from, or whether it may be used.

- `dataset-<name>.zip` - the archive, **gitignored**
- `dataset-<name>.md` - the sidecar, **tracked**

Sidecar survives the archive. Archives are large, rebuildable and machine-local; the sidecar is the only record that reaches another machine, another repo, or a reader six months on.

## Ask where it goes (MANDATORY - before creating anything)

Propose a location and WAIT for the answer. Not before the first byte is fetched - before the directory is created, because the sidecar is written and tracked before any download happens. Projects differ on where external data lives, and a corpus written to the wrong tree is a large file to move and a gitignore rule to redo.

- Suggest `data/external/<task>-datasets/`, naming the task you inferred from the request
- Offer the alternatives you can see on disk - an existing `data/external/*` sibling, a `datasets/` root, a path already in `.gitignore`
- **No path confirmed in this conversation** → ask, and put the question before the first step that creates or fills the folder. That step and all after it wait for "yes" or another path; silence is not a yes
- **Path confirmed** → reuse it for the rest of that task without asking again

## Layout

```
data/external/<task>-datasets/
├── dataset-ragtruth.zip          # gitignored
├── dataset-ragtruth.md           # tracked
├── dataset-edgar-restricted.md   # tracked - describes the tree below, no archive
└── edgar-restricted/             # gitignored
```

- **Task folder, not a flat dump** - one folder per task (`grounding-datasets/`, `ner-datasets/`, `forecasting-datasets/`), so a project running three tasks does not have to reason about which corpus belongs to which
- **Archive per corpus** where the corpus fits an archive; an extracted tree beside the sidecar where it does not (multi-GB, incremental, or fetched file-by-file)
- **`<name>`** - lowercase-hyphen, matches the spec key, identical across `.zip` and `.md`
- Scaffolding a project that will hold data → create `data/external/<task>-datasets/` with the gitignore rules below before the first fetch

## Admission gate

Decide admission BEFORE downloading and before writing the sidecar, and say which filter a rejected corpus failed. Discovering after the fetch that the licence forbids the use means the data is already on disk and in someone's pipeline.

- **Licence permits the intended use** - the gating filter, and the one that is checked first. Commercial use, training and redistribution are three separate permissions; verify each. A CC-BY-NC or "no training" card fails a commercial project regardless of how good the corpus is
- **The corpus carries what the task consumes** - claims without their source documents cannot be grounded; text without labels cannot be supervised. Name what the task needs and confirm it ships
- **Task shape maps** - write the mapping as a one-line rewrite (`response span → claim; retrieved passage → evidence`). If it cannot be written, the corpus does not fit
- **Provenance overlap** - a corpus drawn from the same document population as the evaluation set contaminates it. Either exclude, or admit as a restricted slice with the disjointness clause spelled out

## The sidecar

**Generated from the spec, never hand-written and never hand-edited.** A hand-written sidecar drifts from what the fetcher actually downloaded; a generated one cannot. To change one, change the spec and re-render.

```bash
cp <this skill's folder>/examples/fetch_datasets.py scripts/fetch_<task>_datasets.py  # then set TASK and replace the DATASETS entry
python3 scripts/fetch_<task>_datasets.py --dry-run   # writes every sidecar, downloads nothing, standard library only
```

| Excuse | Reality |
|---|---|
| "A stopgap by hand tonight, regenerated tomorrow" | The dry run writes the same file in under a second |
| "There is no fetch script yet" | One `cp` and one spec entry, with the words you would type into the sidecar |
| "The archive is already on disk" | The dry run needs no download. The archive moves in as `dataset-<name>.zip` |

**Licence is the load-bearing field.** It is why the sidecar is tracked while the archive is not - months later the archive says nothing about what may be done with it, and a corpus whose terms nobody can state is a corpus nobody can ship. Record the identifier exactly (`MIT`, `CC-BY-4.0`, `Apache-2.0`), not a paraphrase - "open" and "free" are not licences - plus the underlying works' status when it differs from the packaging - a public-domain government document redistributed under an Apache-2.0 dataset card is two different permissions and both matter. Where the terms restrict use (non-commercial, no-training, attribution-required, share-alike), that restriction goes in the bullet, not in a caveat. The fetch does not check the licence: verify it against the card.

Fixed shape - title, why-this-corpus paragraph, fact bullets, `## Caveats`, `## Provenance`:

| Field | Carries |
|---|---|
| Source | HuggingFace id, GitHub repo, or the URL pattern fetched - one `Source` line whatever the kind |
| Licence | the identifier, plus the underlying works' status when it differs |
| Size | rows and splits, or documents and pages - a number, not "large" |
| Languages | enumerated |
| How negatives were made | perturbation, natural, or none-ship-with-the-corpus |
| How labels were made | human, LLM-judged, or unlabeled |
| Mapping onto our task | the one-line rewrite from the admission gate |

- **Why-this-corpus first** - one paragraph naming what this corpus does that the others do not. Without it the next reader cannot tell whether it can be dropped
- **Caveats are mandatory and specific** - register mismatch, machine translation, unverified labels, low document diversity, a host that 403s an unrecognised user agent. "Some limitations apply" is not a caveat
- **Provenance names the decision** - who admitted this corpus, when (spec key `admitted`), and the script that fetched it. Close with the tracked-vs-gitignored line so a reader who sees only the sidecar knows the archive is absent by design

Mirror `examples/dataset-ragtruth.md` verbatim for shape.

**Access needs a login or token, the terms forbid redistribution, or only a slice is admitted** → read `references/restricted.md` before you write the spec: three more bullets, the rule for credentials, and no archive where redistribution is forbidden.

## The fetcher

One script per task folder, `scripts/fetch_<task>_datasets.py`, from the skeleton `examples/fetch_datasets.py`. Named args fetch one corpus, no args fetch all.

- **One spec dict is the source of truth** - the sidecar is rendered from it, then re-rendered after the fetch with the row counts the download actually produced
- **Sidecar first, then download** - so the licences and sizes can be read before a byte costs bandwidth
- **A corpus that is not on the Hub** gets its own branch in `fetch()`, which keeps what the skeleton does: splits land in `_staging_<name>/` as parquet, get zipped, staging is removed (a partial download never masquerades as a complete archive); the archive contains its own sidecar; a failed corpus prints `SKIP <id>: <error>` and the run continues; a re-run clears staging and overwrites the archive

## Gitignore

Whitelist the sidecars, ignore everything else under the folder - so in this folder a new corpus is ignored by default and a new sidecar is tracked by default. Every other task folder needs its own last three lines; without them `/data/external/*` ignores its sidecars too:

```gitignore
!/data/external/
/data/external/*
!/data/external/.gitkeep
# Sidecars are tracked. The archives and extracted trees they describe are not.
!/data/external/<task>-datasets/
/data/external/<task>-datasets/*
!/data/external/<task>-datasets/*.md
```

Verify on one archive and one sidecar before the first commit. `git check-ignore -v` prints a line and exits 0 for both, also for the tracked one; the rule in that line is the answer:

| `git check-ignore -v data/external/<task>-datasets/...` | Rule it prints | Meaning |
|---|---|---|
| `dataset-<name>.zip` | `.gitignore:6:/data/external/<task>-datasets/*` | ignored |
| `dataset-<name>.md` | `.gitignore:7:!/data/external/<task>-datasets/*.md` | tracked, because the rule starts with `!` |

Never commit an archive or an extracted tree. One committed by accident is expensive to remove from history.

## Audit

When asked what a project holds: list the tracked `dataset-*.md` sidecars under `data/external/`, report each corpus's licence, size and restrictions from its sidecar, and flag any archive or extracted tree present WITHOUT a sidecar - that is a defect.
<!-- improved 2026-08-12 | body authored at 1301w / 121L (within the 1500-2000w budget for a skill of this scope) | quality n/a (eval skipped at author request) | trigger n/a (eval skipped at author request) | via improve-skill -->
<!-- improved 2026-12-20 | body 1325→1382w / 115→114L | quality 59/60 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->

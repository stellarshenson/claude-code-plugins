---
description: Use when outside data enters a project or its terms matter - a dataset, corpus, benchmark or public archive is downloaded, copied in, received under an agreement or fetched again by a script; its source, version, size or licence is recorded or corrected; somebody asks what data/external holds, what has no note, or whether a product may be trained on it. Files dataset-*.zip, dataset-*.md, fetch_*_datasets.py. For papers use datascience:papers; for other folder names use datascience:datascience.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, WebFetch, Skill]
argument-hint: "the corpus to acquire or audit, e.g. 'fetch ragtruth for the grounding task' or 'what datasets does this project hold, under which licences'"
---

# Dataset

Read this plugin's skill file `skills/datascience/SKILL.md`, then its reference `skills/datascience/references/dataset.md`, and follow them exactly. The reference owns the whole procedure; this command only routes into it.

Pass the remainder of this invocation through unchanged as the skill's arguments.

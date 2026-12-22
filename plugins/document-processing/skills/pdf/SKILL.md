---
name: pdf
description: Use when a PDF or scanned pages have to be filled in, read, turned into text or a table, made or changed - an application or form to fill in, scanned letters, invoices or forms without a text layer, text or tables wanted from a PDF in Excel or CSV, PDFs to merge, split, rotate, watermark or protect with a password, pages needed as images, a folder with many PDFs. For claims that must be checked against a PDF, use grounding
license: Proprietary. LICENSE.txt has complete terms
---

# PDF Processing Guide

## Toolchain gate (MANDATORY - run before anything else)

Run this first, every session, before any other work. The upgrade always runs; a version mismatch blocks.

```bash
python3 -m pip install --user --upgrade stellars-claude-code-plugins 2>&1 | tail -1
LIB=$(python3 -c "import importlib.metadata as m;print(m.version('stellars-claude-code-plugins'))" 2>/dev/null) || { echo "FATAL: toolkit unavailable"; exit 1; }
PLUG=$(grep -m1 '"version"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | cut -d'"' -f4)
OLDER=$(printf '%s\n%s\n' "$LIB" "$PLUG" | sort -V | head -1)
[ -n "$PLUG" ] && [ "$LIB" != "$PLUG" ] && [ "$OLDER" = "$LIB" ] && { echo "STALE: library $LIB older than plugin $PLUG - refusing to run on an outdated CLI; re-run the upgrade"; exit 1; }
echo "toolkit $LIB"
```

**Run the CLI without touching the caller's project.** The gate above puts it on PATH, so the bare command name is the whole invocation. `uv run` instead resolves whatever project the working directory sits in and writes `uv.lock` and `.venv` into it, so if you reach for uv pass `--no-project` (`uv run --no-project <cli> ...`) - it skips project discovery, leaves the tree untouched and still finds the same PATH binary. `--no-sync` and `--frozen` are not substitutes; both still create `.venv`.

Both branches exit non-zero and neither is advisory: an absent library (`FATAL`) and a version mismatch (`STALE`). A mismatch means the CLI is not the one this file was written against, so its documented flags and rules are unverified. Report the line and stop; do not work around it.

## Read the guide first

**Open the guide for the task first, then plan, answer or run a command.** Reading it is not a later step of the plan, because the plan follows from it.

| The task | Guide |
|---|---|
| Fills in a form, with or without fillable fields | `forms.md`, and follow its steps in order |
| Fills a form for many people, checks the data first, or flattens the result | `forms.md`, then `forms-production.md` |
| Extracts tables that run over pages, have merged cells, or go to CSV or Excel | `tables.md` |
| Needs text from a scan | `ocr.md` |
| Watermarks, passwords, embedded images, page ranges, damaged files, JavaScript libraries, code samples for pypdf, pdfplumber, reportlab, qpdf | `reference.md` |

Default tools: pypdf to merge, split and rotate, pdfplumber for text and tables, reportlab to create, qpdf on the command line.

## Shipped scripts

**When a script in this table does a step of the task, run that script.** Do not write your own code for the step, and do not embed another library for it in a larger script: call the shipped script with `subprocess`. The guides build on the file names and formats that these scripts write.

| Call | Result |
|---|---|
| `check_fillable_fields.py input.pdf` | One sentence: whether the PDF has fillable fields |
| `extract_form_field_info.py input.pdf field_info.json` | Id, type, page, position and allowed values of every field |
| `analyze_form.py input.pdf [--output fields.json] [--summary] [--verbose]` | Type, required and read-only flag of every field |
| `fill_fillable_fields.py input.pdf field_values.json output.pdf` | Fills the fields, refuses unknown ids and values |
| `convert_pdf_to_images.py input.pdf output_directory` | `page_1.png`, `page_2.png`, ... with at most 1000 pixels per side. The directory must exist. Needs `pip install pdf2image` and poppler (`pdftoppm`) |
| `check_bounding_boxes.py fields.json` | Reports boxes that overlap or are too small for their text |
| `create_validation_image.py page_number fields.json page_image.png output.png` | The page with the boxes drawn on it |
| `fill_pdf_form_with_annotations.py input.pdf fields.json output.pdf` | Writes the answers onto a form without fields |

- All arguments are positional, in this order. Only `analyze_form.py` has options and `--help`
- The scripts are in `scripts/` in the folder of this file. Write the absolute path into a command or a script that the user starts from another folder

## Scanned PDFs

The plugin ships an offline OCR engine, no system tesseract. `document-processing ground --ocr-lang <code> --source scanned.pdf ...` OCRs any source whose text extraction is sparse and writes the text as `<stem>.ocr.txt` beside it. How to review that file, the use without grounding, and the tesseract fallback: `ocr.md`.

## Many files in one run

One damaged file must neither stop the run nor hold it up. Every batch script has these four parts: the output directory is created, the call has a `timeout`, a failure is recorded with its reason, and the failures are listed at the end.

```python
import subprocess, sys
from pathlib import Path

SCRIPT = "/absolute/path/to/skills/pdf/scripts/convert_pdf_to_images.py"
failed = []
for pdf in sorted(Path("scans").glob("*.pdf")):
    out = Path("images") / pdf.stem
    out.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run([sys.executable, SCRIPT, str(pdf), str(out)],
                           capture_output=True, text=True, timeout=120)
        error = r.stderr.strip()[-300:] if r.returncode else None
    except subprocess.TimeoutExpired:
        error = "timeout after 120 s"
    if error is not None:
        failed.append((pdf.name, error))
for name, error in failed:
    print(f"FAILED {name}: {error}")
sys.exit(3 if failed else 0)
```

- Exit codes of your own scripts: 0 success, 1 file not found, 2 invalid input, 3 processing error, 4 validation error
- Test on a few sample files before the full run, and back up originals before you change them
- Read PDFs over 50 MB page by page (`for page in pdf.pages: ...`), not as a whole
<!-- improved 2026-12-21 | body 872→874w / 114→85L | quality 40/40 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 4/8 held-out | on haiku | via improve-skill -->

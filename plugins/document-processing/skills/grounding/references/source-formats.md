# Source formats and the gate warnings

`ground` reads these formats through `--source`. `validate` reads UTF-8 text only.

- `.txt` / `.md` / `.rst` - read as UTF-8
- `.pdf` with text, `.docx`, `.odt`, `.rtf`, `.html` / `.htm` - the text is extracted
- `.pdf` that is scanned (fewer than 100 characters per page) - the chain below
- Any other file is read as UTF-8 text, for example `.csv`, `.json` and `.log`. A binary file is skipped with `SOURCE-SKIPPED`: convert it first (`pdftotext`, `pandoc`, `libreoffice --headless --convert-to docx` for `.doc`)

## Scanned PDF

1. **A text file with the same name in the same folder** is used in place of the PDF. First match wins: `.ocr.txt`, `.txt`, `.docx`, `.doc`, `.odt`, `.md`, `.rst`, `.html`, `.htm`, `.rtf`. The tool cannot read a `.doc`, so convert it or put a `.txt` beside it
2. **Built-in OCR**, offline, when `--ocr-lang CODE` is given. The result is saved as `<stem>.ocr.txt` next to the source. The code is recorded only; the model reads Latin script and is not switched per language
3. **You read the pages**, when the built-in OCR fails or its text is poor: open the PDF with the Read tool, page by page (`pages`), write down each page in the language of the source (a German contract in German), save it as `<stem>.ocr.txt` next to the PDF, and run the same `ground` command again

A file that the tool wrote starts with the header `# OCR candidate for ...` (quality, language, time). Delete that header only after you have compared the text with the pages: without it the tool treats the text as reviewed.

## Warnings

A warning blocks the run with exit 2 until its cause is gone or it is acknowledged. To acknowledge, run the same command again with the name of the warning and a reason: `--ack-class 'OCR-FALLBACK=sibling text accepted'`. (`--ack-warning` takes the `W-...` token that the tool prints for one single warning, not the name.)

| Warning | Cause | What to do |
|---|---|---|
| `OCR-FALLBACK` | A text file with the same name was used, or the OCR had a mean confidence of 80% or more and at least 100 characters | Acknowledge: `sibling text accepted` or `good OCR accepted` |
| `OCR-CANDIDATE` | Mean confidence 60-80%, or `<stem>.ocr.txt` still has the tool's header | Open `<stem>.ocr.txt`, compare numbers, names and technical terms with the pages, correct them in place, delete the header. Then acknowledge: `candidate reviewed` |
| `OCR-FAILED` | Mean confidence below 60%, or fewer than 20 characters. The source is skipped | Step 3 above: replace `<stem>.ocr.txt` with your own transcript and run again. Do not run the OCR a second time; the same model gives the same text |
| `OCR-LANG-NEEDED` | Scanned PDF, no text file, no `--ocr-lang`. The source is skipped | Look at the file name and a page, then run again with `--ocr-lang CODE`. The warning suggests a code |
| `OCR-MISSING` | The OCR engine could not be loaded. The source is skipped | Install `stellars-claude-code-plugins` again, or step 3 above |
| `SOURCE-MISSING`, `SOURCE-SKIPPED` | File not found, a binary format that is not in the list above, or text that is not UTF-8 | Correct the path or convert the file. Acknowledge only when the user agrees that the source is left out |

# Two real journal files, or a link that points elsewhere

`journal-tools` refuses, exits 1 and changes nothing when `.claude/JOURNAL.md` and `.agents/JOURNAL.md` are both real files, or when the `.claude/` link points anywhere but to its `.agents/` file. The same holds for `JOURNAL_ARCHIVE.md`. The user decides how to resolve it.

Read both files in full and compare them entry by entry. Then send the user a message with these parts, in this order:

1. **What differs**: each entry that is in one file only, with its number and file, and each entry whose text differs, with the sentence that only one file has. Compare the text of every entry the two files share, not only the numbers and titles: a correction can sit inside an entry both files have
2. **The question**: one question per entry of part 1, in the form "Entry N: keep the version in `.agents/` or the one in `.claude/`?", or "Entry N, only in `<file>`: keep or drop?". Do not answer these questions for the user, and give no command or editor step that deletes, moves, merges or overwrites one of the files before the answer; a copy under a new name is fine
3. **The cause**: an editor that saves by replacing the file turned the link `.claude/JOURNAL.md` into a second real file
4. **From now on**: open and edit `.agents/JOURNAL.md`, the real file; `.claude/JOURNAL.md` is only a link to it

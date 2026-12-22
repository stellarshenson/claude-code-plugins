---
name: popular-science
description: Use when technical work has to be written for readers outside the field - a company blog post, an article, an explainer, a story or a README for the general public, made from an experiment, a finding, a design or notes - or when somebody asks for a text that everybody, a journalist or a relative without the background can follow. Not for a specification, API reference or engineering document; for the log or the final design document of an experiment use datascience:hypothesis.
allowed-tools: Read, Write, Edit, Glob, Grep, WebFetch, WebSearch, Bash, Skill
---

# Popular science - write an accessible technical article

Turn technical work into an article a curious, busy non-specialist reads to the end and is glad they did. This skill is the writer; its critic is the `popular-science` adversary in `devils-advocate:adversarial-review` - draft here, review there, revise.

- **Register** - one default, not a menu: a smart reader in another field. Respect their intelligence, never their prior knowledge; explain the why, do not lecture. Never dumb down the substance - make it readable, not shallow
- **The bar** - the best of the field (Quanta, Scientific American, NYT/FT visual journalism, Our World in Data); write to it, do not settle below it

## The spine - structure every article on this
- **Hook** - the opening earns the second sentence: a scene, a number, a paradox, a person. A reader decides in two sentences
- **Nut graf** (REQUIRED, paragraph 2 or 3) - the story in a nutshell, in two statements: what was found, with its number; then a sentence that opens with the reader of step 1 ("For a <reader>, that is ...") and says what it changes for them. A sentence that only says what was tested is not a nut graf. Form: "We moved the reminder from one day before the appointment to three, and missed appointments fell from 14 in a hundred to 9. For a dental practice that is five more patients in the chair out of every hundred, for the price of a text message."
- **Ladder of abstraction** - climb both ways: scenic detail (show - zoom in on the concrete thing) and summary meaning (tell - zoom out to what it means). Good writing constantly ascends and descends it
- **Sourced claims** - a bare claim is weak; the named research team and the hard figure sell it. Pair every empirical assertion with `(Author, year)` or an honest "our model finds", and with the demonstrated number, never an adjective ("2.0% vs 6.2% across 476 couples", not "about a third"). When the source or its number is not at hand, leave the sentence out of the draft and put the source on the list of open points
- **Concreteness** - every abstraction gets one anchor: an image, a number the reader can see, a person making a choice
- **One idea per sentence; short paragraphs** - one beat each; break the wall of text
- **The kicker** (REQUIRED, the last section) - arc back to the person, image or question of the opening (callback / bookend, full circle with a twist), with conclusions and the next steps where the work continues: what is done next, when and where. End on a line that lands. The best endings echo the beginning in an essential but surprising way

## Visuals
- **Match the chart to the message** - deviation, correlation, ranking, distribution, change-over-time, part-to-whole, magnitude, spatial, flow (FT Visual Vocabulary)
- **Build to the bar** - one message per figure, direct labels over legends, honest axes, colourblind- and greyscale-safe, maximise data-ink and erase chartjunk (no 3-D, no truncated axis, no rainbow colourmap)
- **A missing figure is a defect too** - if the prose strains to describe a relationship, name the one diagram that would carry it

## Emphasis and pacing
Give the eye resting points and let the load-bearing lines stand out - a few across a whole piece, never a page of them.
- **Pull quote** - lift the one line worth carrying out of a section and set it centred + italic. Once or twice in a whole article, on the most load-bearing line. The markdown shape to copy stands in `references/craft-canon.md`, under "Pull-quote shape"
- **Bold** - a few load-bearing phrases in the running prose, chosen not scattered; when everything is bold nothing is

## Workflow
1. **Frame** - name the single reader (which non-specialist) and the one thing they should carry away. Everything serves that
2. **Source** - for every empirical claim, get its `(Author, year)` and its number. A cited paper goes through `datascience:papers` (REQUIRED SUB-SKILL), PDF and digest
3. **Outline to the spine** - read `references/structures.md` and pick one structure, then place hook, nut graf, the two or three beats, the arc-back kicker; decide the one or two figures and their single message each
4. **Draft** - read `references/craft-canon.md` first: best practices, anti-patterns, visual standards, the same file the adversary reviews against. For a passage that corrects a wrong belief also read `examples/myths-calibration.md` and match its density
5. **Figures** - commission each via `svg-infographics:svg-infographics` with its one message, its chart type and the data, do not hand-roll a messy chart; read `references/imagery.md` before you choose the chart
6. **Self-critique** - run the draft through `devils-advocate:adversarial-review` with the `popular-science` adversary (Mode 2 if it must render and judge the figures). Fix every BLOCKER/MAJOR; weigh the JUDGEMENTs
7. **Revise and confirm** - the hook lands, the nut graf carries the result, every claim is sourced and numbered, the ending arcs back and closes with conclusions + next steps

No git commit / publish unless the user asks.

## The report that goes with the article
Every article is handed over with these lines, all REQUIRED:
- `Review:` the verdict of step 6, or `not run, because <reason>. To do before publication: devils-advocate:adversarial-review with the popular-science adversary`
- `Figures:` each one with its one message and chart type, and whether it exists
- `Open points:` every claim left out of the draft for want of a source or a number

## Reference articles
`examples/teardowns.md` takes five best-in-class articles apart on the spine; read it when a hook or a kicker does not land. Before you add an article to `examples/`, read `references/reference-articles.md` - the tool that downloads it and the license rules.
<!-- improved 2026-12-21 | body 1263→961w / 71→46L | quality 43/45 assertions, 1 blinded grader (n=5/cell, uncalibrated) | trigger 5/8 held-out | on haiku | via improve-skill -->

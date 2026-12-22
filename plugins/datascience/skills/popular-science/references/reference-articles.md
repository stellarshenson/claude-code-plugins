# Bringing in reference articles

How an exemplar article gets into `examples/`. Do not fetch and read exemplar articles into context by hand - run the tool. It downloads and extracts out-of-context (saving tokens) and enforces licensing so you do not have to judge it.

- **Run from a temp dir** - so no `uv.lock` / `__pycache__` lands in the repo; output still goes to `examples/downloaded/` (the script uses an absolute path):
  ```bash
  W="$(mktemp -d)/run"; mkdir -p "$W"; cd "$W"
  python3 <skill>/scripts/fetch_article.py URL --license <spdx> --name "<short>" --author "<a>" --outlet "<o>"
  ```
- **License policy the tool enforces** - a verbatim-redistributable license (CC-BY, CC-BY-SA, CC-BY-ND, CC0, public-domain) → full text saved with an attribution + license header; proprietary / unknown / NonCommercial → a link + attribution stub ONLY, no body. Every run appends to `examples/downloaded/ATTRIBUTION.md`
- **Proprietary sources** - never bundle the body; keep your own teardown + short fair-use excerpts + the link in `examples/teardowns.md`

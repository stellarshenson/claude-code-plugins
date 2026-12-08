"""Deterministic helpers around an adversarial code review.

A whole-repo reviewer re-reads its entire transcript on every API turn, so
its bill grows with the square of the turn count while the files it reads
stay a few hundred KB. Measured over 69 reviews of this repository: 67-115
turns, 9-16M cached input tokens and 15-25 minutes each, of which roughly
1-2% was file content. Forty to sixty of those turns rediscover the same
inventory every time - which files exist, where the symbols are, what the
CLI surface is, where the risky primitives live, which literal is duplicated
across modules. Three commands remove that cost or make it measurable, a
fourth keeps researched best practices from being researched twice, and a
fifth prints the reviewer prompt the workflow script would send, for a
reviewer spawned by hand:

    dossier   one markdown document with the inventory, produced by AST in
              seconds, pasted into every reviewer's prompt
    cost      turns, tokens, tool mix and re-reads per subagent transcript,
              grouped by stage, adversary or round from the meta sidecar the
              harness writes beside each transcript, so a review's bill and
              its wall time are read per lens and a prompt change can be
              shown to have saved something
    findings  the VERDICT line and severity-tagged bullets of N reviewer
              reports merged by file:line, so the adjudicator starts from
              one table rather than four prose reports
    research  the entries of adversary research files ranked against a
              question, so a cached best practice is found before anyone
              researches it again
    prompt    the reviewer prompt for one lens from the same args object the
              workflow script takes - target, scope, bar, graph, closures -
              so a hand-spawned reviewer gets the context the script gives
              (DEF-ADVR-68); the block text is a copy of the script's and a
              test holds the two equal

Everything here is read-only over the repository; the only file it writes is
the one `--out` names.
"""

from __future__ import annotations

import argparse
import ast
import collections
import datetime as dt
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

# ---------------------------------------------------------------------------
# Dossier
# ---------------------------------------------------------------------------

# Executable primitives a reviewer greps for first. Each is a class name and
# the line regex that finds it; the dossier lists every hit as file:line.
RISKY = (
    ("write", re.compile(r"""\bopen\([^)]*["'][wax]b?\+?["']|\.write_text\(|\.write_bytes\(""")),
    (
        "delete",
        re.compile(r"\bos\.(?:remove|unlink|rmdir)\(|\.unlink\(|\.rmdir\(|shutil\.rmtree\("),
    ),
    ("subprocess", re.compile(r"\bsubprocess\.|\bos\.system\(|\bos\.exec\w*\(")),
    ("environ", re.compile(r"\bos\.environ\b|\bos\.getenv\(")),
    (
        "broad-except",
        re.compile(
            r"^\s*except\s*(?:\(?\s*(?:Exception|BaseException)\s*\)?\s*(?:as\s+\w+)?)?\s*:"
        ),
    ),
    ("clock", re.compile(r"\b(?:datetime|date)\.(?:now|today|utcnow)\(|\btime\.time\(")),
    (
        "fs-order",
        re.compile(
            r"\.(?:glob|rglob|iterdir)\(|\bos\.(?:listdir|walk|scandir)\(|\bglob\.i?glob\("
        ),
    ),
    ("tempfile", re.compile(r"\btempfile\.")),
    ("exit", re.compile(r"\bsys\.exit\(")),
    ("eval", re.compile(r"(?<![\w.])(?:eval|exec)\(")),
)

# Literals too common to mean anything when they recur.
_TRIVIAL_STRINGS = {"__main__", "store_true", "store_false", "utf-8", "ascii", "replace", "strict"}
_STRING_MIN, _STRING_MAX = 4, 40
_INT_MIN = 10  # smaller integers recur everywhere and mean nothing
_MAX_FILES = 8  # a literal in more files than this is a convention, not drift
_CAP_HITS = 60  # per risky class
_CAP_LITERALS = 40
_CAP_CALLERS = 5  # per most-called symbol
_SNIPPET = 70


def py_files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if p.is_dir():
            out.extend(sorted(q for q in p.rglob("*.py") if "__pycache__" not in q.parts))
        elif p.suffix == ".py":
            out.append(p)
    return out


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        return str(path)


def symbol_index(tree: ast.AST) -> list[str]:
    """Compact locators: `name:L12` per top-level def, `Class:L5{m:L6,m:L9}` per class."""
    rows: list[str] = []
    for node in tree.body if isinstance(tree, ast.Module) else []:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            rows.append(f"{node.name}:L{node.lineno}")
        elif isinstance(node, ast.ClassDef):
            methods = ",".join(
                f"{s.name}:L{s.lineno}"
                for s in node.body
                if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))
            )
            rows.append(f"{node.name}:L{node.lineno}" + (f"{{{methods}}}" if methods else ""))
    return rows


def cli_surface(tree: ast.AST) -> dict[str, list[tuple[str, dict, int]]]:
    """argparse surface from the AST: parser label -> [(flag names, kwargs, line)].

    A parser variable bound by `x = sub.add_parser("name")` is labelled by that
    name and the `ArgumentParser(...)` itself is `(top)`. An `add_argument` on a
    variable this walk never saw bound (a helper's parameter, a loop variable)
    keeps the variable name with a `?` prefix, so shared-filter helpers stay
    visible instead of vanishing. Subcommands themselves come from `--help`
    (see `help_subcommands`), because a loop-built parser has no literal here.
    """
    labels: dict[str, str] = {}
    out: dict[str, list[tuple[str, dict, int]]] = collections.OrderedDict()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)):
            continue
        fn = node.value.func
        name = (
            fn.attr
            if isinstance(fn, ast.Attribute)
            else fn.id
            if isinstance(fn, ast.Name)
            else None
        )
        args = node.value.args
        if name == "add_parser" and args and isinstance(args[0], ast.Constant):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    labels[t.id] = str(args[0].value)
            out.setdefault(str(args[0].value), [])
        elif name == "ArgumentParser":
            for t in node.targets:
                if isinstance(t, ast.Name):
                    labels[t.id] = "(top)"
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "add_argument"
        ):
            continue
        owner = node.func.value
        label = labels.get(owner.id, f"?{owner.id}") if isinstance(owner, ast.Name) else "?"
        names = "/".join(str(a.value) for a in node.args if isinstance(a, ast.Constant))
        kws = {
            k.arg: ast.unparse(k.value)
            for k in node.keywords
            if k.arg in ("default", "action", "choices", "required", "nargs")
        }
        out.setdefault(label, []).append((names, kws, node.lineno))
    return out


def help_subcommands(module: str) -> set[str] | None:
    """Subcommand names of a console script, or None when the module cannot run.

    Three shapes are read, in order: argparse's `invalid choice: ... (choose from
    'a', 'b')` error for a probe subcommand, which is right even for a parser built
    in a loop or hidden behind a `metavar`; the `{a,b,c}` group in `--help`; and a
    hand-written help whose `Subcommands:` section lists one name per indented line.
    """

    def run(*args: str) -> subprocess.CompletedProcess | None:
        try:
            return subprocess.run(
                [sys.executable, "-m", module, *args],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            return None

    probe = run("__probe__")
    if probe is None:
        return None
    m = re.search(r"choose from (.+?)\)", probe.stderr + probe.stdout, re.S)
    if m:
        # argparse quotes each choice on some interpreter versions and lists them
        # bare on others; read both shapes, or the probe returns an empty set and
        # the --help fallback never runs
        names = {c.strip().strip("'\"") for c in m.group(1).split(",")}
        return {n for n in names if re.fullmatch(r"[\w-]+", n)}
    help_ = run("--help")
    if help_ is None or help_.returncode != 0:
        return None
    usage = help_.stdout.split("\n\n")[0]
    for m in re.finditer(r"(\S+)\s+\{([\w,-]+)\}", usage):
        if not m.group(1).startswith(
            "-"
        ):  # `--mode {a,b}` is a flag's choices, not the subcommands
            return set(m.group(2).split(","))
    names: set[str] = set()
    listing = False
    for line in help_.stdout.split("\n"):
        if re.match(r"^\S.*commands:\s*$", line, re.I):
            listing = True
            continue
        if listing:
            lm = re.match(r"^\s{2,}([a-z][a-z0-9-]*)\s{2,}\S", line)
            if lm:
                names.add(lm.group(1))
            elif line.strip() and not line.startswith(" "):
                listing = False
    return names


def literals(tree: ast.AST) -> list[tuple[object, int]]:
    """Constant values worth cross-checking - no docstrings, no f-string parts, no help texts."""
    skip: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            skip.update(id(v) for v in node.values)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            skip.add(id(node.value))
        elif isinstance(node, ast.Call):
            for k in node.keywords:
                if k.arg in ("help", "description", "epilog"):
                    skip.add(id(k.value))
    out: list[tuple[object, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or id(node) in skip:
            continue
        v = node.value
        if isinstance(v, bool) or v is None:
            continue
        if isinstance(v, str):
            if not (_STRING_MIN <= len(v) <= _STRING_MAX) or "\n" in v or v in _TRIVIAL_STRINGS:
                continue
        elif isinstance(v, int):
            if abs(v) < _INT_MIN:
                continue
        elif isinstance(v, float):
            if v in (0.0, 1.0):
                continue
        else:
            continue
        out.append((v, node.lineno))
    return out


def risky_hits(lines: list[str]) -> dict[str, list[tuple[int, str]]]:
    hits: dict[str, list[tuple[int, str]]] = collections.defaultdict(list)
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if s.startswith("#"):
            continue
        for cls, rx in RISKY:
            if rx.search(line):
                hits[cls].append((i, s[:_SNIPPET]))
    return hits


def load_scripts(pyproject: Path | None) -> dict[str, str]:
    """console script name -> 'pkg.module' from [project.scripts]."""
    if not pyproject or not pyproject.exists():
        return {}
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    scripts = data.get("project", {}).get("scripts", {})
    return {name: target.split(":")[0] for name, target in scripts.items()}


_CODE_RX = re.compile(r"```.*?```|`[^`\n]+`", re.S)


def doc_references(
    plugins: Path | None, scripts: dict[str, str]
) -> tuple[collections.Counter, collections.Counter]:
    """(module refs, (script, subcommand) refs) counted over code spans and fenced blocks only.

    Prose after a script name is not a command (`pm-tools console output`), so
    only what the docs present as runnable text counts as advertised.
    """
    mods: collections.Counter = collections.Counter()
    subs: collections.Counter = collections.Counter()
    if not plugins or not plugins.exists():
        return mods, subs
    mod_rx = re.compile(r"python3?\s+-m\s+([\w.]+)")
    sub_rx = (
        re.compile(
            r"(?<![\w/-])(" + "|".join(re.escape(s) for s in scripts) + r")\s+([a-z][a-z0-9-]*)"
        )
        if scripts
        else None
    )
    for md in sorted(plugins.rglob("*.md")):
        text = md.read_text(encoding="utf-8", errors="replace")
        for span in _CODE_RX.findall(text):
            for m in mod_rx.finditer(span):
                if m.group(1) != "pip":
                    mods[m.group(1)] += 1
            if sub_rx:
                for m in sub_rx.finditer(span):
                    subs[(m.group(1), m.group(2))] += 1
    return mods, subs


def graph_callers(graph: Path, files: set[str], top: int) -> list[tuple[str, str, list[str]]]:
    """Most-called function nodes inside `files`: (label, file:line, callers)."""
    data = json.loads(graph.read_text(encoding="utf-8"))
    nodes = {n["id"]: n for n in data.get("nodes", [])}
    callers: dict[str, set[str]] = collections.defaultdict(set)
    for e in data.get("links", data.get("edges", [])):
        if e.get("relation") != "calls":
            continue
        tgt = nodes.get(e.get("target"))
        src = nodes.get(e.get("source"))
        if (
            not tgt
            or not src
            or tgt.get("source_file") not in files
            or not str(tgt.get("label", "")).endswith("()")
        ):
            continue
        site = f"{e.get('source_file', src.get('source_file'))}:{e.get('source_location', src.get('source_location'))}"
        callers[tgt["id"]].add(f"{src.get('label')} ({site})")
    ranked = sorted(callers.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:top]
    return [
        (
            nodes[k]["label"],
            f"{nodes[k].get('source_file')}:{nodes[k].get('source_location')}",
            sorted(v),
        )
        for k, v in ranked
    ]


def build_dossier(
    paths: list[Path],
    root: Path,
    pyproject: Path | None,
    plugins: Path | None,
    graph: Path | None,
    top: int = 20,
    run_help: bool = True,
) -> dict:
    files = py_files(paths)
    inventory: list[dict] = []
    symbols: dict[str, list[str]] = {}
    surface: dict[str, dict] = {}
    risky: dict[str, dict[str, list[tuple[int, str]]]] = {}
    lit_index: dict[object, dict[str, list[int]]] = collections.defaultdict(
        lambda: collections.defaultdict(list)
    )
    for f in files:
        rel = _rel(f, root)
        text = f.read_text(encoding="utf-8", errors="replace")
        lines = text.split("\n")
        try:
            tree = ast.parse(text)
        except SyntaxError as exc:
            inventory.append(
                {"file": rel, "lines": len(lines), "error": f"syntax error line {exc.lineno}"}
            )
            continue
        syms = symbol_index(tree)
        inventory.append({"file": rel, "lines": len(lines), "symbols": len(syms)})
        symbols[rel] = syms
        cli = cli_surface(tree)
        if cli:
            surface[rel] = cli
        hits = risky_hits(lines)
        if hits:
            risky[rel] = hits
        for v, ln in literals(tree):
            lit_index[v][rel].append(ln)
    shared = sorted(
        ((v, dict(fs)) for v, fs in lit_index.items() if 2 <= len(fs) <= _MAX_FILES),
        key=lambda kv: (len(kv[1]), -sum(len(x) for x in kv[1].values()), repr(kv[0])),
    )
    scripts = load_scripts(pyproject)
    mod_refs, sub_refs = doc_references(plugins, scripts)
    module_of = {rel.removesuffix(".py").replace("/", "."): rel for rel in symbols}
    surface_check = []
    for script, module in scripts.items():
        rel = next((r for m, r in module_of.items() if m.endswith(module)), None)
        if rel is None:
            surface_check.append({"script": script, "module": module, "file": None})
            continue
        live = help_subcommands(module) if run_help else None
        defined = (
            live
            if live is not None
            else {d for d in surface.get(rel, {}) if d != "(top)" and not d.startswith("?")}
        )
        referenced = {sub for (s, sub) in sub_refs if s == script} - {"subcommand", "command"}
        if not defined:
            referenced = set()
        surface_check.append(
            {
                "script": script,
                "module": module,
                "file": rel,
                "source": "--help" if live is not None else "ast",
                "defined": sorted(defined),
                "advertised_undefined": sorted(referenced - defined),
                "defined_unadvertised": sorted(defined - referenced),
            }
        )
    callers: list = []
    graph_note = None
    if graph:
        if graph.exists():
            try:
                callers = graph_callers(graph, set(symbols), top)
            except (OSError, ValueError, KeyError) as exc:
                graph_note = f"graph unreadable: {exc}"
        else:
            graph_note = f"graph not found: {graph}"
    return {
        "root": str(root),
        "inventory": inventory,
        "symbols": symbols,
        "surface": surface,
        "risky": risky,
        "shared_literals": shared,
        "scripts": scripts,
        "module_refs": dict(mod_refs),
        "surface_check": surface_check,
        "callers": callers,
        "graph_note": graph_note,
    }


def render_dossier(d: dict) -> str:
    out: list[str] = ["# Review dossier", "", f"Root: `{d['root']}`", ""]
    out += ["## Inventory", "", "| file | lines | symbols |", "|---|---:|---:|"]
    total = 0
    for row in d["inventory"]:
        total += row["lines"]
        out.append(
            f"| `{row['file']}` | {row['lines']} | {row.get('symbols', row.get('error', '-'))} |"
        )
    out += [f"| **total** | **{total}** | |", ""]
    out += [
        "## Symbols",
        "",
        "`name:Lnn` per top-level def, `Class:Lnn{method:Lnn,...}` per class.",
        "",
    ]
    for rel, syms in d["symbols"].items():
        if syms:
            out.append(f"- `{rel}`: " + " ".join(syms))
    out.append("")
    out += ["## CLI surface", ""]
    for rel, cli in d["surface"].items():
        out.append(f"### `{rel}`")
        for label, args in cli.items():
            head = f"- **{label}**" + (
                " (shared helper, parser variable unresolved)" if label.startswith("?") else ""
            )
            parts = []
            for names, kws, ln in args:
                extra = ",".join(f"{k}={v}" for k, v in kws.items())
                parts.append(f"`{names}`" + (f"({extra})" if extra else "") + f" L{ln}")
            out.append(head + ": " + "; ".join(parts) if parts else head)
        out.append("")
    if d["surface_check"]:
        out += ["## Advertised surface vs parser", ""]
        for row in d["surface_check"]:
            if not row["file"]:
                out.append(f"- `{row['script']}` → `{row['module']}` (module not in scope)")
                continue
            out.append(
                f"- `{row['script']}` → `{row['file']}` ({row['source']}): "
                + ", ".join(f"`{s}`" for s in row["defined"])
            )
            if row["advertised_undefined"]:
                out.append(
                    f"  - advertised in docs, no parser: {', '.join('`' + s + '`' for s in row['advertised_undefined'])}"
                )
            if row["defined_unadvertised"]:
                out.append(
                    f"  - parser defines, docs never mention: {', '.join('`' + s + '`' for s in row['defined_unadvertised'])}"
                )
        if d["module_refs"]:
            out.append(
                "- `python -m` references in docs: "
                + ", ".join(f"`{m}` ×{n}" for m, n in sorted(d["module_refs"].items()))
            )
        out.append("")
    out += ["## Risky primitives", ""]
    by_class: dict[str, list[str]] = collections.defaultdict(list)
    for rel, hits in d["risky"].items():
        for cls, rows in hits.items():
            by_class[cls].extend(f"`{rel}:{ln}` `{s}`" for ln, s in rows)
    for cls, _ in RISKY:
        rows = by_class.get(cls)
        if not rows:
            continue
        out.append(f"### {cls} ({len(rows)})")
        out.extend(f"- {r}" for r in rows[:_CAP_HITS])
        if len(rows) > _CAP_HITS:
            out.append(f"- ... {len(rows) - _CAP_HITS} more")
        out.append("")
    out += ["## Literals shared across modules", ""]
    if not d["shared_literals"]:
        out.append("- none")
    for v, fs in d["shared_literals"][:_CAP_LITERALS]:
        items = sorted(fs.items())
        where = "; ".join(f"`{rel}`:{','.join(map(str, lns[:4]))}" for rel, lns in items[:4])
        out.append(f"- `{v!r}` in {len(fs)} files - {where}" + (" ..." if len(items) > 4 else ""))
    if len(d["shared_literals"]) > _CAP_LITERALS:
        out.append(f"- ... {len(d['shared_literals']) - _CAP_LITERALS} more")
    out.append("")
    if d["callers"] or d["graph_note"]:
        out += ["## Most-called symbols (code graph)", ""]
        if d["graph_note"]:
            out.append(f"- {d['graph_note']}")
        for label, site, callers in d["callers"]:
            shown = ", ".join(f"`{c}`" for c in callers[:_CAP_CALLERS])
            out.append(
                f"- `{label}` `{site}` ← {len(callers)} callers: {shown}"
                + (" ..." if len(callers) > _CAP_CALLERS else "")
            )
        out.append("")
    return "\n".join(out)


def cmd_dossier(args: argparse.Namespace) -> int:
    root = args.root or Path.cwd()
    pyproject = (
        args.pyproject
        if args.pyproject
        else (root / "pyproject.toml" if (root / "pyproject.toml").exists() else None)
    )
    d = build_dossier(
        args.paths, root, pyproject, args.plugins, args.graph, args.top, run_help=not args.no_help
    )
    text = json.dumps(d, indent=2, default=str) if args.json else render_dossier(d)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
        print(f"{args.out} ({len(text) // 1024} KB, {len(d['inventory'])} files)")
    else:
        print(text)
    return 0


# ---------------------------------------------------------------------------
# Cost
# ---------------------------------------------------------------------------


def _ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def _bash_verb(cmd: str) -> str:
    """First command word, looking past `cd X &&`, `cd X;` and a `cd` on its own line."""
    for line in cmd.strip().split("\n"):
        toks = [t.lstrip("(") for t in line.split() if not re.match(r"^[A-Z_]+=", t)]
        toks = [t for t in toks if t]
        if not toks:
            continue
        if toks[0] == "cd":
            rest = toks[3:] if len(toks) > 3 and toks[2] in ("&&", ";") else []
            if not rest:
                continue
            toks = rest
        return toks[0]
    return "?"


# The harness writes `agent-<id>.meta.json` beside every subagent transcript:
# `description` is the label the caller gave the spawn, `workflowPhase` the
# phase a workflow ran it under, `agentType` the agent definition. A label
# written `<stage>:<lens>` - what the loop script uses - is what turns a heap
# of transcripts into a ledger per stage and per adversary, so a hand spawn
# names itself the same way.
def spawn_meta(path: Path) -> dict:
    """The `<transcript>.meta.json` sidecar, or empty when there is none."""
    try:
        meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return meta if isinstance(meta, dict) else {}


def stage_and_lens(meta: dict) -> tuple[str, str]:
    """Stage and adversary of one spawn.

    Stage is the workflow phase when a workflow ran it, else the label's part
    before the colon. The adversary is the label's part after the colon for a
    reviewer - every lens runs the same agent, so the type cannot name it -
    and the agent type for everything else, which is what makes the
    adjudicator's round label (`adjudicate:r2`) read as `adjudicator`.
    """
    label = (meta.get("description") or "").strip()
    kind = (meta.get("agentType") or "").strip()
    head, colon, tail = label.partition(":")
    stage = (meta.get("workflowPhase") or "").strip() or (head.strip() if colon else "") or "-"
    if kind.endswith("adversarial-reviewer"):
        lens = tail.strip() or label or "-"
    else:
        lens = kind.split(":")[-1] or label or "-"
    return stage, lens


def transcript_files(paths: list[Path]) -> list[Path]:
    """Transcripts to profile: a directory contributes the ones inside it.

    One workflow run directory is one round of the loop - its reviewers, its
    adjudicator - so a round is measured by naming its directory.
    """
    out: list[Path] = []
    for p in paths:
        out.extend(sorted(p.glob("agent-*.jsonl")) if p.is_dir() else [p])
    return out


def cost_of(path: Path) -> dict:
    """Per-transcript cost profile, deduplicated by API message id.

    The harness writes one transcript line per content block, so a turn that
    thought and then called a tool appears twice with the same `message.id`
    and the same `usage`; summing per line double-counts the bill.
    """
    turns: dict[str, dict] = collections.OrderedDict()
    tool_name: dict[str, str] = {}
    result_bytes: collections.Counter = collections.Counter()
    tiny = 0
    targets: collections.Counter = collections.Counter()
    verbs: collections.Counter = collections.Counter()
    first = last = None
    events = 0
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            ts = ev.get("timestamp")
            if ts:
                t = _ts(ts)
                first = first or t
                last = t
            msg = ev.get("message") or {}
            content = msg.get("content")
            if msg.get("role") == "assistant":
                events += 1
                turn = turns.setdefault(
                    msg.get("id") or f"anon{events}", {"usage": {}, "tools": []}
                )
                u = msg.get("usage") or {}
                for k in (
                    "input_tokens",
                    "output_tokens",
                    "cache_read_input_tokens",
                    "cache_creation_input_tokens",
                ):
                    turn["usage"][k] = max(turn["usage"].get(k, 0), u.get(k) or 0)
                for c in content if isinstance(content, list) else []:
                    if not isinstance(c, dict) or c.get("type") != "tool_use":
                        continue
                    name = c.get("name", "?")
                    turn["tools"].append(name)
                    tool_name[c.get("id")] = name
                    inp = c.get("input") or {}
                    if name == "Bash":
                        verbs[_bash_verb(inp.get("command", ""))] += 1
                    tgt = inp.get("file_path") or inp.get("path") or inp.get("pattern")
                    if name in ("Read", "Grep", "Glob") and tgt:
                        targets[(name, tgt)] += 1
            elif msg.get("role") == "user" and isinstance(content, list):
                for c in content:
                    if isinstance(c, dict) and c.get("type") == "tool_result":
                        name = tool_name.get(c.get("tool_use_id"), "?")
                        body = c.get("content")
                        if isinstance(body, str):
                            n = len(body)
                        elif isinstance(body, list):
                            n = sum(len(x.get("text", "")) for x in body if isinstance(x, dict))
                        else:
                            n = 0
                        result_bytes[name] += n
                        tiny += n < 80
    usage: collections.Counter = collections.Counter()
    contexts: list[int] = []
    tool_calls: collections.Counter = collections.Counter()
    tool_turns = multi = 0
    for turn in turns.values():
        u = turn["usage"]
        usage.update(u)
        contexts.append(
            u.get("input_tokens", 0)
            + u.get("cache_read_input_tokens", 0)
            + u.get("cache_creation_input_tokens", 0)
        )
        tool_calls.update(turn["tools"])
        tool_turns += bool(turn["tools"])
        multi += len(turn["tools"]) > 1
    meta = spawn_meta(path)
    stage, lens = stage_and_lens(meta)
    return {
        "file": str(path),
        "label": (meta.get("description") or "").strip() or path.name,
        "stage": stage,
        "lens": lens,
        "run": path.parent.name,
        "agent_type": (meta.get("agentType") or "").strip() or "-",
        "started": first.isoformat() if first else None,
        "ended": last.isoformat() if last else None,
        "turns": len(turns),
        "events": events,
        "wall_min": round((last - first).total_seconds() / 60, 1) if first and last else None,
        "input_tokens": usage["input_tokens"],
        "cache_read": usage["cache_read_input_tokens"],
        "cache_create": usage["cache_creation_input_tokens"],
        "output_tokens": usage["output_tokens"],
        "context_median": int(statistics.median(contexts)) if contexts else 0,
        "context_max": max(contexts) if contexts else 0,
        "tool_turns": tool_turns,
        "multi_tool_turns": multi,
        "tool_calls": dict(tool_calls.most_common()),
        "result_kb": {k: round(v / 1024, 1) for k, v in result_bytes.most_common()},
        "tiny_results": tiny,
        "distinct_targets": len(targets),
        "rereads": sum(v - 1 for v in targets.values() if v > 1),
        "bash_verbs": dict(verbs.most_common(8)),
    }


def render_cost(rows: list[dict]) -> str:
    out = [
        "| transcript | turns | min | cache read | cache create | output | ctx median | tool calls | result KB | re-reads |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def line(name: str, r: dict, ctx: str) -> str:
        wall = r["wall_min"] if r["wall_min"] is not None else "-"
        return (
            f"| {name} | {r['turns']} | {wall} | {r['cache_read']:,} | {r['cache_create']:,} | {r['output_tokens']:,} "
            f"| {ctx} | {sum(r['tool_calls'].values())} | {sum(r['result_kb'].values()):.0f} | {r['rereads']} |"
        )

    for r in rows:
        out.append(
            line(f"`{r.get('label') or Path(r['file']).name}`", r, f"{r['context_median']:,}")
        )
    if len(rows) > 1:
        total = {
            "turns": sum(r["turns"] for r in rows),
            "wall_min": round(sum(r["wall_min"] or 0 for r in rows), 1),
            "cache_read": sum(r["cache_read"] for r in rows),
            "cache_create": sum(r["cache_create"] for r in rows),
            "output_tokens": sum(r["output_tokens"] for r in rows),
            "tool_calls": collections.Counter(),
            "result_kb": collections.Counter(),
            "rereads": sum(r["rereads"] for r in rows),
        }
        for r in rows:
            total["tool_calls"].update(r["tool_calls"])
            total["result_kb"].update(r["result_kb"])
        out.append(line("**total**", total, ""))
    out.append("")
    out.append(
        "Cache read is the bill: every turn re-reads the whole transcript, so it grows with turns squared, "
        "while result KB is what the reviewer actually read."
    )
    out.append("")
    for r in rows:
        out.append(
            f"- `{r.get('label') or Path(r['file']).name}`: {r['tool_turns']} tool turns of {r['turns']} ({r['multi_tool_turns']} batched), "
            f"{r['tiny_results']} near-empty results, tools {r['tool_calls']}, bash {r['bash_verbs']}"
        )
    return "\n".join(out)


GROUP_KEYS = ("file", "stage", "lens", "run")


def group_cost(rows: list[dict], by: str) -> list[dict]:
    """Sum the transcripts by stage, adversary or round.

    `elapsed_min` is the wall clock the group took; `wall_min` is the agent
    minutes inside it. A panel runs its lenses at once, so the two differ by
    the concurrency, and reporting one alone either hides how long the review
    made someone wait or hides what it spent.
    """
    groups: dict[str, dict] = collections.OrderedDict()
    for r in rows:
        key = r.get(by) or "-"
        g = groups.setdefault(
            key,
            {
                by: key,
                "agents": 0,
                "turns": 0,
                "wall_min": 0.0,
                "input_tokens": 0,
                "cache_read": 0,
                "cache_create": 0,
                "output_tokens": 0,
                "tool_calls": collections.Counter(),
                "result_kb": collections.Counter(),
                "rereads": 0,
                "started": None,
                "ended": None,
            },
        )
        g["agents"] += 1
        for k in (
            "turns",
            "input_tokens",
            "cache_read",
            "cache_create",
            "output_tokens",
            "rereads",
        ):
            g[k] += r[k]
        g["wall_min"] += r["wall_min"] or 0
        g["tool_calls"].update(r["tool_calls"])
        g["result_kb"].update(r["result_kb"])
        if r["started"] and (g["started"] is None or _ts(r["started"]) < _ts(g["started"])):
            g["started"] = r["started"]
        if r["ended"] and (g["ended"] is None or _ts(r["ended"]) > _ts(g["ended"])):
            g["ended"] = r["ended"]
    for g in groups.values():
        g["wall_min"] = round(g["wall_min"], 1)
        g["elapsed_min"] = _span(g["started"], g["ended"])
        g["tool_calls"] = dict(g["tool_calls"].most_common())
        g["result_kb"] = {k: round(v, 1) for k, v in g["result_kb"].most_common()}
    return list(groups.values())


def _span(started: str | None, ended: str | None) -> float | None:
    return (
        round((_ts(ended) - _ts(started)).total_seconds() / 60, 1) if started and ended else None
    )


def render_grouped(groups: list[dict], by: str) -> str:
    out = [
        f"| {by} | agents | turns | elapsed min | agent min | cache read | cache create | output | tool calls | re-reads |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    def line(name: str, g: dict) -> str:
        elapsed = g["elapsed_min"] if g["elapsed_min"] is not None else "-"
        return (
            f"| {name} | {g['agents']} | {g['turns']} | {elapsed} | {g['wall_min']} | {g['cache_read']:,} "
            f"| {g['cache_create']:,} | {g['output_tokens']:,} | {sum(g['tool_calls'].values())} | {g['rereads']} |"
        )

    for g in groups:
        out.append(line(f"`{g[by]}`", g))
    if len(groups) > 1:
        started = [g["started"] for g in groups if g["started"]]
        ended = [g["ended"] for g in groups if g["ended"]]
        calls: collections.Counter = collections.Counter()
        for g in groups:
            calls.update(g["tool_calls"])
        out.append(
            line(
                "**total**",
                {
                    "agents": sum(g["agents"] for g in groups),
                    "turns": sum(g["turns"] for g in groups),
                    "wall_min": round(sum(g["wall_min"] for g in groups), 1),
                    "cache_read": sum(g["cache_read"] for g in groups),
                    "cache_create": sum(g["cache_create"] for g in groups),
                    "output_tokens": sum(g["output_tokens"] for g in groups),
                    "rereads": sum(g["rereads"] for g in groups),
                    "tool_calls": calls,
                    "elapsed_min": _span(
                        min(started, key=_ts, default=None), max(ended, key=_ts, default=None)
                    ),
                },
            )
        )
    out.append("")
    out.append(
        "Elapsed is the wall clock from the group's first agent to its last, agent minutes the time inside it - a panel runs its lenses at once. "
        "Cache read is the bill: every turn re-reads the whole transcript, so it grows with turns squared."
    )
    return "\n".join(out)


def cmd_cost(args: argparse.Namespace) -> int:
    files = transcript_files(args.transcripts)
    if not files:
        print(
            "no transcripts - name JSONL files, or a directory holding agent-*.jsonl",
            file=sys.stderr,
        )
        return 2
    rows = [cost_of(p) for p in files]
    if args.by == "file":
        print(json.dumps(rows, indent=2) if args.json else render_cost(rows))
        return 0
    groups = group_cost(rows, args.by)
    print(json.dumps(groups, indent=2) if args.json else render_grouped(groups, args.by))
    return 0


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------

VERDICT_RE = re.compile(r"VERDICT:\s*(SHIP|DO-NOT-SHIP)(?:\s*\((\d+)\s*findings?\))?", re.I)
SEV_RE = re.compile(r"\[(CRITICAL|MAJOR|MINOR)(?:\s*\((taste)\))?\]")
BULLET_RE = re.compile(r"^(\s*)(?:[-*+]\s+|\*{0,2}\d+\.\s+)")
LOC_RE = re.compile(
    r"(?<![\w/])((?:[\w.-]+/)*[\w.-]+\.(?:py|md|txt|json|ya?ml|toml|sh|ts|tsx|js|css|svg|html|cfg|ini))(?::L?(\d+))?"
)
SEV_RANK = {"CRITICAL": 0, "MAJOR": 1, "MINOR": 2}
NEAR_LINES = 25  # two lenses citing the same file this close apart are one defect


def _location(body: str) -> tuple[str | None, int | None]:
    """First cited location, preferring one with a line number over a bare filename in prose."""
    best = None
    for m in LOC_RE.finditer(body):
        if m.group(2):
            return m.group(1), int(m.group(2))
        best = best or m.group(1)
    return best, None


def parse_report(text: str, lens: str) -> dict:
    """VERDICT + one record per severity-tagged finding line, dash bullet or
    numbered-bold heading (`**1. [MAJOR] ...**`), with its continuation lines."""
    verdict = None
    m = VERDICT_RE.search(text)
    if m:
        verdict = {"verdict": m.group(1).upper(), "count": int(m.group(2)) if m.group(2) else None}
    findings: list[dict] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        bm = BULLET_RE.match(line)
        sm = SEV_RE.search(line) if bm else None
        if not sm:
            i += 1
            continue
        indent = len(bm.group(1))
        block = [line]
        j = i + 1
        while j < len(lines):
            nxt = lines[j]
            nb = BULLET_RE.match(nxt)
            if not nxt.strip() or nxt.startswith("#") or (nb and len(nb.group(1)) <= indent):
                break
            block.append(nxt)
            j += 1
        body = " ".join(s.strip() for s in block)
        after = line[sm.end() :].strip().lstrip("*").strip()
        title = re.split(r"\*\*|\s+-\s+", after, maxsplit=1)[0].strip().rstrip(":") or after[:80]
        file, ln = _location(body)
        findings.append(
            {
                "lens": lens,
                "severity": sm.group(1).upper(),
                "taste": bool(sm.group(2)),
                "title": title[:120],
                "file": file,
                "line": ln,
                "text": "\n".join(block),
            }
        )
        i = j
    return {"lens": lens, "verdict": verdict, "findings": findings}


def verdict_inconsistencies(reports: list[dict]) -> list[str]:
    """Coupling rule: SHIP iff the report carries no CRITICAL and no MAJOR finding.

    Reviewer prose drifts - observed 2026-08-28: four of eight rounds returned
    DO-NOT-SHIP on a severity mix the contract maps to SHIP, and the loop ran on.
    """
    out = []
    for rep in reports:
        v = (rep.get("verdict") or {}).get("verdict")
        if not v:
            continue
        blocking = sum(1 for f in rep["findings"] if f["severity"] in ("CRITICAL", "MAJOR"))
        if v == "SHIP" and blocking:
            out.append(
                f"{rep['lens']}: VERDICT INCONSISTENT - SHIP with {blocking} CRITICAL/MAJOR "
                "finding(s); the coupling rule maps this mix to DO-NOT-SHIP"
            )
        elif v == "DO-NOT-SHIP" and not blocking:
            out.append(
                f"{rep['lens']}: VERDICT INCONSISTENT - DO-NOT-SHIP with no CRITICAL or MAJOR "
                "finding parsed; the coupling rule maps this mix to SHIP"
            )
    return out


def merge_findings(reports: list[dict]) -> list[dict]:
    """One row per defect: same file (by basename) within NEAR_LINES, or the same normalised title."""
    rows: list[dict] = []
    for rep in reports:
        for f in rep["findings"]:
            base = Path(f["file"]).name if f["file"] else None
            tkey = re.sub(r"\W+", " ", f["title"].lower()).strip()
            hit = None
            for row in rows:
                if (
                    base
                    and row["base"] == base
                    and f["line"]
                    and row["line"]
                    and abs(f["line"] - row["line"]) <= NEAR_LINES
                ):
                    hit = row
                    break
                if row["tkey"] == tkey:
                    hit = row
                    break
            if hit is None:
                rows.append(
                    {**f, "base": base, "tkey": tkey, "lenses": [f["lens"]], "texts": [f["text"]]}
                )
                continue
            hit["lenses"].append(f["lens"])
            hit["texts"].append(f["text"])
            if SEV_RANK[f["severity"]] < SEV_RANK[hit["severity"]]:
                hit["severity"], hit["title"] = f["severity"], f["title"]
    rows.sort(
        key=lambda r: (SEV_RANK[r["severity"]], r["taste"], r["file"] or "~", r["line"] or 0)
    )
    return rows


def render_findings(reports: list[dict], rows: list[dict], full: bool) -> str:
    out = [
        "## Verdicts",
        "",
        "| lens | verdict | claimed | parsed | critical | major | minor |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for rep in reports:
        v = rep["verdict"] or {}
        sev = collections.Counter(f["severity"] for f in rep["findings"])
        claimed = v.get("count") if v.get("count") is not None else "-"
        out.append(
            f"| {rep['lens']} | {v.get('verdict', '-')} | {claimed} | {len(rep['findings'])} | {sev['CRITICAL']} | {sev['MAJOR']} | {sev['MINOR']} |"
        )
    out += [
        "",
        f"## Findings ({len(rows)} after merge)",
        "",
        "| # | severity | location | title | lenses |",
        "|---:|---|---|---|---|",
    ]
    for n, r in enumerate(rows, 1):
        loc = (
            f"`{r['file']}:{r['line']}`"
            if r["file"] and r["line"]
            else (f"`{r['file']}`" if r["file"] else "-")
        )
        sev = r["severity"] + (" (taste)" if r["taste"] else "")
        out.append(
            f"| {n} | {sev} | {loc} | {r['title']} | {', '.join(dict.fromkeys(r['lenses']))} |"
        )
    if full:
        out += ["", "## Full text", ""]
        for n, r in enumerate(rows, 1):
            out.append(f"### {n}. [{r['severity']}] {r['title']}")
            for lens, text in zip(r["lenses"], r["texts"]):
                out += [f"_{lens}_", text, ""]
    return "\n".join(out)


def cmd_findings(args: argparse.Namespace) -> int:
    reports = [parse_report(p.read_text(encoding="utf-8"), p.stem) for p in args.reports]
    rows = merge_findings(reports)
    bad = verdict_inconsistencies(reports)
    if args.json:
        summary = [
            {"lens": r["lens"], "verdict": r["verdict"], "findings": len(r["findings"])}
            for r in reports
        ]
        print(json.dumps({"reports": summary, "findings": rows, "inconsistencies": bad}, indent=2))
    else:
        print(render_findings(reports, rows, args.full))
        if bad:
            print("\n## Verdict check\n\n" + "\n".join(f"- {b}" for b in bad))
    return 1 if bad else 0


# ---------------------------------------------------------------------------
# Research
# ---------------------------------------------------------------------------

WORD = re.compile(r"[a-z0-9]+")


def research_entries(paths: list[Path]) -> list[dict]:
    """Every `- [title](url): ...` line of the research files that exist, with its
    `## ` topic. A project that has no cache yet is not an error."""
    rows = []
    for path in paths:
        if not path.is_file():
            continue
        topic = ""
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("## "):
                topic = line[3:].strip()
            elif line.startswith("- ["):
                rows.append({"file": str(path), "line": n, "topic": topic, "text": line[2:]})
    return rows


def rank_research(query: str, rows: list[dict]) -> list[tuple[float, dict]]:
    """BM25 over topic plus entry, best first; entries scoring 0 are dropped. A query
    word of four letters or more also matches a word it prefixes or that prefixes
    it, so `tooltips` finds `tooltip`."""
    query_words = set(WORD.findall(query.lower()))
    docs = [WORD.findall(f"{r['topic']} {r['text']}".lower()) for r in rows]
    if not query_words or not docs:
        return []
    n, avgdl = len(docs), sum(map(len, docs)) / len(docs)
    df = collections.Counter(w for d in docs for w in set(d))
    k1, b = 1.5, 0.75
    hits = []
    for row, doc in zip(rows, docs, strict=True):
        tf = collections.Counter(doc)
        score = 0.0
        for w in query_words:
            variants = [
                v
                for v in tf
                if v == w or (min(len(v), len(w)) >= 4 and (v.startswith(w) or w.startswith(v)))
            ]
            score += max(
                (
                    math.log(1 + (n - df[v] + 0.5) / (df[v] + 0.5))
                    * tf[v]
                    * (k1 + 1)
                    / (tf[v] + k1 * (1 - b + b * len(doc) / avgdl))
                    for v in variants
                ),
                default=0.0,
            )
        if score > 0:
            hits.append((score, row))
    hits.sort(key=lambda h: -h[0])
    return hits


def cmd_research_search(args: argparse.Namespace) -> int:
    rows = research_entries(args.files)
    hits = rank_research(args.query, rows)[: args.top]
    if args.json:
        print(json.dumps([{"score": round(s, 3), **r} for s, r in hits], indent=2))
    elif not hits:
        print(f"no entry matches ({len(rows)} entries searched)")
    else:
        for s, r in hits:
            print(f"{s:.2f}  {r['file']}:{r['line']}  [{r['topic']}]  {r['text']}")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Reviewer prompt
# ---------------------------------------------------------------------------

# The shape of `state` and `appliedFixes` the workflow script reads; the same
# number as the script's LOOP_CONTRACT, so a state from another version is
# refused here as it is there.
LOOP_CONTRACT = 6

# The finding fields of the script's FINDINGS_SCHEMA, in its order. A hand
# spawn has no structured-output tool, so the prompt ends by naming them.
FINDING_FIELDS = (
    "severity",
    "taste",
    "title",
    "file",
    "line",
    "evidence",
    "material",
    "materiality",
    "selfChallenge",
    "remedy",
    "outOfBar",
    "research",
    "closure",
)


def validate_review_args(args: dict) -> None:
    """The workflow script's own checks on its args, raised as ValueError."""
    bar = args.get("bar")
    lenses = args.get("lenses")
    if not args.get("target") or not bar or not isinstance(lenses, list) or not lenses:
        raise ValueError(
            "args.target, args.bar and args.lenses are mandatory - the bar is the review's "
            "scope anchor, refuse to review without one"
        )
    if not isinstance(bar, dict) or not all(
        bar.get(k) for k in ("purpose", "inputs", "primaryPath")
    ):
        raise ValueError(
            "args.bar must be an object with purpose, inputs and primaryPath - an output-only "
            "bar gives reviewers nothing to test materiality against"
        )
    custom = args.get("customAdversaries", {})
    if not isinstance(custom, dict):
        raise ValueError(
            "args.customAdversaries must be an object mapping a custom adversary name to its brief"
        )
    for lens in lenses:
        if not lens.startswith("custom:"):
            continue
        name = lens[len("custom:") :]
        brief = custom.get(name)
        if not isinstance(brief, str) or not brief.strip():
            raise ValueError(
                f"lens {lens} has no brief - a custom adversary is refused without one; pass "
                f"args.customAdversaries.{name} as a non-empty string describing the expert"
            )
    state = args.get("state")
    if state:
        if state.get("contract") != LOOP_CONTRACT:
            raise ValueError(
                f"args.state was written under loop contract {state.get('contract')} and this "
                f"command reads contract {LOOP_CONTRACT} - the state and the command come from "
                "different versions"
            )
        fixes = args.get("appliedFixes")
        confirmation = state.get("shipped") and not fixes
        if not confirmation and (
            not isinstance(fixes, list)
            or not fixes
            or any(
                not f.get("site")
                or not f.get("summary")
                or not f.get("patch")
                or not isinstance(f.get("files"), list)
                or not f["files"]
                for f in fixes
            )
        ):
            raise ValueError(
                "args.appliedFixes must list every applied change as {site, summary, files, "
                "patch} - files the change touched, patch the path of a file holding the diff "
                "of exactly that change; without them a confirming reviewer re-reads the whole "
                "delta. Only a confirmation round after SHIP omits them"
            )


def bar_block(bar: dict) -> str:
    lines = [
        "BAR (the product bar - severity is judged against THIS, not against all inputs in the world):",
        f"PURPOSE (what the product is for, and for whom): {bar['purpose']}",
        f"INPUT UNIVERSE (what it handles - anything outside is out of bar): {bar['inputs']}",
        f"PRIMARY PATH (every CRITICAL or MAJOR must sit on it): {bar['primaryPath']}",
        f"GUARANTEES (on the primary path, for the input universe): {bar['guarantees']}"
        if bar.get("guarantees")
        else None,
        f"OUT OF SCOPE (explicitly): {bar['outOfScope']}" if bar.get("outOfScope") else None,
        f"DEGRADE GRACEFULLY COVERS: {bar['degrade']}" if bar.get("degrade") else None,
        "HEURISTIC COMPONENTS (accuracy is a rate measured on data - one misread input is not "
        "a finding unless it crashes, regresses against HEAD or breaks a guarantee): "
        f"{bar['heuristics']}"
        if bar.get("heuristics")
        else None,
        "The script caps material=false at MINOR/outOfBar whatever the reproduction shows.",
    ]
    return "\n".join(line for line in lines if line)


def confirm_body(closures: list[dict], new_delta: list[dict]) -> str:
    return "\n".join(
        [
            "This is a CONFIRMING round, pinned - not a fresh sweep. Two jobs only:",
            "1. Reproduce each closure below and verify the defect is gone - a closure that is NOT closed is reported with its text in the `closure` field.",
            "2. Attack what the applied changes could have broken - the applied delta is your only attack surface; do not review code the changes did not touch. A regression the change caused outside its own files - a caller, a test - is reported with the causing closure quoted in `closure`; the filter keeps a finding by that field, so an unnamed closure means the finding is discarded.",
            "TURN BUDGET: read the patch of each NEWEST DELTA entry, then only the lines a closure you reproduce needs; run the test command once if one is named; report. Never re-read the whole delta - no diff against the base, no re-reading of documents the target names - it was reviewed in full in round 1. Do not rebuild the inventory, do not audit prose, naming, comments or test style, do not write scratch specs beyond what reproduces a closure. The script DISCARDS any finding that is taste, sits outside the applied delta without naming a failing closure, or repeats a finding already ruled at a site no fix has touched since - do not spend turns producing one.",
            "CLOSURES (all applied so far):",
            "\n".join(f"- {c['site']}: {c['summary']} [patch: {c['patch']}]" for c in closures),
            "NEWEST DELTA (this invocation's attack surface - read these patches first):\n"
            + "\n".join(
                f"- {c['site']}: {c['summary']} [{', '.join(c['files'])}] patch: {c['patch']}"
                for c in new_delta
            )
            if new_delta
            else "NEWEST DELTA: none - the previous round shipped and nothing changed since. The user asked for this confirmation round, so every closure above is the attack surface.",
        ]
    )


def reviewer_prompt(args: dict, lens: str) -> str:
    """The prompt the workflow script sends to one lens, for the same args.

    Every block is the script's text; only the last line differs, because a
    hand-spawned reviewer returns prose and the script's reviewer returns
    structured output.
    """
    validate_review_args(args)
    validate_review_args({**args, "lenses": [*args["lenses"], lens]})
    state = args.get("state")
    fixes = args.get("appliedFixes") or []
    # No closure means no change was ever applied: the first round, or a
    # confirmation round after a review that shipped without a PLAN.
    closures = list(state.get("closures") or []) + list(fixes) if state else []
    confirming = bool(closures)
    research = args.get("research", state.get("research") if state else None)
    if confirming:
        body = confirm_body(closures, fixes)
    else:
        body = "This is a discovery round: the full scope against the bar."
    graph = args.get("graph")
    custom = lens.startswith("custom:")
    blocks = [
        f"Adversary lens: {lens} - a CUSTOM adversary supplied by the caller, not a shipped lens. "
        "Adopt that persona exactly, refined from the brief below."
        if custom
        else f"Adversary lens: {lens}. Adopt that persona file exactly.",
        f"TARGET (reviewed in full in round 1 - orientation only; do not re-read it): {args['target']}"
        if confirming
        else f"TARGET: {args['target']}",
        f"SCOPE: {args.get('scope') or 'the named target only'}",
        bar_block(args["bar"]),
        f"INSTRUMENT AVAILABLE - a refreshed code graph matching HEAD at {graph}. It answers callers, dependents and whether two sites share one cause faster than grepping. It covers symbols, files and call edges; it does NOT cover CSS rules and rendered geometry, lint config, test bodies, the accessibility tree, browser behaviour or rendered layout. Use it as your method sees fit and point it at that path."
        if graph
        else None,
        "RESEARCH: denied by the user for this review - no research request is acted on."
        if research and research.get("allowed") is False
        else None,
        body,
        f"CUSTOM ADVERSARY BRIEF: {args['customAdversaries'][lens.removeprefix('custom:')]}"
        if custom
        else None,
        "Return your findings in the adversary file's output format, one finding per entry with: "
        + ", ".join(FINDING_FIELDS)
        + ".",
    ]
    return "\n\n".join(b for b in blocks if b)


def cmd_prompt(args: argparse.Namespace) -> int:
    review_args = json.loads(args.args.read_text(encoding="utf-8"))
    try:
        prompt = reviewer_prompt(review_args, args.lens)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if args.lens not in review_args["lenses"]:
        print(
            f"warning: {args.lens} is not in args.lenses {review_args['lenses']}", file=sys.stderr
        )
    if args.out:
        args.out.write_text(prompt + "\n", encoding="utf-8")
        print(f"{args.out}: {len(prompt.splitlines())} lines")
    else:
        print(prompt)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="review-tools", description="Deterministic helpers around an adversarial code review."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_d = sub.add_parser(
        "dossier",
        help="Inventory a tree for reviewers: symbols, CLI surface, risky primitives, shared literals, callers.",
    )
    p_d.add_argument("paths", nargs="+", type=Path, help="Python files or directories in scope.")
    p_d.add_argument(
        "--root", type=Path, help="Path prefix to strip from file names (default: cwd)."
    )
    p_d.add_argument(
        "--pyproject",
        type=Path,
        help="pyproject.toml for console scripts (default: ./pyproject.toml when present).",
    )
    p_d.add_argument(
        "--plugins",
        type=Path,
        help="Markdown tree whose code spans are the advertised CLI surface.",
    )
    p_d.add_argument("--graph", type=Path, help="graphify graph.json for the most-called symbols.")
    p_d.add_argument(
        "--top", type=int, default=20, help="Most-called symbols to list from the graph."
    )
    p_d.add_argument(
        "--no-help",
        action="store_true",
        help="Do not run each console script's --help; read subcommands from the AST only.",
    )
    p_d.add_argument("--out", type=Path, help="Write here instead of stdout.")
    p_d.add_argument("--json", action="store_true")

    p_c = sub.add_parser(
        "cost",
        help="Wall time, tokens, tool mix and re-reads per transcript, stage, adversary or round.",
    )
    p_c.add_argument(
        "transcripts",
        nargs="+",
        type=Path,
        help="Transcript JSONL files, or a directory holding agent-*.jsonl - one workflow run directory is one round of the loop.",
    )
    p_c.add_argument(
        "--by",
        choices=GROUP_KEYS,
        default="file",
        help="Group the table: stage (Discover, Adjudicate, Confirm), lens (the adversary), run (the transcripts' parent directory - one workflow `wf_*` directory is one round), file (default, one row per transcript).",
    )
    p_c.add_argument("--json", action="store_true")

    p_f = sub.add_parser(
        "findings", help="Merge reviewer reports into one severity table keyed by file:line."
    )
    p_f.add_argument(
        "reports", nargs="+", type=Path, help="Reviewer reports; the file stem is the lens name."
    )
    p_f.add_argument(
        "--full", action="store_true", help="Append every finding's original text under the table."
    )
    p_f.add_argument("--json", action="store_true")

    p_r = sub.add_parser("research", help="Adversary research files: the cache of best practices.")
    research_sub = p_r.add_subparsers(dest="research_command", required=True)
    p_rs = research_sub.add_parser(
        "search", help="Rank research entries against a question, best first."
    )
    p_rs.add_argument("query", help="The best practice, paradigm or pattern asked for.")
    p_rs.add_argument(
        "files",
        nargs="+",
        type=Path,
        help="Research files; one that does not exist yet is skipped.",
    )
    p_rs.add_argument("--top", type=int, default=5, help="Entries to show.")
    p_rs.add_argument("--json", action="store_true")

    p_p = sub.add_parser(
        "prompt",
        help="Print the reviewer prompt the workflow script would send to one lens, from its args JSON.",
    )
    p_p.add_argument(
        "args",
        type=Path,
        help="JSON with the workflow args: target, scope, bar, lenses, graph, research, state, appliedFixes.",
    )
    p_p.add_argument("--lens", required=True, help="The adversary the prompt is for.")
    p_p.add_argument("--out", type=Path, help="Write here instead of stdout.")

    args = parser.parse_args(argv)
    if args.command == "dossier":
        return cmd_dossier(args)
    if args.command == "cost":
        return cmd_cost(args)
    if args.command == "findings":
        return cmd_findings(args)
    if args.command == "research":
        return cmd_research_search(args)
    if args.command == "prompt":
        return cmd_prompt(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())

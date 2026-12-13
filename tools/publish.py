"""Make the copy of a Weft graph that can be published, from the private copy.

    python tools/publish.py private.ttl [more.ttl ...] --output public.ttl [--allow-undecided]

First it checks the private copy as it is: the Weft checker, Weft core's shapes and Weft
Outcomes' shapes with the private ones. A copy that fails them isn't published: taking things
out could hide the mistake (a confirmation of one's own work, once its confirmer is taken out,
would look like a real one).

What it refuses:
- an outcome with no visibility decision (wfo:visibility) whose figures nobody else
  published, or that has a baseline in an absolute unit. Unlike competency question 5, which
  is about the person's own decisions, this covers every outcome in the graph, another
  person's own included, because all of them get published. Pass --allow-undecided to
  publish those anyway;
- an internal or confidential outcome whose highlight snapshot (wfo:fromHighlight) still has a
  figure in it and matches a highlight on the role or project it came through, or no longer
  matches any of them while one of those highlights has a figure in it: that highlight is
  published with the role, so the figure could get out anyway;
- a figure of an internal or confidential outcome that something else in the graph also refers
  to: it would stay in the published copy. Take that link out, or decide on it.

What it takes out:
- every confidential outcome (wfo:visibility-confidential), with its contributions, every
  confirmation about it or about those contributions, and every link to any of them;
- the figures of every internal outcome (wfo:visibility-internal): measure, change, baseline
  and wfo:figure (which RDFS inference adds), and its highlight snapshot;
- every confirmer link (wfo:confirmedBy): confirmers are personal data about someone else;
- then every node that only the removed parts led to: a confirmer, a figure, a source, and
  anything they in turn point to, cycles included. A node stays when it can still be reached
  from something untouched (the person, their roles, other outcomes).

It prints, without refusing, internal or confidential outcomes with no snapshot whose role or
project has a highlight with a digit in it: read those highlights.

The result is then checked: the Weft checker, Weft core's shapes and Weft Outcomes' shapes for
every copy and for the published copy. The output is written only if it passes.

This is a redaction tool, not anonymisation: a standing, an employer and a date can still
point to one person, and a description or a core highlight can still give a figure away. Read
what it writes before publishing it. Exits 1 if anything is refused or fails a check.
"""
import argparse
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ONTOLOGY_FILE, OUTCOMES_FILE, ROOT, check_data, load_ontology  # noqa: E402

WFO = Namespace("https://w3id.org/weft/outcomes#")
SCHEMA = Namespace("https://schema.org/")
WEFT = Namespace("https://w3id.org/weft#")
SH = Namespace("http://www.w3.org/ns/shacl#")
FIGURES = (WFO.measure, WFO.change, WFO.baseline, WFO.figure)
CORE_SHAPES = [ROOT / "shapes" / "weft.shacl.ttl", ROOT / "shapes" / "outcomes.shacl.ttl"]
SHAPES = CORE_SHAPES + [ROOT / "shapes" / "outcomes-public.shacl.ttl"]
PRIVATE_SHAPES = CORE_SHAPES + [ROOT / "shapes" / "outcomes-private.shacl.ttl"]
# terms, not data: never taken out, only the links to them
VOCABULARIES = ("http://www.w3.org/", "https://schema.org/", str(WFO), str(WEFT))

RELATIVE_UNITS = {"P1", str(WFO["unit-percentage-point"]), str(WFO["unit-basis-point"]), str(WFO["unit-times"])}


def _people(g):
    """The graph's person (the main entity of its profile page): never removed."""
    return set(g.objects(None, SCHEMA.mainEntity))


def _reach(g, starts):
    """Every node reachable from starts along triples, forwards."""
    seen, todo = set(), [s for s in starts if not isinstance(s, Literal)]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        todo.extend(o for o in g.objects(n, None) if not isinstance(o, Literal) and o not in seen)
    return seen


def _vocabulary(n):
    return isinstance(n, URIRef) and str(n).startswith(VOCABULARIES)


def undecided(g):
    """Outcomes with no visibility decision whose figures someone could object to: a measure
    or change nobody else published, or a baseline in an absolute unit. Every outcome in the
    graph, not only the person's own (question 5 leaves out other people's own outcomes)."""
    out = []
    for o in sorted(set(g.subjects(RDF.type, WFO.Outcome)), key=str):
        if (o, WFO.visibility, None) in g:
            continue
        unpublished = (o, WFO.publishedIn, None) not in g and any((o, f, None) in g for f in (WFO.measure, WFO.change))
        absolute = any(str(g.value(b, SCHEMA.unitCode)) not in RELATIVE_UNITS for b in g.objects(o, WFO.baseline))
        if unpublished or absolute:
            out.append(str(o))
    return out


def _kept_back(g):
    for vis in ("internal", "confidential"):
        for o in sorted(g.subjects(WFO.visibility, WFO["visibility-" + vis]), key=str):
            yield vis, o


def _source_highlights(g, o):
    items = {g.value(c, WFO.through) for c in g.subjects(WFO.towards, o)} - {None}
    return [h for i in items for h in g.objects(i, WEFT.highlight)]


def _digit(text):
    return any(ch.isdigit() for ch in str(text))


def highlight_leaks(g):
    """Internal or confidential outcomes whose figure could get out with a published highlight."""
    out = []
    for vis, o in _kept_back(g):
        highlights = _source_highlights(g, o)
        numbered = [h for h in highlights if _digit(h)]
        for snap in g.objects(o, WFO.fromHighlight):
            if any(str(h) == str(snap) for h in highlights):
                if _digit(snap):
                    out.append(f"{o}: it is {vis}, but the highlight it came from is published with its role or project and has a figure in it; take the figure out of the highlight (and update wfo:fromHighlight)")
            elif numbered:
                out.append(f"{o}: it is {vis}, and its highlight snapshot (wfo:fromHighlight) matches no highlight on its role or project, while one of them has a figure in it; update the snapshot to the highlight it came from, and take the figure out of that highlight")
    return out


def highlight_notes(g):
    """Internal or confidential outcomes with no snapshot whose role or project has a highlight
    with a digit in it: not refused, but worth reading."""
    return [f"{o}: it is {vis}; check that no highlight on its role or project gives its figure away: {', '.join(repr(str(h)) for h in _source_highlights(g, o) if _digit(h))}"
            for vis, o in _kept_back(g)
            if (o, WFO.fromHighlight, None) not in g and any(_digit(h) for h in _source_highlights(g, o))]


def _validate(g, shape_files):
    from pyshacl import validate
    shapes = Graph()
    for f in shape_files:
        shapes.parse(f, format="turtle")
    _, report, _ = validate(g, shacl_graph=shapes, advanced=True, allow_warnings=True)
    violations, warnings = [], []
    for r in report.subjects(RDF.type, SH.ValidationResult):
        msg = f"{report.value(r, SH.focusNode)}: {report.value(r, SH.resultMessage)}"
        (warnings if report.value(r, SH.resultSeverity) == SH.Warning else violations).append(msg)
    return violations, warnings


def check_private(g):
    """Violations of the checker and the private shapes, on the private copy as it is."""
    vocab = load_ontology(ONTOLOGY_FILE, OUTCOMES_FILE)
    return check_data(vocab, g, "private copy") + _validate(g, PRIVATE_SHAPES)[0]


def publish(private, allow_undecided=False):
    """Return (published graph, problems). The private graph is left as it is. Anything in
    problems means the copy mustn't be published."""
    g = Graph()
    for prefix, ns in private.namespaces():
        g.bind(prefix, ns, override=True)
    g += private
    problems = [f"the private copy fails its own checks, so it isn't published: {v}" for v in check_private(g)]
    problems += highlight_leaks(g)
    if not allow_undecided:
        problems += [f"{o}: its figures have no visibility decision (wfo:visibility); decide public, internal or confidential, or pass --allow-undecided"
                     for o in undecided(g)]
    keep = _people(g)

    # what goes: confidential outcomes with their parts and confirmations (whole nodes), and
    # these links: internal outcomes' figures and snapshots, every confirmer
    confidential = set(g.subjects(WFO.visibility, WFO["visibility-confidential"]))
    internal = set(g.subjects(WFO.visibility, WFO["visibility-internal"]))
    parts = {c for o in confidential for c in g.subjects(WFO.towards, o)}
    confirmations = {k for t in confidential | parts for k in g.subjects(WFO.about, t)}
    nodes = confidential | parts | confirmations
    protected = {(o, q) for o in confidential | internal for p in FIGURES for q in g.objects(o, p)
                 if not isinstance(q, Literal)}
    links = {t for n in nodes for t in g.triples((n, None, None))}
    links |= {t for n in nodes for t in g.triples((None, None, n))}
    links |= {t for o in internal for p in (*FIGURES, WFO.fromHighlight) for t in g.triples((o, p, None))}
    links |= set(g.triples((None, WFO.confirmedBy, None)))

    # everything the removed parts led to is in question; it stays only if something untouched
    # still leads to it once they are gone (so a cycle reachable only through them goes too)
    affected = _reach(g, nodes | {o for _, _, o in links})
    for t in links:
        g.remove(t)
    roots = keep | {n for n in set(g.subjects()) | set(g.objects())
                    if not isinstance(n, Literal) and n not in affected}
    reachable = _reach(g, roots)
    for n in affected - reachable - keep:
        if not _vocabulary(n):
            g.remove((n, None, None))
            g.remove((None, None, n))

    # a kept-back figure that something else still refers to would be published
    for o, q in sorted(protected, key=str):
        if (q, None, None) in g or (None, None, q) in g:
            refs = sorted({str(s) for s in g.subjects(None, q)}) or ["its own triples"]
            problems.append(f"{o}: one of its figures is kept back, but {', '.join(refs)} still refers to it, so it would be published; take that link out, or decide on the figure")
    return g, problems


def check(g):
    """Violations of the checker and the published-copy shapes (warnings are reported apart)."""
    vocab = load_ontology(ONTOLOGY_FILE, OUTCOMES_FILE)
    violations, warnings = _validate(g, SHAPES)
    return check_data(vocab, g, "published copy") + violations, warnings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", nargs="+", type=Path, help="the private copy (Turtle), in one or more files")
    ap.add_argument("--output", "-o", type=Path, required=True, help="where to write the published copy")
    ap.add_argument("--allow-undecided", action="store_true",
                    help="publish figures that have no visibility decision")
    args = ap.parse_args(argv)
    private = Graph()
    for f in args.inputs:
        private.parse(f, format="turtle")
    out, problems = publish(private, args.allow_undecided)
    failures, warnings = check(out)
    for w in warnings:
        print("warning:", w)
    for n in highlight_notes(private):
        print("check:", n)
    if problems or failures:
        print("Not written:")
        print("\n".join("  - " + x for x in problems + failures))
        return 1
    if args.output.resolve() in {f.resolve() for f in args.inputs}:
        print("Not written: the output would overwrite the private copy.")
        return 1
    out.serialize(args.output, format="turtle")
    print(f"Wrote {args.output}: {len(private) - len(out)} triples taken out, {len(out)} left. "
          "Read it before publishing: descriptions and core highlights can still give a figure away.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

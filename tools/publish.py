"""Make the copy of a Weft graph that can be published, from the private copy.

    python tools/publish.py private.ttl [more.ttl ...] --output public.ttl [--allow-undecided]

What it takes out:
- every confirmer (wfo:confirmedBy), and the confirmer's own node when nothing else in the
  graph refers to it: confirmers are personal data about someone else;
- every confidential outcome (wfo:visibility-confidential), with its figures, its
  contributions, every confirmation about it or about those contributions, and every link
  to it from other outcomes;
- the figures of every internal outcome (wfo:visibility-internal): its measure, change and
  baseline, and its highlight snapshot (wfo:fromHighlight).

What it refuses:
- an outcome with no visibility decision (wfo:visibility) whose figures nobody else
  published, or that has a baseline in an absolute unit (the same figures competency
  question 5 lists). Pass --allow-undecided to publish those anyway;
- an internal or confidential outcome whose highlight (the weft:highlight its
  wfo:fromHighlight snapshot matches, on the role or project it came through) has a digit
  in it: that highlight is published with the role, so the figure would get out anyway.
  Take the figure out of the highlight first.

The result is then checked: the Weft checker, Weft core's shapes and Weft Outcomes' shapes for
every copy and for the published copy. The output is written only if it passes.

This is a redaction tool, not anonymisation: a standing, an employer and a date can still
point to one person, and a description or a core highlight can still give a figure away. Read
what it writes before publishing it. Exits 1 if anything is refused or fails a check.
"""
import argparse
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace
from rdflib.namespace import RDF

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ONTOLOGY_FILE, OUTCOMES_FILE, ROOT, check_data, load_ontology  # noqa: E402

WFO = Namespace("https://w3id.org/weft/outcomes#")
SCHEMA = Namespace("https://schema.org/")
WEFT = Namespace("https://w3id.org/weft#")
FIGURES = (WFO.measure, WFO.change, WFO.baseline)
SHAPES = [ROOT / "shapes" / "weft.shacl.ttl", ROOT / "shapes" / "outcomes.shacl.ttl",
          ROOT / "shapes" / "outcomes-public.shacl.ttl"]


RELATIVE_UNITS = {"P1", str(WFO["unit-percentage-point"]), str(WFO["unit-basis-point"]), str(WFO["unit-times"])}


def _drop_tree(g, node, keep):
    """Remove a node's own triples, and then those of every node it pointed to (a figure, a
    source, a confirmer) that nothing else refers to any more, blank or not."""
    for _, _, o in list(g.triples((node, None, None))):
        g.remove((node, None, o))
        if not isinstance(o, Literal) and o not in keep and (None, None, o) not in g:
            _drop_tree(g, o, keep)


def _drop_node(g, node, keep):
    g.remove((None, None, node))
    _drop_tree(g, node, keep)


def _people(g):
    """The graph's person (the main entity of its profile page): never removed."""
    return set(g.objects(None, SCHEMA.mainEntity))


def undecided(g):
    """Outcomes with no visibility decision whose figures someone could object to: a measure
    or change nobody else published, or a baseline in an absolute unit (as question 5)."""
    out = []
    for o in sorted(set(g.subjects(RDF.type, WFO.Outcome)), key=str):
        if (o, WFO.visibility, None) in g:
            continue
        unpublished = (o, WFO.publishedIn, None) not in g and any((o, f, None) in g for f in (WFO.measure, WFO.change))
        absolute = any(str(g.value(b, SCHEMA.unitCode)) not in RELATIVE_UNITS for b in g.objects(o, WFO.baseline))
        if unpublished or absolute:
            out.append(str(o))
    return out


def highlight_leaks(g):
    """Internal or confidential outcomes whose source highlight, published with the role or
    project, has a digit in it."""
    out = []
    for vis in ("internal", "confidential"):
        for o in g.subjects(WFO.visibility, WFO["visibility-" + vis]):
            snap = g.value(o, WFO.fromHighlight)
            if snap is None:
                continue
            items = {g.value(c, WFO.through) for c in g.subjects(WFO.towards, o)}
            if any(str(h) == str(snap) and any(ch.isdigit() for ch in str(h))
                   for i in items if i is not None for h in g.objects(i, WEFT.highlight)):
                out.append(f"{o}: it is {vis}, but the highlight it came from is published with its role or project and has a figure in it; take the figure out of the highlight (and update wfo:fromHighlight)")
    return out


def publish(private, allow_undecided=False):
    """Return (published graph, problems). The private graph is left as it is."""
    g = Graph()
    for prefix, ns in private.namespaces():
        g.bind(prefix, ns, override=True)
    g += private
    problems = highlight_leaks(g)
    if not allow_undecided:
        problems += [f"{o}: its figures have no visibility decision (wfo:visibility); decide public, internal or confidential, or pass --allow-undecided"
                     for o in undecided(g)]
    keep = _people(g)
    confirmers = set(g.objects(None, WFO.confirmedBy))   # before anything is taken out

    # confidential outcomes go entirely, with their parts and everything about them
    for o in list(g.subjects(WFO.visibility, WFO["visibility-confidential"])):
        parts = list(g.subjects(WFO.towards, o))
        for target in [o, *parts]:
            for k in list(g.subjects(WFO.about, target)):
                _drop_node(g, k, keep)
        for c in parts:
            _drop_node(g, c, keep)
        _drop_node(g, o, keep)

    # internal outcomes keep their statement, not their figures
    for o in list(g.subjects(WFO.visibility, WFO["visibility-internal"])):
        for prop in FIGURES:
            for q in list(g.objects(o, prop)):
                g.remove((o, prop, q))
                if (None, None, q) not in g:
                    _drop_tree(g, q, keep)
        g.remove((o, WFO.fromHighlight, None))

    # confirmers: the link always, the node when nothing else refers to it (including those
    # whose confirmations went with a confidential outcome above)
    g.remove((None, WFO.confirmedBy, None))
    for c in confirmers:
        if c not in keep and (None, None, c) not in g:
            _drop_tree(g, c, keep)
    return g, problems


def check(g):
    """Violations of the checker and the published-copy shapes (warnings are reported apart)."""
    from pyshacl import validate
    vocab = load_ontology(ONTOLOGY_FILE, OUTCOMES_FILE)
    errors = check_data(vocab, g, "published copy")
    shapes = Graph()
    for f in SHAPES:
        shapes.parse(f, format="turtle")
    _, report, _ = validate(g, shacl_graph=shapes, advanced=True, allow_warnings=True)
    SH = Namespace("http://www.w3.org/ns/shacl#")
    violations, warnings = [], []
    for r in report.subjects(RDF.type, SH.ValidationResult):
        msg = f"{report.value(r, SH.focusNode)}: {report.value(r, SH.resultMessage)}"
        (warnings if report.value(r, SH.resultSeverity) == SH.Warning else violations).append(msg)
    return errors + violations, warnings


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

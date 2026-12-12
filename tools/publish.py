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

What it refuses: an outcome whose figures the person hasn't decided on (no wfo:visibility)
and that nobody else published. Pass --allow-undecided to publish those anyway.

The result is then checked: the Weft checker, Weft core's shapes and Weft Outcomes' shapes for
every copy and for the published copy. The output is written only if it passes.

This is a redaction tool, not anonymisation: a standing, an employer and a date can still
point to one person, and a description or a core highlight can still give a figure away. Read
what it writes before publishing it. Exits 1 if anything is refused or fails a check.
"""
import argparse
import sys
from pathlib import Path

from rdflib import BNode, Graph, Namespace
from rdflib.namespace import RDF

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ONTOLOGY_FILE, OUTCOMES_FILE, ROOT, check_data, load_ontology  # noqa: E402

WFO = Namespace("https://w3id.org/weft/outcomes#")
SCHEMA = Namespace("https://schema.org/")
FIGURES = (WFO.measure, WFO.change, WFO.baseline)
SHAPES = [ROOT / "shapes" / "weft.shacl.ttl", ROOT / "shapes" / "outcomes.shacl.ttl",
          ROOT / "shapes" / "outcomes-public.shacl.ttl"]


def _drop_tree(g, node):
    """Remove a node's own triples, and those of the blank nodes it alone points to."""
    for _, _, o in list(g.triples((node, None, None))):
        g.remove((node, None, o))
        if isinstance(o, BNode) and (None, None, o) not in g:
            _drop_tree(g, o)


def _drop_node(g, node):
    _drop_tree(g, node)
    g.remove((None, None, node))


def undecided(g):
    """Outcomes with figures, no visibility decision, and no published source."""
    return sorted(str(o) for o in set(g.subjects(RDF.type, WFO.Outcome))
                  if any((o, f, None) in g for f in FIGURES)
                  and (o, WFO.visibility, None) not in g and (o, WFO.publishedIn, None) not in g)


def publish(private, allow_undecided=False):
    """Return (published graph, problems). The private graph is left as it is."""
    g = Graph()
    for prefix, ns in private.namespaces():
        g.bind(prefix, ns, override=True)
    g += private
    problems = []
    if not allow_undecided:
        problems += [f"{o}: its figures have no visibility decision (wfo:visibility); decide public, internal or confidential, or pass --allow-undecided"
                     for o in undecided(g)]

    # confidential outcomes go entirely, with their parts and everything about them
    for o in list(g.subjects(WFO.visibility, WFO["visibility-confidential"])):
        parts = list(g.subjects(WFO.towards, o))
        for target in [o, *parts]:
            for k in list(g.subjects(WFO.about, target)):
                _drop_node(g, k)
        for c in parts:
            _drop_node(g, c)
        _drop_node(g, o)

    # internal outcomes keep their statement, not their figures
    for o in list(g.subjects(WFO.visibility, WFO["visibility-internal"])):
        for prop in FIGURES:
            for q in list(g.objects(o, prop)):
                g.remove((o, prop, q))
                if isinstance(q, BNode) and (None, None, q) not in g:
                    _drop_tree(g, q)
        g.remove((o, WFO.fromHighlight, None))

    # confirmers: the link always, the node when nothing else refers to it
    confirmers = set(g.objects(None, WFO.confirmedBy))
    g.remove((None, WFO.confirmedBy, None))
    for c in confirmers:
        if (None, None, c) not in g:
            _drop_tree(g, c)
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

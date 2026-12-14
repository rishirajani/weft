"""Make the copy of a Weft graph that can be published, from the private copy.

Before publishing: this tool takes out what is marked confidential, the figures of internal
outcomes and the links to whoever confirmed your work. It checks the private copy before it
changes anything and checks the result after. Someone who confirmed your work can still appear
as an author, a contributor or an employer's contact, with their contact details. What is
written elsewhere, in descriptions, highlights, other documents or other properties, also
stays. Read the notes and the file before sharing it. Use --keep for something public on its
own that would otherwise be taken out; the privacy checks still apply to what you keep.

    python tools/publish.py private.ttl [more.ttl ...] --output public.ttl [--allow-undecided] [--keep IRI ...]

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
- an internal or confidential outcome whose highlight snapshot (wfo:fromHighlight) has a figure
  in it and would still be published word for word (as any weft:highlight or other text), or
  that matches no weft:highlight in the graph while having a figure itself or looking taken
  from one that has a figure (nearly the same, or the same with the figure cut out): the figure
  could get out with the highlight. Any digit counts, a year too;
- a figure of an internal or confidential outcome (or a node inside it) that something else in
  the graph also refers to: it would stay in the published copy. Take that link out, or decide;
- a confirmation that stays but still leads to its own confirmer some other way (directly,
  say prov:wasAttributedTo, or through a qualified attribution or a letter they wrote).

What it takes out:
- every confidential outcome (wfo:visibility-confidential), with its contributions, every
  confirmation about it or about those contributions, and every link to any of them;
- the figures of every internal outcome (wfo:visibility-internal): measure, change, baseline
  and wfo:figure (which RDFS inference adds), and its highlight snapshot;
- every confirmer link (wfo:confirmedBy): confirmers are personal data about someone else;
- then what only those led to: blank nodes, figures, confirmers, and sources or other plain
  nodes nothing untouched still leads to, cycles included. Weft data is never taken out this
  way: an outcome, contribution or confirmation that isn't one of the above, anything with
  Weft core properties other than weft:kind (a role, a project, a person's own CV), and the
  terms of any vocabulary stay, even if the only link to them was from something removed.
  Confirmers and kept-back figures go whatever they hold.

It prints, without refusing, the private copy's shape warnings; internal or confidential outcomes
whose role or project has a highlight with a digit in it; confirmers that stay because other
data still refers to them (no longer as confirmers); Weft data that only removed parts referred
to; and nodes that pointed into a confidential part, whose own text stays: read those.

The result is then checked: the Weft checker, Weft core's shapes and Weft Outcomes' shapes for
every copy and for the published copy. The output is written only if it passes.

What it guarantees, for a copy it writes: no confidential outcome, contribution or
confirmation, no kept-back figure (or anything inside one), and no confirmer link is left, in
any position of a triple; no remaining confirmation leads to its own confirmer by any path that
doesn't go through the person, Weft data or a vocabulary term; and the result passes the
published-copy checks. What it can't decide, because the graph doesn't say: whether something
that only kept-back parts referred to is public on its own (it goes, and is listed, unless you
name it with --keep); and what
plain text says (a description, a highlight without a snapshot, a figure written in words).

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

RELATIVE_UNITS = {"P1", str(WFO["unit-percentage-point"]), str(WFO["unit-basis-point"]), str(WFO["unit-times"])}


def _people(g):
    """The graph's person: the main entity of its profile page (as the shapes define it, not
    of any page, such as someone else's biography). Never removed."""
    return {p for page in g.subjects(RDF.type, SCHEMA.ProfilePage) for p in g.objects(page, SCHEMA.mainEntity)}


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


def _terms(g, vocab):
    """Vocabulary terms: the loaded vocabularies' own terms (classes, properties, concepts,
    units) and whatever the data uses as a property or a class. Never taken out."""
    return set(vocab.subjects()) | set(g.predicates()) | set(g.objects(None, RDF.type))


def _weft_data(g, n):
    """Weft data that a removal mustn't cascade into: an outcome, contribution or confirmation,
    or anything described with Weft core's properties (a role, a project, a person's CV)."""
    if any((n, RDF.type, c) in g for c in (WFO.Outcome, WFO.Contribution, WFO.Confirmation)):
        return True
    return any(str(p).startswith(str(WEFT)) and p not in (WEFT.kind,) for p in g.predicates(n, None))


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


def _words(text):
    import re
    return " ".join(re.findall(r"[^\W_]+", str(text).lower()))


def _resembles(snap, highlight):
    """The snapshot was probably taken from this highlight: nearly the same text, or the
    highlight with something cut out of it (the snapshot's words, three or more, appear in it
    in order, as when "from 2.5% to 2.1%" was cut from the end)."""
    from difflib import SequenceMatcher
    a, b = _words(snap), _words(highlight)
    if SequenceMatcher(None, str(snap), str(highlight)).ratio() >= 0.8:
        return True
    if len(a.split()) < 3:
        return False
    matched = sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    return matched >= 0.9 * len(a)


def highlight_leaks(g, published=None):
    """Internal or confidential outcomes whose figure could get out with a published highlight.
    Snapshots are compared with every weft:highlight in the graph, not only the ones on the
    outcome's own role or project, and, if given, with every text in the published copy."""
    out = []
    highlights = set(g.objects(None, WEFT.highlight))
    texts = {o for o in published.objects() if isinstance(o, Literal)} if published is not None else set()
    for vis, o in _kept_back(g):
        for snap in g.objects(o, WFO.fromHighlight):
            exact = [h for h in highlights | texts if str(h) == str(snap)]
            if exact and _digit(snap):
                out.append(f"{o}: it is {vis}, but its highlight snapshot has a figure in it and the same text is published (a highlight on a role or project); take the figure out of that highlight (and update wfo:fromHighlight)")
            elif not any(str(h) == str(snap) for h in highlights):
                near = sorted(str(h) for h in highlights if _digit(h) and _resembles(snap, h))
                if _digit(snap):
                    out.append(f"{o}: it is {vis}, and its highlight snapshot (wfo:fromHighlight) has a figure in it but matches no highlight; update the snapshot to the highlight it came from, and take the figure out of that highlight")
                elif near:
                    out.append(f"{o}: it is {vis}, and its highlight snapshot looks taken from a highlight that has a figure in it ({near[0]!r}); take the figure out of that highlight, and update the snapshot to match it")
    return out


def highlight_notes(g):
    """Internal or confidential outcomes whose role or project has a highlight with a digit in
    it: not refused (it may be about something else), but worth reading."""
    return [f"{o}: it is {vis}; check that no highlight on its role or project gives its figure away: {', '.join(repr(str(h)) for h in _source_highlights(g, o) if _digit(h))}"
            for vis, o in _kept_back(g)
            if any(_digit(h) and not any(str(h) == str(s) for s in g.objects(o, WFO.fromHighlight)) for h in _source_highlights(g, o))]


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
    """(violations, warnings) of the checker and the private shapes, on the private copy as it is."""
    vocab = load_ontology(ONTOLOGY_FILE, OUTCOMES_FILE)
    violations, warnings = _validate(g, PRIVATE_SHAPES)
    return check_data(vocab, g, "private copy") + violations, warnings


def publish(private, allow_undecided=False, notes=None, keep=()):
    """Return (published graph, problems). The private graph is left as it is. Anything in
    problems means the copy mustn't be published. If notes is a list, things worth reading that
    don't stop publishing are added to it. keep lists IRIs to keep even if only kept-back parts
    referred to them (a public report); a kept-back part itself can't be kept."""
    notes = [] if notes is None else notes
    g = Graph()
    for prefix, ns in private.namespaces():
        g.bind(prefix, ns, override=True)
    g += private
    violations, warnings = check_private(g)
    problems = [f"the private copy fails its own checks, so it isn't published: {v}" for v in violations]
    notes += [f"private copy: {w}" for w in warnings] + highlight_notes(g)
    if not allow_undecided:
        problems += [f"{o}: its figures have no visibility decision (wfo:visibility); decide public, internal or confidential, or pass --allow-undecided"
                     for o in undecided(g)]
    # what --keep names is only kept from being taken out; every privacy check still applies to it
    asked = {URIRef(str(k)) for k in keep}
    owner = _people(g)
    keep = owner | asked
    terms = _terms(g, load_ontology(ONTOLOGY_FILE, OUTCOMES_FILE))

    # what goes: confidential outcomes with their parts and confirmations (whole nodes), and
    # these links: internal outcomes' figures and snapshots, every confirmer
    confidential = set(g.subjects(WFO.visibility, WFO["visibility-confidential"]))
    internal = set(g.subjects(WFO.visibility, WFO["visibility-internal"]))
    parts = {c for o in confidential for c in g.subjects(WFO.towards, o)}
    confirmations = {k for t in confidential | parts for k in g.subjects(WFO.about, t)}
    nodes = confidential | parts | confirmations
    figures = {(o, q) for o in confidential | internal for p in FIGURES for q in g.objects(o, p)
               if not isinstance(q, Literal)}
    confirmers = set(g.objects(None, WFO.confirmedBy))
    confirmed = {k: set(g.objects(k, WFO.confirmedBy)) for k in g.subjects(WFO.confirmedBy, None)}
    # a kept-back part used as a property or a class: Weft can't tell what that use reveals,
    # and it would look like a vocabulary term, so the copy isn't published. Privacy comes first.
    protected = (nodes | {q for _, q in figures} | confirmers) - _people(g)
    for n in sorted(asked & protected, key=str):
        problems.append(f"{n}: asked to keep it, but it is kept back (a confidential part, a kept-back figure or a confirmer), so it can't be")
    keep -= protected
    for n in sorted(protected, key=str):
        if (None, n, None) in g or (None, RDF.type, n) in g:
            problems.append(f"{n}: it is kept back (a confidential part, a kept-back figure or a confirmer), but the graph also uses it as a property or a class; take that use out")
    terms -= protected
    links = {t for n in nodes for t in g.triples((n, None, None))}
    links |= {t for n in nodes for t in g.triples((None, None, n))}
    links |= {t for n in nodes for t in g.triples((None, n, None))}
    links |= {t for o in internal for p in (*FIGURES, WFO.fromHighlight) for t in g.triples((o, p, None))}
    links |= set(g.triples((None, WFO.confirmedBy, None)))

    # what only the removed parts led to may go too; it stays if something untouched still
    # leads to it (so a cycle reachable only through them goes). The cascade stops at Weft
    # data, the person and vocabulary terms: those stay whatever pointed to them.
    def stop(n):
        return isinstance(n, Literal) or n in keep or n in terms or (_weft_data(g, n) and n not in nodes)
    # kept-back figures and confirmers always go (or are refused below), whatever they hold;
    # what they point to follows the usual rule
    candidates = set()
    todo = [o for _, _, o in links if not stop(o)] + [q for _, q in figures] + [c for c in confirmers if c not in keep and c not in terms]
    while todo:
        n = todo.pop()
        if n in candidates:
            continue
        candidates.add(n)
        todo.extend(o for o in g.objects(n, None) if not stop(o) and o not in candidates)
    # a figure and everything in it, worked out apart from what gets removed or kept, so that
    # nothing kept (by --keep, or because something else refers to it) escapes the check below
    def inside_of(q):
        seen, todo = {q}, [q]
        while todo:
            for o in g.objects(todo.pop(), None):
                if o in seen or isinstance(o, Literal) or o in owner or o in terms or _weft_data(g, o):
                    continue
                seen.add(o)
                todo.append(o)
        return seen
    inside = {q: inside_of(q) for _, q in figures}
    # Weft data that only removed parts referred to stays, but is listed
    orphans = {o for s_, _, o in links if not isinstance(o, Literal) and o not in nodes and o not in keep
               and o not in terms and o not in candidates and _weft_data(g, o)}
    # what pointed into a removed confidential part keeps its own text: list it
    pointers = {s_ for s_, _, o in links if o in nodes and s_ not in nodes}
    for t in links:
        g.remove(t)
    for n in nodes:
        g.remove((n, None, None))
        g.remove((None, None, n))
    roots = {n for n in set(g.subjects()) | set(g.objects()) if not isinstance(n, Literal) and n not in candidates}
    reachable = _reach(g, roots)
    for n in sorted(candidates - reachable, key=str):
        # a thing with its own IRI that goes only because removed parts alone referred to it may
        # be public on its own (a published report): the graph can't say, so it goes, and is listed
        name = g.value(n, SCHEMA.name)
        withheld = confirmers | {m for q in inside.values() for m in q}
        if isinstance(n, URIRef) and n not in withheld:
            label = f" ({name})" if name is not None else ""
            notes.append(f"{n}{label}: taken out because only kept-back parts referred to it; if it is public on its own, keep it with --keep {n}")
        g.remove((n, None, None))
        g.remove((None, None, n))

    # a kept-back figure (or a node inside it) that something else still refers to would be published
    for o, q in sorted(figures, key=str):
        left = sorted(str(n) for n in inside[q] if (n, None, None) in g or (None, None, n) in g or (None, n, None) in g)
        if left:
            refs = sorted({str(s) for n in inside[q] for s in g.subjects(None, n)} - {str(n) for n in inside[q]}) or ["its own triples (kept with --keep)"]
            problems.append(f"{o}: one of its figures is kept back, but {', '.join(refs)} still refers to it, so it would be published; take that link out, or decide on the figure")
    # a confirmation that still leads to its own confirmer, in either direction, directly or
    # through anything that isn't the person, Weft data or a term (a qualified attribution, a
    # letter they wrote, a letter about the confirmation) still names them
    for k, cs in confirmed.items():
        if (k, None, None) not in g:
            continue
        seen, todo = set(), [k]
        while todo:
            n = todo.pop()
            for o in list(g.objects(n, None)) + list(g.subjects(None, n)):
                if o in seen or isinstance(o, Literal) or o in owner or o in terms or (_weft_data(g, o) and o not in cs):
                    continue
                seen.add(o)
                todo.append(o)
        for c in sorted(cs & seen, key=str):
            problems.append(f"{c}: confirmed {k}, and that confirmation still leads to them in another way; take that link out")
    for c in sorted(confirmers, key=str):
        if (c, None, None) in g or (None, None, c) in g:
            if not any(p.startswith(f"{c}: confirmed") for p in problems):
                refs = sorted({str(s) for s in g.subjects(None, c)})
                why = ", ".join(refs[:3]) + (f" and {len(refs) - 3} more" if len(refs) > 3 else "")
                contact = [str(p).rsplit("/", 1)[-1] for p in (SCHEMA.email, SCHEMA.telephone, SCHEMA.address) if (c, p, None) in g]
                extra = f"; its {', '.join(contact)} would be published too" if contact else ""
                notes.append(f"{c} confirmed something; it stays, no longer as a confirmer, because {why} refers to it{extra}")
    for n in sorted(orphans, key=str):
        if (n, None, None) in g and (None, None, n) not in g:
            notes.append(f"{n}: only removed parts referred to it; it stays because it is Weft data (a role, a project, a person): check it should be published")
    for n in sorted(pointers, key=str):
        if (n, None, None) in g:
            notes.append(f"{n}: it referred to a confidential outcome, contribution or confirmation; the link is gone, but check its own text and any figures it holds")
    problems += highlight_leaks(private, g)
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
    ap.add_argument("--keep", action="append", default=[], metavar="IRI",
                    help="keep this node even if only kept-back parts referred to it (say, a public report); repeat for more")
    ap.add_argument("--allow-undecided", action="store_true",
                    help="publish figures that have no visibility decision")
    args = ap.parse_args(argv)
    private = Graph()
    for f in args.inputs:
        private.parse(f, format="turtle")
    notes = []
    out, problems = publish(private, args.allow_undecided, notes, keep=args.keep)
    # a private copy that fails its own checks is reported once, not again for the output
    failures, warnings = ([], []) if any("its own checks" in p for p in problems) else check(out)
    for w in warnings:
        print("warning:", w)
    for n in notes:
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

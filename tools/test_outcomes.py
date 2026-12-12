"""Test Weft Outcomes: the example, the competency questions and the cases that must fail.

    python tools/test_outcomes.py

1. Jordan's outcomes, loaded with Weft core's Jordan, pass the checker and the shapes
   (core's, the module's and the module's private ones) with no warnings, and use every
   Weft Outcomes term meant for data. The copy Jordan would publish (confirmers, confidential
   outcomes and internal figures taken out) passes the public shapes, with one warning: the
   food bank's figures, which Jordan hasn't decided on yet.
2. Every query in competency-questions-outcomes.md gives the answer written there.
3. Each file in tests/outcomes/ is a mistake or an attack, added to the example: each must
   be caught by the check it names below, and must not change what it shouldn't.
Exits 1 if anything fails.
"""
import logging
import re
import sys
from pathlib import Path

from rdflib import Literal, Graph, Namespace, URIRef
from rdflib.namespace import RDF

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import OUTCOMES_FILE, ONTOLOGY_FILE, ROOT, check_data, check_ontology, load_ontology, terms_of  # noqa: E402

# ill-typed-numbers.ttl writes "lots"^^xsd:integer on purpose; rdflib logs a traceback for it
logging.getLogger("rdflib.term").setLevel(logging.ERROR)

WFO = Namespace("https://w3id.org/weft/outcomes#")
CORE_EXAMPLE = ROOT / "examples" / "jordan.ttl"
EXAMPLE = ROOT / "examples" / "jordan-outcomes.ttl"
SHAPES = [ROOT / "shapes" / "weft.shacl.ttl", ROOT / "shapes" / "outcomes.shacl.ttl"]
PRIVATE_SHAPES = SHAPES + [ROOT / "shapes" / "outcomes-private.shacl.ttl"]
PUBLIC_SHAPES = SHAPES + [ROOT / "shapes" / "outcomes-public.shacl.ttl"]
QUESTIONS = ROOT / "competency-questions-outcomes.md"
NEGATIVE = ROOT / "tests" / "outcomes"

# The answers competency-questions-outcomes.md gives, as the rows each query returns.
DELAYS, FOOD = "Average delivery delay fell after the dashboard launched", "Food waste at the food bank fell"
ONTIME = "On-time deliveries rose after the delay alerts went live"
ROUTES = "Routes planned per hour more than doubled with the new planning view"
PENALTIES = "The late-delivery penalty rate fell"
REPORT = "The weekly spreadsheet report was replaced by a daily dashboard"
DEPOTS = "Depot analytics rolled out to three regional depots"
ANSWERS = {
    1: [("Data Analyst", REPORT, "led", "Jordan Example"),
        ("Delivery delay dashboard", DELAYS, "led", "Jordan Example"),
        ("Food bank stock tracker (volunteer)", FOOD, "supported", "Jordan Example"),
        ("Senior Data Analyst", ONTIME, "led", "Jordan Example"),
        ("Senior Data Analyst", ROUTES, "contributed", "Jordan Example"),
        ("Senior Data Analyst", ROUTES, "contributed", "Lumen Freight"),
        ("Senior Data Analyst", PENALTIES, "supported", "Jordan Example"),
        ("Team award for the depot analytics rollout", DEPOTS, "contributed", "Lumen Freight")],
    2: [(DELAYS, "Delivery delay dashboard", "confirmed (claimed)"),
        (DEPOTS, "Team award for the depot analytics rollout", "confirmed (claimed)"),
        (FOOD, "Food bank stock tracker (volunteer)", "stated"),
        (ONTIME, "Senior Data Analyst", "stated"),
        (ROUTES, "Senior Data Analyst", "stated"),
        (PENALTIES, "Senior Data Analyst", "stated"),
        (REPORT, "Data Analyst", "corroborated (claimed)")],
    3: [(DELAYS, "disputed (claimed)"), (FOOD, "stated"), (ONTIME, "stated"), (ROUTES, "stated"),
        (PENALTIES, "stated"), (REPORT, "stated")],
    4: [(DELAYS, "change", "-18", "-12.0", "Lumen Freight", "Lumen Freight annual report 2024")],
    5: [(FOOD, "a baseline in an absolute unit, which with a percentage reveals an absolute figure"),
        (FOOD, "a figure the person states that nobody has published")],
}

# For each case: where the problem must be reported (the checker, the shapes as a violation or
# a warning, or only the private shapes) and a piece of the message, or "valid" for realistic
# data that must pass everything; then how the competency questions' answers change, as a dict
# per question: {outcome: new status}, and "+": rows that must be added. Answers are compared
# exactly: a missing or an unexpected row fails. Data that conforms (valid cases, warnings, and
# cases with no expected problem) is checked on every question, and a question not listed must
# answer as on the example. Answers are only defined for conforming data, so for data the
# checker or shapes reject only the questions listed are checked: there the point is that the
# query holds up even so. (A list names questions that must answer as on the example.)
CASES = {
    "self-confirmation.ttl": ("shapes", "a confirmation of one's own work never counts", [2]),
    # an unnamed confirmer would count; the private copy must name every confirmer
    "missing-confirmer.ttl": ("private", "names its confirmer", []),
    "non-numeric-measure.ttl": ("shapes", "finite numbers", []),
    "reversed-range.ttl": ("shapes", "minimum is greater than the maximum", []),
    "value-and-range.ttl": ("shapes", "either a value or a range", []),
    "two-values.ttl": ("shapes", "at most one value", []),
    "unknown-unit.ttl": ("shapes", "one in the UN/CEFACT format", []),
    "corporation-only.ttl": ("shapes", "a subclass such as schema:Corporation also needs schema:Organization", []),
    "measure-on-contribution.ttl": ("shapes", "Only an outcome has a measure", []),
    "unmapped-role.ttl": ("shapes", "role from wfo:roles", []),
    "source-without-url.ttl": ("warning", "no schema:url", []),
    # without a type it isn't a confirmation, so it changes nothing
    "untyped-confirmation.ttl": ("shapes", "Only a confirmation is about something", [2, 3]),
    # a confirmation of the outcome says nothing about the person's part, and the reverse
    "outcome-only-confirmation.ttl": (None, None, {2: {}, 3: {FOOD: "confirmed (claimed)"}}),
    # one dispute outweighs the organisation's confirmation
    "contribution-dispute.ttl": (None, None, {2: {"Depot analytics rolled out to three regional depots": "disputed (claimed)"}}),
    # the colleague's confirmation still only corroborates, whatever the data says about the standing
    "redefine-standing.ttl": ("checker", "data can't redefine Weft terms",
                              {2: {FOOD: "corroborated (claimed)"}}),
    "not-own-role.ttl": ("shapes", "isn't the person's own", []),
    "highlight-mismatch.ttl": ("warning", "doesn't match any weft:highlight", {
        1: {"+": [("Senior Data Analyst", "Depot delays analysed", "led", "Jordan Example")]},
        2: {"+": [("Depot delays analysed", "Senior Data Analyst", "stated")]},
        3: {"+": [("Depot delays analysed", "stated")]}}),
    "organisation-without-source.ttl": ("shapes", "needs wfo:publishedIn", []),
    "stance-as-text.ttl": ("checker", "should point to an item", [2]),
    "two-standings.ttl": ("shapes", "exactly one standing", []),
    "periods-dont-overlap.ttl": ("shapes", "periods don't overlap", []),
    "measure-without-unit.ttl": ("shapes", "unit code", []),
    # neither 40 vs 40.0 nor figures in different units differ (question 4 stays the same)
    "figures-not-differing.ttl": (None, None, {
        1: {"+": [("Senior Data Analyst", "Different unit", "led", "Jordan Example"),
                  ("Senior Data Analyst", "Same figure", "led", "Jordan Example")]},
        2: {"+": [("Different unit", "Senior Data Analyst", "stated"), ("Same figure", "Senior Data Analyst", "stated")]},
        3: {"+": [("Different unit", "stated"), ("Same figure", "stated")]},
        5: {"+": [("Different unit", "a figure the person states that nobody has published"), ("Same figure", "a figure the person states that nobody has published")]}}),
    # from the independent review
    "confirmation-stated-by-confirmer.ttl": ("shapes", "stated by the person whose work it is about", []),
    "contribution-stated-by-other.ttl": ("shapes", "stated by its own person", []),
    "claim-someone-elses-part.ttl": ("shapes", "stated by its own person", []),
    "outcome-stated-by-manager.ttl": ("shapes", "other than the person and its contributors", []),
    "contributor-confirms-outcome.ttl": ("shapes", "never counts", [3]),
    "corporation-subclass-triple.ttl": ("shapes", "can't add subclasses", []),
    "source-without-name.ttl": ("shapes", "needs a schema:name", []),
    "two-classes-at-once.ttl": ("shapes", "not two of them", []),
    "ill-typed-numbers.ttl": ("shapes", "finite numbers", []),
    # whose graph it is comes from the profile page, not from who holds Weft items
    "colleague-states-outcome.ttl": ("shapes", "other than the person and its contributors", []),
    "two-profiles.ttl": ("shapes", "more than one person", []),
    "no-profile.ttl": ("shapes", "Name the person whose graph this is", []),
    "untyped-redefinition.ttl": ("shapes", "can't redefine Weft terms", [2]),
    "second-contributor.ttl": ("valid", None, []),
    "realistic-figures.ttl": ("valid", None, {
        1: {"+": [("Data Analyst", "At least 10% fewer failed deliveries", "supported", "Jordan Example"),
                  ("Delivery delay dashboard", "At least 10% fewer failed deliveries", "led", "Jordan Example")]},
        2: {"+": [("At least 10% fewer failed deliveries", "Data Analyst", "stated"),
                  ("At least 10% fewer failed deliveries", "Delivery delay dashboard", "stated")]},
        3: {"+": [("At least 10% fewer failed deliveries", "stated")]},
        # a fall of at least 10 against Lumen's fall of at most 5: they can't overlap, so they differ
        4: {"+": [("At least 10% fewer failed deliveries", "change", "at least -10", "at most -5", "Lumen Freight",
                   "Lumen Freight annual report 2024")]},
        5: {"+": [("At least 10% fewer failed deliveries", "a figure the person states that nobody has published")]}}),
    # the person reports a manager confirming an outcome they state, with no part recorded yet
    "own-outcome-confirmed.ttl": ("valid", None, {3: {"+": [("Wrote the team's onboarding guide", "confirmed (claimed)")]}}),
    "other-number-types.ttl": ("valid", None, {
        1: {"+": [("Data Analyst", "Faster reports", "led", "Jordan Example"),
                  ("Data Analyst", "Fewer support tickets", "led", "Jordan Example")]},
        2: {"+": [("Faster reports", "Data Analyst", "stated"), ("Fewer support tickets", "Data Analyst", "stated")]},
        3: {"+": [("Faster reports", "stated"), ("Fewer support tickets", "stated")]},
        5: {"+": [("Faster reports", "a figure the person states that nobody has published"), ("Fewer support tickets", "a figure the person states that nobody has published"), ("Fewer support tickets", "a baseline in an absolute unit, which with a percentage reveals an absolute figure")]}}),
    # 0.2: units, qualifiers, level vs change, visibility, several authors
    "qualifier-on-range.ttl": ("shapes", "qualify a single value", []),
    "unknown-weft-unit.ttl": ("shapes", "one of Weft's own units", []),
    "times-not-positive.ttl": ("shapes", "above zero", []),
    "two-changes.ttl": ("shapes", "at most one change", []),
    "two-visibilities.ttl": ("shapes", "at most one visibility", []),
    "percentage-point-level.ttl": ("warning", "Percentage points are the difference between two rates", {
        1: {"+": [("Senior Data Analyst", "Repeat rate reached", "led", "Jordan Example")]},
        2: {"+": [("Repeat rate reached", "Senior Data Analyst", "stated")]},
        3: {"+": [("Repeat rate reached", "stated")]}}),
    "qualifier-on-outcome.ttl": ("shapes", "Only a quantity", []),
    "second-stater-without-source.ttl": ("shapes", "other than the person and its contributors", []),
    "public-confirmer.ttl": ("public", "never names a confirmer", []),
    "public-confidential.ttl": ("public", "stays in the private copy", []),
    "public-internal-figure.ttl": ("public", "not its figures", []),
    "public-internal-digit.ttl": ("public-warning", "has a digit in it", []),
    # a change isn't compared with a level (question 4 stays the same)
    "level-vs-change.ttl": (None, None, {
        1: {"+": [("Senior Data Analyst", "Failed deliveries", "led", "Jordan Example")]},
        2: {"+": [("Failed deliveries", "Senior Data Analyst", "stated")]},
        3: {"+": [("Failed deliveries", "stated")]}}),
    # anyone who published a figure is compared, not only an organisation
    "colleague-published-figure.ttl": (None, None, {4: {"+": [
        (ROUTES, "change", "at least 2", "1.5", "A colleague at Lumen Freight", "How we cut route planning time")]}}),
    # 0.3: figure kinds, one outside author, impossible falls, messages, the published copy
    "second-outside-author.ttl": ("shapes", "at most one outside author", []),
    "bare-figure.ttl": ("shapes", "not as wfo:figure itself", []),
    "percent-fall-over-100.ttl": ("shapes", "nothing falls by more than 100 percent", []),
    "times-on-level.ttl": ("warning", "Times (wfo:unit-times) is a multiplier", {
        1: {"+": [("Senior Data Analyst", "Throughput reached", "led", "Jordan Example")]},
        2: {"+": [("Throughput reached", "Senior Data Analyst", "stated")]},
        3: {"+": [("Throughput reached", "stated")]}}),
    "visibility-literal.ttl": ("shapes", "A visibility is one of", []),
    "qualifier-literal.ttl": ("shapes", "A qualifier is one of", []),
    "public-internal-highlight.ttl": ("public-warning", "the highlight it was taken from", []),
    "co-stated-with-contributor.ttl": (None, None, {
        1: {"+": [("Senior Data Analyst", "Returns processing time fell", "led", "Jordan Example"),
                  ("Senior Data Analyst", "Returns processing time fell", "led", "A colleague at Lumen Freight")]},
        2: {"+": [("Returns processing time fell", "Senior Data Analyst", "stated")]},
        3: {"+": [("Returns processing time fell", "stated")]},
        5: {"+": [("Returns processing time fell", "a figure the person states that nobody has published")]}}),
    "unit-as-typed-string.ttl": (None, None, {}),
    "baseline-on-organisation-outcome.ttl": (None, None, {5: {"+": [
        ("Average delivery delay fell", "a baseline in an absolute unit, which with a percentage reveals an absolute figure")]}}),
}


def graph(*paths):
    g = Graph()
    for p in paths:
        g.parse(p, format="turtle")
    return g


def queries():
    blocks = re.findall(r"```sparql\n(.*?)```", QUESTIONS.read_text(), re.S)
    prefixes, rest = blocks[0], blocks[1:]
    return prefixes, {i + 1: q for i, q in enumerate(rest)}


def answer(g, prefixes, q):
    return [tuple(str(x) for x in row) for row in g.query(prefixes + q)]


WFO_CONFIRMED_BY = WFO.confirmedBy


def published_copy(g):
    """What Jordan would publish, made by tools/publish.py (undecided figures allowed, so the
    public shapes' warning about them can be tested)."""
    from publish import publish
    return publish(g, allow_undecided=True)[0]


def publish_edge_cases(example):
    """tools/publish.py on cases found in review: a confirmer of a confidential outcome only,
    figures that are IRIs, a kept-back figure still in its highlight, and an undecided
    absolute baseline on someone else's published outcome."""
    from publish import publish
    failures = []
    extra = """@prefix wfo: <https://w3id.org/weft/outcomes#> . @prefix schema: <https://schema.org/> .
@prefix ex: <https://example.org/jordan#> .
ex:x-auditor a schema:Person ; schema:name "Alice Auditor" .
ex:k-penalties a wfo:Confirmation ; wfo:about ex:o-penalties ; wfo:standing wfo:standing-assessor ;
  wfo:stance wfo:stance-confirms ; schema:dateCreated "2024-05-01" ; wfo:statedBy ex:me ; wfo:confirmedBy ex:x-auditor .
ex:o-int a wfo:Outcome ; schema:description "Parcel damage fell" ; wfo:statedBy ex:me ; wfo:visibility wfo:visibility-internal ;
  wfo:change ex:q-int .
ex:q-int a schema:QuantitativeValue ; schema:value -37 ; schema:unitCode "P1" .
ex:o-conf a wfo:Outcome ; schema:description "Contract value" ; wfo:statedBy ex:me ; wfo:visibility wfo:visibility-confidential ;
  wfo:measure ex:q-conf .
ex:q-conf a schema:QuantitativeValue ; schema:value 1234567 ; schema:unitCode "EUR" .
"""
    g = example + Graph().parse(data=extra, format="turtle")
    out, refused = publish(g, allow_undecided=True)
    EX = Namespace("https://example.org/jordan#")
    left = [n for n in ("x-auditor", "q-int", "q-conf", "k-penalties") if (EX[n], None, None) in out or (None, None, EX[n]) in out]
    if left or refused:
        failures.append(f"publish.py edge cases: left {left}, refused {refused}")
    # an internal outcome whose source highlight still has its figure in it is refused
    leak = """@prefix wfo: <https://w3id.org/weft/outcomes#> . @prefix weft: <https://w3id.org/weft#> .
@prefix ex: <https://example.org/jordan#> .
ex:r-senior weft:highlight "Raised on-time deliveries by 3-4 points with delay alerts." .
ex:o-ontime wfo:fromHighlight "Raised on-time deliveries by 3-4 points with delay alerts." .
"""
    _, refused = publish(example + Graph().parse(data=leak, format="turtle"), allow_undecided=True)
    if not any("o-ontime" in r and "highlight" in r for r in refused):
        failures.append(f"publish.py didn't refuse an internal figure still in its highlight: {refused}")
    # an undecided baseline in an absolute unit is refused even on a published outcome
    case = graph(CORE_EXAMPLE, EXAMPLE, NEGATIVE / "baseline-on-organisation-outcome.ttl")
    _, refused = publish(case)
    if len(refused) < 2:
        failures.append(f"publish.py didn't refuse the undecided absolute baseline: {refused}")
    return failures


def shapes_report(data, private=False, public=False):
    from pyshacl import validate
    shapes = graph(*(PRIVATE_SHAPES if private else PUBLIC_SHAPES if public else SHAPES))
    conforms, report, _ = validate(data, shacl_graph=shapes, advanced=True, allow_warnings=True)
    if not hasattr(report, "subjects"):  # the shapes themselves are broken
        raise SystemExit(f"The shapes can't be used: {report}")
    SH = Namespace("http://www.w3.org/ns/shacl#")
    found = {"Violation": [], "Warning": []}
    for r in report.subjects(RDF.type, SH.ValidationResult):
        level = str(report.value(r, SH.resultSeverity)).rsplit("#", 1)[-1]
        found.setdefault(level, []).append(str(report.value(r, SH.resultMessage)))
    return found


def main():
    failures = []
    vocab = load_ontology(ONTOLOGY_FILE, OUTCOMES_FILE)
    labels = graph(OUTCOMES_FILE)
    prefixes, qs = queries()

    # 1. the example
    errors = check_ontology(vocab) + check_data(vocab, graph(CORE_EXAMPLE, EXAMPLE), "example")
    failures += [f"checker on the example: {e}" for e in errors]
    example = graph(CORE_EXAMPLE, EXAMPLE)
    found = shapes_report(example, private=True)
    failures += [f"shapes on the example: {m}" for m in found["Violation"] + found["Warning"]]
    unused = sorted(str(t).split("#")[1] for t in terms_of(vocab, WFO)
                    if (None, t, None) not in example and (None, RDF.type, t) not in example
                    and (t, RDF.type, Namespace("http://www.w3.org/2004/02/skos/core#").Concept) not in vocab
                    and (t, RDF.type, Namespace("http://www.w3.org/2004/02/skos/core#").ConceptScheme) not in vocab)
    unused = [u for u in unused if (WFO[u], RDF.type, Namespace("http://www.w3.org/2002/07/owl#").AnnotationProperty) not in vocab
              and u != "figure"]   # the parent of measure, change and baseline: never written in data
    if unused:
        failures.append("the example doesn't use: " + ", ".join(unused))
    published = published_copy(example)
    found = shapes_report(published, public=True)
    failures += [f"public shapes on the published example: {m}" for m in found["Violation"]]
    if sorted(found["Warning"]) != ["This outcome's figures are being published without a visibility decision (wfo:visibility). Most employment contracts cover business figures that aren't public: decide public, internal or confidential first."]:
        failures.append(f"public shapes on the published example: expected one warning (the food bank), got {found['Warning']}")
    # and the private copy as it is can't be published
    found = shapes_report(example, public=True)
    if not any("never names a confirmer" in m for m in found["Violation"]) or not any("confidential" in m for m in found["Violation"]):
        failures.append("public shapes didn't stop the private copy (confirmers, a confidential outcome)")
    # the publishing tool: refuses undecided figures, and takes out what it should
    from publish import publish
    _, refused = publish(example)
    if len(refused) != 1 or "o-foodbank" not in refused[0]:
        failures.append(f"publish.py should refuse only the food bank's undecided figures, got {refused}")
    EX = Namespace("https://example.org/jordan#")
    leaks = [str(x) for x in (EX["x-manager"], EX["x-colleague"], EX["o-penalties"], EX["c-penalties"])
             if (x, None, None) in published or (None, None, x) in published]
    leaks += ["a confirmedBy link"] * ((None, WFO.confirmedBy, None) in published)
    leaks += ["an internal figure"] * any((EX["o-ontime"], f, None) in published for f in (WFO.measure, WFO.change, WFO.baseline))
    leaks += ["the delay figure missing"] * ((EX["o-delays"], WFO.change, None) not in published)
    if leaks:
        failures.append(f"publish.py left or took out the wrong things: {leaks}")
    failures += publish_edge_cases(example)
    # with RDFS inference over both vocabularies, the example still passes and every answer holds
    import owlrl
    closure = example + vocab
    owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(closure)
    # keep what the reasoner says about the data, not about the vocabularies' own terms
    terms = set(vocab.subjects()) | set(vocab.objects())
    inferred = Graph()
    for t in closure:
        # literal values are kept as written: no Weft property has a literal-valued subproperty,
        # and owlrl's literal handling can otherwise merge "Award" with "Award"@en
        if isinstance(t[0], Literal) or isinstance(t[2], Literal) or t[0] in terms:
            continue
        if str(t[0]).startswith(("http://www.w3.org/", "https://schema.org/", str(WFO), "https://w3id.org/weft#")):
            continue
        inferred.add(t)
    inferred += example
    found = shapes_report(inferred, private=True)
    failures += [f"under RDFS inference: {m}" for m in found["Violation"] + found["Warning"]]
    for n, q in qs.items():
        got, want = sorted(set(answer(inferred, prefixes, q))), sorted(set(ANSWERS.get(n, [])))
        if got != want:
            failures.append(f"under RDFS inference, question {n}: unexpected {sorted(set(got) - set(want))}, missing {sorted(set(want) - set(got))}")

    # 2. the competency questions
    example_with_labels = example + labels
    if sorted(qs) != sorted(ANSWERS):
        failures.append(f"competency-questions-outcomes.md has {len(qs)} questions; the test knows {len(ANSWERS)}")
    baseline = {}
    for n, q in qs.items():
        got = sorted(answer(example_with_labels, prefixes, q))
        baseline[n] = got
        if got != sorted(ANSWERS.get(n, [])):
            failures.append(f"question {n} answers {got}, not what the page says")
        # the questions don't depend on the vocabulary being loaded
        if sorted(answer(example, prefixes, q)) != got:
            failures.append(f"question {n} answers differently without the vocabulary loaded")

    # 3. the cases that must fail
    for name, (kind, message, unchanged) in sorted(CASES.items()):
        path = NEGATIVE / name
        data = graph(CORE_EXAMPLE, EXAMPLE)
        # a case can take something out of the example: a line "# remove: <IRI>" drops every
        # triple about that node, before the case's own triples are added
        for iri in re.findall(r"^# remove: <(\S+)>", path.read_text(), re.M):
            data.remove((URIRef(iri), None, None))
        data.parse(path, format="turtle")
        if kind == "checker":
            errs = check_data(vocab, data, name)
            if not any(message in e for e in errs):
                failures.append(f"{name}: the checker didn't report \"{message}\" ({errs or 'nothing'})")
        elif kind in ("valid", None):
            # realistic data, and the data behind query-behaviour cases, must pass everything
            errs = check_data(vocab, data, name)
            found = shapes_report(data, private=True)
            if errs or found["Violation"] or found["Warning"]:
                failures.append(f"{name}: data that should pass was rejected: {errs + found['Violation'] + found['Warning']}")
        elif kind in ("public", "public-warning"):
            # the case is added to what Jordan would publish
            data = published_copy(graph(CORE_EXAMPLE, EXAMPLE)) + graph(path)
            found = shapes_report(data, public=True)
            level = "Warning" if kind == "public-warning" else "Violation"
            if not any(message in m for m in found[level]):
                failures.append(f"{name}: the public shapes didn't report a {level.lower()} \"{message}\" ({found[level] or 'nothing'})")
        elif kind in ("shapes", "warning", "private"):
            found = shapes_report(data, private=kind == "private")
            level = "Warning" if kind == "warning" else "Violation"
            if not any(message in m for m in found[level]):
                failures.append(f"{name}: the shapes didn't report a {level.lower()} \"{message}\" ({found[level] or 'nothing'})")
        changes = unchanged if isinstance(unchanged, dict) else {n: {} for n in unchanged}
        conforming = kind in (None, "valid", "warning")
        if kind in ("public", "public-warning"):
            changes, conforming = {}, False
        for n in (qs if conforming else changes):
            change = changes.get(n, {})
            # a change gives the new status (the last column) of the row for that outcome
            expected = sorted([r[:-1] + (change[r[0]],) if r[0] in change else r for r in baseline[n]]
                              + list(change.get("+", [])))
            got = sorted(answer(data + labels, prefixes, qs[n]))
            if sorted(answer(data, prefixes, qs[n])) != got:
                failures.append(f"{name}: question {n} answers differently without the vocabulary loaded")
            if got != expected:
                failures.append(f"{name}: question {n}: unexpected {sorted(set(got) - set(expected))}, "
                                f"missing {sorted(set(expected) - set(got))}")
        print(f"  ok  {name}" if not any(f.startswith(name) for f in failures) else f"  FAIL {name}")

    if failures:
        print("Weft Outcomes tests failed:")
        print("\n".join("  - " + f for f in failures))
        return 1
    print(f"Weft Outcomes: the example passes, {len(qs)} competency questions give the documented answers, "
          f"and all {len(CASES)} cases behave as expected (mistakes caught; realistic data and query-behaviour cases pass and answer exactly).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

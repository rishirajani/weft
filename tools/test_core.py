"""Test Weft core: the example, the competency questions and the cases that must fail.

    python tools/test_core.py

1. The ontology passes the checker, weft:wrote is narrower than the inverse of schema:author
   (not its inverse), and the example passes the checker and the shapes with no warnings.
2. Every query in competency-questions.md gives the answer written there, compared exactly:
   a missing or an unexpected row fails.
3. Each file in tests/core/ is added to the example: a mistake that must be caught where its
   entry below says, or realistic data that must pass everything. Conforming data is run
   through every question, and the answers must change only as listed.
Exits 1 if anything fails.
"""
import re
import sys
from pathlib import Path

from rdflib import BNode, Graph, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ONTOLOGY_FILE, ROOT, SCHEMA, WEFT, check_data, check_ontology, load_ontology, terms_of  # noqa: E402

EXAMPLE = ROOT / "examples" / "jordan.ttl"
SHAPES = ROOT / "shapes" / "weft.shacl.ttl"
QUESTIONS = ROOT / "competency-questions.md"
CASES_DIR = ROOT / "tests" / "core"
SH = Namespace("http://www.w3.org/ns/shacl#")

THESIS = "Bachelor's thesis: forecasting weekly parcel volumes"
# The answers competency-questions.md gives, as the rows each query returns. Columns that list
# several names (GROUP_CONCAT) are compared as sets, since their order isn't fixed.
ANSWERS = {
    1: [("Senior Data Analyst", "Lumen Freight", "current", "2023-03", "None"),
        ("Data Analyst", "Lumen Freight", "ended", "2020-09", "2023-02")],
    2: [("Data Analyst", "Lumen Freight"), ("Senior Data Analyst", "Lumen Freight")],
    3: [("Senior Data Analyst", "Data Analyst", "Lumen Freight")],
    4: [("Analytics Engineering Certificate", "Data Analyst")],
    5: [("Gap year", "2015-09", "2016-09", "Food bank stock tracker (volunteer)"),
        ("Gap year", "2015-09", "2016-09", "Cloud Data Practitioner")],
    6: [("B.Sc. Statistics", "Example University of Applied Sciences", "studied"),
        ("Analytics Engineering Certificate", "Example Data Academy", "studied"),
        ("Cloud Data Practitioner", "None", "holds")],
    7: [("Analytics Engineering Certificate", "Example Data Academy", "Lumen Freight")],
    8: [(THESIS, "B.Sc. Statistics")],
    9: [("German", "Data Analyst"),
        ("Python", f"Data Analyst, {THESIS}"),
        ("SQL", "Data Analyst, Senior Data Analyst, Delivery delay dashboard"),
        ("Spreadsheets", "Gap year, Food bank stock tracker (volunteer)"),
        ("Statistical modelling", THESIS),
        ("dbt", "Senior Data Analyst, Delivery delay dashboard, Team award for the depot analytics rollout")],
    10: [],
    11: [("Cloud Data Practitioner", "SQL")],
    12: [],
    13: [("Data engineering", "4", "SQL, dbt, Python, Spreadsheets"), ("Statistics", "1", "Statistical modelling")],
    14: [("Spreadsheets", "2015-09", "2"), ("SQL", "2016-05", "5"), ("Python", "2016-10", "3"),
         ("Statistical modelling", "2016-10", "2"), ("German", "2020-09", "1"), ("dbt", "2023-03", "3")],
    15: [("Python", "http://www.wikidata.org/entity/Q28865", "exact"),
         ("SQL", "http://www.wikidata.org/entity/Q47607", "exact"),
         ("Statistical modelling", "http://www.wikidata.org/entity/Q12483", "close")],
    16: [("English", "Native"), ("German", "B2")],
    17: [("Team award for the depot analytics rollout", "Lumen Freight", "dbt")],
    18: [("Delivery delay dashboard", "built", "2023-05"), ("A short note on seasonal parcel forecasts", "wrote", "2021-03")],
}
LISTS = {9: 1, 13: 2, 17: 2}  # question: column holding a comma-separated list

# For each case: where the problem must be reported ("shapes" a violation, "warning", "checker"),
# or "valid" for data that must pass everything; and the rows each question gains (every other
# question must answer exactly as on the example). Cases the shapes or checker reject only have
# their listed questions checked, since answers are defined for conforming data.
CASES = {
    "promotion-cycle.ttl": ("shapes", "goes round in a circle", {}),
    "part-cycle.ttl": ("shapes", "ends up part of itself", {}),
    "kind-with-language.ttl": ("shapes", "weft:kind is a plain string", {}),
    "proficiency-number.ttl": ("shapes", "weft:proficiency is a plain string", {}),
    "highlight-number.ttl": ("shapes", "weft:highlight is text", {}),
    "location-date.ttl": ("shapes", "weft:location is text", {}),
    "bad-date.ttl": ("shapes", "YYYY, YYYY-MM or YYYY-MM-DD", {}),
    "end-before-start.ttl": ("shapes", "end date is before the start date", {}),
    "promotion-other-org.ttl": ("shapes", "links roles at different organisations", {}),
    "current-role-ended.ttl": ("shapes", "weft:worksAs is for a current role", {}),
    "impossible-date.ttl": ("shapes", "doesn't exist in the calendar", {}),
    "unbacked-skill.ttl": ("warning", "No one's roles", {}),
    # evidence that isn't the person's own doesn't count (Weft 1.0's shape accepted this)
    "skill-on-orphan-role.ttl": ("warning", "No one's roles", {}),
    # one person's experience doesn't back another's skill (Weft 1.1's shape accepted this)
    "second-person-unbacked.ttl": ("warning", "one of this person's skill areas", {}),
    # a skill in two of the person's areas is listed once by question 12
    "multi-area-unbacked-skill.ttl": ("warning", "one of this person's skill areas", {
        12: [("https://example.org/jordan#s-r", "R")],
        13: {"+": [("Data engineering", "5", "Python, R, SQL, Spreadsheets, dbt"), ("Statistics", "2", "R, Statistical modelling")],
             "-": [("Data engineering", "4", "Python, SQL, Spreadsheets, dbt"), ("Statistics", "1", "Statistical modelling")]}}),
    # everything below must pass, and shows the questions answering for the right person
    "second-person.ttl": ("valid", None, {}),
    "studied-and-holds.ttl": ("valid", None, {}),
    "role-stated-twice.ttl": ("valid", None, {}),
    "same-name-areas.ttl": ("valid", None, {
        9: [("Survey design", THESIS)],
        13: [("Statistics", "1", "Survey design")],
        14: [("Survey design", "2020-02", "1")]}),
    "nested-parts.ttl": ("valid", None, {8: [("Chapter 3: seasonal effects", "B.Sc. Statistics")]}),
    "publication-date.ttl": ("valid", None, {18: [("Delay patterns in regional parcel networks", "wrote", "2024-06")]}),
    "highlight-with-language.ttl": ("valid", None, {}),
    # a certification still being studied isn't certification evidence (question 11, Weft 1.2)
    # (it still counts as something the person is working on: questions 6 and 14 list it)
    "studied-certificate-not-evidence.ttl": ("valid", None, {
        6: [("Python Data Associate", "None", "studied")],
        14: {"+": [("Python", "2016-10", "4")], "-": [("Python", "2016-10", "3")]}}),
}


def queries():
    blocks = re.findall(r"```sparql\n(.*?)```", QUESTIONS.read_text(), re.S)
    return blocks[0], {i + 1: q for i, q in enumerate(blocks[1:])}


def norm(n, rows):
    col = LISTS.get(n)
    out = []
    for r in rows:
        r = tuple(r)
        if col is not None:
            r = r[:col] + (", ".join(sorted(r[col].split(", "))),) + r[col + 1:]
        out.append(r)
    return sorted(out)


def answer(g, prefixes, q):
    return [tuple(str(x) for x in row) for row in g.query(prefixes + q)]


def shapes_report(data):
    from pyshacl import validate
    conforms, report, _ = validate(data, shacl_graph=Graph().parse(SHAPES), advanced=True, allow_warnings=True)
    if not hasattr(report, "subjects"):
        raise SystemExit(f"The shapes can't be used: {report}")
    found = {"Violation": [], "Warning": []}
    for r in report.subjects(RDF.type, SH.ValidationResult):
        level = str(report.value(r, SH.resultSeverity)).rsplit("#", 1)[-1]
        found.setdefault(level, []).append(str(report.value(r, SH.resultMessage)))
    return found


def case_graph(path):
    """The example, minus any node the case names in a "# remove: <IRI>" line, plus the case."""
    g = Graph().parse(EXAMPLE)
    for iri in re.findall(r"^# remove: <(\S+)>", path.read_text(), re.M):
        g.remove((URIRef(iri), None, None))
    return g.parse(path)


def main():
    failures = []
    vocab = load_ontology(ONTOLOGY_FILE)
    prefixes, qs = queries()

    # 1. the ontology and the example
    failures += [f"ontology: {e}" for e in check_ontology(vocab)]
    supers = list(vocab.objects(WEFT.wrote, RDFS.subPropertyOf))
    if (WEFT.wrote, OWL.inverseOf, SCHEMA.author) in vocab or not any(
            isinstance(s, BNode) and vocab.value(s, OWL.inverseOf) == SCHEMA.author for s in supers):
        failures.append("ontology: weft:wrote should be narrower than the inverse of schema:author, not its inverse")
    example = Graph().parse(EXAMPLE)
    failures += [f"checker on the example: {e}" for e in check_data(vocab, example, "example")]
    found = shapes_report(example)
    failures += [f"shapes on the example: {m}" for m in found["Violation"] + found["Warning"]]
    unused = sorted(str(t)[len(str(WEFT)):] for t in terms_of(vocab)
                    if (None, t, None) not in example and (None, RDF.type, t) not in example and t != WEFT.heldRole)
    if unused:
        failures.append("the example doesn't use: " + ", ".join(unused))

    # 2. the competency questions
    if sorted(qs) != sorted(ANSWERS):
        failures.append(f"competency-questions.md has {len(qs)} questions; the test knows {len(ANSWERS)}")
    for n, q in qs.items():
        got = norm(n, answer(example, prefixes, q))
        if got != norm(n, ANSWERS.get(n, [])):
            failures.append(f"question {n} answers {got}, not what the page says")

    # 3. the cases
    for name, (kind, message, added) in sorted(CASES.items()):
        data = case_graph(CASES_DIR / name)
        errs = check_data(vocab, data, name)
        found = shapes_report(data)
        if kind == "checker":
            if not any(message in e for e in errs):
                failures.append(f"{name}: the checker didn't report \"{message}\" ({errs or 'nothing'})")
        elif kind == "valid":
            if errs or found["Violation"] or found["Warning"]:
                failures.append(f"{name}: data that should pass was rejected: {errs + found['Violation'] + found['Warning']}")
        else:
            level = "Warning" if kind == "warning" else "Violation"
            if not any(message in m for m in found[level]):
                failures.append(f"{name}: the shapes didn't report a {level.lower()} \"{message}\" ({found[level] or 'nothing'})")
            if kind == "warning" and (errs or found["Violation"]):
                failures.append(f"{name}: expected only a warning, also got {errs + found['Violation']}")
        conforming = kind in ("valid", "warning")
        for n in (qs if conforming else added):
            change = added.get(n, [])
            plus, minus = (change.get("+", []), change.get("-", [])) if isinstance(change, dict) else (change, [])
            expected = norm(n, [r for r in ANSWERS[n] if norm(n, [r])[0] not in norm(n, minus)] + plus)
            got = norm(n, answer(data, prefixes, qs[n]))
            if got != expected:
                failures.append(f"{name}: question {n}: unexpected {sorted(set(got) - set(expected))}, "
                                f"missing {sorted(set(expected) - set(got))}")
        print(f"  ok  {name}" if not any(f.startswith(name) for f in failures) else f"  FAIL {name}")
    missing = sorted(p.name for p in CASES_DIR.glob("*.ttl") if p.name not in CASES)
    if missing:
        failures.append("tests/core has cases the test doesn't know: " + ", ".join(missing))

    if failures:
        print("Weft core tests failed:")
        print("\n".join("  - " + f for f in failures))
        return 1
    print(f"Weft core: the example passes, {len(qs)} competency questions give the documented answers, "
          f"and all {len(CASES)} cases behave as expected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Changelog

Weft follows [semantic versioning](https://semver.org/) for its terms: a minor version adds
terms or loosens constraints; a major version removes or changes the meaning of a term.
Every version stays available at `https://w3id.org/weft/<version>`.

## Weft Outcomes 0.1 (draft module): frozen 2026-12-04, not yet published

Feature-frozen after three outside reviews and two independent release reviews. Until it is
published, only release blockers change it; everything else waits for real use or 0.2.

A separate module next to Weft core, at `https://w3id.org/weft/outcomes#` (prefix `wfo:`). Core
1.0 is unchanged and doesn't need it. The module has its own version (0.1, a draft that can
still change) and is published at `https://w3id.org/weft/outcomes`.

- 3 disjoint classes (`wfo:Outcome`, `wfo:Contribution`, `wfo:Confirmation`), all PROV-O
  entities, with 13 relations, 1 value property and 3 concept lists (roles, standings, stances).
- Every confirmation in a graph the person holds is claimed (stated by the person), and any
  status but stated is shown as "(claimed)"; signed confirmations, withdrawals and
  corrections are planned for 0.2.
- `measure` and `baseline` take the names of the Open Professional Data Model (OPDM) and point
  to OPDM's terms with `rdfs:seeAlso`, as does `wfo:Outcome`.
- SHACL shapes for published data and extra shapes for a graph's private copy (which require
  every confirmer to be named), an example that adds outcomes to Jordan, five competency
  questions, 41 test cases (33 mistakes that must be caught, plus 4 of realistic data and 4
  query-behaviour cases that must pass the checker and the shapes), and
  `tools/test_outcomes.py`, which the build runs. Answers on conforming data are compared
  exactly: a missing or unexpected row fails.
- A graph using Weft Outcomes names its person with `schema:ProfilePage` and
  `schema:mainEntity`, which the shapes use to tell the person from colleagues and confirmers.
- The status questions return "(claimed)" themselves, so an application can't drop it.
- Each version is published with its own shapes, example and competency questions; earlier
  versions are kept in `releases/outcomes/<version>/`, pinned to Weft 1.0.
- The competency questions take the person as a parameter (`VALUES ?p { ex:me }`), so they
  work on graphs that also describe confirmers and colleagues.
- The SHACL shapes catch any description of a Weft term in the data, typed or not, so they no
  longer need `tools/check.py` for that.
- `tools/check.py` checks modules: `--outcomes` (or `--ontology` more than once), and
  `--together` to check several data files as one graph. Data can no longer redefine Weft
  terms. Checking core alone works as before.

## 1.0 — 2026-11-05

First public release.

- 2 classes (`weft:Award`, `weft:CareerBreak`), 22 relations and 4 value properties, built on
  schema.org.
- Namespace `https://w3id.org/weft#`; documentation, Turtle, JSON-LD, RDF/XML and N-Triples
  published from this repository.
- A JSON-LD context, SHACL shapes, a made-up example that uses every term, and a checker for
  domains and ranges.
- Licensed under CC BY 4.0.

Weft started as the `gr:` vocabulary of [Graph Resume](https://rishirajani.github.io/Graph-Resume/)
in October 2026. The terms are the same; only the namespace changed, and the descriptions
were made general.

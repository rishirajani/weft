# Changelog

Weft follows [semantic versioning](https://semver.org/) for its terms: a minor version adds
terms or loosens constraints; a major version removes or changes the meaning of a term.
Every version stays available at `https://w3id.org/weft/<version>`.

## 1.1 — 2026-12-11

Compatible with 1.0: no term is removed or changes meaning, and data that was correct stays
correct. From an outside review of 1.0 and use on real data (Graph Resume's graph passes the 1.1
shapes with no warnings).

- **`weft:wrote`** is now narrower than the inverse of `schema:author`
  (`rdfs:subPropertyOf [ owl:inverseOf schema:author ]`) instead of its inverse. Before, any
  `schema:author` statement implied `weft:wrote`, and with its range, typed every authored work as
  a `schema:ScholarlyArticle`. Now `weft:wrote` implies `schema:author`, not the reverse.
- **Value datatypes:** `weft:kind` and `weft:proficiency` stay plain strings; `weft:highlight` and
  `weft:location` now accept a language tag too (`xsd:string` or `rdf:langString`). The shapes
  check all four.
- **Shapes:** `weft:promotedFrom` and `weft:partOf` can't go round in a circle; a skill counts
  as backed only by the person's own experience (their roles, studies, credentials, projects,
  publications, awards and breaks, a project within one of them, or something done during a
  break), not by any item in the graph.
- **Competency questions:** every query takes the person as a parameter
  (`VALUES ?p { ex:me }`) and follows only that person's links. Fixed: question 6 listed a
  credential both studied and held twice; 9, 10, 12, 14 and 15 counted items that weren't the
  person's; 13 merged areas with the same name and could count a skill twice; 17 merged awards
  with the same name; 18 ignored `schema:datePublished`. Reworded 10, 12 and 14 to say what the
  graph records ("recorded", "the earliest dated experience"), not what the person can do.
- **Tests:** `tools/test_core.py` checks all 18 questions' answers on the example exactly and
  runs 19 cases in `tests/core/` (10 mistakes the shapes must catch, 2 warnings, 7 cases of
  realistic data that must pass and answer for the right person). The build runs it.
- **Documentation:** what "evidence-backed" means (traceable, not verified), soft and hard
  signals, credentials as the stand-in for study, language nodes that belong to the person,
  `weft:kind` as a display hint, `weft:heldRole` covering current roles, and dates checked for
  format only.
- **1.0 frozen whole** in `releases/1.0/` (ontology, shapes, example, questions and its page),
  published at `https://w3id.org/weft/1.0` with its own shapes and example.
- **Citing:** `CITATION.cff`, and `.zenodo.json` for archiving each release on Zenodo with a DOI.

## Weft Outcomes 0.1 (draft module): frozen 2026-12-04, published 2026-12-05

Feature-frozen after three outside reviews and two independent release reviews. Published at
`https://w3id.org/weft/outcomes`; changes wait for real use or 0.2.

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

# Changelog

Weft follows [semantic versioning](https://semver.org/) for its terms: a minor version adds
terms or loosens constraints; a major version removes or changes the meaning of a term.
Every version stays available at `https://w3id.org/weft/<version>`.

## Weft 1.2 and Weft Outcomes 0.3 (draft module) — 2026-12-14

One release for both, after two reviews of 1.1 and 0.2 (an independent agent review and one
by ChatGPT), and the same two reviews of this release before it was published. Published at `https://w3id.org/weft/1.2` and `https://w3id.org/weft/outcomes/0.3`;
1.1 and Outcomes 0.2 are kept whole in `releases/1.1/` and `releases/outcomes/0.2/`.
Archived on Zenodo as release `v1.2`: DOI [10.5281/zenodo.25241786](https://doi.org/10.5281/zenodo.25241786).

### Weft 1.2

- **Competency question 11** counts only certifications the person holds (`weft:holds`) as
  certification evidence. 1.1 also counted ones still being studied; they remain training, and
  questions 6 and 14 still count them.
- **The "skill backed by experience" warning is checked per person**, like question 12: in a
  graph with several people, one person's experience no longer silences the warning for
  another person who has the same skill area. A skill in no one's skill area is still backed
  by anyone's experience.
- **Dates must exist in the calendar:** 2026-02-31 and 29 February outside a leap year are now
  violations (1.1 checked only the format). Data with such dates was already wrong.
- **Competency question 12** lists a skill once, not once for each of the person's areas it
  is in, and returns the skill's IRI so two skills with one name stay apart.
- **Tooling:** exact library versions in `requirements.txt`, used by CI; the build refuses to
  delete a folder that isn't an earlier build; the frozen shapes in `releases/` import the
  versioned IRIs of their own version, and the current shapes now do too (`/weft/1.2`,
  `/weft/outcomes/0.3`), which the build checks against the version being built; every version
  on the site, current and frozen, now carries its competency questions (the core ones were
  missing), and the build stops if a version is missing a file.
- **Tests:** 23 core cases (4 new); the core case runner can now expect a row to disappear.

### Weft Outcomes 0.3

- **`wfo:figure`**, the parent of `wfo:measure` (the level reached), `wfo:change` and
  `wfo:baseline`. In 0.2 `wfo:change` was a subproperty of `wfo:measure`, so under RDFS
  inference every change also counted as a level: that broke the one-measure rule, the
  percentage-point warning and question 4. The three are now siblings. `wfo:figure` isn't
  written in data; a shape says so.
- **At most one outside author per outcome** (anyone but the person and its contributors). One
  published source can't speak for several outside parties; a second one who published the
  same result gets an outcome of its own, linked with `wfo:sameResultAs`. Data from 0.2 with two
  outside authors on one outcome now fails, which is why 0.3 doesn't claim backward
  compatibility with 0.2.
- **Unit conversions only where they hold:** the basis point converts to P1 for levels;
  percentage points and times are for changes and no longer claim a UN/CEFACT equivalent
  (in 0.2, converting a change of 15 percentage points to P1 read as a 15% relative change).
- **`tools/publish.py`** makes the published copy from the private one. It was tested on
  graphs that aren't trees (shared figures, reference cycles, links in either direction), after
  four reviews found leaks and over-deletion in earlier drafts:
  - it checks the private copy first (checker, core shapes, Outcomes and private shapes) and
    stops if it fails, since taking things out can hide a mistake such as a self-confirmation;
  - it refuses outcomes with no visibility decision that have a figure nobody published or a
    baseline in an absolute unit (unless told otherwise), in every outcome of the graph;
  - it refuses an internal or confidential outcome whose highlight snapshot has a figure and
    would still be published word for word (on any role or project, or anywhere else), or
    matches no highlight while having a figure or looking taken from one that has (nearly the
    same, or the same with the figure cut out); and it lists,
    without refusing, ones whose role or project has a highlight with a digit;
  - it takes out confidential outcomes with their contributions and confirmations, internal
    outcomes' figures (inferred `wfo:figure` links too) and snapshots, and every confirmer link;
    then what only those led to (blank nodes, figures, confirmers, sources), worked out by what
    untouched parts of the graph still reach, so a confirmer in a reference cycle goes too. It
    never cascades into Weft data (other outcomes, a role, a project, anyone's CV) or
    vocabulary terms, whichever way the links point;
  - it refuses a kept-back figure, or anything inside one, that something else still points
    to, and a remaining confirmation that still leads to its own confirmer another way; it
    lists confirmers that stay because other data refers to them, Weft data only removed parts
    referred to, and nodes that pointed into a confidential part;
  - it refuses a kept-back part used as a property or a class, and looks for a confirmation
    leading back to its confirmer in both directions;
  - its documentation states what it guarantees and what it can't decide (whether something
    only kept-back parts referred to is public on its own: it goes, and is listed);
  - then it checks the result. The tests use it.
- **Shapes:** a relative fall of more than 100 percent is a violation; times on a level or a
  baseline is a warning; an internal outcome's highlight snapshot with a digit in it is a
  warning in the published copy; the published-copy warning about undecided figures covers the
  same outcomes as `tools/publish.py` (an absolute baseline too, even on a published outcome); separate messages for "more than one" and "not one of the
  list" for visibility and qualifiers; `owl:versionInfo` and a corrected header on the private
  shapes; duplicate prefix lines removed.
- **Competency questions:** question 5 no longer drops an outcome the person co-states with a
  colleague who also contributed; question 4 matches qualifiers and question 1 its role
  labels without the vocabulary loaded, compares unit codes by their text (so `"P1"` and
  `"P1"^^xsd:string` match), skips results the person co-states, and says correctly that a
  contributor's own outcome needs no source; question 5 counts a baseline in times as
  relative, and labels its first reason "a figure the person states that nobody has
  published" (it was "a figure only the person states", which no longer fitted co-stated
  outcomes); every question also returns the IRIs of the statements a row is about, so two
  statements with one description stay two rows; questions 1 and 2 fall back to the IRI for a
  role, project or author without a name instead of dropping the row; question 4 credits a
  source to the outcome's outside author, not to a contributor who co-states it. Question 5 is
  about the person's own decisions and leaves out another person's own outcome; publishing is
  stricter and also refuses those, since they get published too. The page now says so.
- **Wording:** at least and at most are defined as one-sided bounds that follow the figure's
  sign: "at most" on a figure of zero or more means the value or less, on a negative change the
  value or higher, and the other side of zero isn't ruled out. 0.2's "no further from zero"
  said otherwise; question 4 already worked the one-sided way.
- **Reasoning with two versions:** don't load 0.2 and 0.3 into one graph for a reasoner:
  0.2's axiom making `wfo:change` a subproperty of `wfo:measure` would bring back the inference
  0.3 removes.
- **Breaking change in 0.2, recorded now:** 0.2 changed the meaning of `wfo:measure` from "a
  figure" to "the level reached". Data written for 0.1 that used `wfo:measure` for a change
  should move it to `wfo:change`. 0.3 records this with `owl:incompatibleWith` 0.1.
- **Shapes, published copy:** the internal-figures check also covers `wfo:figure`. The current
  shapes files carry `owl:versionIRI` (for example `/weft/outcomes/0.3/shapes`).
- **Tests:** 67 cases (12 new), and 31 cases for `tools/publish.py` (and a `--keep` option for a node that is public on its own) in `tests/publish/` (shared
  figures, reference cycles, stale snapshots, an invalid private copy, IRI figures, links into
  Weft data in either direction), plus
  inferred figure links and the difference from question 5; every question is also run without
  the vocabulary loaded, on the example and on every passing case, and the example and all
  answers are checked again after RDFS inference over both vocabularies.

## Weft Outcomes 0.2 (draft module) — 2026-12-11

From using 0.1 on a real career graph (Graph Resume's eleven outcomes). Published at
`https://w3id.org/weft/outcomes/0.2`; 0.1 stays at `https://w3id.org/weft/outcomes/0.1`, kept
whole in `releases/outcomes/0.1/`. Now imports Weft 1.1.
Archived on Zenodo as release `outcomes-v0.2`: DOI
[10.5281/zenodo.25088928](https://doi.org/10.5281/zenodo.25088928).

- **Level or change.** New `wfo:change`, narrower than `wfo:measure`: how much something moved,
  signed, so a fall is negative. `wfo:measure` written on its own is now read as the level
  reached, with `wfo:baseline` the level before. In 0.1 a measure could be either: data that
  used `wfo:measure` for a change ("fell 18%") should move the figure to `wfo:change` and make
  it negative for a fall.
- **Weft's own units**, extending UN/CEFACT Recommendation 20 where it has no code:
  `wfo:unit-basis-point`, `wfo:unit-percentage-point` and `wfo:unit-times`, written as
  `schema:unitCode` with the IRI. Each records the UN/CEFACT code it converts to and the factor
  (`wfo:convertsTo`, `wfo:factor`). UN/CEFACT codes are still used wherever one fits.
- **How exact a figure is:** `wfo:qualifier` with about, at least, at most and exactly
  (`wfo:qualifiers`), each with the words that mean it in English and German (over, more than,
  up to, roughly, ~, mindestens, etwa…). At least and at most are about size, away from zero.
- **Who may see an outcome:** `wfo:visibility` with public, internal (published without its
  figures) and confidential (private copy only) (`wfo:visibilities`).
- **Several authors:** an outcome can be stated by more than one party. Anyone other than the
  person and its contributors still needs a published source.
- **Shapes:** a unit is a UN/CEFACT-format code or one of Weft's units; at least, at most and
  exactly qualify a single value; a change in times is above zero; percentage points on a level
  or baseline are warned about. New `shapes/outcomes-public.shacl.ttl` for the copy that gets
  published: no confirmer named, no confidential outcome, no figures on an internal one, and a
  warning for figures published without a visibility decision.
- **Competency questions:** question 4 compares like with like (change with change, level with
  level), shows qualifiers, respects their bounds, and finds a figure anyone else published,
  not only an organisation. Question 5 lists only outcomes without a visibility decision, and a
  baseline only when it is in an absolute unit (a rate as baseline reveals nothing).
- **Tests:** 55 cases (14 new, including 4 for the published copy).
- **Not in 0.2:** referees ("could vouch") aren't confirmations and stay out of the graph;
  signed confirmations, withdrawals and corrections are planned for a later version.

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

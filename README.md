# Weft

**A vocabulary for evidence-backed career graphs.**

Why it exists: [My CV Is a Knowledge Graph Now](https://rishi-rajani.medium.com/my-cv-is-a-knowledge-graph-now-140f447fde92).

Weft is a small, open OWL vocabulary for describing a career as a graph: the roles a person
held, what they studied, built and wrote, the credentials and awards they received, and the
skills each of those involved. Every role, degree and project is its own node, linked to where
it happened and to the skills it used, taught or certified, so any skill can be traced back to
the work behind it.

It builds on [schema.org](https://schema.org/) for the kinds of things and adds the relations
schema.org doesn't have. Skills can be matched to [ESCO](https://esco.ec.europa.eu/) or
[Wikidata](https://www.wikidata.org/) with SKOS.

- **Permanent IRI:** <https://w3id.org/weft>. Browsers get the documentation
  (hosted at <https://rishirajani.github.io/weft/>); RDF clients asking for
  `text/turtle`, `application/ld+json`, `application/rdf+xml` or
  `application/n-triples` get that format
- **Namespace:** `https://w3id.org/weft#`, prefix `weft:`
- **DOI:** [10.5281/zenodo.25082986](https://doi.org/10.5281/zenodo.25082986) for Weft in general
  (always the latest version)
- **Version:** 1.2 (`https://w3id.org/weft/1.2`, DOI [10.5281/zenodo.25241786](https://doi.org/10.5281/zenodo.25241786)), see the
  [changelog](CHANGELOG.md); 1.1 (DOI
  [10.5281/zenodo.25082987](https://doi.org/10.5281/zenodo.25082987)) and 1.0 stay available at
  `https://w3id.org/weft/1.1` and `https://w3id.org/weft/1.0`
- **Licence:** [CC BY 4.0](LICENSE). Data you describe with Weft is yours.

The name comes from weaving: the warp is the timeline of roles, studies and projects, and the
weft is the skills threaded through them.

## A taste

```turtle
@prefix weft:   <https://w3id.org/weft#> .
@prefix schema: <https://schema.org/> .
@prefix ex:     <https://example.org/jordan#> .

ex:me a schema:Person ;
  schema:name "Jordan Example" ;
  weft:worksAs ex:r-senior .

ex:r-senior a schema:OrganizationRole ;
  schema:name "Senior Data Analyst" ;
  schema:startDate "2023-03" ;
  weft:at ex:o-lumen ;
  weft:used ex:s-sql .
```

The full [example](examples/jordan.ttl) is a made-up person that uses every term.

## What Weft records, and what it doesn't

- **Evidence-backed means traceable, not verified.** Every skill points to the roles,
  studies, certifications, projects, breaks or awards it comes from, so a reader can follow
  and check it. The graph is still the person's own account: Weft doesn't verify anything.
- **Soft and hard signals.** A claim only the person makes is a soft signal. A credential, a
  public record (a merged pull request, a published paper) or a confirmation from someone else
  is a harder one. Weft keeps them apart instead of blending them into one score; confirmations
  and results others published live in [Weft Outcomes](https://w3id.org/weft/outcomes). This
  matters more now that AI-written applications make text alone a weaker signal: see Arjun
  Ramani and Whitney Zhang, *Adversarial Hiring* (MIT job market paper, 2026), via
  [Whitney Zhang's page](https://economics.mit.edu/people/phd-students/whitney-zhang).
- **Skills count when they're backed by the person's own experience**: something the person
  held, studied, holds, built, wrote, received or took, a project within it, or something done
  during a break. The shapes warn about a skill nothing of the person's backs.
- **Credentials stand for study.** A degree in progress is the credential the person
  `studied` but doesn't `holds` yet; Weft has no separate class for a programme.
- **Language nodes belong to the person**, since each carries that person's level; link them
  to a shared concept with `skos:exactMatch`.
- **`weft:kind` is a display hint** for applications, not a type. Query by `rdf:type` and the
  Weft relations.
- **`weft:heldRole` covers current and finished roles**; `workedAs` and `worksAs` say which.
- **Dates are checked for format and order only** (`YYYY`, `YYYY-MM` or `YYYY-MM-DD`, end not
  before start), not for being true.
- **The competency questions take the person as a parameter** (`VALUES ?p { ex:me }`), so a
  graph that also describes colleagues answers for the right person.

## Weft Outcomes (draft module)

[Weft Outcomes](https://w3id.org/weft/outcomes) (prefix `wfo:`, version 0.3, draft) adds the
results work led to: who says the result happened, the person's part in it (led, contributed
or supported, through one of their Weft roles or projects), and who confirms or disputes that.
Status (disputed, confirmed, corroborated, stated) is worked out by query, never stored, and a
confirmation of one's own work never counts. Every confirmation is the person's own report, so
the queries return any status but stated as "(claimed)", for example "confirmed (claimed)".
A figure is a level or a change, in a UN/CEFACT unit or one of Weft's own (basis point,
percentage point, times), can say how exact it is (about, at least, at most, exactly), and its
outcome can record who may see it (public, internal, confidential). A graph using it names its person with
`ex:profile a schema:ProfilePage ; schema:mainEntity ex:me`. Weft core doesn't need it. Where its terms mean what the
[Open Professional Data Model](https://docs.opdm.org/model/)'s do, it uses OPDM's names.

## What's here

| Path | |
| --- | --- |
| [`ontology/weft.ttl`](ontology/weft.ttl) | The ontology: 2 classes, 22 relations, 4 value properties. |
| [`CITATION.cff`](CITATION.cff), [`.zenodo.json`](.zenodo.json) | How to cite Weft, and the record Zenodo archives each release with. |
| [`shapes/weft.shacl.ttl`](shapes/weft.shacl.ttl) | SHACL shapes for Weft data, including a warning for skills nothing backs up. |
| [`examples/jordan.ttl`](examples/jordan.ttl) | The example. |
| [`competency-questions.md`](competency-questions.md) | The questions Weft is built to answer, each with a SPARQL query and its answer on the example. |
| [`ontology/outcomes.ttl`](ontology/outcomes.ttl), [`shapes/outcomes.shacl.ttl`](shapes/outcomes.shacl.ttl), [`shapes/outcomes-private.shacl.ttl`](shapes/outcomes-private.shacl.ttl), [`shapes/outcomes-public.shacl.ttl`](shapes/outcomes-public.shacl.ttl), [`examples/jordan-outcomes.ttl`](examples/jordan-outcomes.ttl), [`competency-questions-outcomes.md`](competency-questions-outcomes.md) | Weft Outcomes: the module, its shapes (for every copy, plus extra ones for the private copy, which require every confirmer to be named, and for the published copy, which require that none is and that the person's visibility decisions are kept), its example (load it with `jordan.ttl`) and its questions. |
| [`tests/core/`](tests/core/), [`tools/test_core.py`](tools/test_core.py) | Cases Weft core must catch (and realistic data it must accept), and the test that runs them and checks every competency question's answer exactly. |
| [`tests/outcomes/`](tests/outcomes/), [`tools/test_outcomes.py`](tools/test_outcomes.py) | The same for Weft Outcomes. |
| [`tests/publish/`](tests/publish/) | Graphs `tools/publish.py` must refuse or clean fully (shared figures, reference cycles, stale highlight snapshots, an invalid private copy), run by `tools/test_outcomes.py`. |
| [`tools/check.py`](tools/check.py) | Checks that data uses Weft's terms with the right domains and ranges. |
| [`tools/build.py`](tools/build.py) | Runs all checks and builds the website (documentation, Turtle, JSON-LD, RDF/XML, N-Triples, JSON-LD context). |
| [`tools/publish.py`](tools/publish.py) | Makes the copy of a graph with Weft Outcomes that can be published: checks the private copy, takes out confirmers, confidential outcomes and internal figures (and anything only they led to), refuses figures nobody has decided on or that would still be reachable, and checks the result. |
| [`requirements.txt`](requirements.txt) | The exact library versions the build and tests are checked with. |
| [`releases/`](releases/) | Earlier versions, each kept whole (ontology, shapes, example, competency questions and its page), so their version IRIs keep resolving. |
| [`w3id/`](w3id/) | The redirect rules for w3id.org and how to register them. |

## Checking your own data

```sh
pip install -r requirements.txt
python tools/check.py my-career.ttl
python -m pyshacl -s shapes/weft.shacl.ttl my-career.ttl

# with Weft Outcomes
python tools/check.py --outcomes my-career.ttl my-outcomes.ttl --together
cat my-career.ttl my-outcomes.ttl > both.ttl    # the shapes check outcomes against the career
cat shapes/weft.shacl.ttl shapes/outcomes.shacl.ttl > every.ttl
cat every.ttl shapes/outcomes-private.shacl.ttl > private.ttl
python -m pyshacl -s private.ttl both.ttl                                     # private copy
python tools/publish.py both.ttl --output published.ttl                       # what you publish
# (it runs the published-copy shapes itself; by hand:
#  cat every.ttl shapes/outcomes-public.shacl.ttl > public.ttl
#  python -m pyshacl -s public.ttl published.ttl)
```

The SHACL shapes are the portable rules: any SHACL engine that supports SHACL-SPARQL can check
Weft Outcomes data with them. Validate the data as it is, without inference or the ontology
mixed in (no `-i` or `-e` in pyshacl): those add statements about Weft's own terms, which the
shapes reject because data must not make them. (The tests also check that the example and
every competency question still hold when the data is first expanded with RDFS inference over
both vocabularies.) `tools/check.py` adds readable diagnostics on top. The
competency questions' answers are defined for data that passes both; statuses need the
private copy's shapes too. To publish, let `tools/publish.py` make the published copy. It
checks the private copy first and stops if that fails; refuses figures nobody has decided on
(in any outcome in the graph, which is stricter than competency question 5), kept-back
outcomes whose source highlight still has a figure in it, and kept-back figures something else
still points to; takes out confirmers, confidential outcomes and the figures and highlight
snapshots of internal ones, with what only those led to (cycles included, Weft data never);
and checks
what's left with the published-copy shapes. Read the result before publishing it: a
description or a core highlight can still give a figure away.

## Building the site

```sh
python tools/build.py site    # checks everything, then writes site/
```

On every push to `main`, the [workflow](.github/workflows/pages.yml) runs the same build and
publishes `site/` to GitHub Pages. If a check fails, nothing is published.

## Used by

- [Graph Resume](https://rishirajani.github.io/Graph-Resume/), Rishi Rajani's résumé as an
  interactive knowledge graph ([data](https://rishirajani.github.io/Graph-Resume/resume.ttl)).

Using Weft? Open an issue to be listed, or to suggest a change to the vocabulary.

## Citing

Rishi Rajani (2026). *Weft: a vocabulary for evidence-backed career graphs*, version 1.2.
https://w3id.org/weft/1.2. [doi:10.5281/zenodo.25241786](https://doi.org/10.5281/zenodo.25241786)

To cite Weft without a particular version, use
[doi:10.5281/zenodo.25082986](https://doi.org/10.5281/zenodo.25082986), which always opens the
latest version. From 1.1 on, each GitHub release is archived on [Zenodo](https://zenodo.org/)
with a DOI of its own;
[`CITATION.cff`](CITATION.cff) has the details GitHub shows under "Cite this repository".

To cite Weft Outcomes: Rishi Rajani (2026). *Weft Outcomes*, version 0.3.
https://w3id.org/weft/outcomes/0.3. [doi:10.5281/zenodo.25241786](https://doi.org/10.5281/zenodo.25241786)
(the archived release covers the whole repository, Weft core 1.2 included; Weft Outcomes 0.2 is
[doi:10.5281/zenodo.25088928](https://doi.org/10.5281/zenodo.25088928)).

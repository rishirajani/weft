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
- **Version:** 1.0 (`https://w3id.org/weft/1.0`), see the [changelog](CHANGELOG.md)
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

## Weft Outcomes (draft module)

[Weft Outcomes](https://w3id.org/weft/outcomes) (prefix `wfo:`, version 0.1, draft) adds the
results work led to: who says the result happened, the person's part in it (led, contributed
or supported, through one of their Weft roles or projects), and who confirms or disputes that.
Status (disputed, confirmed, corroborated, stated) is worked out by query, never stored, and a
confirmation of one's own work never counts. In version 0.1 every confirmation is the person's
own report, so the queries return any status but stated as "(claimed)", for example "confirmed
(claimed)". A graph using it names its person with
`ex:profile a schema:ProfilePage ; schema:mainEntity ex:me`. Weft core doesn't need it. Where its terms mean what the
[Open Professional Data Model](https://docs.opdm.org/model/)'s do, it uses OPDM's names.

## What's here

| Path | |
| --- | --- |
| [`ontology/weft.ttl`](ontology/weft.ttl) | The ontology: 2 classes, 22 relations, 4 value properties. |
| [`shapes/weft.shacl.ttl`](shapes/weft.shacl.ttl) | SHACL shapes for Weft data, including a warning for skills nothing backs up. |
| [`examples/jordan.ttl`](examples/jordan.ttl) | The example. |
| [`competency-questions.md`](competency-questions.md) | The questions Weft is built to answer, each with a SPARQL query and its answer on the example. |
| [`ontology/outcomes.ttl`](ontology/outcomes.ttl), [`shapes/outcomes.shacl.ttl`](shapes/outcomes.shacl.ttl), [`shapes/outcomes-private.shacl.ttl`](shapes/outcomes-private.shacl.ttl), [`examples/jordan-outcomes.ttl`](examples/jordan-outcomes.ttl), [`competency-questions-outcomes.md`](competency-questions-outcomes.md) | Weft Outcomes: the module, its shapes (for published data, plus the extra ones for the private copy, which require every confirmer to be named), its example (load it with `jordan.ttl`) and its questions. |
| [`tests/outcomes/`](tests/outcomes/), [`tools/test_outcomes.py`](tools/test_outcomes.py) | Cases Weft Outcomes must catch (and realistic data it must accept), and the test that runs them with the competency questions. |
| [`tools/check.py`](tools/check.py) | Checks that data uses Weft's terms with the right domains and ranges. |
| [`tools/build.py`](tools/build.py) | Runs all checks and builds the website (documentation, Turtle, JSON-LD, RDF/XML, N-Triples, JSON-LD context). |
| [`releases/`](releases/) | Earlier versions, kept so their version IRIs keep resolving. |
| [`w3id/`](w3id/) | The redirect rules for w3id.org and how to register them. |

## Checking your own data

```sh
pip install rdflib pyshacl
python tools/check.py my-career.ttl
python -m pyshacl -s shapes/weft.shacl.ttl my-career.ttl

# with Weft Outcomes
python tools/check.py --outcomes my-career.ttl my-outcomes.ttl --together
cat my-career.ttl my-outcomes.ttl > both.ttl    # the shapes check outcomes against the career
cat shapes/weft.shacl.ttl shapes/outcomes.shacl.ttl > published.ttl
python -m pyshacl -s published.ttl both.ttl                                   # published copy
cat published.ttl shapes/outcomes-private.shacl.ttl > private.ttl
python -m pyshacl -s private.ttl both.ttl                                     # private copy
```

The SHACL shapes are the portable rules: any SHACL engine that supports SHACL-SPARQL can check
Weft Outcomes data with them. Validate the data as it is, without inference or the ontology
mixed in (no `-i` or `-e` in pyshacl): those add statements about Weft's own terms, which the
shapes reject because data must not make them. `tools/check.py` adds readable diagnostics on top. The
competency questions' answers are defined for data that passes both; statuses need the
private copy's shapes too.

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

Rishi Rajani (2026). *Weft: a vocabulary for evidence-backed career graphs*, version 1.0.
https://w3id.org/weft/1.0

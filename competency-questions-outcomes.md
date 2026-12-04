# Competency questions: Weft Outcomes

What [Weft Outcomes](https://github.com/rishirajani/weft/blob/main/ontology/outcomes.ttl) is for, written as the questions a graph described
with it should be able to answer. Each question comes with a SPARQL query and its answer on the
example: Weft core's made-up [Jordan](https://github.com/rishirajani/weft/blob/main/examples/jordan.ttl) together with
[Jordan's outcomes](https://github.com/rishirajani/weft/blob/main/examples/jordan-outcomes.ttl). `python tools/test_outcomes.py` runs every
query below on the example and checks the answers, so this page can't drift from the data.

The queries use these prefixes:

```sparql
PREFIX wfo:    <https://w3id.org/weft/outcomes#>
PREFIX weft:   <https://w3id.org/weft#>
PREFIX schema: <https://schema.org/>
PREFIX skos:   <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd:    <http://www.w3.org/2001/XMLSchema#>
PREFIX ex:     <https://example.org/jordan#>   # the example; use your own
```

Load both example files, and Weft Outcomes itself for the role labels:

```python
import rdflib

g = rdflib.Graph()
for f in ("examples/jordan.ttl", "examples/jordan-outcomes.ttl", "ontology/outcomes.ttl"):
    g.parse(f)
```

Notes that apply throughout:

- Each query is about one person, given explicitly: `VALUES ?p { ex:me }` is Jordan in the
  example. Put the person's own IRI there, or bind `?p` when running the query. A graph can hold
  other people (confirmers, colleagues with their own parts), so the queries don't guess. The
  graph itself names its person for the shapes, with schema.org's own terms:
  `ex:profile a schema:ProfilePage ; schema:mainEntity ex:me`.
- **The answers are defined for conforming graphs**: ones that pass `tools/check.py` and the
  SHACL shapes. The queries don't repeat every rule the shapes check. For statuses, the graph
  also needs to pass the private shapes (`shapes/outcomes-private.shacl.ttl`), which require
  every confirmer to be named: a confirmation by the person themselves is left out by
  comparing names, so without them it can't be.
- In version 0.1 every confirmation in a person-held graph is **claimed**: the person reports
  it, so it is stated by the person. The statuses below say what the person reports others
  said, and the queries return anything other than stated with "(claimed)", for example
  "confirmed (claimed)", so an application can't drop it by accident.
- Status is an evaluation worked out at query time, not something a reasoner infers: adding a
  dispute can turn "confirmed" into "disputed".
- Which standings confirm (manager, client, assessor, organisation) and which only corroborate
  (colleague) is this module's default policy, written into the queries rather than read from
  the data. Data can't change it; it can still state a standing that isn't true, which is why
  every status is claimed.

## Outcomes and contributions

### 1. Which outcomes came from each role or project, and what was the person's part?

Terms: `towards`, `by`, `as`, `through`, `statedBy`

```sparql
SELECT DISTINCT ?item ?outcome ?role ?statedBy WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?c wfo:by ?p ; wfo:towards ?o ; wfo:as ?r ; wfo:through ?i .
  ?i schema:name ?item .
  ?o schema:description ?outcome ; wfo:statedBy ?s .
  ?s schema:name ?statedBy .
  ?r skos:prefLabel ?role .
} ORDER BY ?item
```

On the example: the weekly report replaced by a daily dashboard (Data Analyst, led, stated by
Jordan); the depot rollout (team award, contributed, stated by Lumen Freight); the delivery delay
(delivery delay dashboard, led, stated by Jordan); food waste at the food bank (food bank stock
tracker, supported, stated by Jordan).

### 2. What is the status of each of the person's contributions?

Terms: `about`, `stance`, `standing`, `confirmedBy`

A dispute outweighs any number of confirmations; then a manager, client, assessor or organisation
confirms; then colleagues corroborate; otherwise the contribution is only stated. A confirmation
by the person themselves never counts. Only confirmations about the contribution count here;
one about the outcome says nothing about the person's part (question 3).

```sparql
SELECT DISTINCT ?outcome ?item ?status WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?c wfo:by ?p ; wfo:towards ?o ; wfo:through ?i .
  ?o schema:description ?outcome .
  ?i schema:name ?item .

  BIND (EXISTS {
      ?k a wfo:Confirmation ; wfo:about ?c ; wfo:stance wfo:stance-disputes .
      FILTER NOT EXISTS { ?k wfo:confirmedBy ?p }
    } AS ?disputed)
  BIND (EXISTS {
      ?k a wfo:Confirmation ; wfo:about ?c ; wfo:stance wfo:stance-confirms ; wfo:standing ?s .
      VALUES ?s { wfo:standing-manager wfo:standing-client wfo:standing-assessor wfo:standing-organisation }
      FILTER NOT EXISTS { ?k wfo:confirmedBy ?p }
    } AS ?confirmed)
  BIND (EXISTS {
      ?k a wfo:Confirmation ; wfo:about ?c ; wfo:stance wfo:stance-confirms ; wfo:standing wfo:standing-colleague .
      FILTER NOT EXISTS { ?k wfo:confirmedBy ?p }
    } AS ?corroborated)

  # every confirmation in version 0.1 is the person's own report, so the status says so
  BIND (IF(?disputed, "disputed (claimed)",
        IF(?confirmed, "confirmed (claimed)",
        IF(?corroborated, "corroborated (claimed)", "stated"))) AS ?status)
} ORDER BY ?outcome
```

On the example: Jordan's part in the delivery delay is confirmed (by a manager); the depot
rollout is confirmed (by Lumen as an organisation); the weekly report is corroborated (by a
colleague); food waste at the food bank is stated. All but the last are shown with "(claimed)".
The colleague's dispute of the delivery figure doesn't count here: it is about the outcome.

### 3. What is the status of each outcome the person states?

Terms: `about`, `stance`, `standing`, `confirmedBy`

The same order, for confirmations about the outcome itself: whether the result happened as
stated, figure included. The person's own outcome can't be confirmed by the person.

```sparql
SELECT DISTINCT ?outcome ?status WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?o a wfo:Outcome ; wfo:statedBy ?p ; schema:description ?outcome .

  BIND (EXISTS {
      ?k a wfo:Confirmation ; wfo:about ?o ; wfo:stance wfo:stance-disputes .
      FILTER NOT EXISTS { ?k wfo:confirmedBy ?x . ?cx wfo:towards ?o ; wfo:by ?x }
    } AS ?disputed)
  BIND (EXISTS {
      ?k a wfo:Confirmation ; wfo:about ?o ; wfo:stance wfo:stance-confirms ; wfo:standing ?s .
      VALUES ?s { wfo:standing-manager wfo:standing-client wfo:standing-assessor wfo:standing-organisation }
      FILTER NOT EXISTS { ?k wfo:confirmedBy ?x . ?cx wfo:towards ?o ; wfo:by ?x }
    } AS ?confirmed)
  BIND (EXISTS {
      ?k a wfo:Confirmation ; wfo:about ?o ; wfo:stance wfo:stance-confirms ; wfo:standing wfo:standing-colleague .
      FILTER NOT EXISTS { ?k wfo:confirmedBy ?x . ?cx wfo:towards ?o ; wfo:by ?x }
    } AS ?corroborated)

  # every confirmation in version 0.1 is the person's own report, so the status says so
  BIND (IF(?disputed, "disputed (claimed)",
        IF(?confirmed, "confirmed (claimed)",
        IF(?corroborated, "corroborated (claimed)", "stated"))) AS ?status)
} ORDER BY ?outcome
```

On the example: Jordan's 18% delivery figure is disputed (claimed) by a colleague, while
Jordan's part in it is confirmed (question 2): Jordan led the work, but how big the result was
is contested. The weekly report and the food bank are stated. Confirmations don't carry across
`sameResultAs`: Lumen's published 12% would get its own status from confirmations about it.

## Figures

### 4. Where does the person's figure differ from the organisation's published one?

Terms: `sameResultAs`, `measure`, `publishedIn`, `statedBy`

```sparql
SELECT DISTINCT ?outcome ?mine ?theirs ?org ?report WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?a wfo:sameResultAs|^wfo:sameResultAs ?b .
  ?a wfo:statedBy ?p ; schema:description ?outcome ; wfo:measure ?m1 .
  ?b wfo:statedBy ?o ; wfo:publishedIn ?r ; wfo:measure ?m2 .
  ?o a schema:Organization .
  OPTIONAL { ?o schema:name ?orgName }  OPTIONAL { ?r schema:name ?reportName }
  BIND (COALESCE(?orgName, STR(?o)) AS ?org)  BIND (COALESCE(?reportName, STR(?r)) AS ?report)
  ?m1 schema:unitCode ?unit .
  ?m2 schema:unitCode ?unit .          # only figures in the same unit are compared

  OPTIONAL { ?m1 schema:value ?v1 }  OPTIONAL { ?m1 schema:minValue ?lo1 }  OPTIONAL { ?m1 schema:maxValue ?hi1 }
  OPTIONAL { ?m2 schema:value ?v2 }  OPTIONAL { ?m2 schema:minValue ?lo2 }  OPTIONAL { ?m2 schema:maxValue ?hi2 }
  BIND (xsd:decimal(COALESCE(?v1, ?lo1)) AS ?low1)   BIND (xsd:decimal(COALESCE(?v1, ?hi1)) AS ?high1)
  BIND (xsd:decimal(COALESCE(?v2, ?lo2)) AS ?low2)   BIND (xsd:decimal(COALESCE(?v2, ?hi2)) AS ?high2)
  BIND (IF(BOUND(?v1), STR(?v1), IF(BOUND(?lo1) && BOUND(?hi1), CONCAT(STR(?lo1), " to ", STR(?hi1)),
        IF(BOUND(?lo1), CONCAT("at least ", STR(?lo1)), CONCAT("at most ", STR(?hi1))))) AS ?mine)
  BIND (IF(BOUND(?v2), STR(?v2), IF(BOUND(?lo2) && BOUND(?hi2), CONCAT(STR(?lo2), " to ", STR(?hi2)),
        IF(BOUND(?lo2), CONCAT("at least ", STR(?lo2)), CONCAT("at most ", STR(?hi2))))) AS ?theirs)

  # the two figures (or ranges) don't overlap; an open-ended range has no upper bound
  FILTER ((BOUND(?high1) && ?low2 > ?high1) || (BOUND(?high2) && ?low1 > ?high2))
}
```

On the example: the delivery delay, 18% stated by Jordan against 12% in Lumen Freight's annual
report 2024. The path `wfo:sameResultAs|^wfo:sameResultAs` finds the pair whichever side states
the link, without a reasoner. The same figure written as 40 and 40.0 isn't listed, and figures in
different units aren't compared.

### 5. Which of the person's figures need a confidentiality check before publishing?

Terms: `statedBy`, `measure`, `baseline`

Confidentiality clauses usually cover any business figure that isn't public, so every figure only
the person states is listed, and every baseline in the graph, even on an organisation's outcome,
because the graph can't show who added it; only baselines on another person's own outcomes are
left out. A baseline with a percentage reveals an
absolute figure.

```sparql
SELECT DISTINCT ?outcome ?what WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?o schema:description ?outcome .
  { ?o wfo:statedBy ?p ; wfo:measure [] . BIND ("a figure only the person states" AS ?what) }
  UNION
  { ?o wfo:baseline [] .
    BIND ("a baseline, which with a percentage reveals an absolute figure" AS ?what) }
  # leave out another person's own claim: an outcome they state and have a part in
  FILTER NOT EXISTS { ?o wfo:statedBy ?q . ?cq wfo:towards ?o ; wfo:by ?q . FILTER (?q != ?p) }
} ORDER BY ?outcome ?what
```

On the example: the delivery delay (Jordan's 18%), and the food bank, both for its 30% and for
its 120 kg baseline. Lumen Freight's own 12% isn't listed, because Lumen published it.

## Questions Weft Outcomes doesn't answer

- **Whether a figure is true.** Only who says so.
- **Whether two figures measure the same thing.** Two percentages in the same unit can still
  measure different things (a fall in delays, a rise in on-time deliveries). Question 4 compares
  only outcomes someone has linked as the same result; what was measured is in the description.
- **How much each person contributed, in numbers.** Credit is shared by role, never split into
  percentages.
- **Whether a confirmer really said what the person entered.** In version 0.1 that needs to be
  taken on trust; version 0.2 adds signed confirmations, which can be checked.
- **Who confirmed.** Confirmers' names are personal data about someone else; they stay in the
  person's private copy and aren't published. Leaving them out is data minimisation, not
  anonymity: a standing, an employer and a date can still point to one person. And without the
  names, no one outside can check that a confirmation isn't the person's own.

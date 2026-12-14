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
  comparing names, so without them it can't be. Run them on the private copy.
- Every confirmation in a person-held graph is **claimed**: the person reports it, so it is
  stated by the person. The statuses below say what the person reports others
  said, and the queries return anything other than stated with "(claimed)", for example
  "confirmed (claimed)", so an application can't drop it by accident.
- Status is an evaluation worked out at query time, not something a reasoner infers: adding a
  dispute can turn "confirmed" into "disputed".
- A figure is a **level** (`wfo:measure`, with `wfo:baseline` for the level before) or a
  **change** (`wfo:change`, signed: a fall is negative). Queries that compare figures compare
  like with like: a change with a change, a level with a level, in the same unit.
- Each query also returns the IRIs of the statements a row is about (`?o` an outcome, `?c` a
  contribution; `?a` and `?b` the two outcomes in question 4), so two different statements with
  the same description stay two rows: the module deliberately keeps apart different statements
  about one result. An application shows the text and hides the IRIs; the answers below leave
  them out. Names that the shapes don't require (a role's, a project's, an author's) fall back
  to the IRI, so a missing name doesn't drop a row.
- Which standings confirm (manager, client, assessor, organisation) and which only corroborate
  (colleague) is this module's default policy, written into the queries rather than read from
  the data. Data can't change it; it can still state a standing that isn't true, which is why
  every status is claimed.

## Outcomes and contributions

### 1. Which outcomes came from each role or project, and what was the person's part?

Terms: `towards`, `by`, `as`, `through`, `statedBy`

```sparql
SELECT DISTINCT ?c ?o ?item ?outcome ?role ?statedBy WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?c wfo:by ?p ; wfo:towards ?o ; wfo:as ?r ; wfo:through ?i .
  ?o schema:description ?outcome ; wfo:statedBy ?s .
  # names if they're given, otherwise the IRI: the shapes don't require them
  OPTIONAL { ?i schema:name ?iName }  OPTIONAL { ?s schema:name ?sName }
  BIND (COALESCE(?iName, STR(?i)) AS ?item)  BIND (COALESCE(?sName, STR(?s)) AS ?statedBy)
  # the role's label, or its name when the vocabulary isn't loaded
  OPTIONAL { ?r skos:prefLabel ?label . FILTER (LANG(?label) = "en") }
  BIND (COALESCE(?label, STRAFTER(STR(?r), "role-")) AS ?role)
} ORDER BY ?item
```

On the example: the weekly report replaced by a daily dashboard (Data Analyst, led, stated by
Jordan); the depot rollout (team award, contributed, stated by Lumen Freight); the delivery delay
(delivery delay dashboard, led, stated by Jordan); food waste at the food bank (food bank stock
tracker, supported, stated by Jordan); and three as senior analyst: on-time deliveries (led),
routes planned per hour (contributed, stated by both Jordan and Lumen Freight, so it has two
rows) and the penalty rate (supported). An outcome stated by more than one party has a row for
each.

### 2. What is the status of each of the person's contributions?

Terms: `about`, `stance`, `standing`, `confirmedBy`

A dispute outweighs any number of confirmations; then a manager, client, assessor or organisation
confirms; then colleagues corroborate; otherwise the contribution is only stated. A confirmation
by the person themselves never counts. Only confirmations about the contribution count here;
one about the outcome says nothing about the person's part (question 3).

```sparql
SELECT DISTINCT ?o ?c ?outcome ?item ?status WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?c wfo:by ?p ; wfo:towards ?o ; wfo:through ?i .
  ?o schema:description ?outcome .
  OPTIONAL { ?i schema:name ?iName }  BIND (COALESCE(?iName, STR(?i)) AS ?item)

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

  # every confirmation is the person's own report, so the status says so
  BIND (IF(?disputed, "disputed (claimed)",
        IF(?confirmed, "confirmed (claimed)",
        IF(?corroborated, "corroborated (claimed)", "stated"))) AS ?status)
} ORDER BY ?outcome
```

On the example: Jordan's part in the delivery delay is confirmed (by a manager); the depot
rollout is confirmed (by Lumen as an organisation); the weekly report is corroborated (by a
colleague); food waste at the food bank and the three senior-analyst outcomes are stated. All but the last are shown with "(claimed)".
The colleague's dispute of the delivery figure doesn't count here: it is about the outcome.

### 3. What is the status of each outcome the person states?

Terms: `about`, `stance`, `standing`, `confirmedBy`

The same order, for confirmations about the outcome itself: whether the result happened as
stated, figure included. The person's own outcome can't be confirmed by the person.

```sparql
SELECT DISTINCT ?o ?outcome ?status WHERE {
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

  # every confirmation is the person's own report, so the status says so
  BIND (IF(?disputed, "disputed (claimed)",
        IF(?confirmed, "confirmed (claimed)",
        IF(?corroborated, "corroborated (claimed)", "stated"))) AS ?status)
} ORDER BY ?outcome
```

On the example: Jordan's 18% delivery figure is disputed (claimed) by a colleague, while
Jordan's part in it is confirmed (question 2): Jordan led the work, but how big the result was
is contested. The weekly report, the food bank and the three senior-analyst outcomes are
stated; routes planned per hour is listed because Jordan is one of its two authors. Confirmations don't carry across
`sameResultAs`: Lumen's published 12% would get its own status from confirmations about it.

## Figures

### 4. Where does the person's figure differ from one someone else published?

Terms: `sameResultAs`, `measure`, `change`, `qualifier`, `publishedIn`, `statedBy`

An outside party who states an outcome (anyone but the person and its contributors) has
published it: the shapes require `publishedIn`. That can be a company's report, a manager's
post or a client's case study. This lists where such a published figure for the same result
doesn't match the person's. A contributor's own outcome needs no source, so it is compared only if it has one.

```sparql
SELECT DISTINCT ?a ?b ?outcome ?kind ?mine ?theirs ?them ?source WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?a wfo:sameResultAs|^wfo:sameResultAs ?b .
  ?a wfo:statedBy ?p ; schema:description ?outcome .
  ?b wfo:statedBy ?x ; wfo:publishedIn ?r .
  FILTER (?x != ?p && ?a != ?b)
  FILTER NOT EXISTS { ?b wfo:statedBy ?p }   # a result the person co-states isn't someone else's figure
  # the source is credited to the outside author (the shapes allow one), not to a contributor
  # who co-states the outcome; a contributor is credited only when there's no outside author
  FILTER (NOT EXISTS { ?cx wfo:towards ?b ; wfo:by ?x }
          || NOT EXISTS { ?b wfo:statedBy ?out . FILTER (?out != ?p)
                          FILTER NOT EXISTS { ?cy wfo:towards ?b ; wfo:by ?out } })
  OPTIONAL { ?x schema:name ?xName }  OPTIONAL { ?r schema:name ?rName }
  BIND (COALESCE(?xName, STR(?x)) AS ?them)  BIND (COALESCE(?rName, STR(?r)) AS ?source)

  # like with like: a change with a change, a level with a level
  { ?a wfo:change ?m1 . ?b wfo:change ?m2 . BIND ("change" AS ?kind) }
  UNION
  { ?a wfo:measure ?m1 . ?b wfo:measure ?m2 . BIND ("level" AS ?kind) }
  ?m1 schema:unitCode ?unit1 .
  ?m2 schema:unitCode ?unit2 .
  FILTER (STR(?unit1) = STR(?unit2))   # only figures in the same unit are compared

  OPTIONAL { ?m1 schema:value ?v1 }  OPTIONAL { ?m1 schema:minValue ?lo1 }  OPTIONAL { ?m1 schema:maxValue ?hi1 }
  OPTIONAL { ?m2 schema:value ?v2 }  OPTIONAL { ?m2 schema:minValue ?lo2 }  OPTIONAL { ?m2 schema:maxValue ?hi2 }
  # the qualifier counts even when the vocabulary isn't loaded; only its label needs it
  OPTIONAL { ?m1 wfo:qualifier ?q1 OPTIONAL { ?q1 skos:prefLabel ?l1 . FILTER (LANG(?l1) = "en") } }
  OPTIONAL { ?m2 wfo:qualifier ?q2 OPTIONAL { ?q2 skos:prefLabel ?l2 . FILTER (LANG(?l2) = "en") } }
  BIND (COALESCE(?l1, REPLACE(STRAFTER(STR(?q1), "qualifier-"), "-", " ")) AS ?ql1)
  BIND (COALESCE(?l2, REPLACE(STRAFTER(STR(?q2), "qualifier-"), "-", " ")) AS ?ql2)

  # the bounds of each figure. At least and at most are one-sided and follow the sign: "fell by
  # at least 10%" is -10 or lower, "rose by at least 10%" is 10 or higher, "up to 5%" is 5 or less
  BIND (BOUND(?v1) && ((?q1 = wfo:qualifier-at-least && ?v1 >= 0) || (?q1 = wfo:qualifier-at-most && ?v1 < 0)) AS ?noTop1)
  BIND (BOUND(?v1) && ((?q1 = wfo:qualifier-at-most && ?v1 >= 0) || (?q1 = wfo:qualifier-at-least && ?v1 < 0)) AS ?noBottom1)
  BIND (BOUND(?v2) && ((?q2 = wfo:qualifier-at-least && ?v2 >= 0) || (?q2 = wfo:qualifier-at-most && ?v2 < 0)) AS ?noTop2)
  BIND (BOUND(?v2) && ((?q2 = wfo:qualifier-at-most && ?v2 >= 0) || (?q2 = wfo:qualifier-at-least && ?v2 < 0)) AS ?noBottom2)
  BIND (COALESCE(?lo1, IF(COALESCE(?noBottom1, false), ?none, ?v1)) AS ?low1)
  BIND (COALESCE(?hi1, IF(COALESCE(?noTop1, false), ?none, ?v1)) AS ?high1)
  BIND (COALESCE(?lo2, IF(COALESCE(?noBottom2, false), ?none, ?v2)) AS ?low2)
  BIND (COALESCE(?hi2, IF(COALESCE(?noTop2, false), ?none, ?v2)) AS ?high2)

  # the figure as written: "about 3 to 4", "at least 10", "-18"
  BIND (IF(BOUND(?v1), STR(?v1), IF(BOUND(?lo1) && BOUND(?hi1), CONCAT(STR(?lo1), " to ", STR(?hi1)),
        IF(BOUND(?lo1), CONCAT("at least ", STR(?lo1)), CONCAT("at most ", STR(?hi1))))) AS ?f1)
  BIND (IF(BOUND(?v2), STR(?v2), IF(BOUND(?lo2) && BOUND(?hi2), CONCAT(STR(?lo2), " to ", STR(?hi2)),
        IF(BOUND(?lo2), CONCAT("at least ", STR(?lo2)), CONCAT("at most ", STR(?hi2))))) AS ?f2)
  BIND (IF(BOUND(?q1), CONCAT(?ql1, " ", ?f1), ?f1) AS ?mine)
  BIND (IF(BOUND(?q2), CONCAT(?ql2, " ", ?f2), ?f2) AS ?theirs)

  # the two figures (or ranges) don't overlap
  FILTER ((BOUND(?high1) && BOUND(?low2) && xsd:decimal(?low2) > xsd:decimal(?high1))
       || (BOUND(?high2) && BOUND(?low1) && xsd:decimal(?low1) > xsd:decimal(?high2)))
} ORDER BY ?outcome
```

On the example: the delivery delay, a change of -18% stated by Jordan against -12% in Lumen
Freight's annual report 2024. The path `wfo:sameResultAs|^wfo:sameResultAs` finds the pair
whichever side states the link, without a reasoner. A result
with several sources has a row for each; the graph doesn't say which source each author
published in, so with a contributor co-stating it, every source is credited to the outside
author. The same figure written as 40 and 40.0 isn't
listed, figures in different units aren't compared, nor is a level with a change. "About" is
shown but doesn't widen a figure: about 18 and about 17 are listed as different, and the reader
judges. The question can only find what someone else has published: for most people's work,
nobody has, and it returns nothing.

### 5. Which of the person's figures still need a confidentiality decision?

Terms: `statedBy`, `measure`, `change`, `baseline`, `visibility`, `publishedIn`

Confidentiality clauses usually cover any business figure that isn't public. An outcome whose
visibility the person has decided (public, internal or confidential) isn't listed; of the rest,
every figure the person states that hasn't been published is listed, and every baseline in an
absolute unit, even on someone else's outcome, because the graph can't show who added it. A
baseline in kilograms, a count or money, with a percentage change, reveals an absolute figure; a
baseline that is itself a rate (percent, percentage points, basis points) or a multiplier
doesn't. Only another person's own outcomes are left out, unless the person states them too.

```sparql
SELECT DISTINCT ?o ?outcome ?what WHERE {
  VALUES ?p { ex:me }    # the person whose graph it is
  ?o schema:description ?outcome .
  FILTER NOT EXISTS { ?o wfo:visibility ?decided }
  { ?o wfo:statedBy ?p ; wfo:measure|wfo:change [] .
    FILTER NOT EXISTS { ?o wfo:publishedIn ?source }
    BIND ("a figure the person states that nobody has published" AS ?what) }
  UNION
  { ?o wfo:baseline/schema:unitCode ?unit .
    FILTER (STR(?unit) NOT IN ("P1", STR(wfo:unit-percentage-point), STR(wfo:unit-basis-point), STR(wfo:unit-times)))
    BIND ("a baseline in an absolute unit, which with a percentage reveals an absolute figure" AS ?what) }
  # leave out another person's own claim: an outcome they state and have a part in, unless
  # the person states it too
  FILTER NOT EXISTS { ?o wfo:statedBy ?q . ?cq wfo:towards ?o ; wfo:by ?q . FILTER (?q != ?p)
                      FILTER NOT EXISTS { ?o wfo:statedBy ?p } }
} ORDER BY ?outcome ?what
```

On the example: only the food bank, both for its 30% and for its 120 kg baseline. Jordan has
decided on the delivery delay (public), on-time deliveries (internal), routes (public) and the
penalty rate (confidential), and Lumen Freight's 12% isn't listed, because Lumen published it.
The penalty rate's 2.5% baseline is a rate, so it would not have been listed for its baseline
either.

This question is about the person's own decisions. Publishing is stricter, because the
published copy carries every figure in the graph: `tools/publish.py` refuses any outcome with no
visibility decision that has a figure nobody published or an absolute baseline, **another
person's own outcome included** (in a graph where a colleague states a result Jordan helped
with, the colleague's figure is published too, so Jordan has to decide on it). The public
shapes' warning covers the same outcomes as the tool. So an outcome can be missing here and
still stop publishing.

To publish, run `tools/publish.py` on the private copy. It first checks the private copy with
the checker and the core, Outcomes and private shapes, and stops if it fails them. It refuses
undecided figures (unless told otherwise), any internal or confidential outcome whose
highlight snapshot still has a figure in it or no longer matches the highlight it came from
while that one has a figure, and any kept-back figure that something else in the graph still
refers to. Then it takes out confidential outcomes (with their contributions and
confirmations), the figures (inferred `wfo:figure` links too) and highlight snapshots of internal
ones, every confirmer link, and what only those led to (a confirmer and anything only the
confirmer pointed to, cycles included), never Weft data or vocabulary terms. It checks the result with
`shapes/outcomes-public.shacl.ttl`.

## Questions Weft Outcomes doesn't answer

- **Whether a figure is true.** Only who says so.
- **Whether two figures measure the same thing.** Two percentages in the same unit can still
  measure different things (a fall in delays, a rise in on-time deliveries). Question 4 compares
  only outcomes someone has linked as the same result; what was measured is in the description.
- **How much each person contributed, in numbers.** Credit is shared by role, never split into
  percentages.
- **Whether a confirmer really said what the person entered.** That needs to be taken on
  trust; signed confirmations, which can be checked, are planned for a later version.
- **Who could vouch.** A referee who hasn't said anything yet isn't a confirmation; referees
  belong in an application, not in the graph.
- **Whether a figure may be published.** The visibility records the person's decision; the
  person's contracts set what they may publish.
- **Who confirmed.** Confirmers' names are personal data about someone else; they stay in the
  person's private copy and aren't published. Leaving them out is data minimisation, not
  anonymity: a standing, an employer and a date can still point to one person. And without the
  names, no one outside can check that a confirmation isn't the person's own.

# Competency questions

What Weft is for, written as the questions a graph described with Weft should be able to answer.
Each question comes with a SPARQL query and its answer on the [example](examples/jordan.ttl), so
you can check the vocabulary against them, or run them on your own data. `tools/test_core.py`
runs every query on the example and checks the answer given here exactly.

This page is for Weft 1.1. The questions for 1.0 are kept with that version, in
[releases/1.0/competency-questions.md](releases/1.0/competency-questions.md).

The queries use these prefixes:

```sparql
PREFIX weft:   <https://w3id.org/weft#>
PREFIX schema: <https://schema.org/>
PREFIX skos:   <http://www.w3.org/2004/02/skos/core#>
PREFIX ex:     <https://example.org/jordan#>   # the example; use your own
```

Put the prefixes in front of a query and run it in any SPARQL tool, or in Python with
[rdflib](https://rdflib.readthedocs.io/):

```python
import rdflib

PREFIXES = """
PREFIX weft:   <https://w3id.org/weft#>
PREFIX schema: <https://schema.org/>
PREFIX skos:   <http://www.w3.org/2004/02/skos/core#>
PREFIX ex:     <https://example.org/jordan#>
"""
query = """
SELECT ?language ?level WHERE {
  VALUES ?p { ex:me }
  ?p weft:speaks ?l . ?l schema:name ?language .
  OPTIONAL { ?l weft:proficiency ?level }
}
"""
g = rdflib.Graph().parse("examples/jordan.ttl")
for row in g.query(PREFIXES + query):
    print(row)
```

Notes that apply throughout:

- **The person is a parameter.** Every query starts with `VALUES ?p { ex:me }`, the person the
  question is about; put your own person's IRI there. The queries only follow links from that
  person, so a graph that also describes colleagues, referees or anyone else answers for the
  right person.
- **The person's own experience** is everything the person held, studied, holds, built, wrote,
  received or took, a project done as part of one of those, and anything done during a break.
  In SPARQL that is the path
  `(weft:heldRole|weft:workedAs|weft:worksAs|weft:studied|weft:holds|weft:built|weft:wrote|weft:received|weft:took)/(weft:included|^weft:partOf)*`,
  used by the skill questions.
- **Recorded, not verified.** The answers say what the graph records. A skill with evidence is
  traceable to the work behind it; Weft doesn't check that the work happened.
- **Dates** are plain text in `YYYY`, `YYYY-MM` or `YYYY-MM-DD` form (the SHACL shapes check the
  format, not that a date is right), so they sort correctly as text.

## Roles and career path

### 1. What roles does the person hold now, and which have ended?

Terms: `worksAs`, `workedAs`, `at`

```sparql
SELECT ?roleName ?org ?status ?start ?end WHERE {
  VALUES ?p { ex:me }
  { ?p weft:worksAs ?role . BIND("current" AS ?status) }
  UNION
  { ?p weft:workedAs ?role . BIND("ended" AS ?status) }
  ?role schema:name ?roleName .
  OPTIONAL { ?role weft:at/schema:name ?org }
  OPTIONAL { ?role schema:startDate ?start }
  OPTIONAL { ?role schema:endDate ?end }
} ORDER BY DESC(?start)
```

On the example: Senior Data Analyst at Lumen Freight (current, since 2023-03); Data Analyst at Lumen Freight (ended, 2020-09 to 2023-02).

### 2. Where was each role held?

Terms: `heldRole`, `workedAs`, `worksAs`, `at`

```sparql
SELECT DISTINCT ?roleName ?orgName WHERE {
  VALUES ?p { ex:me }
  ?p weft:heldRole|weft:workedAs|weft:worksAs ?role .
  ?role schema:name ?roleName ; weft:at/schema:name ?orgName .
}
```

On the example: Both roles at Lumen Freight. `heldRole` covers current and finished roles alike; `DISTINCT` keeps a role stated with more than one of the three relations from appearing twice.

### 3. Which roles came from a promotion, and from which earlier role?

Terms: `promotedFrom`

```sparql
SELECT DISTINCT ?roleName ?fromName ?orgName WHERE {
  VALUES ?p { ex:me }
  ?p weft:heldRole|weft:workedAs|weft:worksAs ?role .
  ?role weft:promotedFrom ?from .
  ?role schema:name ?roleName . ?from schema:name ?fromName .
  OPTIONAL { ?role weft:at/schema:name ?orgName }
}
```

On the example: Senior Data Analyst, promoted from Data Analyst, at Lumen Freight.

### 4. Which programme of study led directly to a role?

Terms: `ledTo`

```sparql
SELECT DISTINCT ?studyName ?roleName WHERE {
  VALUES ?p { ex:me }
  ?p weft:studied|weft:holds ?study .
  ?study weft:ledTo ?role .
  ?study schema:name ?studyName . ?role schema:name ?roleName .
}
```

On the example: The Analytics Engineering Certificate led to the Data Analyst role.

### 5. What happened during a gap between roles?

Terms: `took`, `included`

```sparql
SELECT ?breakName ?start ?end ?whatName WHERE {
  VALUES ?p { ex:me }
  ?p weft:took ?brk .
  ?brk schema:name ?breakName .
  OPTIONAL { ?brk schema:startDate ?start }
  OPTIONAL { ?brk schema:endDate ?end }
  OPTIONAL { ?brk weft:included/schema:name ?whatName }
}
```

On the example: A gap year (2015-09 to 2016-09) that included a volunteer food bank stock tracker and the Cloud Data Practitioner certification.

## Education and credentials

### 6. Which degrees or certificates did the person study, and which do they hold?

Terms: `studied`, `holds`, `at`

```sparql
SELECT DISTINCT ?name ?schoolName ?status WHERE {
  VALUES ?p { ex:me }
  ?p weft:studied|weft:holds ?c .
  ?c schema:name ?name .
  OPTIONAL { ?c weft:at/schema:name ?schoolName }
  BIND (IF(EXISTS { ?p weft:holds ?c }, "holds", "studied") AS ?status)
}
```

On the example: Studied: B.Sc. Statistics and the Analytics Engineering Certificate. Holds: Cloud Data Practitioner. Each credential appears once, as held if the person holds it, even when it's also stated as studied. Studying something doesn't claim it was finished or awarded; only `holds` does.

### 7. Which organisations co-ran a programme with the school?

Terms: `runWith`

```sparql
SELECT DISTINCT ?programme ?school ?partner WHERE {
  VALUES ?p { ex:me }
  ?p weft:studied|weft:holds ?c .
  ?c weft:runWith ?o ; schema:name ?programme .
  ?o schema:name ?partner .
  OPTIONAL { ?c weft:at/schema:name ?school }
}
```

On the example: The Analytics Engineering Certificate, run by Example Data Academy with Lumen Freight.

### 8. Which projects were done as part of a degree?

Terms: `partOf`

```sparql
SELECT DISTINCT ?projectName ?degreeName WHERE {
  VALUES ?p { ex:me }
  ?p weft:studied|weft:holds ?degree .
  ?project weft:partOf+ ?degree .
  ?project schema:name ?projectName . ?degree schema:name ?degreeName .
}
```

On the example: The bachelor's thesis on forecasting weekly parcel volumes, part of the B.Sc. Statistics. `partOf+` also finds a chapter that is part of a thesis that is part of a degree.

## Skills and the evidence behind them

### 9. Where does the person's own experience record each skill as used?

Terms: `used`, and the path to the person's own items

```sparql
SELECT ?skillName (GROUP_CONCAT(DISTINCT ?whereName; separator=", ") AS ?usedIn) WHERE {
  VALUES ?p { ex:me }
  ?p (weft:heldRole|weft:workedAs|weft:worksAs|weft:studied|weft:holds|weft:built|weft:wrote|weft:received|weft:took)/(weft:included|^weft:partOf)* ?where .
  ?where weft:used ?skill .
  ?skill schema:name ?skillName . ?where schema:name ?whereName .
} GROUP BY ?skill ?skillName ORDER BY ?skillName
```

On the example: Six skills, for example SQL in both roles and the delivery delay dashboard, and dbt in the senior role, the dashboard and the team award. Only items that belong to the person count: their roles, studies, credentials, projects, publications, awards and breaks, a project done as part of one of them, and anything done during a break. (The order of the places within a row isn't fixed.)

### 10. Which skills are recorded only as taught, never as used?

Terms: `trainedIn`, `used`

```sparql
SELECT DISTINCT ?skillName ?courseName WHERE {
  VALUES ?p { ex:me }
  ?p weft:studied|weft:holds ?course .
  ?course weft:trainedIn ?skill .
  ?skill schema:name ?skillName . ?course schema:name ?courseName .
  FILTER NOT EXISTS { ?p (weft:heldRole|weft:workedAs|weft:worksAs|weft:studied|weft:holds|weft:built|weft:wrote|weft:received|weft:took)/(weft:included|^weft:partOf)* ?w . ?w weft:used ?skill }
} ORDER BY ?skillName
```

On the example: None: every skill taught in the example is also recorded as used somewhere. On a real graph, this finds skills that rest on coursework alone, as far as the graph records.

### 11. Which certifications are evidence of which skills?

Terms: `shows`

```sparql
SELECT DISTINCT ?certName ?skillName WHERE {
  VALUES ?p { ex:me }
  ?p weft:holds ?cert .
  ?cert weft:shows ?skill .
  ?cert schema:name ?certName . ?skill schema:name ?skillName .
}
```

On the example: Cloud Data Practitioner is evidence of SQL. Only a certification the person holds counts; one still being studied (`weft:studied`) isn't certification evidence yet, though questions 6 and 14 still count it as something the person is working on. (Weft 1.1 counted studied ones too.)

### 12. Which skills in the person's skill areas have no recorded evidence in their own experience?

Terms: `focusOn`, `inGroup`, `used`, `trainedIn`, `shows`

```sparql
SELECT DISTINCT ?skill ?skillName WHERE {
  VALUES ?p { ex:me }
  ?p weft:focusOn ?area .
  ?skill weft:inGroup ?area ; schema:name ?skillName .
  FILTER NOT EXISTS { ?p (weft:heldRole|weft:workedAs|weft:worksAs|weft:studied|weft:holds|weft:built|weft:wrote|weft:received|weft:took)/(weft:included|^weft:partOf)* ?x . ?x weft:used|weft:trainedIn|weft:shows ?skill }
} ORDER BY ?skillName
```

On the example: None, and that's the expected answer. The SHACL shapes warn about any skill that would appear here. A certification still being studied counts here as training towards the skill, though question 11 doesn't count it as certification evidence. A skill in two of the person's areas is listed once. "No recorded evidence" means the graph doesn't link it to anything the person did, not that the person lacks the skill.

### 13. Which skill areas does the person focus on, and which skills fall under each?

Terms: `focusOn`, `inGroup`

```sparql
SELECT ?areaName (COUNT(DISTINCT ?skill) AS ?skills) (GROUP_CONCAT(DISTINCT ?skillName; separator=", ") AS ?list) WHERE {
  VALUES ?p { ex:me }
  ?p weft:focusOn ?area . ?area schema:name ?areaName .
  OPTIONAL { ?skill weft:inGroup ?area ; schema:name ?skillName }
} GROUP BY ?area ?areaName ORDER BY DESC(?skills) ?areaName
```

On the example: Data engineering, 4 skills (SQL, dbt, Python, Spreadsheets), and Statistics, 1 (Statistical modelling). Areas are grouped by the area itself, so two areas with the same name stay apart, and each skill counts once. (The order of the skills within a row isn't fixed.)

### 14. For each skill, what is the earliest dated experience that records it, and in how many of the person's experiences is it recorded?

Terms: `used`, `trainedIn`, `shows`, `schema:startDate`

```sparql
SELECT ?skillName (IF(?first = "~", "no date", ?first) AS ?earliest) ?places WHERE {
  { SELECT ?skill ?skillName (MIN(?date) AS ?first) (COUNT(DISTINCT ?where) AS ?places) WHERE {
      VALUES ?p { ex:me }
      ?p (weft:heldRole|weft:workedAs|weft:worksAs|weft:studied|weft:holds|weft:built|weft:wrote|weft:received|weft:took)/(weft:included|^weft:partOf)* ?where .
      ?where weft:used|weft:trainedIn|weft:shows ?skill .
      ?skill schema:name ?skillName .
      OPTIONAL { ?where schema:startDate ?start }
      BIND (COALESCE(STR(?start), "~") AS ?date)   # "~" sorts after every date
    } GROUP BY ?skill ?skillName }
} ORDER BY ?first ?skillName
```

On the example: Spreadsheets first, from 2015-09 (the gap year), in 2 places; SQL from 2016-05 (the Cloud Data Practitioner certification), in 5; dbt last, from 2023-03, in 3. The date is the earliest start date among the experiences that record the skill, not when the person first learned it; experiences without a date still count as places, and a skill recorded only in undated ones shows "no date".

### 15. Which of the person's skills match a Wikidata or ESCO concept?

Terms: `skos:exactMatch`, `skos:closeMatch`

```sparql
SELECT DISTINCT ?skillName ?match ?how WHERE {
  VALUES ?p { ex:me }
  ?p (weft:heldRole|weft:workedAs|weft:worksAs|weft:studied|weft:holds|weft:built|weft:wrote|weft:received|weft:took)/(weft:included|^weft:partOf)* ?where .
  ?where weft:used|weft:trainedIn|weft:shows ?skill .
  ?skill schema:name ?skillName .
  { ?skill skos:exactMatch ?match . BIND("exact" AS ?how) }
  UNION
  { ?skill skos:closeMatch ?match . BIND("close" AS ?how) }
} ORDER BY ?skillName
```

On the example: Python and SQL match Wikidata exactly; Statistical modelling is a close match.

## Languages, awards and work

### 16. Which languages does the person speak, and at what level?

Terms: `speaks`, `proficiency`

```sparql
SELECT ?language ?level WHERE {
  VALUES ?p { ex:me }
  ?p weft:speaks ?l . ?l schema:name ?language .
  OPTIONAL { ?l weft:proficiency ?level }
}
```

On the example: English (Native) and German (B2). Each language node belongs to the person: a second person in the same graph has their own node for English, with their own level.

### 17. Which awards came from which organisation, and for which skills?

Terms: `received`, `awardedBy`, `used`

```sparql
SELECT ?awardName ?orgName (GROUP_CONCAT(DISTINCT ?skillName; separator=", ") AS ?skills) WHERE {
  VALUES ?p { ex:me }
  ?p weft:received ?award . ?award schema:name ?awardName .
  OPTIONAL { ?award weft:awardedBy/schema:name ?orgName }
  OPTIONAL { ?award weft:used/schema:name ?skillName }
} GROUP BY ?award ?awardName ?orgName
```

On the example: The team award for the depot analytics rollout, from Lumen Freight, for dbt.

### 18. What did the person build or write, and when?

Terms: `built`, `wrote`

```sparql
SELECT DISTINCT ?what ?how ?date WHERE {
  VALUES ?p { ex:me }
  { ?p weft:built ?w . BIND("built" AS ?how) } UNION { ?p weft:wrote ?w . BIND("wrote" AS ?how) }
  ?w schema:name ?what .
  OPTIONAL { ?w schema:datePublished ?published }
  OPTIONAL { ?w schema:startDate ?start }
  BIND (COALESCE(?published, ?start) AS ?date)
} ORDER BY DESC(?date)
```

On the example: Built the delivery delay dashboard (2023-05); wrote a short note on seasonal parcel forecasts (2021-03). A publication's date is its `schema:datePublished` when given, otherwise its start date.

## Questions Weft doesn't answer

These are left out on purpose, and they mark the edges of the vocabulary. Weft adds a term only
when real data needs it.

- **How good is the person at a skill?** Weft records evidence that a skill was used, taught or
  certified, not a self-rated level. Only languages have a level (`weft:proficiency`).
- **Did it really happen?** A Weft graph is the person's own account. It makes every claim
  traceable, but a claim only the person makes is a soft signal; confirmations by others and
  results others published belong to the [Weft Outcomes](https://w3id.org/weft/outcomes) module.
- **Who can vouch for a claim?** References and referees aren't described.
- **Pay, team size and reporting lines.** Not part of a career graph as Weft sees it.
- **When within a role was a skill used?** `weft:used` links a skill to the whole role, project,
  break or award, not to a period inside it.

If you need one of these, [open an issue](https://github.com/rishirajani/weft/issues) and describe
the data you have.

"""Check Weft and build its website.

    python tools/build.py [out-dir]        (default: site/)

1. Checks the ontology (labels, comments, licence) and the examples (domain, range and
   the SHACL shapes). Stops with exit code 1 if anything fails, so nothing broken is
   published.
2. Writes the site GitHub Pages serves at https://rishirajani.github.io/weft/ and
   https://w3id.org/weft redirects to:
     index.html            documentation of the current version
     weft.ttl .jsonld .rdf .nt
     context.jsonld        a JSON-LD context for writing Weft data as plain JSON
     shapes.ttl            the SHACL shapes
     examples/jordan.ttl   the example
     <version>/...         the same files for each version, with that version's shapes.ttl and
                           examples/jordan.ttl: the current one, and each release kept whole in
                           releases/<version>/ (its ontology, shapes, example, competency questions
                           and the page it was published with)
     outcomes/             the Weft Outcomes module: documentation, outcomes.ttl .jsonld
                           .rdf .nt, shapes.ttl, shapes-private.ttl, shapes-public.ttl (from 0.2), examples/jordan-outcomes.ttl,
                           and the same for each version in outcomes/<version>/ (current, and
                           releases/outcomes/<version>/)
   Weft core is checked by tools/test_core.py and Weft Outcomes by tools/test_outcomes.py
   (example, competency questions and the cases that must fail) before anything is written.
"""
import html
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS, XSD

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check import ONTOLOGY, ONTOLOGY_FILE, OUTCOMES_FILE, ROOT, SCHEMA, WEFT, check, class_options, terms_of  # noqa: E402
import test_core  # noqa: E402
import test_outcomes  # noqa: E402

REPO = "https://github.com/rishirajani/weft"
PAGES = "https://rishirajani.github.io/weft/"
SHAPES_FILE = ROOT / "shapes" / "weft.shacl.ttl"
EXAMPLE_FILE = ROOT / "examples" / "jordan.ttl"
EX = Namespace("https://example.org/jordan#")
WFO = Namespace("https://w3id.org/weft/outcomes#")
OUTCOMES = URIRef("https://w3id.org/weft/outcomes")
OUTCOMES_SHAPES_FILE = ROOT / "shapes" / "outcomes.shacl.ttl"
OUTCOMES_PRIVATE_SHAPES_FILE = ROOT / "shapes" / "outcomes-private.shacl.ttl"
OUTCOMES_EXAMPLE_FILE = ROOT / "examples" / "jordan-outcomes.ttl"
USED_BY = [
    ("Graph Resume", "https://rishirajani.github.io/Graph-Resume/",
     "Rishi Rajani's résumé as an interactive knowledge graph, published as Turtle and JSON-LD.",
     "https://rishirajani.github.io/Graph-Resume/resume.ttl"),
]
# The DOI Zenodo gave each GitHub release (from 1.1 on), shown on that version's page.
DOIS = {"1.1": "10.5281/zenodo.25082987", "1.2": "10.5281/zenodo.25241786"}
OUTCOMES_DOIS = {"0.2": "10.5281/zenodo.25088928", "0.3": "10.5281/zenodo.25241786"}  # Weft Outcomes, per version
CONTEXT_PREFIXES = {"weft": str(WEFT), "schema": str(SCHEMA), "skos": str(SKOS), "xsd": str(XSD)}


# ---------------------------------------------------------------- page style, shared by Weft and its modules
STYLE = """:root { --paper:#EEF1F4; --surface:#fff; --ink:#17202D; --ink-2:#3A4456; --muted:#5F687A; --rule:#D3D9E1; --accent:#0D7776;
  --sans:"Schibsted Grotesk",system-ui,sans-serif; --serif:"Newsreader",Georgia,serif; }
* { box-sizing:border-box }
body { margin:0; background:var(--paper); color:var(--ink); font:16px/1.55 var(--sans) }
main { max-width:880px; margin:0 auto; padding:48px 24px 96px }
a { color:var(--ink); text-underline-offset:3px }
code { font:13.5px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace; background:#E3E8EE; padding:1px 5px; border-radius:4px }
.weave { display:block; width:72px; height:36px; margin:0 0 18px }
h1 { font-size:52px; letter-spacing:-.025em; line-height:1; margin:0 0 8px }
.sub { font:400 22px/1.4 var(--serif); color:var(--ink-2); margin:0 0 28px }
.lede p { font:400 18.5px/1.55 var(--serif); color:var(--ink-2); margin:0 0 12px; max-width:68ch }
h2 { font-size:24px; margin:56px 0 14px; padding-top:12px; border-top:1px solid var(--rule) }
h2 a { text-decoration:none }
.meta { display:grid; grid-template-columns:max-content 1fr; gap:6px 18px; margin:24px 0; font-size:15px }
.meta dt { color:var(--muted) } .meta dd { margin:0; word-break:break-word }
.downloads a { display:inline-block; margin:0 8px 8px 0; padding:6px 14px; border:1px solid var(--rule); border-radius:999px; background:var(--surface); text-decoration:none; font-size:14.5px }
.downloads a:hover { border-color:var(--ink) }
.banner { background:#FFF6CC; border:1px solid #E9D77A; border-radius:10px; padding:10px 14px }
table { width:100%; border-collapse:collapse; font-size:15px; background:var(--surface); border:1px solid var(--rule); border-radius:10px; overflow:hidden }
th, td { text-align:left; padding:8px 12px; border-top:1px solid var(--rule); vertical-align:top }
th { font-size:13px; color:var(--muted); font-weight:600; border-top:0; background:#F6F8FA }
.term { background:var(--surface); border:1px solid var(--rule); border-radius:12px; padding:18px 20px 14px; margin:14px 0; scroll-margin-top:16px }
.term:target { outline:3px solid #F6DE3D; outline-offset:2px }
.term h3 { margin:0; font-size:20px; display:flex; gap:10px; align-items:baseline; flex-wrap:wrap }
.term h3 .anchor { text-decoration:none }
.curie { font-size:13px }
.def { font:400 17px/1.5 var(--serif); color:var(--ink-2); margin:8px 0 12px }
.term dl { display:grid; grid-template-columns:120px 1fr; gap:4px 14px; margin:0; font-size:14.5px }
.term dt { color:var(--muted) } .term dd { margin:0; word-break:break-word }
.ex { margin:10px 0 0; padding:10px 14px; list-style:none; background:#F6F8FA; border-radius:8px; font-size:14.5px }
.ex li { margin:2px 0 } .ex .rel { color:var(--muted); font-style:italic; margin:0 4px }
.note { margin:10px 0 0; font-size:14.5px; color:var(--muted) }
.related { display:grid; gap:12px }
.related div { background:var(--surface); border:1px solid var(--rule); border-radius:12px; padding:14px 18px }
.related h3 { margin:0 0 4px; font-size:17px }
.related p { margin:0; font-size:15px; color:var(--ink-2) }
pre { background:var(--surface); border:1px solid var(--rule); border-radius:10px; padding:14px 16px; overflow:auto; font-size:13px }
pre code { background:none; padding:0 }
ul.plain { padding-left:20px }
footer { margin-top:64px; color:var(--muted); font-size:14px }
@media (max-width:640px) { h1 { font-size:38px } .term dl, .meta { grid-template-columns:1fr } .term dt, .meta dt { margin-top:6px } }
"""


# ---------------------------------------------------------------- shapes
def run_shapes(data, shapes):
    try:
        from pyshacl import validate
    except ImportError:
        print("pyshacl isn't installed; skipping the SHACL check (pip install pyshacl).")
        return True, []
    conforms, report, text = validate(data, shacl_graph=shapes, ont_graph=None, advanced=True, allow_warnings=True)
    SH = Namespace("http://www.w3.org/ns/shacl#")
    warnings = []
    for r in report.subjects(SH.resultSeverity, SH.Warning):
        node = report.value(r, SH.focusNode)
        warnings.append(f"{data.value(node, SCHEMA.name) or node}: {report.value(r, SH.resultMessage)}")
    if not conforms:
        print(text)
    return conforms, sorted(warnings)


# ---------------------------------------------------------------- JSON-LD context
def context(vocab):
    ctx = {"@version": 1.1, **CONTEXT_PREFIXES}
    for t in sorted(terms_of(vocab)):
        local = t[len(WEFT):]
        if (t, RDF.type, OWL.ObjectProperty) in vocab:
            ctx[local] = {"@id": f"weft:{local}", "@type": "@id"}
        elif (t, RDF.type, OWL.DatatypeProperty) in vocab:
            ctx[local] = {"@id": f"weft:{local}"}
        else:
            ctx[local] = f"weft:{local}"
    # the schema.org terms Weft data uses most, so a plain JSON document reads naturally
    for name in ("name", "description", "startDate", "endDate", "url", "author"):
        ctx[name] = {"@id": f"schema:{name}", **({"@type": "@id"} if name in ("url", "author") else {})}
    for cls in ("Person", "Organization", "CollegeOrUniversity", "OrganizationRole", "EducationalOccupationalCredential",
                "CreativeWork", "ScholarlyArticle", "Language", "DefinedTerm", "DefinedTermSet"):
        ctx[cls] = f"schema:{cls}"
    ctx["exactMatch"] = {"@id": "skos:exactMatch", "@type": "@id"}
    ctx["closeMatch"] = {"@id": "skos:closeMatch", "@type": "@id"}
    ctx["id"] = "@id"
    ctx["type"] = "@type"
    return {"@context": ctx}


# ---------------------------------------------------------------- documentation
def docs(vocab, example, version_dir=None):
    """The documentation page. version_dir is set for the copy inside <version>/."""
    e = html.escape
    up = "../" if version_dir else ""
    lit = lambda s, p: str(vocab.value(s, p) or "")
    names = {s: str(o) for s, o in example.subject_objects(SCHEMA.name)}

    def short(x):
        s = str(x)
        for p, ns in (("weft", str(WEFT)), ("schema", str(SCHEMA)), ("xsd", str(XSD)), ("skos", str(SKOS)), ("rdf", str(RDF))):
            if s.startswith(ns):
                return f"{p}:{s[len(ns):]}"
        return s

    def ref(x):
        if isinstance(x, BNode):
            inv = vocab.value(x, OWL.inverseOf)
            if inv is not None:  # an anonymous inverse, as in weft:wrote ⊑ inverse of schema:author
                return f"the inverse of {ref(inv)}"
            return " or ".join(ref(o) for o in class_options(x, vocab))
        s = str(x)
        if s.startswith(str(WEFT)):
            return f'<a href="#{e(s[len(str(WEFT)):])}"><code>{e(short(x))}</code></a>'
        if s.startswith("http"):
            return f'<a href="{e(s)}"><code>{e(short(x))}</code></a>'
        return f"<code>{e(short(x))}</code>"

    def node(n):
        return f"<span class='n'>{e(names.get(n, short(n)))}</span>"

    usage = Counter(p for p in example.predicates() if str(p).startswith(str(WEFT)))
    class_usage = Counter(o for o in example.objects(None, RDF.type))
    labels = {t: lit(t, RDFS.label) for t in terms_of(vocab)}

    def term_block(t, kind):
        local = str(t)[len(str(WEFT)):]
        rows = [("IRI", f"<code>{e(str(t))}</code>")]
        for p, name in ((RDFS.domain, "From"), (RDFS.range, "To")):
            v = vocab.value(t, p)
            if v is not None:
                rows.append((name, ref(v)))
        for p, name in ((RDFS.subClassOf, "Subclass of"), (RDFS.subPropertyOf, "Narrower than"), (OWL.inverseOf, "Inverse of")):
            vs = list(vocab.objects(t, p))
            if vs:
                rows.append((name, ", ".join(ref(v) for v in vs)))
        narrower = sorted(s for s in vocab.subjects(RDFS.subPropertyOf, t))
        if narrower:
            rows.append(("Broader than", ", ".join(ref(v) for v in narrower)))
        sees = list(vocab.objects(t, RDFS.seeAlso))
        if sees:
            rows.append(("Compare", ", ".join(ref(v) for v in sees)))
        examples = ""
        if kind == "class" and class_usage[t]:
            ex = sorted(example.subjects(RDF.type, t))[:2]
            examples = "<ul class='ex'>" + "".join(f"<li>{node(s)} <span class='rel'>is a</span> {e(labels[t])}</li>" for s in ex) + "</ul>"
        elif kind == "object" and usage[t]:
            ex = sorted(example.subject_objects(t))[:3]
            examples = "<ul class='ex'>" + "".join(f"<li>{node(s)} <span class='rel'>{e(labels[t])}</span> {node(o)}</li>" for s, o in ex) + "</ul>"
        elif kind == "data" and usage[t]:
            s, o = sorted(example.subject_objects(t))[0]
            val = str(o) if len(str(o)) < 90 else str(o)[:88] + "…"
            examples = f"<ul class='ex'><li>{node(s)} <span class='rel'>{e(labels[t])}</span> “{e(val)}”</li></ul>"
        elif kind == "object":
            subs = [s for s in narrower if usage[s]]
            if subs:
                examples = f"<p class='note'>Usually stated through {', '.join(ref(s) for s in subs)}.</p>"
        return f"""<section class="term" id="{e(local)}">
  <h3><a class="anchor" href="#{e(local)}">{e(labels[t])}</a> <code class="curie">weft:{e(local)}</code></h3>
  <p class="def">{e(lit(t, RDFS.comment))}</p>
  <dl>{''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in rows)}</dl>
  {examples}
</section>"""

    order = {s: i for i, s in enumerate(s for s, p, o in vocab.triples((None, RDF.type, None)))}
    pick = lambda kind: sorted((s for s in vocab.subjects(RDF.type, kind) if str(s).startswith(str(WEFT))), key=lambda s: order.get(s, 0))
    classes, objects, datas = pick(OWL.Class), pick(OWL.ObjectProperty), pick(OWL.DatatypeProperty)

    def overview_row(t):
        d, r = vocab.value(t, RDFS.domain), vocab.value(t, RDFS.range)
        return f"<tr><td>{ref(d) if d is not None else '—'}</td><td><a href='#{e(str(t)[len(str(WEFT)):])}'>{e(labels[t])}</a></td><td>{ref(r) if r is not None else '—'}</td></tr>"

    jsonld = vocab.serialize(format="json-ld", context={"weft": str(WEFT), "owl": str(OWL), "rdfs": str(RDFS), "schema": str(SCHEMA), "xsd": str(XSD), "dcterms": str(DCTERMS)}, indent=1)
    version = lit(ONTOLOGY, OWL.versionInfo)
    version_iri = lit(ONTOLOGY, OWL.versionIRI)
    issued = lit(ONTOLOGY, DCTERMS.modified) or lit(ONTOLOGY, DCTERMS.issued)  # when this version came out
    doi = DOIS.get(lit(ONTOLOGY, OWL.versionInfo), "")
    doi_link = f' · DOI <a href="https://doi.org/{e(doi)}">{e(doi)}</a>' if doi else ""
    creator = lit(ONTOLOGY, DCTERMS.creator)
    title = lit(ONTOLOGY, DCTERMS.title)
    description = "".join(f"<p>{e(' '.join(par.split()))}</p>" for par in lit(ONTOLOGY, DCTERMS.description).split("\n\n"))
    year = issued[:4]
    used_by = "".join(f'<li><a href="{e(u)}">{e(n)}</a>: {e(d)} <a href="{e(data)}">Data (Turtle)</a></li>' for n, u, d, data in USED_BY)
    this_version = (f'<p class="banner">This is version {e(version)}. <a href="../">The current version</a> may be newer.</p>' if version_dir else "")
    snippet_ttl = """@prefix weft:   <https://w3id.org/weft#> .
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

ex:o-lumen a schema:Organization ; schema:name "Lumen Freight" .
ex:s-sql a schema:DefinedTerm ; schema:name "SQL" ."""
    snippet_json = json.dumps({
        "@context": "https://w3id.org/weft/context.jsonld",
        "id": "https://example.org/jordan#me", "type": "Person", "name": "Jordan Example",
        "worksAs": {"id": "https://example.org/jordan#r-senior", "type": "OrganizationRole", "name": "Senior Data Analyst",
                    "startDate": "2023-03",
                    "at": {"id": "https://example.org/jordan#o-lumen", "type": "Organization", "name": "Lumen Freight"},
                    "used": [{"id": "https://example.org/jordan#s-sql", "type": "DefinedTerm", "name": "SQL"}]},
    }, indent=2, ensure_ascii=False)
    query = """PREFIX weft:   <https://w3id.org/weft#>
PREFIX schema: <https://schema.org/>

# Which roles, projects and courses back each skill?
SELECT ?skill ?evidence WHERE {
  ?x weft:used|weft:trainedIn|weft:shows ?s .
  ?s schema:name ?skill .
  ?x schema:name ?evidence .
} ORDER BY ?skill"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}: a vocabulary for evidence-backed career graphs</title>
<meta name="description" content="Weft is an open OWL vocabulary, built on schema.org, for describing a career as a graph in which every skill links to the roles, projects and courses that show it.">
<link rel="canonical" href="{e(version_iri if version_dir else str(ONTOLOGY))}">
<link rel="alternate" type="text/turtle" href="weft.ttl">
<link rel="alternate" type="application/ld+json" href="weft.jsonld">
<link rel="alternate" type="application/rdf+xml" href="weft.rdf">
<link rel="license" href="https://creativecommons.org/licenses/by/4.0/">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Newsreader:opsz,wght@6..72,300..600&display=swap" rel="stylesheet">
<script type="application/ld+json">
{jsonld}
</script>
<style>
{STYLE}</style>
</head>
<body>
<main>
{this_version}
<svg class="weave" viewBox="0 0 72 36" aria-hidden="true">
  <g stroke="#17202D" stroke-width="3" stroke-linecap="round" fill="none">
    <path d="M10 3v30M26 3v30M42 3v30M58 3v30" opacity=".35"/>
  </g>
  <path d="M3 12 C 10 7, 10 7, 18 12 S 26 17, 34 12 S 42 7, 50 12 S 58 17, 69 12" stroke="#0D7776" stroke-width="3.2" fill="none" stroke-linecap="round"/>
  <path d="M3 24 C 10 29, 10 29, 18 24 S 26 19, 34 24 S 42 29, 50 24 S 58 19, 69 24" stroke="#A1275D" stroke-width="3.2" fill="none" stroke-linecap="round"/>
</svg>
<h1>{e(title)}</h1>
<p class="sub">A vocabulary for evidence-backed career graphs.</p>
<div class="lede">{description}
<p>The name comes from weaving: the warp is the timeline of roles, studies and projects, and the weft is the skills threaded through them.</p></div>
<dl class="meta">
  <dt>IRI</dt><dd><code>{e(str(ONTOLOGY))}</code></dd>
  <dt>This version</dt><dd><code>{e(version_iri)}</code> (version {e(version)}, published {e(issued)}){doi_link}</dd>
  <dt>Namespace</dt><dd><code>{e(str(WEFT))}</code>, prefix <code>weft:</code></dd>
  <dt>Author</dt><dd>{e(creator)}</dd>
  <dt>Licence</dt><dd><a href="https://creativecommons.org/licenses/by/4.0/" rel="license">CC BY 4.0</a>: free to use and adapt, including commercially, with credit. Data you describe with Weft is yours.</dd>
  <dt>Terms</dt><dd>{len(classes)} classes, {len(objects)} relations, {len(datas)} value properties</dd>
  <dt>Modules</dt><dd><a href="{up}outcomes/">Weft Outcomes</a> (draft): the results work led to, the person's part in them, and who confirms it</dd>
  <dt>Source</dt><dd><a href="{REPO}">{REPO.replace('https://', '')}</a> · <a href="{REPO}/blob/main/CHANGELOG.md">Changes</a> · <a href="{REPO}/issues">Suggest a change</a></dd>
</dl>
<p class="downloads"><a href="weft.ttl">Turtle</a><a href="weft.jsonld">JSON-LD</a><a href="weft.rdf">RDF/XML</a><a href="weft.nt">N-Triples</a><a href="{up}context.jsonld">JSON-LD context</a><a href="{up}shapes.ttl">SHACL shapes</a><a href="{up}examples/jordan.ttl">Example</a></p>

<h2 id="design"><a href="#design">How it fits together</a></h2>
<div class="lede">
<p>The kinds of things come from <a href="https://schema.org/">schema.org</a>: the person is a <code>schema:Person</code>, each job a <code>schema:OrganizationRole</code>, each degree or certificate a <code>schema:EducationalOccupationalCredential</code>, each project a <code>schema:CreativeWork</code>, each skill a <code>schema:DefinedTerm</code>, grouped into skill areas (<code>schema:DefinedTermSet</code>). Only awards and career breaks needed classes of their own.</p>
<p>The relations are Weft's. schema.org mostly links a person straight to an organisation (<code>schema:worksFor</code>, <code>schema:alumniOf</code>) and lists skills on the person as text. In Weft every job, degree and project is its own node, linked to where it happened and to the skills it <a href="#used">used</a>, <a href="#trainedIn">trained</a> or <a href="#shows">certified</a>. That's the evidence layer: any skill can be traced back to the work behind it, and a skill nothing points to stands out.</p>
<p>Where a Weft relation is a special case of a schema.org property it says so (<code>rdfs:subPropertyOf</code>, <code>owl:inverseOf</code>), so data stays useful to tools that only know schema.org. Skills, languages and tools can be matched to shared concepts in <a href="https://esco.ec.europa.eu/">ESCO</a> or <a href="https://www.wikidata.org/">Wikidata</a> with <code>skos:exactMatch</code> and <code>skos:closeMatch</code>.</p>
</div>

<h2 id="start"><a href="#start">Using it</a></h2>
<p>In Turtle, declare the prefix and describe the career with schema.org types and Weft relations:</p>
<pre><code>{e(snippet_ttl)}</code></pre>
<p>As JSON-LD, the <a href="{up}context.jsonld">context</a> lets you write the same thing as plain JSON:</p>
<pre><code>{e(snippet_json)}</code></pre>
<p>Then ask the graph questions, for example in SPARQL:</p>
<pre><code>{e(query)}</code></pre>
<p>To check data, run <a href="{REPO}/blob/main/tools/check.py"><code>tools/check.py</code></a> from the repository (every relation connects the kinds of things it should) and validate it against the <a href="{up}shapes.ttl">SHACL shapes</a>, which also warn about skills nothing backs up.</p>

<h2 id="overview"><a href="#overview">All relations at a glance</a></h2>
<table><thead><tr><th>From</th><th>Relation</th><th>To</th></tr></thead><tbody>
{''.join(overview_row(t) for t in objects)}
</tbody></table>

<h2 id="classes"><a href="#classes">Classes</a></h2>
{''.join(term_block(t, 'class') for t in classes)}

<h2 id="relations"><a href="#relations">Relations</a></h2>
<p>Examples are from <a href="{up}examples/jordan.ttl">the example</a>, a made-up person.</p>
{''.join(term_block(t, 'object') for t in objects)}

<h2 id="values"><a href="#values">Value properties</a></h2>
{''.join(term_block(t, 'data') for t in datas)}

<h2 id="related"><a href="#related">Related vocabularies</a></h2>
<p>Weft reuses or links to these rather than replacing them.</p>
<div class="related">
<div><h3><a href="https://schema.org/">schema.org</a></h3><p>Weft's base: all of its classes except two are schema.org's, and several relations are declared as special cases of schema.org properties. schema.org can say a person has skills or worked for an organisation, but not which role or project a skill came from.</p></div>
<div><h3><a href="https://esco.ec.europa.eu/">ESCO</a> and <a href="https://www.wikidata.org/">Wikidata</a></h3><p>Shared concepts to map skills, occupations, languages and tools to. ESCO is the EU's multilingual classification of skills, competences and occupations. Weft describes a person's evidence; these say what the skill is.</p></div>
<div><h3><a href="https://europass.europa.eu/en/european-learning-model">European Learning Model</a></h3><p>The European Commission's ontology behind Europass and European Digital Credentials: qualifications, learning outcomes and signed credentials issued by institutions. It covers the issuer's side of learning; Weft covers a person's own account across work and study, and a Weft credential can link to a European Digital Credential.</p></div>
<div><h3><a href="https://www.w3.org/wiki/ResumeRDFOntology">ResumeRDF</a></h3><p>An early RDF vocabulary for CVs (Bojārs and Breslin, 2007), modelling the CV as a document with work-history, education and skill entries. It hasn't been updated in many years. Weft models the career rather than the document, and ties skills to evidence.</p></div>
<div><h3><a href="https://jsonresume.org/">JSON Resume</a> and <a href="https://www.hropenstandards.org/">HR Open Standards</a></h3><p>JSON schemas for CV and recruiting data: JSON Resume for rendering a CV from one file, HR Open (formerly HR-XML) for exchanging candidate and job data between HR systems. Neither is linked data, and skills are lists rather than links to the work that shows them.</p></div>
<div><h3>Commercial skills catalogues</h3><p>Skills taxonomies from vendors such as Lightcast, LinkedIn, Workday and Textkernel describe which skills exist and how they relate, mostly under their own licences. Weft data can map to any of them with SKOS.</p></div>
</div>

<h2 id="used-by"><a href="#used-by">Used by</a></h2>
<ul class="plain">{used_by}</ul>
<p>Using Weft somewhere? <a href="{REPO}/issues">Open an issue</a> to be listed.</p>

<h2 id="cite"><a href="#cite">Citing</a></h2>
<p>{e(creator)} ({e(year)}). <em>Weft: a vocabulary for evidence-backed career graphs</em>, version {e(version)}. <code>{e(version_iri)}</code>{f'. <a href="https://doi.org/{e(doi)}">https://doi.org/{e(doi)}</a>' if doi else ""}</p>

<footer>Generated from <a href="weft.ttl">weft.ttl</a>. Term IRIs such as <code>{e(str(WEFT))}used</code> open their section on this page.<br>
{e(lit(ONTOLOGY, DCTERMS.rights))}</footer>
</main>
</body>
</html>
"""


# ---------------------------------------------------------------- Weft Outcomes
STATUS_ROWS = [
    ("disputed (claimed)", "Someone is reported to dispute it: an unresolved disagreement, not proof that it's false. One dispute outweighs any number of confirmations."),
    ("confirmed (claimed)", "A manager, client, assessor or the organisation is reported to confirm it."),
    ("corroborated (claimed)", "Only colleagues are reported to confirm it."),
    ("stated", "Only the person says so. Still shown, with a stated badge."),
]
SNIPPET = """@prefix wfo:    <https://w3id.org/weft/outcomes#> .
@prefix schema: <https://schema.org/> .
@prefix prov:   <http://www.w3.org/ns/prov#> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .
@prefix ex:     <https://example.org/jordan#> .

# Whose graph it is
ex:profile a schema:ProfilePage ; schema:mainEntity ex:me .

# The result, as Jordan states it
ex:o-delays a wfo:Outcome ;
  schema:description "Average delivery delay fell after the dashboard launched" ;
  wfo:change [ a schema:QuantitativeValue ; schema:value -18 ; schema:unitCode "P1" ] ;   # fell 18%
  schema:startDate "2023-10" ; schema:endDate "2023-12" ;
  wfo:visibility wfo:visibility-public ;   # Jordan decided the figure can be published
  wfo:statedBy ex:me .

# Jordan's part in it, done in one of Jordan's Weft projects
ex:c-delays a wfo:Contribution ;
  wfo:towards ex:o-delays ; wfo:by ex:me ; wfo:as wfo:role-led ;
  wfo:through ex:p-dashboard ; wfo:statedBy ex:me .

# Jordan reports that their manager confirms the part: confirmed (claimed)
ex:k-delays-manager a wfo:Confirmation ;
  wfo:about ex:c-delays ;
  wfo:standing wfo:standing-manager ; wfo:stance wfo:stance-confirms ;
  wfo:confirmedBy ex:x-manager ;        # private copy only
  wfo:statedBy ex:me ;
  prov:generatedAtTime "2024-01-10T10:00:00Z"^^xsd:dateTime ."""


def outcomes_docs(vocab, example, version_dir=None):
    """The Weft Outcomes page. version_dir is set for the copy inside outcomes/<version>/."""
    e = html.escape
    up = "../" if version_dir else ""
    lit = lambda s, p: str(vocab.value(s, p) or "")
    names = {s: str(o) for s, o in example.subject_objects(SCHEMA.name)}
    names.update({s: str(o) for s, o in example.subject_objects(SCHEMA.description)
                  if s not in names and (s, RDF.type, SCHEMA.QuantitativeValue) not in example})
    prefixes = (("wfo", str(WFO)), ("weft", str(WEFT)), ("schema", str(SCHEMA)), ("xsd", str(XSD)),
                ("skos", str(SKOS)), ("prov", "http://www.w3.org/ns/prov#"))

    def short(x):
        s = str(x)
        for p, ns in prefixes:
            if s.startswith(ns):
                return f"{p}:{s[len(ns):]}"
        return s

    def ref(x):
        if isinstance(x, BNode):
            return " or ".join(ref(o) for o in class_options(x, vocab))
        s = str(x)
        if s.startswith(str(WFO)):
            return f'<a href="#{e(s[len(str(WFO)):])}"><code>{e(short(x))}</code></a>'
        if s.startswith(str(WEFT)):
            return f'<a href="{up}../#{e(s[len(str(WEFT)):])}"><code>{e(short(x))}</code></a>'
        if s.startswith("http"):
            return f'<a href="{e(s)}"><code>{e(short(x))}</code></a>'
        return f"<code>{e(short(x))}</code>"

    def cut(text, n=60):
        return text if len(text) <= n else text[:n - 2].rstrip() + "…"

    def name_of(n):
        # contributions and confirmations have no name: label them by what they are about
        if (n, RDF.type, WFO.Contribution) in example:
            o = example.value(n, WFO.towards)
            return f"part in “{cut(names.get(o, short(o)), 48)}”"
        if (n, RDF.type, SCHEMA.QuantitativeValue) in example:
            code = example.value(n, SCHEMA.unitCode)
            unit = ({"P1": "%", "KGM": " kg", "HUR": " h"}.get(str(code), " " + str(code)) if not isinstance(code, URIRef)
                    else {"unit-basis-point": " bp", "unit-percentage-point": " percentage points", "unit-times": "x"}
                    .get(str(code)[len(str(WFO)):], " " + short(code)))
            v, lo, hi = (example.value(n, p) for p in (SCHEMA.value, SCHEMA.minValue, SCHEMA.maxValue))
            amount = f"{v}" if v is not None else f"{lo if lo is not None else '…'} to {hi if hi is not None else '…'}"
            q = example.value(n, WFO.qualifier)
            qual = (str(vocab.value(q, RDFS.label)) + " ") if q is not None else ""
            per = example.value(n, SCHEMA.description)
            return f"{qual}{amount}{unit}" + (f" {per}" if per else "")
        if (n, RDF.type, WFO.Confirmation) in example:
            return f"confirmation of the {name_of(example.value(n, WFO.about))}"
        return cut(names.get(n) or lit(n, RDFS.label) or short(n))

    def node(n):
        return f"<span class='n'>{e(name_of(n))}</span>"

    labels = {t: lit(t, RDFS.label) for t in terms_of(vocab, WFO)}

    def term_block(t, kind):
        local = str(t)[len(str(WFO)):]
        rows = [("IRI", f"<code>{e(str(t))}</code>")]
        for p, name in ((RDFS.domain, "From"), (RDFS.range, "To")):
            v = vocab.value(t, p)
            if v is not None:
                rows.append((name, ref(v)))
        for p, name in ((RDFS.subClassOf, "Subclass of"), (RDFS.subPropertyOf, "Narrower than"),
                        (SKOS.inScheme, "In"), (SKOS.exactMatch, "Same as"), (SKOS.closeMatch, "Close to"),
                        (RDFS.seeAlso, "Compare")):
            vs = sorted(vocab.objects(t, p))
            if vs:
                rows.append((name, ", ".join(ref(v) for v in vs)))
        if (t, RDF.type, OWL.SymmetricProperty) in vocab:
            rows.append(("Symmetric", "yes: stating it one way states it both ways"))
        examples = ""
        if kind == "class":
            ex = sorted(example.subjects(RDF.type, t))[:2]
            examples = "".join(f"<li>{node(s)}</li>" for s in ex)
        elif kind in ("object", "data"):
            ex = sorted(example.subject_objects(t))[:2]
            examples = "".join(f"<li>{node(s)} <span class='rel'>{e(labels[t])}</span> "
                               f"{node(o) if kind == 'object' else '“' + e(str(o)) + '”'}</li>" for s, o in ex)
        elif kind == "concept":
            ex = sorted(example.subjects(None, t))[:2]
            examples = "".join(f"<li>{node(s)} <span class='rel'>is</span> {e(labels[t])}</li>" for s in ex)
            alts = sorted({str(a) for a in vocab.objects(t, SKOS.altLabel)} | {str(a) for a in vocab.objects(t, SKOS.prefLabel) if getattr(a, "language", None) not in (None, "en")})
            if alts:
                rows.append(("Also written as", e(", ".join(alts))))
            code, factor = vocab.value(t, WFO.convertsTo), vocab.value(t, WFO.factor)
            if code is not None:
                rows.append(("UN/CEFACT", f"value × {e(str(factor))} = value in <code>{e(str(code))}</code>"))
        examples = f"<ul class='ex'>{examples}</ul>" if examples else ""
        return f"""<section class="term" id="{e(local)}">
  <h3><a class="anchor" href="#{e(local)}">{e(labels[t])}</a> <code class="curie">wfo:{e(local)}</code></h3>
  <p class="def">{e(lit(t, RDFS.comment))}</p>
  <dl>{''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k, v in rows)}</dl>
  {examples}
</section>"""

    order = {s: i for i, (s, p, o) in enumerate(vocab.triples((None, RDF.type, None)))}
    pick = lambda kind: sorted((s for s in vocab.subjects(RDF.type, kind) if str(s).startswith(str(WFO))),
                               key=lambda s: order.get(s, 0))
    classes, objects, datas = pick(OWL.Class), pick(OWL.ObjectProperty), pick(OWL.DatatypeProperty)
    annotations = pick(OWL.AnnotationProperty)
    schemes = pick(SKOS.ConceptScheme)

    def scheme_block(sc):
        local = str(sc)[len(str(WFO)):]
        concepts = sorted(vocab.subjects(SKOS.inScheme, sc), key=lambda s: order.get(s, 0))
        return (f'<h3 class="scheme" id="{e(local)}"><a class="anchor" href="#{e(local)}">{e(labels[sc])}</a> '
                f'<code class="curie">wfo:{e(local)}</code></h3><p>{e(lit(sc, RDFS.comment))}</p>'
                + "".join(term_block(c, "concept") for c in concepts))

    def overview_row(t):
        d, r = vocab.value(t, RDFS.domain), vocab.value(t, RDFS.range)
        return (f"<tr><td>{ref(d) if d is not None else '—'}</td><td><a href='#{e(str(t)[len(str(WFO)):])}'>"
                f"{e(labels[t])}</a></td><td>{ref(r) if r is not None else '—'}</td></tr>")

    version = lit(OUTCOMES, OWL.versionInfo)
    version_iri = lit(OUTCOMES, OWL.versionIRI)
    created = lit(OUTCOMES, DCTERMS.created)
    creator = lit(OUTCOMES, DCTERMS.creator)
    title = lit(OUTCOMES, DCTERMS.title)
    description = "".join(f"<p>{e(' '.join(par.split()))}</p>" for par in lit(OUTCOMES, DCTERMS.description).split("\n\n"))
    this_version = (f'<p class="banner">This is version {e(version)}. <a href="../">The current version</a> may be newer.</p>'
                    if version_dir else
                    f'<p class="banner">Draft. Version {e(version)} can still change; terms may be renamed before 1.0.</p>')
    status = "".join(f"<tr><td><b>{e(k)}</b></td><td>{e(v)}</td></tr>" for k, v in STATUS_ROWS)
    weft_home = f"{up}../"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}: results of work, people's parts in them, and who says so</title>
<meta name="description" content="Weft Outcomes is a module of the Weft vocabulary for linking a career graph to the results work led to: who says the result happened, the person's part in it, and who confirms or disputes it.">
<link rel="canonical" href="{e(version_iri if version_dir else str(OUTCOMES))}">
<link rel="alternate" type="text/turtle" href="outcomes.ttl">
<link rel="alternate" type="application/ld+json" href="outcomes.jsonld">
<link rel="alternate" type="application/rdf+xml" href="outcomes.rdf">
<link rel="license" href="https://creativecommons.org/licenses/by/4.0/">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400..800&family=Newsreader:opsz,wght@6..72,300..600&display=swap" rel="stylesheet">
<style>
{STYLE}.scheme {{ margin:28px 0 4px; font-size:19px; display:flex; gap:10px; align-items:baseline; flex-wrap:wrap }}
.scheme .anchor {{ text-decoration:none }}
.crumb {{ font-size:14.5px; margin:0 0 18px }}
</style>
</head>
<body>
<main>
<p class="crumb"><a href="{weft_home}">Weft</a> / Outcomes</p>
{this_version}
<h1>{e(title)}</h1>
<p class="sub">Results of work, people's parts in them, and who says so.</p>
<div class="lede">{description}</div>
<dl class="meta">
  <dt>IRI</dt><dd><code>{e(str(OUTCOMES))}</code></dd>
  <dt>This version</dt><dd><code>{e(version_iri)}</code> (version {e(version)}, {e(created)}){f' · DOI <a href="https://doi.org/{e(OUTCOMES_DOIS[version])}">{e(OUTCOMES_DOIS[version])}</a>' if version in OUTCOMES_DOIS else ''}</dd>
  <dt>Namespace</dt><dd><code>{e(str(WFO))}</code>, prefix <code>wfo:</code></dd>
  <dt>Builds on</dt><dd><a href="{weft_home}">Weft</a>, which it imports; Weft doesn't need it</dd>
  <dt>Author</dt><dd>{e(creator)}</dd>
  <dt>Licence</dt><dd><a href="https://creativecommons.org/licenses/by/4.0/" rel="license">CC BY 4.0</a>. Data described with it belongs to whoever publishes it.</dd>
  <dt>Terms</dt><dd>{len(classes)} classes, {len(objects)} relations, {len(datas)} value property, {len(schemes)} concept lists{f', {len(annotations)} properties describing its units' if annotations else ''}</dd>
  <dt>Source</dt><dd><a href="{REPO}">{REPO.replace('https://', '')}</a> · <a href="competency-questions.md">Questions it answers</a> · <a href="{REPO}/issues">Suggest a change</a></dd>
</dl>
<p class="downloads"><a href="outcomes.ttl">Turtle</a><a href="outcomes.jsonld">JSON-LD</a><a href="outcomes.rdf">RDF/XML</a><a href="outcomes.nt">N-Triples</a><a href="shapes.ttl">SHACL shapes</a><a href="shapes-private.ttl">Private-copy shapes</a>{'<a href="shapes-public.ttl">Published-copy shapes</a>' if annotations else ''}<a href="examples/jordan-outcomes.ttl">Example</a></p>

<h2 id="why"><a href="#why">Why</a></h2>
<div class="lede"><p>Being on a project that saved €2 million isn't saving €2 million. Weft Outcomes keeps three things apart that a CV runs together: the result, one person's part in it, and who says so. Several people can share a result without splitting it into percentages, and when the person's figure and the organisation's differ, both are kept, each with its author.</p></div>

<h2 id="example"><a href="#example">A worked example</a></h2>
<pre><code>{e(SNIPPET)}</code></pre>
<p>The <a href="examples/jordan-outcomes.ttl">full example</a> adds Lumen Freight's published fall of 12% for the same result, a colleague disputing the 18%, outcomes with no figure at all, and figures in Weft's own units with qualifiers and visibility.</p>

<h2 id="figures"><a href="#figures">Figures</a></h2>
<ul class="plain">
<li><b>A level or a change.</b> <a href="#measure"><code>wfo:measure</code></a> is the level reached (a reject rate of 5%), with <a href="#baseline"><code>wfo:baseline</code></a> for the level before (20%). <a href="#change"><code>wfo:change</code></a> is how much it moved, signed: “fell 40%” is −40 percent. All three are kinds of <a href="#figure"><code>wfo:figure</code></a>, side by side, so a reasoner never reads a change as a level. Figures are compared like with like.</li>
<li><b>Units.</b> A UN/CEFACT Recommendation 20 code wherever one fits (P1 percent, C62 one, KGM kilogram), and otherwise one of <a href="#units">Weft's own units</a>: basis point, percentage point and times. Each is an IRI, so it can't clash with a code UN/CEFACT adds later. The basis point says which code it converts to as a level; percentage points and times are for changes and have no UN/CEFACT equivalent.</li>
<li><b>How exact.</b> <a href="#qualifier"><code>wfo:qualifier</code></a>: about, at least, at most or exactly, each with the words people use for it (over, more than, up to, roughly, ~, and German ones), so “over 100” and “more than 100” are stored alike. At least and at most are one-sided bounds that follow the figure’s sign: “fell by at least 10%” is −10 with at least (−10 or lower), “up to 5%” is 5 with at most (5 or less).</li>
<li><b>Who may see it.</b> <a href="#visibility"><code>wfo:visibility</code></a>: public; internal, published without its figures; or confidential, kept in the private copy. Decided once by the person; <a href="shapes-public.ttl">the published-copy shapes</a> check that what gets published keeps to it and names no confirmer, and <a href="https://github.com/rishirajani/weft/blob/main/tools/publish.py"><code>tools/publish.py</code></a> makes that copy from the private one.</li>
<li><b>Several authors.</b> An outcome can be stated by more than one party, each vouching for it as written: the person, the outcome's contributors, and at most one outside party, which needs a published source. A second outsider who published the same result gets an outcome of its own, linked with same result as; a colleague who agrees but hasn't published anything is a confirmation, not an author.</li>
</ul>

<h2 id="status"><a href="#status">How status is worked out</a></h2>
<p>Status is never stored. It is worked out at query time, separately for each contribution and each outcome, from the confirmations about it: a confirmation of the result says nothing about anyone's part in it, and the reverse. A confirmation of one's own work never counts. Because every confirmation is the person's own report, any status but stated is shown with “(claimed)”.</p>
<table><thead><tr><th>Shown as</th><th>When</th></tr></thead><tbody>{status}</tbody></table>
<p>Which standings confirm and which only corroborate is this module's default evaluation policy. It suits employment and client work; in open source or research a peer may know the work best, and an application may apply its own policy if it says so. The policy is written into the queries, so data can't change it, but data can still claim a standing that isn't true. Status is defined for graphs that pass the shapes, and adding a dispute can change it: it is an evaluation, not something a reasoner infers.</p>

<h2 id="not-verified"><a href="#not-verified">What version {e(version)} doesn't verify</a></h2>
<ul class="plain">
<li><b>That a confirmation happened.</b> The person enters it. Signed confirmations are planned for a later version.</li>
<li><b>That a confirmer has the standing given.</b> The standing is the person's description.</li>
<li><b>That a figure is true, or what exactly it measures.</b> Only who states it. What was measured is in the description; two percentages in the same unit can measure different things.</li>
<li><b>That a published source says what the outcome says.</b> A source names the claimed origin of an outcome; it doesn't establish that every field was checked against it. A source needs a name and should have a URL, so a reader can check.</li>
<li><b>That a unit code is a real one.</b> The shapes check the UN/CEFACT format (two or three capitals or digits), not that the code is in the list. Weft's own units are checked against their list.</li>
<li><b>That a figure may be published.</b> The visibility records the person's decision; their contracts set what they may publish.</li>
<li><b>In published data, that a confirmation isn't the person's own.</b> Confirmers stay in the private copy, where <a href="shapes-private.ttl">the private-copy shapes</a> require them and the check is made. Leaving them out is data minimisation, not anonymity: a standing, an employer and a date can still point to one person.</li>
</ul>

<h2 id="overview"><a href="#overview">All relations at a glance</a></h2>
<table><thead><tr><th>From</th><th>Relation</th><th>To</th></tr></thead><tbody>
{''.join(overview_row(t) for t in objects + datas)}
</tbody></table>

<h2 id="classes"><a href="#classes">Classes</a></h2>
<p>Examples are from <a href="examples/jordan-outcomes.ttl">the example</a>, which adds outcomes to Weft's made-up <a href="{up}../examples/jordan.ttl">Jordan</a>.</p>
{''.join(term_block(t, 'class') for t in classes)}

<h2 id="relations"><a href="#relations">Relations</a></h2>
{''.join(term_block(t, 'object') for t in objects)}

<h2 id="values"><a href="#values">Value properties</a></h2>
{''.join(term_block(t, 'data') for t in datas)}

<h2 id="concepts"><a href="#concepts">Concept lists</a></h2>
{''.join(scheme_block(sc) for sc in schemes)}

<h2 id="later"><a href="#later">Later: signed confirmations</a></h2>
<p>In a graph the person holds, “my manager confirmed this” is typed in by the person, so every confirmation counts as claimed. A later version plans confirmations the confirmer signs (W3C Verifiable Credentials), and with them withdrawals, corrections and recorded state changes, reusing OPDM's names where they fit.</p>

<h2 id="credits"><a href="#credits">Credits</a></h2>
<div class="related">
<div><h3><a href="https://docs.opdm.org/model/">Open Professional Data Model (OPDM)</a></h3><p>Weft Outcomes takes OPDM's names where the meaning is the same (<code>measure</code>, <code>baseline</code>), points to OPDM's terms with <code>rdfs:seeAlso</code>, and follows its concept naming. The standings are modelled on OPDM's reviewer roles, and the planned withdrawals and state changes reuse OPDM's names too.</p></div>
<div><h3><a href="https://www.w3.org/TR/prov-o/">PROV-O</a></h3><p>Every outcome, contribution and confirmation is a <code>prov:Entity</code> attributed to whoever states it.</p></div>
<div><h3><a href="https://credit.niso.org/">CRediT</a></h3><p>The contributor-role taxonomy for research outputs. Its degrees of contribution (lead, equal, supporting) are the closest thing to led, contributed and supported; its roles, such as software or data curation, say what kind of work it was, which Weft Outcomes doesn't model yet.</p></div>
<div><h3><a href="https://schema.org/">schema.org</a></h3><p>Quantities are <code>schema:QuantitativeValue</code> with UN/CEFACT unit codes, or Weft's own units where UN/CEFACT has none; reports and articles are schema.org creative works.</p></div>
</div>

<h2 id="cite"><a href="#cite">Citing</a></h2>
<p>{e(creator)} ({e(created[:4])}). <em>Weft Outcomes</em>, version {e(version)}. <code>{e(version_iri)}</code></p>

<footer>Generated from <a href="outcomes.ttl">outcomes.ttl</a>. Term IRIs such as <code>{e(str(WFO))}towards</code> open their section on this page.<br>
{e(lit(OUTCOMES, DCTERMS.rights))}</footer>
</main>
</body>
</html>
"""


def write_outcomes(out, core_example):
    """Writes outcomes/ (the current version), outcomes/<version>/ for it, and outcomes/<version>/
    for each release kept in releases/outcomes/<version>/. Every version directory has its own
    ontology, shapes, example and competency questions, so a version's rules and intended
    behaviour stay as they were."""
    ctx = {"wfo": str(WFO), "weft": str(WEFT), "owl": str(OWL), "rdfs": str(RDFS), "schema": str(SCHEMA),
           "xsd": str(XSD), "dcterms": str(DCTERMS), "skos": str(SKOS), "vann": "http://purl.org/vocab/vann/",
           "prov": "http://www.w3.org/ns/prov#"}

    def bundle(d, files, version_dir):
        vocab = Graph().parse(files["outcomes.ttl"], format="turtle")
        example = Graph() + core_example
        example.parse(files["jordan-outcomes.ttl"], format="turtle")
        (d / "examples").mkdir(parents=True, exist_ok=True)
        shutil.copy(files["outcomes.ttl"], d / "outcomes.ttl")
        shutil.copy(files["shapes.ttl"], d / "shapes.ttl")
        shutil.copy(files["shapes-private.ttl"], d / "shapes-private.ttl")
        if files.get("shapes-public.ttl") is not None and Path(files["shapes-public.ttl"]).exists():
            shutil.copy(files["shapes-public.ttl"], d / "shapes-public.ttl")
        shutil.copy(files["jordan-outcomes.ttl"], d / "examples" / "jordan-outcomes.ttl")
        shutil.copy(files["competency-questions.md"], d / "competency-questions.md")
        (d / "outcomes.jsonld").write_text(vocab.serialize(format="json-ld", context=ctx, indent=1))
        (d / "outcomes.rdf").write_text(vocab.serialize(format="xml"))
        (d / "outcomes.nt").write_text(vocab.serialize(format="nt"))
        # a release keeps the page it was published with; only a version without one is rendered
        frozen = files.get("index.html")
        if frozen is not None and Path(frozen).exists():
            shutil.copy(frozen, d / "index.html")
        else:
            (d / "index.html").write_text(outcomes_docs(vocab, example, version_dir))
        return vocab

    current = {"outcomes.ttl": OUTCOMES_FILE, "shapes.ttl": OUTCOMES_SHAPES_FILE,
               "shapes-private.ttl": OUTCOMES_PRIVATE_SHAPES_FILE, "shapes-public.ttl": ROOT / "shapes" / "outcomes-public.shacl.ttl",
               "jordan-outcomes.ttl": OUTCOMES_EXAMPLE_FILE,
               "competency-questions.md": ROOT / "competency-questions-outcomes.md"}
    vocab = bundle(out / "outcomes", current, None)
    version = str(vocab.value(OUTCOMES, OWL.versionInfo))
    bundle(out / "outcomes" / version, current, version)
    for rel in sorted(p for p in (ROOT / "releases" / "outcomes").glob("*") if p.is_dir() and p.name != version):
        bundle(out / "outcomes" / rel.name, {name: rel / name for name in [*current, "index.html"]}, rel.name)
    return version, len(terms_of(vocab, WFO))


# ---------------------------------------------------------------- build
def write_version(out, vocab, ttl_text, example, version_dir=None, page=None, shapes=None, example_file=None,
                  questions=None):
    out.mkdir(parents=True, exist_ok=True)
    (out / "weft.ttl").write_text(ttl_text)
    if questions:
        shutil.copy(questions, out / "competency-questions.md")
    # a version directory has its own shapes and example, so its rules stay with it
    if shapes:
        shutil.copy(shapes, out / "shapes.ttl")
    if example_file:
        (out / "examples").mkdir(exist_ok=True)
        shutil.copy(example_file, out / "examples" / "jordan.ttl")
    ctx = {"weft": str(WEFT), "owl": str(OWL), "rdfs": str(RDFS), "schema": str(SCHEMA), "xsd": str(XSD),
           "dcterms": str(DCTERMS), "skos": str(SKOS), "vann": "http://purl.org/vocab/vann/"}
    (out / "weft.jsonld").write_text(vocab.serialize(format="json-ld", context=ctx, indent=1))
    (out / "weft.rdf").write_text(vocab.serialize(format="xml"))
    (out / "weft.nt").write_text(vocab.serialize(format="nt"))
    # a release keeps the page it was published with
    (out / "index.html").write_text(page.read_text() if page else docs(vocab, example, version_dir))


CORE_BUNDLE = ("weft.ttl", "weft.jsonld", "weft.rdf", "weft.nt", "index.html", "shapes.ttl",
               "examples/jordan.ttl", "competency-questions.md")
OUTCOMES_BUNDLE = ("outcomes.ttl", "outcomes.jsonld", "outcomes.rdf", "outcomes.nt", "index.html", "shapes.ttl",
                   "shapes-private.ttl", "examples/jordan-outcomes.ttl", "competency-questions.md")


def stale_imports(core_version, outcomes_version):
    """The current shapes import the versioned IRIs of the current versions, so a release is
    reproducible from the day it is published; a version bump has to bump them too."""
    want = {ROOT / "shapes" / "weft.shacl.ttl": f"https://w3id.org/weft/{core_version}",
            ROOT / "shapes" / "outcomes.shacl.ttl": f"https://w3id.org/weft/outcomes/{outcomes_version}",
            ROOT / "shapes" / "outcomes-private.shacl.ttl": f"https://w3id.org/weft/outcomes/{outcomes_version}/shapes",
            ROOT / "shapes" / "outcomes-public.shacl.ttl": f"https://w3id.org/weft/outcomes/{outcomes_version}/shapes"}
    out = []
    for f, iri in want.items():
        got = [str(o) for o in Graph().parse(f, format="turtle").objects(None, OWL.imports)]
        if got != [iri]:
            out.append(f"{f.relative_to(ROOT)} imports {got}, not {iri}")
    return out


def incomplete_bundles(out):
    """Every version on the site, current and frozen, has all of its files (shapes-public
    from Outcomes 0.2 on, which is when it was added)."""
    missing = []
    for d in [out, *(p for p in out.glob("[0-9]*") if p.is_dir())]:
        missing += [f"{d.relative_to(out) or '.'}/{f}" for f in CORE_BUNDLE if not (d / f).exists()]
    for d in [out / "outcomes", *(p for p in (out / "outcomes").glob("[0-9]*") if p.is_dir())]:
        need = OUTCOMES_BUNDLE + (("shapes-public.ttl",) if d.name not in ("0.1",) else ())
        missing += [f"{d.relative_to(out)}/{f}" for f in need if not (d / f).exists()]
    return missing


def safe_output(out):
    """Refuse, before anything runs, an output folder the build would wrongly delete: the
    repository, a folder above it, one of its source folders, or a folder with files in it
    that this script didn't write."""
    if not out.exists():
        return
    here, target = ROOT.resolve(), out.resolve()
    built = (target / ".weft-build").exists() or all((target / f).exists() for f in ("weft.ttl", "context.jsonld", ".nojekyll", "outcomes"))
    source = here in target.parents and target.relative_to(here).parts[0] in (
        "ontology", "shapes", "examples", "tools", "tests", "releases", "w3id", ".git", ".github")
    if target == here or target in here.parents or source or not target.is_dir() or (any(target.iterdir()) and not built):
        print(f"Refusing to write the site to {target}: the build replaces its output folder, and this "
              "isn't an earlier Weft build. Pick an empty or new folder.")
        sys.exit(1)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
    safe_output(out)
    from rdflib import Graph
    vocab = Graph().parse(ONTOLOGY_FILE, format="turtle")
    example = Graph().parse(EXAMPLE_FILE, format="turtle")
    shapes = Graph().parse(SHAPES_FILE, format="turtle")

    errors = check(vocab, [EXAMPLE_FILE])
    unused = sorted(t[len(WEFT):] for t in terms_of(vocab)
                    if (None, t, None) not in example and (None, RDF.type, t) not in example and t != WEFT.heldRole)
    if unused:
        errors.append("The example doesn't use: " + ", ".join(unused))
    if errors:
        print("Weft check failed:")
        print("\n".join("  - " + x for x in errors))
        sys.exit(1)
    conforms, warnings = run_shapes(example, shapes)
    if not conforms:
        print("The example doesn't conform to the shapes.")
        sys.exit(1)
    if warnings:
        print("Shape warnings on the example (fix them; the example should be clean):")
        print("\n".join("  - " + w for w in warnings))
        sys.exit(1)
    # Weft core's competency questions (exact answers) and the cases that must fail or pass
    if test_core.main() != 0:
        sys.exit(1)
    # Weft Outcomes: the module, its example, its competency questions and the cases that must fail
    if test_outcomes.main() != 0:
        sys.exit(1)

    outcomes_vocab = Graph().parse(OUTCOMES_FILE, format="turtle")
    stale = stale_imports(str(vocab.value(ONTOLOGY, OWL.versionInfo)), str(outcomes_vocab.value(OUTCOMES, OWL.versionInfo)))
    if stale:
        print("The shapes import other versions than the ones being built:\n" + "\n".join("  - " + x for x in stale))
        sys.exit(1)
    if out.exists():
        shutil.rmtree(out)   # safe_output() checked at the start that this is an earlier build
    version = str(vocab.value(ONTOLOGY, OWL.versionInfo))
    ttl = ONTOLOGY_FILE.read_text()
    questions = ROOT / "competency-questions.md"
    write_version(out, vocab, ttl, example, questions=questions)
    write_version(out / version, vocab, ttl, example, version_dir=version, shapes=SHAPES_FILE, example_file=EXAMPLE_FILE,
                  questions=questions)
    # earlier versions, each kept whole in releases/<version>/
    for rel in sorted(p for p in (ROOT / "releases").glob("[0-9]*") if p.is_dir() and p.name != version):
        g = Graph().parse(rel / "weft.ttl", format="turtle")
        page = rel / "index.html"
        write_version(out / rel.name, g, (rel / "weft.ttl").read_text(), example, version_dir=rel.name,
                      page=page if page.exists() else None, shapes=rel / "shapes.ttl", example_file=rel / "jordan.ttl",
                      questions=rel / "competency-questions.md")
    (out / "context.jsonld").write_text(json.dumps(context(vocab), indent=1) + "\n")
    shutil.copy(SHAPES_FILE, out / "shapes.ttl")
    (out / "examples").mkdir()
    shutil.copy(EXAMPLE_FILE, out / "examples" / "jordan.ttl")
    outcomes_version, outcomes_terms = write_outcomes(out, example)
    (out / ".nojekyll").write_text("")
    missing = incomplete_bundles(out)
    if missing:
        print("A version on the site is missing files:\n" + "\n".join("  - " + m for m in missing))
        sys.exit(1)
    (out / ".weft-build").write_text("Written by tools/build.py; the next build may replace this folder.\n")
    print(f"Weft {version}: {len(terms_of(vocab))} terms checked; the example uses all of them and passes the shapes. "
          f"Weft Outcomes {outcomes_version}: {outcomes_terms} terms. Site written to {out}.")


if __name__ == "__main__":
    main()

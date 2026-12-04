"""Check that RDF data uses Weft correctly.

    python tools/check.py data.ttl [more.ttl ...] [--ontology path/to/weft.ttl] ...
    python tools/check.py --outcomes jordan.ttl jordan-outcomes.ttl --together

Every Weft term the data uses must exist, and each relation must connect the kinds of
things its domain and range say (schema.org classes, with the few subclass links that
matter here). Each ontology loaded must give every term a label, a comment and
rdfs:isDefinedBy. --ontology can be given more than once to check modules such as Weft
Outcomes alongside core; --outcomes is a shortcut that loads core and Weft Outcomes.
--together checks the data files as one graph, for data split across files.
Exits 1 and lists the problems if anything is wrong.
"""
import sys
from collections import defaultdict
from pathlib import Path

from rdflib import BNode, Graph, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS

VANN = Namespace("http://purl.org/vocab/vann/")

ROOT = Path(__file__).resolve().parent.parent
ONTOLOGY_FILE = ROOT / "ontology" / "weft.ttl"
OUTCOMES_FILE = ROOT / "ontology" / "outcomes.ttl"
WEFT = Namespace("https://w3id.org/weft#")
ONTOLOGY = URIRef("https://w3id.org/weft")
SCHEMA = Namespace("https://schema.org/")

# The part of the schema.org class hierarchy the checks need (schema.org itself isn't loaded).
SUPER = {
    SCHEMA.CollegeOrUniversity: SCHEMA.EducationalOrganization,
    SCHEMA.HighSchool: SCHEMA.EducationalOrganization,
    SCHEMA.School: SCHEMA.EducationalOrganization,
    SCHEMA.EducationalOrganization: SCHEMA.Organization,
    SCHEMA.Corporation: SCHEMA.Organization,
    SCHEMA.NGO: SCHEMA.Organization,
    SCHEMA.GovernmentOrganization: SCHEMA.Organization,
    SCHEMA.ResearchOrganization: SCHEMA.Organization,
    SCHEMA.EmployeeRole: SCHEMA.OrganizationRole,
    SCHEMA.ScholarlyArticle: SCHEMA.Article,
    SCHEMA.Article: SCHEMA.CreativeWork,
    SCHEMA.SoftwareSourceCode: SCHEMA.CreativeWork,
    SCHEMA.SoftwareApplication: SCHEMA.CreativeWork,
    SCHEMA.Dataset: SCHEMA.CreativeWork,
    SCHEMA.Thesis: SCHEMA.CreativeWork,
    SCHEMA.Report: SCHEMA.Article,
    SCHEMA.NewsArticle: SCHEMA.Article,
    SCHEMA.WebPage: SCHEMA.CreativeWork,
    SCHEMA.CategoryCode: SCHEMA.DefinedTerm,
    SCHEMA.CategoryCodeSet: SCHEMA.DefinedTermSet,
}


def load_ontology(*paths):
    g = Graph()
    for path in paths or (ONTOLOGY_FILE,):
        g.parse(path, format="turtle")
    return g


def modules(vocab):
    """{namespace: ontology IRI} for every ontology loaded that declares its namespace."""
    found = {str(ns): o for o, ns in vocab.subject_objects(VANN.preferredNamespaceUri) if (o, RDF.type, OWL.Ontology) in vocab}
    return found or {str(WEFT): ONTOLOGY}


def ancestors(c, vocab):
    seen, todo = set(), [c]
    while todo:
        x = todo.pop()
        if x in seen:
            continue
        seen.add(x)
        if x in SUPER:
            todo.append(SUPER[x])
        todo.extend(o for o in vocab.objects(x, RDFS.subClassOf) if isinstance(o, URIRef))
    return seen


def class_options(node, vocab):
    """A class, or the members of an owl:unionOf."""
    if node is None:
        return None
    u = vocab.value(node, OWL.unionOf)
    return list(Collection(vocab, u)) if u is not None else [node]


def terms_of(vocab, ns=WEFT):
    return {s for s in vocab.subjects(RDF.type, None) if isinstance(s, URIRef) and str(s).startswith(str(ns))}


def all_terms(vocab):
    return set().union(*(terms_of(vocab, ns) for ns in modules(vocab)))


def check_ontology(vocab):
    errors = []
    for ns, onto in sorted(modules(vocab).items()):
        prefix = vocab.value(onto, VANN.preferredNamespacePrefix) or "weft"
        if vocab.value(onto, DCTERMS.license) is None:
            errors.append(f"<{onto}> has no dcterms:license.")
        if vocab.value(onto, OWL.versionIRI) is None:
            errors.append(f"<{onto}> has no owl:versionIRI.")
        for t in sorted(terms_of(vocab, ns)):
            for p, what in ((RDFS.label, "label"), (RDFS.comment, "comment")):
                if vocab.value(t, p) is None:
                    errors.append(f"{prefix}:{t[len(ns):]} has no {what}.")
            if vocab.value(t, RDFS.isDefinedBy) != onto:
                errors.append(f"{prefix}:{t[len(ns):]} has no rdfs:isDefinedBy <{onto}>.")
        # a term the ontology mentions in its own namespace but never declares is a typo
        mentioned = {x for triple in vocab for x in triple if isinstance(x, URIRef) and str(x).startswith(ns)}
        for t in sorted(mentioned - terms_of(vocab, ns)):
            errors.append(f"{prefix}:{t[len(ns):]} is used in the ontology but never declared.")
    return errors


def check_data(vocab, g, name="data"):
    """Domain, range and existence checks for one graph."""
    def short(x):
        q = g.namespace_manager.normalizeUri(x) if isinstance(x, URIRef) else str(x)
        return q if not q.startswith("<") else str(x)

    errors = []
    spaces = tuple(modules(vocab))
    ours = lambda x: isinstance(x, URIRef) and str(x).startswith(spaces)
    terms = all_terms(vocab)
    types = defaultdict(set)
    for graph in (vocab, g):  # concepts such as wfo:role-led are typed in the ontology
        for s, o in graph.subject_objects(RDF.type):
            types[s] |= ancestors(o, vocab)
    for c in set(g.objects(None, RDF.type)):
        if ours(c) and c not in terms:
            errors.append(f"{name}: class {short(c)} isn't defined in Weft.")
    for s in sorted(set(g.subjects())):
        if ours(s):
            errors.append(f"{name}: describes {short(s)}, which belongs to the vocabulary; data can't redefine Weft terms.")
    for s, p, o in sorted(g):
        if not ours(p):
            continue
        if p not in terms:
            errors.append(f"{name}: {short(p)} isn't defined in Weft.")
            continue
        is_object = (p, RDF.type, OWL.ObjectProperty) in vocab
        # an object property points to an item: an IRI, or a typed blank node such as a quantity
        points_to_item = isinstance(o, URIRef) or (isinstance(o, BNode) and (o, RDF.type, None) in g)
        if is_object != points_to_item:
            errors.append(f"{name}: {short(s)} {short(p)} should point to {'an item' if is_object else 'a value'}.")
            continue
        dom = class_options(vocab.value(p, RDFS.domain), vocab)
        if dom and not types[s] & set(dom):
            errors.append(f"{name}: {short(s)} {short(p)} …: the subject isn't a {' or '.join(short(d) for d in dom)}.")
        rng = class_options(vocab.value(p, RDFS.range), vocab)
        if is_object and rng and not types[o] & set(rng):
            errors.append(f"{name}: … {short(p)} {short(o)}: the target isn't a {' or '.join(short(r) for r in rng)}.")
    return errors


def check(vocab, data_paths, together=False):
    errors = check_ontology(vocab)
    if together:
        g = Graph()
        for path in data_paths:
            g.parse(Path(path), format="turtle")
        return errors + check_data(vocab, g, " + ".join(Path(p).name for p in data_paths))
    for path in data_paths:
        path = Path(path)
        errors += check_data(vocab, Graph().parse(path, format="turtle"), path.name)
    return errors


def main(argv):
    ontologies = []
    while "--ontology" in argv:
        i = argv.index("--ontology")
        ontologies.append(Path(argv[i + 1]))
        argv = argv[:i] + argv[i + 2:]
    if "--outcomes" in argv:
        argv.remove("--outcomes")
        ontologies = ontologies or [ONTOLOGY_FILE]
        ontologies.append(OUTCOMES_FILE)
    together = "--together" in argv
    if together:
        argv.remove("--together")
    if not argv:
        print(__doc__)
        return 2
    vocab = load_ontology(*ontologies)
    errors = check(vocab, argv, together)
    if errors:
        print("The data doesn't match Weft:")
        print("\n".join("  - " + x for x in errors))
        return 1
    names = ", ".join(f"{vocab.value(o, DCTERMS.title) or 'Weft'} {vocab.value(o, OWL.versionInfo)}" for o in modules(vocab).values())
    print(f"{names}: {len(all_terms(vocab))} terms; "
          f"{', '.join(Path(p).name for p in argv)} use{'s' if len(argv) == 1 else ''} them correctly.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

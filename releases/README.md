# Earlier releases

Each earlier version of Weft is kept whole in `<version>/`, because a version's shapes,
example and competency questions belong with it. Before a new version changes anything, the
current one is copied there: `ontology/weft.ttl` as `weft.ttl`, `shapes/weft.shacl.ttl` as
`shapes.ttl`, `examples/jordan.ttl` as `jordan.ttl`, `competency-questions.md` as
`competency-questions.md`, and the built page `site/<version>/index.html` as `index.html`
(with its links to the shapes and example pointing inside the version), so the old page keeps
describing the old version. The build publishes each at `https://w3id.org/weft/<version>`, with
its own `shapes.ttl` and `examples/jordan.ttl` next to it on GitHub Pages.

- `1.0/`: Weft 1.0 (2026-11-05), frozen when 1.1 was released.

## Weft Outcomes

Weft Outcomes keeps whole bundles, because a version's shapes and example belong with it. When
a new version is released, the previous one is copied to `outcomes/<version>/` first:
`ontology/outcomes.ttl` as `outcomes.ttl`, `shapes/outcomes.shacl.ttl` as `shapes.ttl`,
`shapes/outcomes-private.shacl.ttl` as `shapes-private.ttl` and
`examples/jordan-outcomes.ttl` as `jordan-outcomes.ttl`, `competency-questions-outcomes.md` as
`competency-questions.md`, and the built page
`site/outcomes/<version>/index.html` as `index.html`, so the old page keeps describing the old
version. The build publishes each at `https://w3id.org/weft/outcomes/<version>`, with its own
shapes and example.

Version 0.1 is the current version, so nothing is here yet.

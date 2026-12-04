# Earlier releases

When a new version of Weft is released, the previous `ontology/weft.ttl` is copied here as
`<version>.ttl` (for example `1.0.ttl`) before the ontology is changed. The build publishes
each file here at `https://w3id.org/weft/<version>`, so version IRIs keep resolving.

Version 1.0 is the current version, so nothing is here yet.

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

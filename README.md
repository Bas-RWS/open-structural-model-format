# Open Structural Model Format (OSMF)

## Purpose

OSMF is an open, vendor-neutral data format for representing, exchanging,
preserving and connecting structural engineering data throughout the lifecycle
of structures and infrastructure.

The format aims to support structural modeling, analysis, inspection,
monitoring, measurement data, reality capture and engineering results.

OSMF is intended to be independent of specific software vendors, solvers,
modeling tools or engineering workflows.

## Vision

Structural engineering data should be accessible, exchangeable, interpretable
and reusable throughout the entire lifecycle of a structure.

OSMF aims to provide a common semantic framework that connects different
types of engineering data while allowing each domain to exist independently.

## Core principles

- Open and vendor-neutral
- Modular and domain-independent
- Semantically explicit
- Extensible
- Traceable
- Suitable for long-term data preservation
- AI-compatible
- No mandatory workflow or modeling sequence
- Large datasets stored externally and referenced
- All computational results stored in external result datasets

## Domains

OSMF may contain or reference the following domains:

- Project Core
- Geometry Model
- Structural Model
- Analysis Model
- Calculations
- Results
- Inspection
- Reality Capture
- Measurements and Monitoring
- Libraries
- Relationships
- Extensions

Domains are independent and optional. A project may contain any combination
of these domains.

## Project status

The current version is **0.9.0**, the first frozen draft of the format. It
covers the Project Core, Structural Model, Analysis Model, Geometry Model
references, Calculations and Results, and is now being tested in practice with
trial importers. Changes that follow from those tests go into 0.x releases;
1.0.0 follows after the practical tests. See [`CHANGELOG.md`](CHANGELOG.md).

Proposals are not considered final until explicitly agreed upon.

Packages and result files can be checked with the reference validator in
[`tools/python/`](tools/python/).

## Repository structure

- `docs/` — vision, principles, architecture, roadmap and the importer guide
- `specification/` — formal format specification
- `schemas/` — machine-readable schemas
- `examples/` — example OSMF projects and datasets
- `tools/` — reference implementations and utilities

## Contributing

Design decisions and specification changes should be discussed, documented
and reviewed before implementation.

The project aims to maintain a clear distinction between agreed decisions,
proposals and open questions.

## License

License not yet determined.

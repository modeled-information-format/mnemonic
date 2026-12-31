---
title: Architecture decision records
description: "Index of the mnemonic decision records, their format and how to add one."
sidebar:
  order: 0
  label: Index of decision records
---

# Architecture Decision Records

This directory contains Architecture Decision Records (ADRs) for the Mnemonic project.

## What is an ADR?

An Architecture Decision Record captures an important architectural decision made along with its context and consequences.

## ADR Format

We use the **Structured MADR** format with YAML frontmatter:

```yaml
---
title: "Decision Title"
description: "Brief description"
type: adr
category: architecture|api|format|storage|integration
tags: [tag1, tag2]
status: proposed|accepted|deprecated|superseded
created: YYYY-MM-DD
updated: YYYY-MM-DD
author: Author Name
project: mnemonic
---

# ADR-NNN: Title

## Status
## Context
## Decision Drivers
## Considered Options
## Decision
## Consequences
## Decision Outcome
## Related Decisions
## Links
## More Information
## Audit
```

## Index

| ADR | Title | Status | Category |
|-----|-------|--------|----------|
| [ADR-001](ADR-001-filesystem-based-storage.md) | Filesystem-based Storage | Accepted | architecture |
| [ADR-002](ADR-002-mif-level-3-format.md) | MIF Level 3 Format | Accepted | architecture |
| [ADR-003](ADR-003-agent-coordination-blackboard.md) | Agent Coordination via Blackboard Extension | Accepted | architecture |
| [ADR-004](ADR-004-mif-schema-validation.md) | MIF Schema as Single Source of Truth for Validation | Accepted | architecture |
| [ADR-005](ADR-005-memory-compression-gc.md) | Memory Compression via GC Extension | Accepted | architecture |
| [ADR-006](ADR-006-validation-as-memory.md) | Validation Results as Episodic Memories | Accepted | architecture |
| [ADR-007](ADR-007-enhanced-search-agents.md) | Enhanced Search with Agent-Driven Iteration | Accepted | architecture |
| [ADR-008](ADR-008-custom-ontologies.md) | Custom Ontology Support | Proposed | architecture |
| [ADR-009](ADR-009-unified-path-resolution.md) | Unified Path Resolution System | Accepted | architecture |
| [ADR-010](ADR-010-integrate-skill-implementation.md) | Integrate Skill Python Implementation | Accepted | architecture |
| [ADR-011](ADR-011-session-scoped-blackboard.md) | Session-Scoped Blackboard | Accepted | architecture |
| [ADR-012](ADR-012-namespaces-without-an-underscore.md) | Namespaces Without an Underscore | Accepted | architecture |

## Status Legend

- **Proposed** - Under consideration
- **Accepted** - Approved and in effect
- **Deprecated** - No longer recommended
- **Superseded** - Replaced by another ADR

## Creating a New ADR

Use the `/adr-new` command or:

1. Copy an existing ADR as template
2. Number sequentially, three digits (ADR-013, ADR-014, etc.)
3. Use format: `ADR-NNN-kebab-title.md`, in `docs/adr/`
4. Fill all Structured MADR sections
5. Include audit section for compliance
6. Update this index

CI validates every `ADR-*.md` file in this folder with the
[Structured MADR](https://smadr.dev/) validator, in strict mode.

## File names and paths in older text

On 2026-12-24 the records moved from `docs/adrs/adr-NNN-slug.md` to
`docs/adr/ADR-NNN-kebab-title.md`, to follow the
[organization's style guide](https://github.com/modeled-information-format/.github/blob/main/STYLE-GUIDE.md).
Every record kept its number. ADR-008 to ADR-011 were put into Structured MADR
form on the same day. No decision changed. Each record's Audit section has an
entry dated 2026-12-24 that says what changed in it.

Paths written inside a record or inside an earlier dated Audit entry are as
they were on that date. For example, ADR-008 names `docs/adrs/` and
`docs/ontologies.md`; the guide is now at
[`docs/how-to/ontologies.md`](../how-to/ontologies.md).

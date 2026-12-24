---
title: "Session-Scoped Blackboard"
description: "Replace the flat blackboard files with one directory per session and a handoff directory"
type: adr
category: architecture
tags:
  - blackboard
  - sessions
  - handoff
  - coordination
status: accepted
created: 2026-02-09
updated: 2026-12-24
author: "Allen R."
project: mnemonic
technologies:
  - markdown
  - json
  - python
audience:
  - developers
  - architects
related:
  - ADR-001-filesystem-based-storage.md
  - ADR-003-agent-coordination-blackboard.md
  - ADR-009-unified-path-resolution.md
---

# ADR-011: Session-Scoped Blackboard

## Status

Accepted

## Context

### Background and Problem Statement

The mnemonic plugin's blackboard system uses flat files (`active-tasks.md`, `session-notes.md`, `shared-context.md`) in a single `${MNEMONIC_ROOT}/.blackboard/` directory. All sessions, agents, and projects append to the same files.

### Problems

1. **Unbounded growth**: `session-notes.md` reached 4,676 lines from dozens of unrelated sessions
2. **Cross-project contamination**: Entries from `zircote/nsip` mixed with `zircote/mnemonic`
3. **No session isolation**: Agents read stale context from previous sessions
4. **No structured handoff**: Session end writes to the same file that session start reads from, with no separation between current and historical entries
5. **Performance**: Hooks tail-read multi-thousand-line files to extract the last entry

## Decision Drivers

### Primary Decision Drivers

None recorded as drivers. The problems the decision answers are listed under Context above.

### Secondary Decision Drivers

None recorded.

## Considered Options

### Option 1: Date-based directory partitioning

Partition by date (`blackboard/2026-02/09/`) instead of session ID. Rejected because multiple sessions can run on the same day and cross-day sessions would be split.

**Advantages**: None recorded.

**Disadvantages**: The reason for rejection above.

**Risk Assessment**: Not assessed.

### Option 2: Database-backed blackboard

Replace filesystem with SQLite or similar. Rejected as over-engineering for the current use case and breaks the filesystem-first design philosophy (ADR-001).

**Advantages**: None recorded.

**Disadvantages**: The reason for rejection above.

**Risk Assessment**: Not assessed.

### Option 3: Append-only with periodic archival

Keep flat files but archive on a schedule. Rejected because it doesn't solve cross-project contamination or session isolation.

**Advantages**: None recorded.

**Disadvantages**: The reason for rejection above.

**Risk Assessment**: Not assessed.

### Option 4: Session-Scoped Directories (chosen)

**Description**: The option chosen. It is set out under Decision below. The original record did not list it among its alternatives.

**Advantages**: See Consequences, Positive.

**Disadvantages**: See Consequences, Negative.

**Risk Assessment**: Not assessed.

## Decision

Replace the flat blackboard with a session-scoped directory structure:

```text
${MNEMONIC_ROOT}/.blackboard/
    _legacy/                    # Old files (frozen after migration)
    sessions/
        {session_id}/
            active-tasks.md
            session-notes.md
            shared-context.md
            _meta.json          # {session_id, started, ended, project, org, status}
    handoff/
        latest-handoff.md       # Overwritten by each ending session
        handoff-{session_id}.md # Archived per-session handoffs
```

### Key Design Choices

- **Session directories** use `CLAUDE_SESSION_ID` environment variable (or timestamp-pid fallback)
- **`_meta.json`** enables programmatic discovery of active vs ended sessions
- **`handoff/latest-handoff.md`** provides a single-file read for the next session's context (replacing tail-parsing of a 4,676-line file)
- **Migration is idempotent**: checks for `_legacy/` before running, safe to invoke on every session start
- **PathResolver integration**: New methods (`get_session_blackboard_dir`, `get_handoff_dir`, `list_session_blackboards`) follow the existing pattern

## Consequences

### Positive

- Session reads scoped to own directory (no parsing multi-thousand-line files)
- Cross-project contamination eliminated via `_meta.json` project field
- Clean handoff mechanism via `handoff/latest-handoff.md`
- Session metadata enables programmatic discovery and cleanup
- Backward-compatible: legacy files preserved in `_legacy/`

### Negative

- More directories to manage (one per session)
- Old tooling that hardcodes flat blackboard paths needs updating
- Migration required on first session start after upgrade

### Neutral

- `_meta.json` adds a structured metadata file alongside markdown files (consistent with memory frontmatter pattern)
- Hooks must be updated to use new paths (consolidated into `lib/` modules as part of this work)

## Decision Outcome

Not assessed in the original record.

## Related Decisions

- [ADR-001: Filesystem-based storage](ADR-001-filesystem-based-storage.md) (design philosophy)
- [ADR-003: Agent coordination blackboard](ADR-003-agent-coordination-blackboard.md) (original blackboard design)
- [ADR-009: Unified path resolution](ADR-009-unified-path-resolution.md) (PathResolver pattern extended here)

## Links

None recorded.

## More Information

- **Date:** 2026-02-09
- **Authors:** Allen R.
- **Deciders:** Project maintainers
- **Source:** Not recorded
- **Related ADRs:** ADR-001, ADR-003, ADR-009

## Audit

### 2026-12-24

**Status:** Pending

**Findings:**

| Finding | Files | Lines | Assessment |
|---------|-------|-------|------------|
| The record was put into Structured MADR form on 2026-12-24: front matter was written from the record's own header lines, the format's required headings were added, and a section the original did not have says "None recorded" or "Not assessed". Under Considered Options, the numbered alternatives became "Option N"; Option 4 was added to name the chosen option and points to the Decision section. "Related" became "Related Decisions", with links. The file moved from `docs/adrs/adr-011-session-scoped-blackboard.md` to `docs/adr/ADR-011-session-scoped-blackboard.md`. Paths and names inside the record are as written on 2026-02-09 | `docs/adr/ADR-011-session-scoped-blackboard.md` | - | form only |

**Summary:** The decision is unchanged. Only the record's form, name and folder changed, to follow the organization's style guide. The implementation has not been audited against this record.

**Action Required:** None.

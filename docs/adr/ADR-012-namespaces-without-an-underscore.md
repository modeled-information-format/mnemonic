---
title: "Namespaces Without an Underscore"
description: "Write a namespace without an underscore before its base type, and read both spellings and both folders for good"
type: adr
category: architecture
tags:
  - namespaces
  - paths
  - compatibility
  - mif
status: accepted
created: 2026-12-31
updated: 2026-12-31
author: "Allen R."
project: mnemonic
technologies:
  - markdown
  - python
audience:
  - developers
  - architects
related:
  - ADR-001-filesystem-based-storage.md
  - ADR-009-unified-path-resolution.md
---

# ADR-012: Namespaces Without an Underscore

## Status

Accepted

## Context

### Background and Problem Statement

Mnemonic wrote a namespace with an underscore before its base type: `_semantic/decisions`, `_episodic/blockers`, `_procedural/patterns`. The namespace is also the name of the folders on disk, so memories are in `{org}/{project}/_semantic/decisions/`.

The owner decided on 2026-12-30 that a namespace never begins its base type with an underscore ([MIF issue 444](https://github.com/modeled-information-format/MIF/issues/444)). MIF section 10.2 already says that `semantic/x` and `_semantic/x` are the same namespace. Mnemonic did not compare them as one. An ontology that wrote `semantic` gave names that stood beside the built-in `_semantic` names as other namespaces.

### Problems

1. **Two names for one namespace**: a name from an ontology in the new spelling did not match a memory in the old one.
2. **Folders follow the name**: a new spelling means a new folder, and users have memories in the old folders.

## Decision Drivers

### Primary Decision Drivers

1. **Nothing that a user saved is lost or hidden.** Every memory saved before is still found.
2. **One spelling is written.** A new memory, a hint and a message all use `semantic/decisions`.

### Secondary Decision Drivers

1. **No step for the user.** An upgrade needs no command and no migration.
2. **No new warning.** The owner decided on 2026-12-31 that the old spelling is only read, and that no check warns of it.

## Considered Options

### Option 1: Move the memories that exist

A command renames `_semantic/` to `semantic/` in every store and rewrites the `namespace:` line of every memory.

**Advantages**: One folder for each namespace afterwards.

**Disadvantages**: It changes the user's files and their Git history. Until the command has run, the plugin must read both folders anyway. A store that is shared by several machines would be in both states at once.

**Risk Assessment**: A fault in the move can lose or duplicate memories.

### Option 2: Read both spellings for good (chosen)

**Description**: The option chosen. It is set out under Decision below.

**Advantages**: See Consequences, Positive.

**Disadvantages**: See Consequences, Negative.

**Risk Assessment**: Low. No file of the user is changed.

### Option 3: Keep writing the underscore

**Description**: Change only the comparison, and go on writing `_semantic/decisions`.

**Advantages**: No second folder.

**Disadvantages**: It goes against the owner's decision and against the form that MIF recommends.

**Risk Assessment**: Not assessed.

## Decision

A namespace is written without an underscore before its base type, and both spellings are read for good.

- **Writing.** A new memory is saved under `semantic/`, `episodic/` or `procedural/`, with `namespace: semantic/decisions`. A namespace given in the old spelling is taken and written in the new one.
- **Reading.** `_semantic/x` and `semantic/x` are one namespace wherever two namespaces are compared: in search, in filters, in the check against an ontology, and in the names that an ontology declares. A search of one namespace reads both folders.
- **Memories that exist stay where they are.** No file is moved and no `namespace:` line is rewritten. There is no migration command.
- **No warning.** A memory or an ontology in the old spelling is valid, and no check says anything about it.
- **Only the three base types are concerned.** The visibility prefixes `_public`, `_shared`, `_local` and `_system` keep their underscore.

`lib/namespaces.py` holds the rule: `canonical_namespace`, `namespace_spellings` and `same_namespace`. `skills/ontology/lib/ontology_registry.py` has a copy of `canonical_namespace`, because that library is also loaded without the plugin root on its path; a test holds the two together.

## Consequences

### Positive

- Every memory saved before is still found, with no step for the user
- Hints, messages and new memories use one spelling
- An ontology may write either spelling; its namespaces are listed once

### Negative

- A store that was used before has two folders for one namespace: `_semantic/decisions/` with the older memories and `semantic/decisions/` with the new ones
- Shell commands in the guides that name a folder must take both, for example with `*semantic`
- A project that is itself named `semantic`, `episodic` or `procedural` has the same folder as the organization-wide namespace of that name, `{org}/semantic/`, so its memories and the organization's are not kept apart. Before, the organization-wide folder was `{org}/_semantic/`. Mnemonic does not guard against such a project name

### Neutral

- The bundled copies of the MIF base ontology under `skills/ontology/fallback/` still write `_semantic`. They are copies of published versions and change when a new version is taken over. The plugin reads them as `semantic`

## Decision Outcome

Tests in `tests/unit/test_namespaces.py` show each comparison both ways round, the folder that a new memory gets, and that a search reads both folders.

## Related Decisions

- [ADR-001: Filesystem-based storage](ADR-001-filesystem-based-storage.md) (the namespace is the folder)
- [ADR-009: Unified path resolution](ADR-009-unified-path-resolution.md) (the path resolver that writes and searches the folders)

## Links

- [MIF issue 444](https://github.com/modeled-information-format/MIF/issues/444): the decision and the change to the specification
- [mnemonic issue 76](https://github.com/modeled-information-format/mnemonic/issues/76): the work in this repository

## More Information

- **Date:** 2026-12-31
- **Authors:** Allen R.
- **Deciders:** Allen R. (owner)
- **Source:** The owner's decisions of 2026-12-30 and 2026-12-31
- **Related ADRs:** ADR-001, ADR-009

## Audit

### 2026-12-31

**Status:** Pending

**Findings:**

| Finding | Files | Lines | Assessment |
|---------|-------|-------|------------|
| The record was written with the change that carries it out | `lib/namespaces.py`, `lib/paths.py`, `tests/unit/test_namespaces.py` | - | new |

**Summary:** The implementation was written together with this record and has not been audited against it.

**Action Required:** None.

#!/usr/bin/env python3
"""
Mnemonic Namespace Spelling

A namespace is written without an underscore before its base type:
``semantic/decisions``, not ``_semantic/decisions``. Both spellings mean the
same namespace (MIF specification, section 10.2), and both are read for good:
memories that were saved under ``_semantic/`` stay where they are and are
still found.

Only the three base types are concerned. The visibility prefixes
(``_public``, ``_shared``, ``_local``, ``_system``) keep their underscore.

Mirrored in ``skills/ontology/lib/ontology_registry.py``, which is also
imported without the plugin root on ``sys.path``; keep them in sync.
"""

from typing import List

BASE_TYPES = ("semantic", "episodic", "procedural")


def canonical_namespace(namespace: str) -> str:
    """Return the namespace in the spelling to write: no underscore before the base type.

    Anything that does not begin with a base type is returned unchanged, so a
    custom namespace or a visibility prefix keeps its spelling.
    """
    if not isinstance(namespace, str) or not namespace.startswith("_"):
        return namespace
    head, sep, rest = namespace.partition("/")
    if head[1:] in BASE_TYPES:
        return head[1:] + sep + rest
    return namespace


def legacy_namespace(namespace: str) -> str:
    """Return the namespace in the older spelling, with the underscore before the base type."""
    canonical = canonical_namespace(namespace)
    if not isinstance(canonical, str):
        return canonical
    head = canonical.partition("/")[0]
    if head in BASE_TYPES:
        return "_" + canonical
    return canonical


def namespace_spellings(namespace: str) -> List[str]:
    """Return every spelling of the namespace, the one to write first.

    Use it to read: a folder or a record may hold either spelling.
    """
    canonical = canonical_namespace(namespace)
    legacy = legacy_namespace(namespace)
    return [canonical] if legacy == canonical else [canonical, legacy]


def same_namespace(first: str, second: str) -> bool:
    """Say whether two namespaces are the same one, whatever their spelling."""
    return canonical_namespace(first) == canonical_namespace(second)


def canonical_namespaces(namespaces) -> List[str]:
    """Return the namespaces in the spelling to write, each once, in their first order."""
    result: List[str] = []
    for namespace in namespaces:
        canonical = canonical_namespace(namespace)
        if canonical not in result:
            result.append(canonical)
    return result

#!/usr/bin/env python3
"""
Mnemonic Ontology Loading Library

Centralized ontology loading for all mnemonic hooks.
Consolidates duplicated ontology resolution logic from:
- hooks/pre_tool_use.py (file patterns)
- hooks/post_tool_use.py (ontology data, file patterns)
- hooks/user_prompt_submit.py (content patterns)
- hooks/session_start.py (namespaces, ontology info)
"""

from pathlib import Path
from typing import Optional

try:
    import yaml
except ImportError:
    yaml = None

from lib.mif_compat import merge_ontologies
from lib.namespaces import BASE_TYPES, canonical_namespace, canonical_namespaces
from lib.paths import get_v2_resolver


def get_ontology_file() -> Optional[Path]:
    """Find the MIF base ontology file.

    Searches standard locations relative to the plugin root directory.

    Returns:
        Path to the ontology file, or None if not found.
    """
    plugin_root = Path(__file__).parent.parent
    ontology_paths = [
        plugin_root / "skills" / "ontology" / "fallback" / "ontologies" / "mif-base.ontology.yaml",
    ]

    for path in ontology_paths:
        if path.exists():
            return path

    return None


def _load_yaml_file(path: Path):
    """Load a YAML file, returning None if yaml is unavailable or on failure."""
    if not yaml:
        return None
    try:
        with open(path) as f:
            return yaml.safe_load(f)
    except Exception:
        return None


def load_ontology_data() -> dict:
    """Load full ontology data including relationships.

    Returns:
        Parsed ontology dict, or empty dict on failure.
    """
    ontology_file = get_ontology_file()
    if not ontology_file or not yaml:
        return {}

    data = _load_yaml_file(ontology_file)
    return data if data else {}


def load_file_patterns() -> list:
    """Load file patterns from MIF ontology discovery configuration.

    Returns:
        List of dicts with keys: patterns, namespaces, context. The namespaces
        have no underscore before their base type, whatever the ontology writes.
    """
    ontology_file = get_ontology_file()
    if not ontology_file or not yaml:
        return get_fallback_file_patterns()

    try:
        with open(ontology_file) as f:
            data = yaml.safe_load(f)

        discovery = data.get("discovery", {})
        if not discovery.get("enabled", False):
            return get_fallback_file_patterns()

        patterns = []
        for fp in discovery.get("file_patterns", []):
            pattern = fp.get("pattern")
            namespaces = fp.get("namespaces", [])
            context = fp.get("context", "")
            if pattern and namespaces:
                patterns.append(
                    {
                        "patterns": pattern.split("|"),
                        "namespaces": canonical_namespaces(namespaces),
                        "context": context,
                    }
                )

        return patterns if patterns else get_fallback_file_patterns()

    except Exception:
        return get_fallback_file_patterns()


def load_content_patterns() -> dict:
    """Load content patterns (capture trigger regexes) from MIF ontology.

    Returns:
        Dict mapping namespace -> list of regex patterns. The namespaces have
        no underscore before their base type, whatever the ontology writes.
    """
    patterns = {}

    ontology_file = get_ontology_file()
    if not ontology_file or not yaml:
        return get_fallback_content_patterns()

    try:
        with open(ontology_file) as f:
            data = yaml.safe_load(f)

        discovery = data.get("discovery", {})
        if not discovery.get("enabled", False):
            return get_fallback_content_patterns()

        for cp in discovery.get("content_patterns", []):
            namespace = canonical_namespace(cp.get("namespace"))
            pattern = cp.get("pattern")
            if namespace and pattern:
                if namespace not in patterns:
                    patterns[namespace] = []
                patterns[namespace].append(pattern)

        return patterns if patterns else get_fallback_content_patterns()

    except Exception:
        return get_fallback_content_patterns()


def load_ontology_namespaces() -> list:
    """Load all namespaces from MIF and custom ontology files.

    A namespace that an ontology writes as ``_semantic/decisions`` and one
    written as ``semantic/decisions`` are the same, and are listed once.

    Returns:
        List of namespace path strings, without an underscore before the base type.
    """
    base_namespaces = [
        "semantic",
        "semantic/decisions",
        "semantic/knowledge",
        "semantic/entities",
        "episodic",
        "episodic/incidents",
        "episodic/sessions",
        "episodic/blockers",
        "procedural",
        "procedural/runbooks",
        "procedural/patterns",
        "procedural/migrations",
    ]

    custom_namespaces = []
    ontology_paths = get_v2_resolver().get_ontology_paths()

    if not yaml:
        return base_namespaces

    for ont_path in ontology_paths:
        if ont_path.exists():
            try:
                with open(ont_path) as f:
                    data = yaml.safe_load(f)
                if data and "namespaces" in data:
                    _collect_namespaces(data["namespaces"], "", custom_namespaces)
            except Exception:
                pass

    return list(set(base_namespaces + canonical_namespaces(custom_namespaces)))


def _collect_namespaces(namespaces: dict, prefix: str, result: list):
    """Recursively collect namespace paths from hierarchical structure."""
    for name, data in namespaces.items():
        path = f"{prefix}/{name}" if prefix else name
        result.append(path)
        if isinstance(data, dict) and "children" in data:
            _collect_namespaces(data["children"], path, result)


def _extract_entity_type_names(data: dict) -> list:
    """Extract entity type names from ontology data."""
    ets = data.get("entity_types", [])
    if isinstance(ets, list):
        return [et.get("name") for et in ets if isinstance(et, dict)]
    return []


def get_fallback_file_patterns() -> list:
    """Canonical fallback file patterns (8 categories).

    Used when ontology loading fails or discovery is disabled.
    """
    return [
        {
            "patterns": ["auth", "login", "session", "jwt", "oauth"],
            "namespaces": ["semantic/knowledge", "semantic/decisions"],
            "context": "authentication",
        },
        {
            "patterns": ["api", "endpoint", "route", "controller"],
            "namespaces": ["semantic/knowledge", "semantic/decisions"],
            "context": "API design",
        },
        {
            "patterns": ["db", "database", "model", "schema", "migration"],
            "namespaces": ["semantic/decisions", "procedural/migrations"],
            "context": "database",
        },
        {"patterns": ["test", "spec", "mock", "fixture"], "namespaces": ["procedural/patterns"], "context": "testing"},
        {
            "patterns": ["config", "settings", "env"],
            "namespaces": ["semantic/decisions", "semantic/knowledge"],
            "context": "configuration",
        },
        {
            "patterns": ["deploy", "docker", "kubernetes", "helm"],
            "namespaces": ["procedural/runbooks", "semantic/decisions"],
            "context": "deployment",
        },
        {
            "patterns": ["security", "encrypt", "hash", "sanitize"],
            "namespaces": ["semantic/knowledge", "semantic/decisions"],
            "context": "security",
        },
        {
            "patterns": ["service", "component", "module"],
            "namespaces": ["semantic/entities", "semantic/decisions"],
            "context": "components",
        },
    ]


def get_fallback_content_patterns() -> dict:
    """Canonical fallback content patterns (capture trigger regexes).

    Used when ontology loading fails or discovery is disabled.
    """
    return {
        "semantic/decisions": [
            r"\blet'?s use\b",
            r"\bwe'?ll use\b",
            r"\bdecided to\b",
            r"\bgoing with\b",
            r"\bdecision:\b",
            r"\bselected\b",
        ],
        "semantic/knowledge": [
            r"\blearned that\b",
            r"\bturns out\b",
            r"\bthe fix was\b",
        ],
        "procedural/patterns": [
            r"\bshould always\b",
            r"\balways use\b",
            r"\bconvention\b",
        ],
        "episodic/blockers": [
            r"\bblocked by\b",
            r"\bstuck on\b",
        ],
        "episodic/incidents": [
            r"\boutage\b",
            r"\bincident\b",
            r"\bpostmortem\b",
        ],
        "procedural/runbooks": [
            r"\brunbook\b",
            r"\bplaybook\b",
            r"\bSOP\b",
        ],
    }


def validate_memory_against_ontology(
    namespace: str,
    memory_type: str,
    ontology_data: dict,
) -> list[str]:
    """Validate a memory's namespace and type against loaded ontology.

    Checks:
    1. Namespace is defined in the ontology's namespace hierarchy
    2. Memory type matches the namespace's expected cognitive type

    Both spellings of a namespace are accepted, in the memory and in the
    ontology: ``_semantic/decisions`` is ``semantic/decisions``.

    Args:
        namespace: Full namespace path (e.g., "semantic/decisions")
        memory_type: Memory type (e.g., "semantic", "episodic", "procedural")
        ontology_data: Parsed ontology YAML dict (from load_ontology_data())

    Returns:
        List of error messages (empty = valid).
    """
    errors: list[str] = []

    if not ontology_data:
        return errors  # No ontology loaded, skip validation

    # Collect all valid namespaces from ontology, and compare in one spelling
    valid_namespaces: list[str] = []
    if "namespaces" in ontology_data:
        _collect_namespaces(ontology_data["namespaces"], "", valid_namespaces)
    valid_namespaces = canonical_namespaces(valid_namespaces)
    written_namespace = namespace
    namespace = canonical_namespace(namespace)

    # Validate namespace exists in ontology
    if valid_namespaces and namespace not in valid_namespaces:
        # Allow bare top-level namespaces (e.g., "semantic") only if they are
        # explicitly defined; unknown sub-namespaces like "semantic/does_not_exist"
        # must be rejected even when the top-level prefix exists.
        top_level = namespace.split("/")[0] if namespace else ""
        if not (namespace == top_level and top_level in valid_namespaces):
            errors.append(
                f"Unknown namespace '{written_namespace}'. Valid namespaces: {', '.join(sorted(valid_namespaces))}"
            )

    # Validate type matches namespace prefix
    if namespace and memory_type:
        top_level = namespace.split("/")[0]
        expected_type = top_level if top_level in BASE_TYPES else None
        if expected_type and memory_type != expected_type:
            errors.append(
                f"Type '{memory_type}' does not match namespace '{written_namespace}' (expected '{expected_type}')"
            )

    return errors


def get_ontology_info() -> dict:
    """Get loaded ontology information including MIF base.

    Returns:
        Dict with ontology metadata, namespaces, entity types, traits,
        relationships, and discovery status.
    """
    info = {
        "loaded": False,
        "id": None,
        "version": None,
        "namespaces": [],
        "entity_types": [],
        "traits": {},
        "relationships": {},
        "discovery_enabled": False,
    }

    if not yaml:
        return info

    # Search paths for MIF ontology
    ontology_file = get_ontology_file()

    mif_data = None
    if ontology_file:
        mif_data = _load_yaml_file(ontology_file)
        if mif_data:
            info["loaded"] = True
            info["source"] = str(ontology_file)

    if mif_data:
        if "ontology" in mif_data:
            info["id"] = mif_data["ontology"].get("id")
            info["version"] = mif_data["ontology"].get("version")
        if "namespaces" in mif_data:
            ns_list = []
            _collect_namespaces(mif_data["namespaces"], "", ns_list)
            info["namespaces"] = canonical_namespaces(ns_list)
        info["entity_types"] = _extract_entity_type_names(mif_data)
        if "traits" in mif_data:
            info["traits"] = mif_data["traits"]
        if "relationships" in mif_data:
            info["relationships"] = mif_data["relationships"]
        if "discovery" in mif_data:
            info["discovery_enabled"] = mif_data["discovery"].get("enabled", False)

    # Also check custom ontologies (they extend MIF base). Every existing file
    # contributes (MIF 1.4.2 section 10.8.5); on conflicts the
    # higher-precedence file (earlier in get_ontology_paths) wins.
    custom_paths = get_v2_resolver().get_ontology_paths()
    loaded_paths = []
    datas = []
    for ont_path in custom_paths:
        if ont_path.exists():
            data = _load_yaml_file(ont_path)
            if isinstance(data, dict) and data:
                loaded_paths.append(ont_path)
                datas.append(data)

    if datas:
        data = merge_ontologies(datas)
        info["loaded"] = True
        info["custom_path"] = str(loaded_paths[0])
        info["custom_paths"] = [str(p) for p in loaded_paths]
        if isinstance(datas[0].get("ontology"), dict):
            info["custom_id"] = datas[0]["ontology"].get("id")
        if "namespaces" in data:
            ns_list = []
            _collect_namespaces(data["namespaces"], "", ns_list)
            info["namespaces"].extend(n for n in canonical_namespaces(ns_list) if n not in info["namespaces"])
        for name in _extract_entity_type_names(data):
            if name not in info["entity_types"]:
                info["entity_types"].append(name)
        if isinstance(data.get("traits"), dict):
            info["traits"].update(data["traits"])
        if isinstance(data.get("relationships"), dict):
            info["relationships"].update(data["relationships"])

    return info

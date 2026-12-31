#!/usr/bin/env python3
"""
Tests for the two spellings of a namespace.

A namespace is written without an underscore before its base type
(``semantic/decisions``). The older spelling (``_semantic/decisions``) is the
same namespace: what was saved under it is still found, and nothing warns of
it. Each test here shows both ways round.
"""

import importlib.machinery
import importlib.util
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from lib.namespaces import (
    canonical_namespace,
    canonical_namespaces,
    legacy_namespace,
    namespace_spellings,
    same_namespace,
)
from lib.ontology import (
    get_fallback_content_patterns,
    get_fallback_file_patterns,
    load_content_patterns,
    load_file_patterns,
    load_ontology_namespaces,
    validate_memory_against_ontology,
)
from lib.paths import PathContext, PathResolver, PathScheme, Scope
from lib.search import find_duplicates, find_memories_for_context, infer_relationship_type

project_root = Path(__file__).parent.parent.parent

yaml = pytest.importorskip("yaml")

OLD_FORM_ONTOLOGY = """\
ontology:
  id: old-form
  version: "1.0.0"
namespaces:
  _semantic:
    description: Facts
    type_hint: semantic
    children:
      decisions:
        description: Decisions
  _procedural:
    description: Steps
    type_hint: procedural
    children:
      runbooks:
        description: Runbooks
discovery:
  enabled: true
  file_patterns:
    - pattern: "auth|login"
      namespaces: [_semantic/decisions, semantic/decisions, _procedural/runbooks]
      context: security
  content_patterns:
    - namespace: _semantic/decisions
      pattern: "decided to"
    - namespace: semantic/decisions
      pattern: "going with"
"""

NEW_FORM_ONTOLOGY = OLD_FORM_ONTOLOGY.replace("_semantic", "semantic").replace("_procedural", "procedural")


def _load_tool(name: str):
    """Load a script from tools/ that has no .py ending."""
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(project_root / "tools" / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module
    loader.exec_module(module)
    return module


def _memory(
    path: Path,
    namespace: str,
    title: str = "Use PostgreSQL for storage",
    uid: str = "11111111-1111-4111-8111-111111111111",
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\n"
        f"id: {uid}\n"
        "type: semantic\n"
        f"namespace: {namespace}\n"
        "created: 2026-01-01T00:00:00Z\n"
        f'title: "{title}"\n'
        "---\n\n# Body\n"
    )
    return path


@pytest.fixture(scope="module")
def query():
    return _load_tool("mnemonic-query")


@pytest.fixture(scope="module")
def validate():
    return _load_tool("mnemonic-validate")


class TestSpellings:
    @pytest.mark.parametrize(
        "written, expected",
        [
            ("_semantic/decisions", "semantic/decisions"),
            ("semantic/decisions", "semantic/decisions"),
            ("_episodic", "episodic"),
            ("_procedural/runbooks/deploy", "procedural/runbooks/deploy"),
            # No base type: unchanged
            ("_shared/semantic/decisions", "_shared/semantic/decisions"),
            ("_local", "_local"),
            ("_public/x", "_public/x"),
            ("_system", "_system"),
            ("_semantics/x", "_semantics/x"),
            ("decisions/_semantic", "decisions/_semantic"),
            ("custom/thing", "custom/thing"),
            ("", ""),
        ],
    )
    def test_canonical_namespace(self, written, expected):
        assert canonical_namespace(written) == expected

    def test_canonical_namespace_leaves_other_values(self):
        assert canonical_namespace(None) is None

    @pytest.mark.parametrize(
        "written, expected",
        [
            ("semantic/decisions", "_semantic/decisions"),
            ("_semantic/decisions", "_semantic/decisions"),
            ("episodic", "_episodic"),
            ("_shared/x", "_shared/x"),
            ("custom/thing", "custom/thing"),
        ],
    )
    def test_legacy_namespace(self, written, expected):
        assert legacy_namespace(written) == expected

    def test_spellings_put_the_form_to_write_first(self):
        assert namespace_spellings("_semantic/decisions") == ["semantic/decisions", "_semantic/decisions"]
        assert namespace_spellings("semantic/decisions") == ["semantic/decisions", "_semantic/decisions"]

    def test_spellings_of_a_namespace_without_base_type(self):
        assert namespace_spellings("_shared/x") == ["_shared/x"]
        assert namespace_spellings("custom") == ["custom"]

    def test_same_namespace_both_ways_round(self):
        assert same_namespace("_semantic/decisions", "semantic/decisions")
        assert same_namespace("semantic/decisions", "_semantic/decisions")
        assert not same_namespace("semantic/decisions", "semantic/knowledge")
        assert not same_namespace("_semantic/decisions", "_procedural/decisions")

    def test_canonical_namespaces_lists_each_once(self):
        assert canonical_namespaces(["_semantic/a", "semantic/a", "custom", "_episodic"]) == [
            "semantic/a",
            "custom",
            "episodic",
        ]

    def test_the_copy_in_the_ontology_skill_agrees(self):
        from skills.ontology.lib.ontology_registry import canonical_namespace as copy

        for written in [
            "_semantic/decisions",
            "semantic/decisions",
            "_episodic",
            "_procedural/x/y",
            "_shared/x",
            "_local",
            "_semantics/x",
            "custom/thing",
            "",
            None,
        ]:
            assert copy(written) == canonical_namespace(written)


class TestPaths:
    @pytest.fixture(params=[PathScheme.LEGACY, PathScheme.V2])
    def resolver(self, request, tmp_path):
        return PathResolver(
            PathContext(
                org="org",
                project="proj",
                home_dir=tmp_path / "home",
                project_dir=tmp_path / "work",
                memory_root=tmp_path / "store",
                scheme=request.param,
            )
        )

    def test_a_new_memory_is_saved_without_the_underscore(self, resolver):
        for scope in (Scope.PROJECT, Scope.USER, Scope.ORG):
            new = resolver.get_memory_dir("semantic/decisions", scope)
            old = resolver.get_memory_dir("_semantic/decisions", scope)
            assert new == old
            assert new.parts[-2:] == ("semantic", "decisions")

    def test_memory_path_has_no_underscore(self, resolver):
        path = resolver.get_memory_path("_episodic/blockers", "x.memory.md")
        assert path.parts[-3:] == ("episodic", "blockers", "x.memory.md")

    def test_a_namespace_without_base_type_keeps_its_spelling(self, resolver):
        assert resolver.get_memory_dir("_shared/notes").parts[-2:] == ("_shared", "notes")

    @pytest.mark.parametrize("asked", ["semantic/decisions", "_semantic/decisions"])
    def test_search_reads_both_folders(self, resolver, asked):
        new_dir = resolver.get_memory_dir("semantic/decisions", Scope.PROJECT)
        old_dir = new_dir.parent.parent / "_semantic" / "decisions"
        new_dir.mkdir(parents=True)
        old_dir.mkdir(parents=True)

        paths = resolver.get_search_paths(asked, include_user=False, include_project=True)

        assert paths == [new_dir, old_dir]

    @pytest.mark.parametrize("asked", ["semantic/decisions", "_semantic/decisions"])
    def test_search_finds_a_store_that_has_only_the_older_folder(self, resolver, asked):
        new_dir = resolver.get_memory_dir("semantic/decisions", Scope.PROJECT)
        old_dir = new_dir.parent.parent / "_semantic" / "decisions"
        old_dir.mkdir(parents=True)

        assert resolver.get_search_paths(asked, include_user=False, include_project=True) == [old_dir]

    def test_search_without_namespace_is_the_root(self, resolver):
        root = resolver.get_memory_dir("semantic/decisions", Scope.PROJECT).parent.parent
        root.mkdir(parents=True)
        assert resolver.get_search_paths(include_user=False, include_project=True) == [root]


class TestOntologyLibrary:
    @pytest.mark.parametrize("text", [OLD_FORM_ONTOLOGY, NEW_FORM_ONTOLOGY])
    def test_namespaces_are_listed_once_without_underscore(self, tmp_path, text):
        ontology = tmp_path / "ontology.yaml"
        ontology.write_text(text)
        with patch("lib.ontology.get_v2_resolver") as resolver:
            resolver.return_value.get_ontology_paths.return_value = [ontology]
            result = load_ontology_namespaces()

        assert sorted(result) == sorted(set(result))
        assert [ns for ns in result if ns.startswith("_")] == []
        assert {"semantic", "semantic/decisions", "procedural/runbooks", "episodic/blockers"} <= set(result)

    @pytest.mark.parametrize("text", [OLD_FORM_ONTOLOGY, NEW_FORM_ONTOLOGY])
    def test_file_patterns_suggest_the_form_to_write(self, tmp_path, text):
        ontology = tmp_path / "ontology.yaml"
        ontology.write_text(text)
        with patch("lib.ontology.get_ontology_file", return_value=ontology):
            patterns = load_file_patterns()

        assert patterns == [
            {
                "patterns": ["auth", "login"],
                "namespaces": ["semantic/decisions", "procedural/runbooks"],
                "context": "security",
            }
        ]

    @pytest.mark.parametrize("text", [OLD_FORM_ONTOLOGY, NEW_FORM_ONTOLOGY])
    def test_content_patterns_are_joined_under_one_name(self, tmp_path, text):
        ontology = tmp_path / "ontology.yaml"
        ontology.write_text(text)
        with patch("lib.ontology.get_ontology_file", return_value=ontology):
            patterns = load_content_patterns()

        assert patterns == {"semantic/decisions": ["decided to", "going with"]}

    def test_the_bundled_ontology_gives_the_form_to_write(self):
        for config in load_file_patterns():
            assert [ns for ns in config["namespaces"] if ns.startswith("_")] == []
        assert [ns for ns in load_content_patterns() if ns.startswith("_")] == []

    def test_fallbacks_have_no_underscore(self):
        for config in get_fallback_file_patterns():
            assert [ns for ns in config["namespaces"] if ns.startswith("_")] == []
        assert [ns for ns in get_fallback_content_patterns() if ns.startswith("_")] == []

    @pytest.mark.parametrize("text", [OLD_FORM_ONTOLOGY, NEW_FORM_ONTOLOGY])
    @pytest.mark.parametrize("namespace", ["semantic/decisions", "_semantic/decisions", "semantic", "_semantic"])
    def test_a_memory_in_either_spelling_is_valid(self, text, namespace):
        assert validate_memory_against_ontology(namespace, "semantic", yaml.safe_load(text)) == []

    @pytest.mark.parametrize("text", [OLD_FORM_ONTOLOGY, NEW_FORM_ONTOLOGY])
    @pytest.mark.parametrize("namespace", ["semantic/unknown", "_semantic/unknown"])
    def test_an_unknown_namespace_is_named_as_it_was_written(self, text, namespace):
        errors = validate_memory_against_ontology(namespace, "semantic", yaml.safe_load(text))

        assert len(errors) == 1
        assert f"Unknown namespace '{namespace}'" in errors[0]
        assert "Valid namespaces: procedural, procedural/runbooks, semantic, semantic/decisions" in errors[0]

    @pytest.mark.parametrize("namespace", ["semantic/decisions", "_semantic/decisions"])
    def test_the_type_must_fit_in_either_spelling(self, namespace):
        errors = validate_memory_against_ontology(namespace, "episodic", yaml.safe_load(OLD_FORM_ONTOLOGY))

        assert errors == [f"Type 'episodic' does not match namespace '{namespace}' (expected 'semantic')"]


class TestSearch:
    @pytest.mark.parametrize(
        "source, target",
        [
            ("semantic/decisions", "_semantic/decisions"),
            ("_semantic/decisions", "semantic/decisions"),
        ],
    )
    def test_the_same_namespace_in_two_spellings_supersedes(self, source, target):
        result = infer_relationship_type(
            "Use PostgreSQL for storage", source, [], {"title": "Use PostgreSQL for storage", "namespace": target}
        )
        assert result == "Supersedes"

    @pytest.mark.parametrize(
        "source, target",
        [
            ("procedural/patterns", "_semantic/decisions"),
            ("_procedural/patterns", "semantic/decisions"),
            ("_procedural/patterns", "_semantic/decisions"),
            ("procedural/patterns", "semantic/decisions"),
        ],
    )
    def test_a_procedure_implements_a_fact_in_either_spelling(self, source, target):
        result = infer_relationship_type(
            "Repository pattern for storage access",
            source,
            [],
            {"title": "Storage access through a repository", "namespace": target},
        )
        assert result == "Implements"

    @pytest.mark.parametrize("asked", ["semantic/decisions", "_semantic/decisions"])
    @pytest.mark.parametrize("stored", ["semantic/decisions", "_semantic/decisions"])
    def test_duplicates_are_found_across_spellings(self, tmp_path, asked, stored):
        memory = _memory(tmp_path / "a.memory.md", stored)
        with patch("lib.search.get_all_memory_roots_with_legacy", return_value=[tmp_path]), patch(
            "lib.search.subprocess.run"
        ) as run:
            run.return_value.returncode = 0
            run.return_value.stdout = f"{memory.name}\n"
            found = find_duplicates("Use PostgreSQL for storage", namespace=asked, threshold=0.4)

        assert [d["path"] for d in found] == [str(memory)]

    def test_duplicates_of_another_base_type_are_left_out(self, tmp_path):
        memory = _memory(tmp_path / "a.memory.md", "_procedural/patterns")
        with patch("lib.search.get_all_memory_roots_with_legacy", return_value=[tmp_path]), patch(
            "lib.search.subprocess.run"
        ) as run:
            run.return_value.returncode = 0
            run.return_value.stdout = f"{memory.name}\n"
            found = find_duplicates("Use PostgreSQL for storage", namespace="semantic/decisions", threshold=0.4)

        assert found == []

    @pytest.mark.parametrize("asked", ["semantic/decisions", "_semantic/decisions"])
    def test_context_search_asks_for_a_pattern_that_fits_both(self, tmp_path, asked):
        with patch("lib.search.get_all_memory_roots_with_legacy", return_value=[tmp_path]), patch(
            "lib.search.subprocess.run"
        ) as run:
            run.return_value.returncode = 1
            run.return_value.stdout = ""
            find_memories_for_context({"namespaces": [asked]})

        pattern = run.call_args[0][0][2]
        assert pattern == "namespace:.*semantic/decisions"


class TestSessionStart:
    def test_both_folders_count_as_one_base_type(self, tmp_path):
        sys.path.insert(0, str(project_root / "hooks"))
        import session_start

        _memory(tmp_path / "proj" / "_semantic" / "decisions" / "a.memory.md", "_semantic/decisions")
        _memory(tmp_path / "proj" / "semantic" / "decisions" / "b.memory.md", "semantic/decisions")
        _memory(tmp_path / "proj" / "_episodic" / "blockers" / "c.memory.md", "_episodic/blockers")

        with patch.object(session_start, "get_all_memory_roots_with_legacy", return_value=[tmp_path]), patch.object(
            session_start, "load_ontology_namespaces", return_value=["semantic", "episodic", "procedural"]
        ):
            counts = session_start.count_memories_by_namespace()

        assert counts == {"semantic": 2, "episodic": 1}

    @pytest.mark.parametrize("name", ["semantic", "episodic", "procedural"])
    def test_an_organization_or_project_named_like_a_base_type_is_not_counted(self, tmp_path, name):
        sys.path.insert(0, str(project_root / "hooks"))
        import session_start

        # A folder above the store, the organization and the project all have the name
        store = tmp_path / name / "store"
        _memory(store / name / name / "_episodic" / "blockers" / "a.memory.md", "_episodic/blockers")
        _memory(store / name / name / "procedural" / "patterns" / "b.memory.md", "procedural/patterns")
        _memory(store / name / "proj" / "semantic" / "decisions" / "c.memory.md", "semantic/decisions")
        _memory(store / name / "_semantic" / "knowledge" / "d.memory.md", "_semantic/knowledge")

        with patch.object(session_start, "get_all_memory_roots_with_legacy", return_value=[store]), patch.object(
            session_start, "load_ontology_namespaces", return_value=["semantic", "episodic", "procedural"]
        ):
            counts = session_start.count_memories_by_namespace()

        assert counts == {"episodic": 1, "procedural": 1, "semantic": 2}

    def test_a_custom_namespace_without_base_type_is_still_counted(self, tmp_path):
        sys.path.insert(0, str(project_root / "hooks"))
        import session_start

        _memory(tmp_path / "org" / "proj" / "glossary" / "a.memory.md", "glossary")

        with patch.object(session_start, "get_all_memory_roots_with_legacy", return_value=[tmp_path]), patch.object(
            session_start, "load_ontology_namespaces", return_value=["semantic", "glossary"]
        ):
            counts = session_start.count_memories_by_namespace()

        assert counts == {"glossary": 1}

    def test_relevant_memories_are_found_in_both_spellings(self, tmp_path):
        sys.path.insert(0, str(project_root / "hooks"))
        import session_start

        old = _memory(tmp_path / "_semantic" / "decisions" / "a.memory.md", "_semantic/decisions")
        new = _memory(tmp_path / "procedural" / "patterns" / "b.memory.md", "procedural/patterns")

        with patch.object(session_start, "get_all_memory_roots_with_legacy", return_value=[tmp_path]):
            found = session_start.find_project_relevant_memories("no-such-project")

        assert sorted(found) == sorted([str(old), str(new)])


class TestCustodian:
    @pytest.mark.parametrize("folder", ["semantic", "_semantic", "procedural", "_episodic"])
    def test_the_project_is_the_folder_above_the_base_type(self, folder):
        from skills.custodian.lib.link_checker import _get_project_from_path

        assert _get_project_from_path(Path("/store/org/proj") / folder / "decisions" / "a.memory.md") == "proj"

    def test_a_path_without_base_type_has_no_project(self):
        from skills.custodian.lib.link_checker import _get_project_from_path

        assert _get_project_from_path(Path("/store/org/proj/_shared/a.memory.md")) == ""

    @pytest.mark.parametrize(
        "path, project",
        [
            # The organization is named like a base type
            ("root/semantic/proj/_episodic/blockers/b.memory.md", "proj"),
            ("root/semantic/proj/episodic/blockers/b.memory.md", "proj"),
            ("root/_procedural/proj/semantic/decisions/b.memory.md", "proj"),
            # The project is named like a base type
            ("root/org/semantic/_episodic/blockers/b.memory.md", "semantic"),
            ("root/org/episodic/episodic/blockers/b.memory.md", "episodic"),
            ("root/org/procedural/_procedural/patterns/b.memory.md", "procedural"),
            # A folder above the store, the organization and the project
            ("/home/semantic/store/episodic/procedural/_semantic/decisions/b.memory.md", "procedural"),
        ],
    )
    def test_the_project_is_found_below_a_folder_named_like_a_base_type(self, path, project):
        from skills.custodian.lib.link_checker import _get_project_from_path

        assert _get_project_from_path(Path(path)) == project

    def test_an_orphan_is_linked_across_the_two_spellings(self, tmp_path):
        """The orphan holds the older spelling, the others the new one.

        The project has three memories, so a link needs 30 points: the same
        project (20) is not enough without the same base type (15). Titles and
        tags share nothing.
        """
        pytest.importorskip("ruamel.yaml")
        from skills.custodian.lib.link_checker import LinkIndex, link_orphans
        from skills.custodian.lib.report import Report

        project = tmp_path / "org" / "proj"
        orphan = _memory(
            project / "_semantic" / "decisions" / "a.memory.md",
            "_semantic/decisions",
            title="Alpha",
            uid="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        )
        other = _memory(
            project / "semantic" / "decisions" / "b.memory.md",
            "semantic/decisions",
            title="Bravo",
            uid="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
        )
        _memory(
            project / "procedural" / "patterns" / "c.memory.md",
            "procedural/patterns",
            title="Charlie",
            uid="cccccccc-cccc-4ccc-8ccc-cccccccccccc",
        )
        index = LinkIndex()
        index.build([tmp_path])
        report = Report("test")

        assert link_orphans(index, [orphan], report) == 1

        assert [f.message for f in report.findings] == ["Linked to b.memory.md (score=45)"]
        assert "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb" in orphan.read_text()
        assert "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa" in other.read_text()


class TestOntologySkill:
    @pytest.fixture(params=[OLD_FORM_ONTOLOGY, NEW_FORM_ONTOLOGY], ids=["old-form", "new-form"])
    def registry(self, request, tmp_path):
        from skills.ontology.lib.ontology_registry import OntologyRegistry

        (tmp_path / "ontology.yaml").write_text(request.param)
        registry = OntologyRegistry()
        registry.load_ontologies([tmp_path])
        return registry

    def test_base_namespaces_have_no_underscore(self):
        from skills.ontology.lib.ontology_registry import OntologyRegistry

        assert [ns for ns in OntologyRegistry.BASE_NAMESPACES if ns.startswith("_")] == []
        assert "semantic/decisions" in OntologyRegistry.BASE_NAMESPACES

    def test_namespaces_are_registered_once_without_underscore(self, registry):
        namespaces = registry.get_all_namespaces()

        assert [ns for ns in namespaces if ns.startswith("_")] == []
        assert namespaces == sorted(set(namespaces))
        assert registry.get_custom_namespaces() == [
            "procedural",
            "procedural/runbooks",
            "semantic",
            "semantic/decisions",
        ]

    @pytest.mark.parametrize("asked", ["semantic/decisions", "_semantic/decisions"])
    def test_lookups_take_either_spelling(self, registry, asked):
        assert registry.validate_namespace(asked)
        assert not registry.is_custom_namespace(asked)
        ontology = registry.get_ontology_for_namespace(asked)
        assert ontology is not None and ontology.id == "old-form"
        assert ontology.get_namespace(asked).name == "semantic/decisions"

    def test_an_unknown_namespace_is_not_valid_in_either_spelling(self, registry):
        assert not registry.validate_namespace("semantic/unknown")
        assert not registry.validate_namespace("_semantic/unknown")

    def test_a_visibility_prefix_is_not_a_base_type(self, registry):
        assert not registry.validate_namespace("_shared")
        assert registry.is_custom_namespace("_shared/semantic")

    @pytest.mark.parametrize("asked", ["procedural/runbooks", "_procedural/runbooks", "procedural", "_procedural"])
    def test_the_loader_gives_the_type_hint_in_either_spelling(self, asked):
        from skills.ontology.lib.ontology_loader import OntologyLoader

        loader = OntologyLoader(plugin_root=project_root / "skills" / "ontology")

        assert loader.get_namespace_type_hint(asked) == "procedural"

    def test_the_loader_takes_only_a_base_type_in_the_older_spelling(self, tmp_path):
        """ "shared" and "_shared" stay two names: only a base type has two spellings."""
        from skills.ontology.lib.ontology_loader import OntologyLoader

        ontologies = tmp_path / "fallback" / "ontologies"
        ontologies.mkdir(parents=True)
        (ontologies / "mif-base.ontology.yaml").write_text(
            "ontology:\n  id: base\n  version: '1.0.0'\n"
            "namespaces:\n"
            "  _shared:\n    type_hint: procedural\n"
            "  _episodic:\n    type_hint: episodic\n"
            "    children:\n      blockers:\n        type_hint: episodic\n"
        )
        loader = OntologyLoader(plugin_root=tmp_path)

        assert loader.get_namespace_type_hint("_shared") == "procedural"
        assert loader.get_namespace_type_hint("shared") == "semantic"  # not known: the default
        assert loader.get_namespace_type_hint("episodic") == "episodic"
        assert loader.get_namespace_type_hint("episodic/blockers") == "episodic"
        assert loader.get_namespace_type_hint("_episodic/blockers") == "episodic"

    def test_the_loader_lists_namespaces_without_underscore(self):
        from skills.ontology.lib.ontology_loader import OntologyLoader

        namespaces = OntologyLoader(plugin_root=project_root / "skills" / "ontology").get_all_namespaces()

        assert "semantic/decisions" in namespaces
        assert [ns for ns in namespaces if ns.startswith("_")] == []
        assert len(namespaces) == len(set(namespaces))

    def test_the_loader_suggests_the_form_to_write(self, tmp_path):
        from skills.ontology.lib.ontology_loader import OntologyLoader

        ontology = tmp_path / "x.ontology.yaml"
        ontology.write_text(
            "ontology:\n  id: x\n  version: '1.0.0'\n"
            "discovery:\n  enabled: true\n  patterns:\n"
            "    - content_pattern: 'decided'\n      suggest_entity: decision\n"
            "      suggest_namespace: _semantic/decisions\n"
            "    - file_pattern: 'deploy'\n      suggest_entity: runbook\n"
            "      suggest_namespace: procedural/runbooks\n"
            "    - file_pattern: 'none'\n      suggest_entity: thing\n"
        )
        loaded = OntologyLoader(plugin_root=project_root / "skills" / "ontology").load_ontology(ontology)

        assert [p.suggest_namespace for p in loaded.discovery_patterns] == [
            "semantic/decisions",
            "procedural/runbooks",
            None,
        ]


class TestQueryTool:
    @pytest.mark.parametrize("stored", ["semantic/decisions", "_semantic/decisions"])
    @pytest.mark.parametrize(
        "asked, expected",
        [
            ("semantic/decisions", True),
            ("_semantic/decisions", True),
            ("semantic/*", True),
            ("_semantic/*", True),
            ("*/decisions", True),
            ("_sem*", True),
            ("sem*", True),
            ("semantic/knowledge", False),
            ("_procedural/*", False),
        ],
    )
    def test_a_filter_finds_a_memory_in_either_spelling(self, query, tmp_path, stored, asked, expected):
        memory = tmp_path / "a.memory.md"
        with patch.object(query, "get_frontmatter_value", return_value=stored):
            assert query.match_filter(memory, query.QueryFilter("namespace", "=", asked)) is expected

    @pytest.mark.parametrize("stored", ["semantic/decisions", "_semantic/decisions"])
    def test_not_equal_treats_both_spellings_as_one(self, query, tmp_path, stored):
        memory = tmp_path / "a.memory.md"
        with patch.object(query, "get_frontmatter_value", return_value=stored):
            assert not query.match_filter(memory, query.QueryFilter("namespace", "!=", "_semantic/decisions"))
            assert not query.match_filter(memory, query.QueryFilter("namespace", "!=", "semantic/decisions"))
            assert query.match_filter(memory, query.QueryFilter("namespace", "!=", "semantic/knowledge"))

    def test_another_field_is_compared_as_written(self, query, tmp_path):
        memory = tmp_path / "a.memory.md"
        with patch.object(query, "get_frontmatter_value", return_value="_semantic"):
            assert not query.match_filter(memory, query.QueryFilter("type", "=", "semantic"))


class TestValidateTool:
    @pytest.mark.parametrize("namespace", ["semantic/decisions", "_semantic/decisions", "episodic/project"])
    def test_both_spellings_have_a_valid_format(self, validate, namespace):
        assert validate.validate_namespace(namespace)

    def test_a_captured_run_is_saved_without_the_underscore(self, validate, tmp_path):
        result = validate.ValidationResult(file="a.memory.md", valid=True)

        saved = validate.capture_as_memory([result], tmp_path)

        assert saved.parent == tmp_path / "episodic" / "project"
        assert "namespace: episodic/project\n" in saved.read_text()

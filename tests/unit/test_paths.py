#!/usr/bin/env python3
"""
Unit tests for lib/paths.py path resolution.

Tests path resolution logic in isolation with mocked context.
"""

import json
from pathlib import Path

import pytest

from lib.paths import (
    PathContext,
    PathResolver,
    PathScheme,
    Scope,
    get_blackboard_dir,
    get_handoff_dir,
    get_memory_dir,
    get_session_blackboard_dir,
    migrate_blackboard_to_session_scoped,
)


@pytest.fixture
def legacy_context():
    """Create a legacy scheme context for testing."""
    return PathContext(
        org="testorg",
        project="testproject",
        home_dir=Path("/home/testuser"),
        project_dir=Path("/home/testuser/projects/testproject"),
        memory_root=Path("/home/testuser/.claude/mnemonic"),
        scheme=PathScheme.LEGACY,
    )


@pytest.fixture
def v2_context():
    """Create a V2 scheme context for testing."""
    return PathContext(
        org="testorg",
        project="testproject",
        home_dir=Path("/home/testuser"),
        project_dir=Path("/home/testuser/projects/testproject"),
        memory_root=Path("/home/testuser/.claude/mnemonic"),
        scheme=PathScheme.V2,
    )


class TestLegacyPathScheme:
    """Test legacy path scheme resolution."""

    def test_project_memory_dir(self, legacy_context):
        """Test project-scoped memory directory."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_memory_dir("semantic/decisions", Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/semantic/decisions")
        assert path == expected

    def test_user_memory_dir(self, legacy_context):
        """Test user-scoped memory directory."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_memory_dir("semantic/decisions", Scope.USER)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/semantic/decisions")
        assert path == expected

    def test_memory_path(self, legacy_context):
        """Test full memory file path."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_memory_path("semantic/decisions", "uuid-test.memory.md", Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/semantic/decisions/uuid-test.memory.md")
        assert path == expected

    def test_blackboard_project(self, legacy_context):
        """Test project blackboard directory."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_blackboard_dir(Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard")
        assert path == expected

    def test_blackboard_user(self, legacy_context):
        """Test user blackboard directory."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_blackboard_dir(Scope.USER)
        expected = Path("/home/testuser/.claude/mnemonic/.blackboard")
        assert path == expected

    def test_search_paths_all(self, legacy_context, tmp_path, monkeypatch):
        """Test search paths with all scopes."""
        # Create temporary directories
        project_dir = tmp_path / "project" / ".claude" / "mnemonic" / "semantic"
        user_org_dir = tmp_path / "home" / ".claude" / "mnemonic" / "testorg" / "semantic"
        user_default_dir = tmp_path / "home" / ".claude" / "mnemonic" / "default" / "semantic"

        project_dir.mkdir(parents=True)
        user_org_dir.mkdir(parents=True)
        user_default_dir.mkdir(parents=True)

        # Update context with temporary paths
        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path / "home",
            project_dir=tmp_path / "project",
            memory_root=tmp_path / "home" / ".claude" / "mnemonic",
            scheme=PathScheme.LEGACY,
        )

        resolver = PathResolver(context)
        paths = resolver.get_search_paths("semantic", include_user=True, include_project=True)

        # Should return in priority order: project, org, default
        assert len(paths) == 3
        assert paths[0] == project_dir
        assert paths[1] == user_org_dir
        assert paths[2] == user_default_dir

    def test_search_paths_project_only(self, legacy_context, tmp_path):
        """Test search paths with project scope only."""
        project_dir = tmp_path / "project" / ".claude" / "mnemonic"
        project_dir.mkdir(parents=True)

        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path / "home",
            project_dir=tmp_path / "project",
            memory_root=tmp_path / "home" / ".claude" / "mnemonic",
            scheme=PathScheme.LEGACY,
        )

        resolver = PathResolver(context)
        paths = resolver.get_search_paths(include_user=False, include_project=True)

        assert len(paths) == 1
        assert paths[0] == project_dir

    def test_ontology_paths(self, legacy_context):
        """Test ontology resolution order."""
        resolver = PathResolver(legacy_context)
        paths = resolver.get_ontology_paths()

        assert len(paths) == 2
        assert paths[0] == Path("/home/testuser/projects/testproject/.claude/mnemonic/ontology.yaml")
        assert paths[1] == Path("/home/testuser/.claude/mnemonic/ontology.yaml")


class TestV2PathScheme:
    """Test V2 (unified) path scheme resolution."""

    def test_project_memory_dir(self, v2_context):
        """Test project-scoped memory directory in V2."""
        resolver = PathResolver(v2_context)
        path = resolver.get_memory_dir("semantic/decisions", Scope.PROJECT)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/testproject/semantic/decisions")
        assert path == expected

    def test_org_memory_dir(self, v2_context):
        """Test org-scoped memory directory in V2."""
        resolver = PathResolver(v2_context)
        path = resolver.get_memory_dir("semantic/decisions", Scope.ORG)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/semantic/decisions")
        assert path == expected

    def test_user_memory_dir(self, v2_context):
        """Test user-scoped memory directory in V2 (stored under project)."""
        resolver = PathResolver(v2_context)
        path = resolver.get_memory_dir("semantic/decisions", Scope.USER)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/testproject/semantic/decisions")
        assert path == expected

    def test_blackboard_project(self, v2_context):
        """Test project blackboard directory in V2."""
        resolver = PathResolver(v2_context)
        path = resolver.get_blackboard_dir(Scope.PROJECT)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/testproject/.blackboard")
        assert path == expected

    def test_blackboard_org(self, v2_context):
        """Test org blackboard directory in V2."""
        resolver = PathResolver(v2_context)
        path = resolver.get_blackboard_dir(Scope.ORG)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/.blackboard")
        assert path == expected

    def test_search_paths_all(self, v2_context, tmp_path):
        """Test search paths with all scopes in V2."""
        # Create temporary directories
        project_dir = tmp_path / ".claude" / "mnemonic" / "testorg" / "testproject" / "semantic"
        org_dir = tmp_path / ".claude" / "mnemonic" / "testorg" / "semantic"
        default_dir = tmp_path / ".claude" / "mnemonic" / "default" / "semantic"

        project_dir.mkdir(parents=True)
        org_dir.mkdir(parents=True)
        default_dir.mkdir(parents=True)

        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path,
            project_dir=tmp_path / "projects" / "testproject",
            memory_root=tmp_path / ".claude" / "mnemonic",
            scheme=PathScheme.V2,
        )

        resolver = PathResolver(context)
        paths = resolver.get_search_paths("semantic", include_user=True, include_project=True, include_org=True)

        # Should return in priority order: project, org, default
        assert len(paths) == 3
        assert paths[0] == project_dir
        assert paths[1] == org_dir
        assert paths[2] == default_dir

    def test_search_paths_org_only(self, v2_context, tmp_path):
        """Test search paths with org scope only in V2."""
        org_dir = tmp_path / ".claude" / "mnemonic" / "testorg" / "semantic"
        org_dir.mkdir(parents=True)

        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path,
            project_dir=tmp_path / "projects" / "testproject",
            memory_root=tmp_path / ".claude" / "mnemonic",
            scheme=PathScheme.V2,
        )

        resolver = PathResolver(context)
        paths = resolver.get_search_paths("semantic", include_user=False, include_project=False, include_org=True)

        assert len(paths) == 1
        assert paths[0] == org_dir

    def test_ontology_paths(self, v2_context):
        """Test ontology resolution order in V2."""
        resolver = PathResolver(v2_context)
        paths = resolver.get_ontology_paths()

        assert len(paths) == 2
        assert paths[0] == Path("/home/testuser/.claude/mnemonic/testorg/testproject/ontology.yaml")
        assert paths[1] == Path("/home/testuser/.claude/mnemonic/testorg/ontology.yaml")

    def test_all_memory_roots(self, v2_context, tmp_path):
        """Test getting all memory root directories in V2."""
        org_dir = tmp_path / ".claude" / "mnemonic" / "testorg"
        org_dir.mkdir(parents=True)

        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path,
            project_dir=tmp_path / "projects" / "testproject",
            memory_root=tmp_path / ".claude" / "mnemonic",
            scheme=PathScheme.V2,
        )

        resolver = PathResolver(context)
        roots = resolver.get_all_memory_roots()

        assert len(roots) == 1
        assert roots[0] == org_dir


class TestConvenienceFunctions:
    """Test convenience wrapper functions."""

    def test_get_memory_dir(self, monkeypatch, legacy_context):
        """Test convenience get_memory_dir function."""

        # Mock the default resolver to use our test context
        def mock_resolver():
            return PathResolver(legacy_context)

        monkeypatch.setattr("lib.paths.get_default_resolver", mock_resolver)

        path = get_memory_dir("semantic/decisions", "project")
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/semantic/decisions")
        assert path == expected

    def test_get_blackboard_dir(self, monkeypatch, legacy_context):
        """Test convenience get_blackboard_dir function."""

        def mock_resolver():
            return PathResolver(legacy_context)

        monkeypatch.setattr("lib.paths.get_default_resolver", mock_resolver)

        path = get_blackboard_dir("project")
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard")
        assert path == expected


class TestNamespaceHierarchy:
    """Test handling of hierarchical namespaces."""

    def test_nested_namespace(self, legacy_context):
        """Test deeply nested namespace paths."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_memory_dir("semantic/decisions/architecture", Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/semantic/decisions/architecture")
        assert path == expected

    def test_root_namespace(self, legacy_context):
        """Test root-level namespace (semantic, episodic, procedural)."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_memory_dir("semantic", Scope.USER)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/semantic")
        assert path == expected


class TestPathContext:
    """Test PathContext creation and detection."""

    def test_manual_context_creation(self):
        """Test manually creating a context."""
        context = PathContext(
            org="myorg",
            project="myproject",
            home_dir=Path("/home/user"),
            project_dir=Path("/home/user/code/myproject"),
            memory_root=Path("/home/user/.claude/mnemonic"),
            scheme=PathScheme.LEGACY,
        )

        assert context.org == "myorg"
        assert context.project == "myproject"
        assert context.scheme == PathScheme.LEGACY

    def test_context_with_v2_scheme(self):
        """Test context with V2 scheme."""
        context = PathContext(
            org="myorg",
            project="myproject",
            home_dir=Path("/home/user"),
            project_dir=Path("/home/user/code/myproject"),
            memory_root=Path("/home/user/.claude/mnemonic"),
            scheme=PathScheme.V2,
        )

        assert context.scheme == PathScheme.V2


class TestEdgeCases:
    """Test edge cases and error conditions."""

    def test_empty_namespace(self, legacy_context):
        """Test handling of empty namespace."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_memory_dir("", Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic")
        assert path == expected

    def test_default_org(self, legacy_context):
        """Test handling of default organization."""
        context = PathContext(
            org="default",
            project="testproject",
            home_dir=Path("/home/testuser"),
            project_dir=Path("/home/testuser/projects/testproject"),
            memory_root=Path("/home/testuser/.claude/mnemonic"),
            scheme=PathScheme.LEGACY,
        )

        resolver = PathResolver(context)
        path = resolver.get_memory_dir("semantic", Scope.USER)
        expected = Path("/home/testuser/.claude/mnemonic/default/semantic")
        assert path == expected

    def test_special_characters_in_namespace(self, legacy_context):
        """Test namespace with special characters."""
        resolver = PathResolver(legacy_context)
        # Path library handles special chars naturally
        path = resolver.get_memory_dir("custom-ns/sub_ns", Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/custom-ns/sub_ns")
        assert path == expected


class TestSessionBlackboard:
    """Test session-scoped blackboard methods on PathResolver."""

    def test_session_blackboard_dir_legacy(self, legacy_context):
        """Test session blackboard path under legacy scheme."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_session_blackboard_dir("sess-123", Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard/sessions/sess-123")
        assert path == expected

    def test_session_blackboard_dir_v2(self, v2_context):
        """Test session blackboard path under V2 scheme."""
        resolver = PathResolver(v2_context)
        path = resolver.get_session_blackboard_dir("sess-456", Scope.PROJECT)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/testproject/.blackboard/sessions/sess-456")
        assert path == expected

    def test_session_blackboard_dir_org_scope(self, v2_context):
        """Test session blackboard at org scope."""
        resolver = PathResolver(v2_context)
        path = resolver.get_session_blackboard_dir("sess-789", Scope.ORG)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/.blackboard/sessions/sess-789")
        assert path == expected

    def test_handoff_dir_legacy(self, legacy_context):
        """Test handoff directory under legacy scheme."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_handoff_dir(Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard/handoff")
        assert path == expected

    def test_handoff_dir_v2(self, v2_context):
        """Test handoff directory under V2 scheme."""
        resolver = PathResolver(v2_context)
        path = resolver.get_handoff_dir(Scope.PROJECT)
        expected = Path("/home/testuser/.claude/mnemonic/testorg/testproject/.blackboard/handoff")
        assert path == expected

    def test_legacy_blackboard_dir(self, legacy_context):
        """Test legacy blackboard subdirectory path."""
        resolver = PathResolver(legacy_context)
        path = resolver.get_legacy_blackboard_dir(Scope.PROJECT)
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard/_legacy")
        assert path == expected

    def test_list_session_blackboards_empty(self, tmp_path):
        """Test listing sessions when sessions dir does not exist."""
        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path / "home",
            project_dir=tmp_path / "project",
            memory_root=tmp_path / "home" / ".claude" / "mnemonic",
            scheme=PathScheme.LEGACY,
        )
        resolver = PathResolver(context)
        assert resolver.list_session_blackboards() == []

    def test_list_session_blackboards_all(self, tmp_path):
        """Test listing all session directories."""
        bb = tmp_path / "project" / ".claude" / "mnemonic" / ".blackboard" / "sessions"
        (bb / "sess-a").mkdir(parents=True)
        (bb / "sess-b").mkdir(parents=True)
        # Create a file that should be excluded (not a dir)
        (bb / "stray-file.txt").write_text("not a dir")

        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path / "home",
            project_dir=tmp_path / "project",
            memory_root=tmp_path / "home" / ".claude" / "mnemonic",
            scheme=PathScheme.LEGACY,
        )
        resolver = PathResolver(context)
        dirs = resolver.list_session_blackboards()
        assert len(dirs) == 2
        names = [d.name for d in dirs]
        assert "sess-a" in names
        assert "sess-b" in names

    def test_list_session_blackboards_active_only(self, tmp_path):
        """Test listing only active sessions based on _meta.json."""
        bb = tmp_path / "project" / ".claude" / "mnemonic" / ".blackboard" / "sessions"

        # Active session
        (bb / "sess-active").mkdir(parents=True)
        (bb / "sess-active" / "_meta.json").write_text(json.dumps({"status": "active", "session_id": "sess-active"}))

        # Ended session
        (bb / "sess-ended").mkdir(parents=True)
        (bb / "sess-ended" / "_meta.json").write_text(json.dumps({"status": "ended", "session_id": "sess-ended"}))

        # Session with no meta (excluded from active filter)
        (bb / "sess-nometa").mkdir(parents=True)

        context = PathContext(
            org="testorg",
            project="testproject",
            home_dir=tmp_path / "home",
            project_dir=tmp_path / "project",
            memory_root=tmp_path / "home" / ".claude" / "mnemonic",
            scheme=PathScheme.LEGACY,
        )
        resolver = PathResolver(context)

        active = resolver.list_session_blackboards(active_only=True)
        assert len(active) == 1
        assert active[0].name == "sess-active"

        all_dirs = resolver.list_session_blackboards(active_only=False)
        assert len(all_dirs) == 3


class TestBlackboardMigration:
    """Test migrate_blackboard_to_session_scoped function."""

    def test_creates_structure_from_empty(self, tmp_path):
        """Test migration on empty blackboard creates sessions/ and handoff/."""
        bb = tmp_path / "bb"
        bb.mkdir()

        result = migrate_blackboard_to_session_scoped(bb)
        assert result is True
        assert (bb / "sessions").is_dir()
        assert (bb / "handoff").is_dir()
        # No _legacy since there were no files to migrate
        assert not (bb / "_legacy").exists()

    def test_moves_md_files_to_legacy(self, tmp_path):
        """Test migration moves existing .md files into _legacy/."""
        bb = tmp_path / "bb"
        bb.mkdir()
        (bb / "active-tasks.md").write_text("# Tasks\n")
        (bb / "shared-context.md").write_text("# Context\n")

        result = migrate_blackboard_to_session_scoped(bb)
        assert result is True
        assert (bb / "_legacy" / "active-tasks.md").exists()
        assert (bb / "_legacy" / "shared-context.md").exists()
        # Originals should be gone
        assert not (bb / "active-tasks.md").exists()
        assert not (bb / "shared-context.md").exists()

    def test_extracts_latest_handoff(self, tmp_path):
        """Test migration extracts latest entry from session-notes.md."""
        bb = tmp_path / "bb"
        bb.mkdir()
        (bb / "session-notes.md").write_text("# Notes\n---\nOld entry\n---\nLatest entry here\n")

        migrate_blackboard_to_session_scoped(bb)

        handoff = bb / "handoff" / "latest-handoff.md"
        assert handoff.exists()
        content = handoff.read_text()
        assert "Latest entry here" in content
        assert "Old entry" not in content

    def test_idempotent_returns_false(self, tmp_path):
        """Test migration is idempotent: returns False if _legacy/ exists."""
        bb = tmp_path / "bb"
        bb.mkdir()
        (bb / "some-file.md").write_text("data")

        first = migrate_blackboard_to_session_scoped(bb)
        assert first is True

        second = migrate_blackboard_to_session_scoped(bb)
        assert second is False

    def test_no_handoff_without_session_notes(self, tmp_path):
        """Test migration skips handoff extraction when no session-notes.md."""
        bb = tmp_path / "bb"
        bb.mkdir()
        (bb / "active-tasks.md").write_text("# Tasks\n")

        migrate_blackboard_to_session_scoped(bb)

        assert not (bb / "handoff" / "latest-handoff.md").exists()

    def test_preserves_non_md_files(self, tmp_path):
        """Test migration only moves .md files, leaving others in place."""
        bb = tmp_path / "bb"
        bb.mkdir()
        (bb / "data.md").write_text("markdown")
        (bb / "config.json").write_text("{}")

        migrate_blackboard_to_session_scoped(bb)

        # .md moved to _legacy
        assert (bb / "_legacy" / "data.md").exists()
        # .json left in place
        assert (bb / "config.json").exists()


class TestNewConvenienceFunctions:
    """Test module-level convenience functions for session blackboard."""

    def test_get_session_blackboard_dir(self, monkeypatch, legacy_context):
        """Test convenience get_session_blackboard_dir function."""

        def mock_resolver():
            return PathResolver(legacy_context)

        monkeypatch.setattr("lib.paths.get_default_resolver", mock_resolver)

        path = get_session_blackboard_dir("my-session", "project")
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard/sessions/my-session")
        assert path == expected

    def test_get_handoff_dir(self, monkeypatch, legacy_context):
        """Test convenience get_handoff_dir function."""

        def mock_resolver():
            return PathResolver(legacy_context)

        monkeypatch.setattr("lib.paths.get_default_resolver", mock_resolver)

        path = get_handoff_dir("project")
        expected = Path("/home/testuser/projects/testproject/.claude/mnemonic/.blackboard/handoff")
        assert path == expected

    def test_get_session_blackboard_dir_user_scope(self, monkeypatch, legacy_context):
        """Test convenience function with user scope."""

        def mock_resolver():
            return PathResolver(legacy_context)

        monkeypatch.setattr("lib.paths.get_default_resolver", mock_resolver)

        path = get_session_blackboard_dir("sess-1", "user")
        expected = Path("/home/testuser/.claude/mnemonic/.blackboard/sessions/sess-1")
        assert path == expected

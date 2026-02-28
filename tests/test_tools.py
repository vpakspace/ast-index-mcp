"""Tests for MCP tools — validate parameter handling and error responses."""

from unittest.mock import AsyncMock, patch

import pytest

from ast_index_mcp.server import (
    ast_annotations,
    ast_call_graph,
    ast_file_analysis,
    ast_index_manage,
    ast_module,
    ast_project,
    ast_query,
    ast_references,
    ast_search,
    ast_todo,
)


# Helper to mock run_command
def _patch_run(return_value="mock result"):
    return patch("ast_index_mcp.server.run_command", new_callable=AsyncMock, return_value=return_value)


# ---------------------------------------------------------------------------
# ast_search
# ---------------------------------------------------------------------------

class TestAstSearch:
    async def test_search_default(self):
        with _patch_run("ViewModel: src/main.kt:42") as mock:
            result = await ast_search(query="ViewModel")
            assert "ViewModel" in result
            mock.assert_called_once()
            args = mock.call_args[0]
            assert args[0] == "search"
            assert args[1] == "ViewModel"

    async def test_search_class(self):
        with _patch_run("Fragment: src/ui/Base.kt:10") as mock:
            result = await ast_search(query="Fragment", search_type="class")
            args = mock.call_args[0]
            assert args[0] == "class"

    async def test_search_symbol(self):
        with _patch_run() as mock:
            await ast_search(query="func", search_type="symbol")
            assert mock.call_args[0][0] == "symbol"

    async def test_search_file(self):
        with _patch_run() as mock:
            await ast_search(query="main", search_type="file")
            assert mock.call_args[0][0] == "file"

    async def test_search_fuzzy(self):
        with _patch_run() as mock:
            await ast_search(query="ViewMdl", fuzzy=True)
            assert "--fuzzy" in mock.call_args[0]

    async def test_search_invalid_type(self):
        result = await ast_search(query="test", search_type="invalid")
        assert "Error" in result

    async def test_search_with_project_path(self):
        with _patch_run() as mock:
            await ast_search(query="test", project_path="/my/project")
            assert mock.call_args[1]["project_path"] == "/my/project"

    async def test_search_limit(self):
        with _patch_run() as mock:
            await ast_search(query="test", limit=10)
            assert "--limit" in mock.call_args[0]
            assert "10" in mock.call_args[0]


# ---------------------------------------------------------------------------
# ast_references
# ---------------------------------------------------------------------------

class TestAstReferences:
    async def test_usages(self):
        with _patch_run("repo.kt:15 repository.save()") as mock:
            result = await ast_references(name="Repository")
            assert "repo.kt" in result
            assert mock.call_args[0][0] == "usages"

    async def test_refs(self):
        with _patch_run() as mock:
            await ast_references(name="Foo", ref_type="refs")
            assert mock.call_args[0][0] == "refs"

    async def test_implementations(self):
        with _patch_run() as mock:
            await ast_references(name="Presenter", ref_type="implementations")
            assert mock.call_args[0][0] == "implementations"

    async def test_hierarchy(self):
        with _patch_run() as mock:
            await ast_references(name="BaseClass", ref_type="hierarchy")
            args = mock.call_args[0]
            assert args[0] == "hierarchy"
            assert "--limit" not in args

    async def test_invalid_ref_type(self):
        result = await ast_references(name="X", ref_type="bad")
        assert "Error" in result


# ---------------------------------------------------------------------------
# ast_file_analysis
# ---------------------------------------------------------------------------

class TestAstFileAnalysis:
    async def test_outline(self):
        with _patch_run("class Foo\n  fun bar()") as mock:
            result = await ast_file_analysis(analysis_type="outline", file_path="src/Foo.kt")
            assert "Foo" in result
            assert mock.call_args[0] == ("outline", "src/Foo.kt")

    async def test_imports(self):
        with _patch_run() as mock:
            await ast_file_analysis(analysis_type="imports", file_path="main.py")
            assert mock.call_args[0] == ("imports", "main.py")

    async def test_outline_no_file(self):
        result = await ast_file_analysis(analysis_type="outline")
        assert "Error" in result
        assert "file_path" in result

    async def test_changed(self):
        with _patch_run() as mock:
            await ast_file_analysis(analysis_type="changed")
            assert mock.call_args[0] == ("changed",)

    async def test_changed_with_base(self):
        with _patch_run() as mock:
            await ast_file_analysis(analysis_type="changed", base_branch="develop")
            assert "--base" in mock.call_args[0]
            assert "develop" in mock.call_args[0]

    async def test_invalid_analysis_type(self):
        result = await ast_file_analysis(analysis_type="bad")
        assert "Error" in result


# ---------------------------------------------------------------------------
# ast_call_graph
# ---------------------------------------------------------------------------

class TestAstCallGraph:
    async def test_callers(self):
        with _patch_run() as mock:
            await ast_call_graph(function_name="processData")
            assert mock.call_args[0][0] == "callers"

    async def test_call_tree(self):
        with _patch_run() as mock:
            await ast_call_graph(function_name="main", graph_type="call-tree")
            assert mock.call_args[0][0] == "call-tree"

    async def test_invalid_graph_type(self):
        result = await ast_call_graph(function_name="f", graph_type="bad")
        assert "Error" in result


# ---------------------------------------------------------------------------
# ast_module
# ---------------------------------------------------------------------------

class TestAstModule:
    async def test_deps(self):
        with _patch_run() as mock:
            await ast_module(module_name="core")
            assert mock.call_args[0] == ("deps", "core")

    async def test_dependents(self):
        with _patch_run() as mock:
            await ast_module(module_name="core", action="dependents")
            assert mock.call_args[0][0] == "dependents"

    async def test_unused_deps(self):
        with _patch_run() as mock:
            await ast_module(module_name="app", action="unused-deps")
            assert mock.call_args[0][0] == "unused-deps"

    async def test_api(self):
        with _patch_run() as mock:
            await ast_module(module_name="core", action="api")
            assert mock.call_args[0][0] == "api"

    async def test_module_find(self):
        with _patch_run() as mock:
            await ast_module(module_name="auth", action="module")
            assert mock.call_args[0] == ("module", "auth")

    async def test_invalid_action(self):
        result = await ast_module(module_name="x", action="bad")
        assert "Error" in result


# ---------------------------------------------------------------------------
# ast_project
# ---------------------------------------------------------------------------

class TestAstProject:
    async def test_stats(self):
        with _patch_run("Files: 100\nSymbols: 5000") as mock:
            result = await ast_project()
            assert "Files" in result
            assert mock.call_args[0] == ("stats",)

    async def test_map(self):
        with _patch_run() as mock:
            await ast_project(analysis_type="map")
            assert mock.call_args[0] == ("map",)

    async def test_map_with_module(self):
        with _patch_run() as mock:
            await ast_project(analysis_type="map", module_name="core")
            assert "--module" in mock.call_args[0]

    async def test_conventions(self):
        with _patch_run() as mock:
            await ast_project(analysis_type="conventions")
            assert mock.call_args[0] == ("conventions",)

    async def test_schema(self):
        with _patch_run() as mock:
            await ast_project(analysis_type="schema")
            assert mock.call_args[0] == ("schema",)

    async def test_invalid_type(self):
        result = await ast_project(analysis_type="bad")
        assert "Error" in result


# ---------------------------------------------------------------------------
# ast_index_manage
# ---------------------------------------------------------------------------

class TestAstIndexManage:
    async def test_rebuild(self):
        with _patch_run("Indexed 5000 symbols") as mock:
            result = await ast_index_manage(action="rebuild")
            assert "Indexed" in result

    async def test_rebuild_with_threads(self):
        with _patch_run() as mock:
            await ast_index_manage(action="rebuild", threads=8)
            assert "--threads" in mock.call_args[0]
            assert "8" in mock.call_args[0]

    async def test_update(self):
        with _patch_run() as mock:
            await ast_index_manage(action="update")
            assert mock.call_args[0] == ("update",)

    async def test_version(self):
        with _patch_run("ast-index v3.21.0") as mock:
            result = await ast_index_manage(action="version")
            assert "3.21.0" in result

    async def test_invalid_action(self):
        result = await ast_index_manage(action="bad")
        assert "Error" in result


# ---------------------------------------------------------------------------
# ast_query
# ---------------------------------------------------------------------------

class TestAstQuery:
    async def test_select_query(self):
        with _patch_run('[{"name": "Foo"}]') as mock:
            result = await ast_query(sql="SELECT name FROM symbols LIMIT 5")
            assert "Foo" in result
            assert mock.call_args[0] == ("query", "SELECT name FROM symbols LIMIT 5")
            assert mock.call_args[1]["parse_json"] is True


# ---------------------------------------------------------------------------
# ast_todo
# ---------------------------------------------------------------------------

class TestAstTodo:
    async def test_todo_no_pattern(self):
        with _patch_run("TODO: fix this") as mock:
            result = await ast_todo()
            assert "TODO" in result
            args = mock.call_args[0]
            assert args[0] == "todo"

    async def test_todo_with_pattern(self):
        with _patch_run() as mock:
            await ast_todo(pattern="FIXME")
            assert "FIXME" in mock.call_args[0]


# ---------------------------------------------------------------------------
# ast_annotations
# ---------------------------------------------------------------------------

class TestAstAnnotations:
    async def test_deprecated(self):
        with _patch_run() as mock:
            await ast_annotations(annotation_type="deprecated")
            assert mock.call_args[0][0] == "deprecated"

    async def test_inject_with_query(self):
        with _patch_run() as mock:
            await ast_annotations(annotation_type="inject", query="Repository")
            assert mock.call_args[0] == ("inject", "Repository", "--limit", "50")

    async def test_annotations_requires_query(self):
        result = await ast_annotations(annotation_type="annotations")
        assert "Error" in result
        assert "query is required" in result

    async def test_extensions_requires_query(self):
        result = await ast_annotations(annotation_type="extensions")
        assert "Error" in result

    async def test_composables(self):
        with _patch_run() as mock:
            await ast_annotations(annotation_type="composables")
            assert mock.call_args[0][0] == "composables"

    async def test_flows(self):
        with _patch_run() as mock:
            await ast_annotations(annotation_type="flows", query="state")
            assert "flows" in mock.call_args[0]

    async def test_invalid_annotation_type(self):
        result = await ast_annotations(annotation_type="nonexistent")
        assert "Error" in result

    async def test_all_valid_types(self):
        valid = (
            "deprecated", "inject", "annotations", "extensions", "provides",
            "composables", "flows", "previews", "suspend", "suppress", "deeplinks",
        )
        for t in valid:
            query = "X" if t in ("annotations", "extensions", "provides", "inject") else None
            with _patch_run():
                result = await ast_annotations(annotation_type=t, query=query)
                assert "Error" not in result

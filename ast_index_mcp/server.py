"""FastMCP server with 10 tools wrapping ast-index CLI commands."""

from fastmcp import FastMCP

from .config import settings
from .errors import AstIndexError
from .runner import run_command

mcp = FastMCP(
    "ast-index",
    instructions="Fast code search via AST (tree-sitter) + SQLite FTS5. "
    "Supports 16 languages, 50+ commands, up to 260x faster than grep.",
)


def _error_response(e: Exception) -> str:
    return f"Error: {e}"


# ---------------------------------------------------------------------------
# 1. ast_search — search, symbol, class, file
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_search(
    query: str,
    search_type: str = "search",
    project_path: str | None = None,
    fuzzy: bool = False,
    limit: int = 50,
) -> str:
    """Search code symbols, classes, files in indexed codebase.

    Args:
        query: Search query string (symbol name, class name, file pattern).
        search_type: Type of search — "search" (universal), "symbol" (any symbol),
            "class" (classes/interfaces/structs), "file" (find files by pattern).
        project_path: Project directory (defaults to configured path).
        fuzzy: Enable fuzzy matching.
        limit: Max number of results.
    """
    if search_type not in ("search", "symbol", "class", "file"):
        return "Error: search_type must be one of: search, symbol, class, file"

    args = [search_type, query, "--limit", str(limit)]
    if fuzzy and search_type in ("search", "symbol", "class"):
        args.append("--fuzzy")

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 2. ast_references — refs, usages, implementations, hierarchy
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_references(
    name: str,
    ref_type: str = "usages",
    project_path: str | None = None,
    limit: int = 50,
) -> str:
    """Find references, usages, implementations, or class hierarchy.

    Args:
        name: Symbol or class name to look up.
        ref_type: Type — "usages" (symbol usage sites), "refs" (cross-references),
            "implementations" (classes implementing interface/parent),
            "hierarchy" (class inheritance tree).
        project_path: Project directory.
        limit: Max results.
    """
    if ref_type not in ("usages", "refs", "implementations", "hierarchy"):
        return "Error: ref_type must be one of: usages, refs, implementations, hierarchy"

    args = [ref_type, name]
    if ref_type != "hierarchy":
        args.extend(["--limit", str(limit)])

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 3. ast_file_analysis — outline, imports, changed
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_file_analysis(
    analysis_type: str = "changed",
    file_path: str | None = None,
    base_branch: str | None = None,
    project_path: str | None = None,
) -> str:
    """Analyze file structure: outline (symbols), imports, or git-changed symbols.

    Args:
        analysis_type: "outline" (symbols in file), "imports" (file imports),
            "changed" (symbols changed since base branch).
        file_path: Required for "outline" and "imports" — path to file.
        base_branch: For "changed" — base git branch to diff against.
        project_path: Project directory.
    """
    if analysis_type not in ("outline", "imports", "changed"):
        return "Error: analysis_type must be one of: outline, imports, changed"

    if analysis_type in ("outline", "imports"):
        if not file_path:
            return f"Error: file_path is required for '{analysis_type}'"
        args = [analysis_type, file_path]
    else:
        args = ["changed"]
        if base_branch:
            args.extend(["--base", base_branch])

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 4. ast_call_graph — callers, call-tree
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_call_graph(
    function_name: str,
    graph_type: str = "callers",
    project_path: str | None = None,
    limit: int = 50,
) -> str:
    """Find function callers or build call tree.

    Args:
        function_name: Function/method name.
        graph_type: "callers" (who calls this function) or
            "call-tree" (functions called by this function).
        project_path: Project directory.
        limit: Max results.
    """
    if graph_type not in ("callers", "call-tree"):
        return "Error: graph_type must be one of: callers, call-tree"

    args = [graph_type, function_name, "--limit", str(limit)]

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 5. ast_module — module, deps, dependents, unused-deps, api
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_module(
    module_name: str,
    action: str = "deps",
    project_path: str | None = None,
) -> str:
    """Analyze modules and their dependencies.

    Args:
        module_name: Module name or pattern.
        action: "module" (find modules), "deps" (module dependencies),
            "dependents" (who depends on this module),
            "unused-deps" (find unused dependencies),
            "api" (public API of module).
        project_path: Project directory.
    """
    if action not in ("module", "deps", "dependents", "unused-deps", "api"):
        return "Error: action must be one of: module, deps, dependents, unused-deps, api"

    args = [action, module_name]

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 6. ast_project — stats, map, conventions, schema
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_project(
    analysis_type: str = "stats",
    module_name: str | None = None,
    project_path: str | None = None,
) -> str:
    """Get project overview: statistics, map, conventions, or DB schema.

    Args:
        analysis_type: "stats" (index statistics), "map" (project structure overview),
            "conventions" (detected patterns/frameworks),
            "schema" (database tables and columns).
        module_name: For "map" — optional module to drill into.
        project_path: Project directory.
    """
    if analysis_type not in ("stats", "map", "conventions", "schema"):
        return "Error: analysis_type must be one of: stats, map, conventions, schema"

    args = [analysis_type]
    if analysis_type == "map" and module_name:
        args.extend(["--module", module_name])

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 7. ast_index_manage — rebuild, update, clear
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_index_manage(
    action: str = "rebuild",
    project_type: str | None = None,
    threads: int | None = None,
    project_path: str | None = None,
) -> str:
    """Manage the code index: rebuild, update, or clear.

    Args:
        action: "rebuild" (full reindex), "update" (incremental update),
            "clear" (delete index), "version" (show version).
        project_type: For "rebuild" — force project type detection.
        threads: For "rebuild" — parallel threads count.
        project_path: Project directory.
    """
    if action not in ("rebuild", "update", "clear", "version"):
        return "Error: action must be one of: rebuild, update, clear, version"

    args = [action]
    if action == "rebuild":
        if project_type:
            args.extend(["--type", project_type])
        if threads:
            args.extend(["--threads", str(threads)])

    timeout = settings.ast_index_rebuild_timeout if action == "rebuild" else None

    try:
        return await run_command(*args, project_path=project_path, timeout=timeout)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 8. ast_query — raw SQL (SELECT only)
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_query(
    sql: str,
    project_path: str | None = None,
) -> str:
    """Execute raw SQL query against the ast-index SQLite database.

    Only SELECT and WITH statements are allowed (mutations are blocked).
    Use 'ast_project(analysis_type="schema")' to see available tables.

    Args:
        sql: SQL query (SELECT/WITH only).
        project_path: Project directory.
    """
    try:
        return await run_command("query", sql, project_path=project_path, parse_json=True)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 9. ast_todo — TODO/FIXME/HACK comments
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_todo(
    pattern: str | None = None,
    project_path: str | None = None,
    limit: int = 50,
) -> str:
    """Find TODO, FIXME, and HACK comments in codebase.

    Args:
        pattern: Optional filter pattern.
        project_path: Project directory.
        limit: Max results.
    """
    args = ["todo"]
    if pattern:
        args.append(pattern)
    args.extend(["--limit", str(limit)])

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)


# ---------------------------------------------------------------------------
# 10. ast_annotations — deprecated, inject, annotations, extensions, etc.
# ---------------------------------------------------------------------------

@mcp.tool()
async def ast_annotations(
    annotation_type: str,
    query: str | None = None,
    project_path: str | None = None,
    limit: int = 50,
) -> str:
    """Find annotations, decorators, and language-specific patterns.

    Args:
        annotation_type: Type of annotation to search:
            "deprecated" — @Deprecated items,
            "inject" — @Inject/@Autowired points,
            "annotations" — classes with specific annotation,
            "extensions" — extension functions for a type,
            "provides" — @Provides/@Binds for a type,
            "composables" — @Composable functions,
            "flows" — Flow/StateFlow/SharedFlow,
            "previews" — @Preview functions,
            "suspend" — suspend functions,
            "suppress" — @Suppress annotations,
            "deeplinks" — deeplinks.
        query: Search query (required for "annotations", "extensions", "provides", "inject";
            optional filter for others).
        project_path: Project directory.
        limit: Max results.
    """
    valid_types = (
        "deprecated", "inject", "annotations", "extensions", "provides",
        "composables", "flows", "previews", "suspend", "suppress", "deeplinks",
    )
    if annotation_type not in valid_types:
        return f"Error: annotation_type must be one of: {', '.join(valid_types)}"

    requires_query = ("annotations", "extensions", "provides", "inject")
    if annotation_type in requires_query and not query:
        return f"Error: query is required for annotation_type='{annotation_type}'"

    args = [annotation_type]
    if query:
        args.append(query)
    args.extend(["--limit", str(limit)])

    try:
        return await run_command(*args, project_path=project_path)
    except AstIndexError as e:
        return _error_response(e)

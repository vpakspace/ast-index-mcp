"""Custom exceptions for ast-index MCP server."""


class AstIndexError(Exception):
    """Base exception for ast-index operations."""


class BinaryNotFoundError(AstIndexError):
    """ast-index binary not found in PATH or configured location."""


class IndexNotBuiltError(AstIndexError):
    """Index has not been built yet. Run ast_index_manage(action='rebuild') first."""


class CommandTimeoutError(AstIndexError):
    """Command exceeded the configured timeout."""


class CommandFailedError(AstIndexError):
    """Command exited with non-zero status."""

    def __init__(self, message: str, returncode: int, stderr: str = ""):
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr

"""Configuration via environment variables."""

import shutil

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """ast-index MCP server settings.

    All values can be overridden via environment variables prefixed with AST_INDEX_.
    """

    ast_index_binary: str = ""
    ast_index_project_path: str = "."
    ast_index_default_timeout: int = 60
    ast_index_rebuild_timeout: int = 300

    model_config = {"env_prefix": ""}

    def get_binary(self) -> str:
        """Resolve ast-index binary path. Checks configured path, then PATH."""
        if self.ast_index_binary:
            return self.ast_index_binary
        found = shutil.which("ast-index")
        if found:
            return found
        raise FileNotFoundError(
            "ast-index binary not found. Set AST_INDEX_BINARY env var "
            "or ensure ast-index is in PATH."
        )


settings = Settings()

"""Tests for config module."""

import shutil
from unittest.mock import patch

import pytest

from ast_index_mcp.config import Settings


class TestSettings:
    def test_default_values(self):
        s = Settings(ast_index_binary="", ast_index_project_path=".", ast_index_default_timeout=60, ast_index_rebuild_timeout=300)
        assert s.ast_index_project_path == "."
        assert s.ast_index_default_timeout == 60
        assert s.ast_index_rebuild_timeout == 300

    def test_get_binary_configured(self):
        s = Settings(ast_index_binary="/custom/ast-index")
        assert s.get_binary() == "/custom/ast-index"

    def test_get_binary_from_path(self):
        s = Settings(ast_index_binary="")
        with patch.object(shutil, "which", return_value="/usr/local/bin/ast-index"):
            assert s.get_binary() == "/usr/local/bin/ast-index"

    def test_get_binary_not_found(self):
        s = Settings(ast_index_binary="")
        with patch.object(shutil, "which", return_value=None):
            with pytest.raises(FileNotFoundError, match="ast-index binary not found"):
                s.get_binary()

    def test_env_override(self):
        with patch.dict("os.environ", {"AST_INDEX_BINARY": "/env/ast-index", "AST_INDEX_DEFAULT_TIMEOUT": "120"}):
            s = Settings()
            assert s.ast_index_binary == "/env/ast-index"
            assert s.ast_index_default_timeout == 120

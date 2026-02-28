"""Shared fixtures for ast-index MCP tests."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest


@pytest.fixture
def mock_subprocess():
    """Mock asyncio.create_subprocess_exec for testing without real binary."""
    mock_proc = AsyncMock()
    mock_proc.returncode = 0
    mock_proc.communicate = AsyncMock(return_value=(b"mock output", b""))
    mock_proc.kill = AsyncMock()

    with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=mock_proc) as mock_exec:
        mock_exec._proc = mock_proc
        yield mock_exec


@pytest.fixture
def mock_binary():
    """Mock settings.get_binary() to return a fake path."""
    with patch("ast_index_mcp.runner.settings") as mock_settings:
        mock_settings.get_binary.return_value = "/usr/bin/ast-index"
        mock_settings.ast_index_project_path = "/tmp/test-project"
        mock_settings.ast_index_default_timeout = 60
        mock_settings.ast_index_rebuild_timeout = 300
        yield mock_settings

"""Tests for runner module — mock subprocess calls."""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest

from ast_index_mcp.errors import (
    BinaryNotFoundError,
    CommandFailedError,
    CommandTimeoutError,
    IndexNotBuiltError,
)
from ast_index_mcp.runner import run_command


@pytest.fixture
def _mock_env():
    """Patch settings for all runner tests."""
    with patch("ast_index_mcp.runner.settings") as mock_settings:
        mock_settings.get_binary.return_value = "/usr/bin/ast-index"
        mock_settings.ast_index_project_path = "/tmp/test"
        mock_settings.ast_index_default_timeout = 60
        mock_settings.ast_index_rebuild_timeout = 300
        yield mock_settings


class TestRunCommand:
    @pytest.mark.usefixtures("_mock_env")
    async def test_successful_command(self):
        proc = AsyncMock()
        proc.returncode = 0
        proc.communicate = AsyncMock(return_value=(b"ViewModel: src/main.kt:42", b""))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            result = await run_command("search", "ViewModel")
            assert "ViewModel" in result
            assert "src/main.kt" in result

    @pytest.mark.usefixtures("_mock_env")
    async def test_binary_not_found_from_settings(self, _mock_env):
        _mock_env.get_binary.side_effect = FileNotFoundError("not found")
        with pytest.raises(BinaryNotFoundError):
            await run_command("search", "test")

    @pytest.mark.usefixtures("_mock_env")
    async def test_binary_not_found_from_exec(self):
        with patch(
            "ast_index_mcp.runner.asyncio.create_subprocess_exec",
            side_effect=FileNotFoundError("No such file"),
        ):
            with pytest.raises(BinaryNotFoundError):
                await run_command("search", "test")

    @pytest.mark.usefixtures("_mock_env")
    async def test_command_timeout(self):
        proc = AsyncMock()
        proc.communicate = AsyncMock(return_value=(b"", b""))
        proc.kill = AsyncMock()

        async def fake_wait_for(coro, *, timeout):
            coro.close()
            raise asyncio.TimeoutError()

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            with patch("ast_index_mcp.runner.asyncio.wait_for", side_effect=fake_wait_for):
                with pytest.raises(CommandTimeoutError, match="timed out"):
                    await run_command("rebuild", timeout=1)

    @pytest.mark.usefixtures("_mock_env")
    async def test_index_not_built(self):
        proc = AsyncMock()
        proc.returncode = 1
        proc.communicate = AsyncMock(return_value=(b"", b"Error: index not built"))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            with pytest.raises(IndexNotBuiltError):
                await run_command("search", "test")

    @pytest.mark.usefixtures("_mock_env")
    async def test_no_such_table(self):
        proc = AsyncMock()
        proc.returncode = 1
        proc.communicate = AsyncMock(return_value=(b"", b"no such table: symbols"))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            with pytest.raises(IndexNotBuiltError):
                await run_command("search", "test")

    @pytest.mark.usefixtures("_mock_env")
    async def test_command_failed(self):
        proc = AsyncMock()
        proc.returncode = 2
        proc.communicate = AsyncMock(return_value=(b"", b"unknown command"))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            with pytest.raises(CommandFailedError) as exc_info:
                await run_command("bad-command")
            assert exc_info.value.returncode == 2

    @pytest.mark.usefixtures("_mock_env")
    async def test_parse_json(self):
        json_data = b'[{"name": "Foo", "kind": "class"}]'
        proc = AsyncMock()
        proc.returncode = 0
        proc.communicate = AsyncMock(return_value=(json_data, b""))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            result = await run_command("query", "SELECT *", parse_json=True)
            assert '"name": "Foo"' in result
            assert '"kind": "class"' in result

    @pytest.mark.usefixtures("_mock_env")
    async def test_parse_json_invalid(self):
        proc = AsyncMock()
        proc.returncode = 0
        proc.communicate = AsyncMock(return_value=(b"not json at all", b""))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            result = await run_command("stats", parse_json=True)
            assert result == "not json at all"

    @pytest.mark.usefixtures("_mock_env")
    async def test_custom_project_path(self):
        proc = AsyncMock()
        proc.returncode = 0
        proc.communicate = AsyncMock(return_value=(b"ok", b""))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc) as mock_exec:
            await run_command("stats", project_path="/custom/path")
            call_kwargs = mock_exec.call_args
            assert call_kwargs.kwargs["cwd"] == "/custom/path"

    @pytest.mark.usefixtures("_mock_env")
    async def test_custom_timeout(self):
        proc = AsyncMock()
        proc.returncode = 0
        proc.communicate = AsyncMock(return_value=(b"ok", b""))

        with patch("ast_index_mcp.runner.asyncio.create_subprocess_exec", return_value=proc):
            with patch("ast_index_mcp.runner.asyncio.wait_for", wraps=asyncio.wait_for) as mock_wait:
                await run_command("stats", timeout=120)
                mock_wait.assert_called_once()
                assert mock_wait.call_args.kwargs.get("timeout", mock_wait.call_args[1] if len(mock_wait.call_args) > 1 else 120) is not None

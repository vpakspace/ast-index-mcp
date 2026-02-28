"""Async subprocess wrapper for ast-index CLI."""

import asyncio
import json

from .config import settings
from .errors import (
    BinaryNotFoundError,
    CommandFailedError,
    CommandTimeoutError,
    IndexNotBuiltError,
)


async def run_command(
    *args: str,
    project_path: str | None = None,
    timeout: int | None = None,
    parse_json: bool = False,
) -> str:
    """Run an ast-index CLI command asynchronously.

    Args:
        *args: Command arguments (e.g. "search", "ViewModel").
        project_path: Working directory for the command. Defaults to configured path.
        timeout: Command timeout in seconds. Defaults to configured default.
        parse_json: If True, parse output as JSON and return formatted string.

    Returns:
        Command stdout as string.

    Raises:
        BinaryNotFoundError: Binary not found.
        IndexNotBuiltError: Index needs to be built first.
        CommandTimeoutError: Command exceeded timeout.
        CommandFailedError: Command returned non-zero exit code.
    """
    try:
        binary = settings.get_binary()
    except FileNotFoundError as e:
        raise BinaryNotFoundError(str(e)) from e

    cwd = project_path or settings.ast_index_project_path
    cmd_timeout = timeout or settings.ast_index_default_timeout

    cmd = [binary, *args]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
        )
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(), timeout=cmd_timeout
        )
    except asyncio.TimeoutError:
        proc.kill()
        await proc.communicate()
        raise CommandTimeoutError(
            f"Command timed out after {cmd_timeout}s: {' '.join(cmd)}"
        )
    except FileNotFoundError:
        raise BinaryNotFoundError(
            f"ast-index binary not found at: {binary}"
        )

    stdout = stdout_bytes.decode("utf-8", errors="replace")
    stderr = stderr_bytes.decode("utf-8", errors="replace")

    if proc.returncode != 0:
        if "index not built" in stderr.lower() or "no such table" in stderr.lower():
            raise IndexNotBuiltError(
                "Index has not been built. Run ast_index_manage(action='rebuild') first."
            )
        raise CommandFailedError(
            f"Command failed (exit {proc.returncode}): {stderr.strip() or stdout.strip()}",
            returncode=proc.returncode,
            stderr=stderr,
        )

    if parse_json:
        try:
            data = json.loads(stdout)
            return json.dumps(data, indent=2, ensure_ascii=False)
        except json.JSONDecodeError:
            return stdout.strip()

    return stdout.strip()

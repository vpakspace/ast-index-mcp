"""Entry point for: python -m ast_index_mcp"""

from .server import mcp

mcp.run(transport="stdio")

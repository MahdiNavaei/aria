# Managed MCP Path

This directory is the single managed path for ARIA-approved MCP runtime entrypoints.

Current managed launcher:

- `launch_node_mcp.js`: runs vendored Node MCP servers (`cursor`, `playwright`, `mcp-playwright`, `filesystem`, `memory`, `sequentialthinking`) through one stable command path.
- `launch_python_mcp.py`: runs vendored Python MCP servers (`fetch`, `git`, `time`, `windows`) through one stable command path.

Example:

```powershell
python tools/mcp/managed/launch_python_mcp.py fetch
node tools/mcp/managed/launch_node_mcp.js playwright
```

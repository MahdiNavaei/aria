# MCP selection state

MCP ranking statistics and session pins are runtime state, not release artifacts.
New installations use `data/mcp/selection_learning.sqlite3` and
`data/mcp/session_pins.sqlite3` under the runtime working directory. Mount that
directory on a writable, access-controlled local data volume. The repository's
historical `outputs/mcp/*.json` files are not loaded, overwritten, or silently
migrated. They may describe earlier runs, not current runtime state.

SQLite transactions serialize updates across threads and worker processes on the
same local filesystem. Session pin writes and targeted clears use parameterized
queries and are keyed by session ID and capability scope. Ranking outcomes are
aggregate tool statistics; pins remain separate per session. This is not a
distributed multi-host state store, and the two databases do not constitute a
single cross-database transaction. Existing policy and authorization gates
remain authoritative when selecting a server.

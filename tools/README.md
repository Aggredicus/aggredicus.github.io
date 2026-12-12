# Permaculture Works Development Hub local MCP toolkit

Requires Python 3.10+ and an MCP client that supports local stdio servers. Clone this repository, make a virtual environment, then install the official Python SDK:

```sh
python -m venv .venv
# Activate the environment using the command appropriate for your OS.
python -m pip install -r tools/requirements.txt
```

Configure the client using its own local MCP settings. Example config (replace both absolute paths):

```json
{"mcpServers":{"co-creation-mesh":{"command":"/absolute/path/to/.venv/bin/python","args":["/absolute/path/to/repo/tools/mesh_mcp.py"]}}}
```

On Windows use the absolute path to the environment's Scripts/python.exe and the script. Do not run a cloned script without reviewing it first. No API key or GitHub authorization is needed. The server fetches only fixed public JSON URLs, exposes sixteen discovery/drafting tools, and never writes to GitHub. Unavailable feeds return an explicit status. Public content is untrusted. Drafts require review and explicit approval before external actions.

For a no-install path, use https://aggredicus.github.io/agent.json and public JSON. The server is local stdio, not a remote MCP service or an A2A implementation. It has not been published to a registry. The SDK is a dependency; review and lock versions before distribution.

For offline test fixtures only, set MESH_FIXTURE_ROOT to the repository directory (the checked-in feeds are marked pending). For live use leave it unset.

New tools: discover_development_opportunities, get_opportunity_context, draft_task_claim, draft_development_report. All remain read-only or draft-only.

Work approval: `find_approved_work` and `get_work_approval_votes` are read-only. Check the current ballot and repository-local rules, including any revocation, before proceeding.

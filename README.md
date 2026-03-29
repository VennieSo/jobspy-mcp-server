# jobspy-mcp-server

An MCP server that exposes [JobSpy](https://github.com/speedyapply/JobSpy) job scraping as a tool for Claude Desktop.

## Installation

```bash
uv sync
```

## Claude Desktop Setup

Add this to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "jobspy": {
      "command": "~/.local/bin/uv",
      "args": [
        "run",
        "--directory",
        "~/Projects/mcp-servers/jobspy-mcp-server",
        "jobspy-mcp-server"
      ]
    }
  }
}
```

Restart Claude Desktop after saving. The `jobspy` server will appear in your MCP tools.

## Tool: `search_jobs`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `search_term` | str | required | Job title/keywords |
| `location` | str | `"USA"` | City/state e.g. `"San Francisco, CA"` |
| `site_name` | list[str] | `["indeed","linkedin","glassdoor"]` | Boards: indeed, linkedin, zip_recruiter, glassdoor, google, bayt, naukri |
| `results_wanted` | int | `20` | Max results per site |
| `hours_old` | int | `72` | Only postings newer than N hours |
| `country_indeed` | str | `"USA"` | Country for Indeed (e.g. `"UK"`) |
| `google_search_term` | str | `""` | Override Google query directly |
| `linkedin_fetch_description` | bool | `false` | Fetch full LinkedIn descriptions (slower) |
| `is_remote` | bool\|null | `null` | `true`=remote only, `false`=on-site only |
| `job_type` | str\|null | `null` | `fulltime`, `parttime`, `internship`, `contract` |

## Example prompts

- "Find 10 remote Python engineer jobs posted in the last 24 hours"
- "Search for data scientist roles in New York on LinkedIn and Indeed"
- "Find full-time software engineering internships"

## Notes

- Scraping can take 10–30 seconds depending on the number of sites and results
- LinkedIn rate-limits aggressively; use `linkedin_fetch_description=false` (default) to stay faster
- For heavy usage, pass proxies via a code wrapper or extend the server with a `proxies` parameter

from __future__ import annotations

import logging
import math
from typing import Any

import pandas as pd
from jobspy import scrape_jobs
from mcp.server.fastmcp import FastMCP, Context

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("jobspy-mcp")

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------
mcp = FastMCP("JobSpy")

VALID_SITES = [
    "indeed", "linkedin", "glassdoor", "zip_recruiter",
    "google", "bayt", "naukri", "bdjobs",
]


def _df_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a JobSpy DataFrame to a JSON-safe list of dicts."""
    df = df.where(pd.notna(df), other=None)
    records = df.to_dict(orient="records")
    cleaned = []
    for record in records:
        clean: dict[str, Any] = {}
        for k, v in record.items():
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                clean[k] = None
            elif isinstance(v, pd.Timestamp):
                clean[k] = v.isoformat()
            elif hasattr(v, "item"):  # numpy scalar → Python native
                clean[k] = v.item()
            else:
                clean[k] = v
        cleaned.append(clean)
    return cleaned


@mcp.tool()
async def search_jobs(
    search_term: str,
    ctx: Context,
    location: str = "USA",
    site_name: list[str] | None = None,
    results_wanted: int = 20,
    hours_old: int = 72,
    country_indeed: str = "USA",
    google_search_term: str = "",
    linkedin_fetch_description: bool = False,
    is_remote: bool | None = None,
    job_type: str | None = None,
    distance: int = 50,
    easy_apply: bool | None = None,
    offset: int = 0,
    enforce_annual_salary: bool = False,
) -> list[dict[str, Any]]:
    """Search for jobs across multiple job boards using JobSpy.

    Args:
        search_term: Job title/keywords e.g. "senior Python engineer"
        ctx: MCP context for progress reporting
        location: City/state e.g. "San Francisco, CA". Default: "USA"
        site_name: Boards to search. Options: indeed, linkedin, zip_recruiter,
            glassdoor, google, bayt, naukri, bdjobs.
            Default: [indeed, linkedin, glassdoor]
        results_wanted: Max results per site. Default: 20
        hours_old: Only postings newer than N hours. Default: 72
        country_indeed: Country for Indeed/Glassdoor e.g. "USA", "UK". Default: "USA"
        google_search_term: Override Google query directly (only used if non-empty)
        linkedin_fetch_description: Fetch full LinkedIn descriptions (slower). Default: False
        is_remote: True=remote only, False=on-site only, None=no filter.
        job_type: fulltime, parttime, internship, contract, or None for no filter.
        distance: Search radius in miles from location (1-100). Default: 50
        easy_apply: Filter for jobs hosted on the job board site. Default: None (no filter).
        offset: Skip N results for pagination. Default: 0
        enforce_annual_salary: Normalise all wages to annual salary. Default: False

    Note — upstream filtering limitations:
        Indeed:   only ONE of hours_old, job_type+is_remote, or easy_apply may be active.
        LinkedIn: only ONE of hours_old or easy_apply may be active.
        If multiple are set, Indeed/LinkedIn will silently ignore some filters.
    """
    if site_name is None:
        site_name = ["indeed", "linkedin", "glassdoor"]

    # --- Site name validation ---
    invalid = [s for s in site_name if s not in VALID_SITES]
    if invalid:
        msg = f"Invalid site names: {invalid}. Valid options: {VALID_SITES}"
        logger.warning(msg)
        await ctx.warning(msg)
        return [{"error": msg}]

    logger.info("Starting job search: %s (location=%s, sites=%s)", search_term, location, site_name)
    await ctx.info(f"Searching for '{search_term}' jobs…")
    await ctx.report_progress(progress=0.1, total=1.0)

    # --- Build kwargs for scrape_jobs ---
    kwargs: dict[str, Any] = {
        "site_name": site_name,
        "search_term": search_term,
        "location": location,
        "results_wanted": results_wanted,
        "hours_old": hours_old,
        "country_indeed": country_indeed,
        "linkedin_fetch_description": linkedin_fetch_description,
        "distance": distance,
        "offset": offset,
        "enforce_annual_salary": enforce_annual_salary,
        "description_format": "markdown",
        "verbose": 0,
    }
    if google_search_term:
        kwargs["google_search_term"] = google_search_term
    if is_remote is not None:
        kwargs["is_remote"] = is_remote
    if job_type is not None:
        kwargs["job_type"] = job_type
    if easy_apply is not None:
        kwargs["easy_apply"] = easy_apply

    # --- Scrape ---
    try:
        await ctx.report_progress(progress=0.2, total=1.0)
        df: pd.DataFrame = scrape_jobs(**kwargs)
        await ctx.report_progress(progress=0.9, total=1.0)
    except Exception as exc:
        logger.error("scrape_jobs failed: %s", exc)
        await ctx.error(f"Job search failed: {exc}")
        return [{"error": str(exc)}]

    if df.empty:
        logger.info("No results for '%s'", search_term)
        await ctx.warning("No jobs found matching the search criteria")
        return []

    results = _df_to_records(df)
    logger.info("Found %d jobs for '%s'", len(results), search_term)
    await ctx.report_progress(progress=1.0, total=1.0)
    return results


def main() -> None:
    logger.info("Starting JobSpy MCP Server…")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

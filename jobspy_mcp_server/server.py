from __future__ import annotations

import math
from typing import Any

import pandas as pd
from jobspy import scrape_jobs
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("JobSpy")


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
def search_jobs(
    search_term: str,
    location: str = "USA",
    site_name: list[str] | None = None,
    results_wanted: int = 20,
    hours_old: int = 72,
    country_indeed: str = "USA",
    google_search_term: str = "",
    linkedin_fetch_description: bool = False,
    is_remote: bool | None = None,
    job_type: str | None = None,
) -> list[dict[str, Any]]:
    """Search for jobs across multiple job boards using JobSpy.

    Args:
        search_term: Job title/keywords e.g. "senior Python engineer"
        location: City/state e.g. "San Francisco, CA". Default: "USA"
        site_name: Boards to search. Options: indeed, linkedin, zip_recruiter,
            glassdoor, google, bayt, naukri. Default: [indeed, linkedin, glassdoor]
        results_wanted: Max results per site. Default: 20
        hours_old: Only postings newer than N hours. Default: 72
        country_indeed: Country for Indeed e.g. "USA", "UK". Default: "USA"
        google_search_term: Override Google query directly (only used if non-empty)
        linkedin_fetch_description: Fetch full LinkedIn descriptions (slower). Default: False
        is_remote: True=remote only, False=on-site only, None=no filter
        job_type: fulltime, parttime, internship, contract, or None for no filter
    """
    if site_name is None:
        site_name = ["indeed", "linkedin", "glassdoor"]

    kwargs: dict[str, Any] = {
        "site_name": site_name,
        "search_term": search_term,
        "location": location,
        "results_wanted": results_wanted,
        "hours_old": hours_old,
        "country_indeed": country_indeed,
        "linkedin_fetch_description": linkedin_fetch_description,
    }
    if google_search_term:
        kwargs["google_search_term"] = google_search_term

    df: pd.DataFrame = scrape_jobs(**kwargs)
    results = _df_to_records(df)

    if is_remote is not None:
        results = [r for r in results if r.get("is_remote") == is_remote]
    if job_type is not None:
        results = [r for r in results if r.get("job_type") == job_type]

    return results


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

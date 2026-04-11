"""
Async HTTP client for the ClauseWise backend.

The real endpoint is POST /analyze (not /analyse), with the PDF uploaded
as the `schedule` field in multipart/form-data — matching main.py exactly.
"""

import httpx
import os

TIMEOUT_SECONDS = 30


async def analyse_policy(pdf_bytes: bytes, filename: str, backend_url: str) -> dict:
    """
    POST the PDF to /analyze and return the parsed JSON scorecard.

    Raises:
        httpx.TimeoutException   – backend did not respond within 30 s
        httpx.HTTPStatusError    – backend returned a 4xx / 5xx
        httpx.RequestError       – network-level failure
    """
    url = backend_url.rstrip("/") + "/analyze"

    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        response = await client.post(
            url,
            files={"schedule": (filename, pdf_bytes, "application/pdf")},
        )
        response.raise_for_status()
        return response.json()

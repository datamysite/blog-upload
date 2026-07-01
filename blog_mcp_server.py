#!/usr/bin/env python3
"""
datamysite_blog_mcp — a remote MCP server that lets Claude talk to your
Laravel blog API (the /api/v1/blogs endpoints you built).

Claude connects to THIS server from Anthropic's cloud. This server then calls
your Laravel API using the bearer token, kept server-side. Blogs are created as
DRAFTS; publishing is a separate, deliberate tool.

Run:
    pip install -r requirements.txt
    export LARAVEL_API_BASE="https://datamysite.com/api/v1"
    export LARAVEL_API_TOKEN="your-BLOG_API_TOKEN"
    python blog_mcp_server.py           # serves streamable HTTP at /mcp on port 8000
"""

import os
import json
from typing import Any, Optional

import httpx
from pydantic import BaseModel, Field, ConfigDict
from mcp.server.fastmcp import FastMCP

API_BASE = os.environ.get("LARAVEL_API_BASE", "https://datamysite.com/api/v1").rstrip("/")
API_TOKEN = os.environ.get("LARAVEL_API_TOKEN", "")
TIMEOUT = 30.0

mcp = FastMCP("datamysite_blog_mcp", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {API_TOKEN}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


async def _request(method: str, path: str, **kwargs) -> Any:
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        resp = await client.request(method, f"{API_BASE}{path}", headers=_headers(), **kwargs)
        resp.raise_for_status()
        return resp.json()


def _handle_error(e: Exception) -> str:
    if isinstance(e, httpx.HTTPStatusError):
        code = e.response.status_code
        try:
            body = e.response.json()
        except Exception:
            body = e.response.text[:300]
        if code == 401:
            return "Error 401: the Laravel API token is invalid. Check LARAVEL_API_TOKEN on the MCP server."
        if code == 404:
            return "Error 404: blog not found — check the id."
        if code == 422:
            return f"Error 422 (validation failed): {json.dumps(body)}"
        return f"Error {code}: {json.dumps(body) if isinstance(body, (dict, list)) else body}"
    if isinstance(e, httpx.TimeoutException):
        return "Error: the request to the Laravel API timed out. Try again."
    return f"Error: {type(e).__name__}: {e}"


# ----------------------- input models -----------------------

class CreateBlogInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    heading: str = Field(..., description="Blog title / H1 (max 255 chars)", min_length=1, max_length=255)
    description: str = Field(..., description="Full body content. Send HTML (preferred) or Markdown.")
    slug: Optional[str] = Field(default=None, description="URL slug; auto-generated from heading if omitted", max_length=255)
    short_description: Optional[str] = Field(default=None, description="Meta description / excerpt")
    faq_schema: Optional[Any] = Field(default=None, description="FAQ/JSON-LD schema, as an object or a JSON string")
    banner: Optional[str] = Field(default=None, description="Banner image URL or path", max_length=255)
    banner_alt: Optional[str] = Field(default=None, description="Banner image alt text", max_length=500)
    category_id: Optional[int] = Field(default=None, description="Category id", ge=1)


class BlogIdInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int = Field(..., description="Blog id", ge=1)


class ListBlogsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Optional[int] = Field(default=None, description="Filter by status: 0 = draft, 1 = published")


# ----------------------- tools -----------------------

@mcp.tool(
    name="datamysite_create_blog_draft",
    annotations={"title": "Create Blog Draft", "readOnlyHint": False,
                 "destructiveHint": False, "idempotentHint": False, "openWorldHint": True},
)
async def datamysite_create_blog_draft(params: CreateBlogInput) -> str:
    """Create a new blog post on datamysite.com as a DRAFT (never auto-published).

    The post is saved with draft status so a human can review it before it goes live.
    Returns JSON containing the new blog's id and status.
    """
    try:
        payload = params.model_dump(exclude_none=True)
        # status intentionally omitted -> the Laravel API defaults it to draft
        return json.dumps(await _request("POST", "/blogs", json=payload), indent=2, ensure_ascii=False)
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="datamysite_publish_blog",
    annotations={"title": "Publish Blog", "readOnlyHint": False,
                 "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def datamysite_publish_blog(params: BlogIdInput) -> str:
    """Publish an existing draft blog, making it live. Use ONLY after human review."""
    try:
        return json.dumps(await _request("POST", f"/blogs/{params.id}/publish"), indent=2, ensure_ascii=False)
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="datamysite_list_blogs",
    annotations={"title": "List Blogs", "readOnlyHint": True,
                 "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def datamysite_list_blogs(params: ListBlogsInput) -> str:
    """List blogs, optionally filtered by status (0 = draft, 1 = published). Read-only."""
    try:
        query = {} if params.status is None else {"status": params.status}
        return json.dumps(await _request("GET", "/blogs", params=query), indent=2, ensure_ascii=False)
    except Exception as e:
        return _handle_error(e)


@mcp.tool(
    name="datamysite_get_blog",
    annotations={"title": "Get Blog", "readOnlyHint": True,
                 "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
)
async def datamysite_get_blog(params: BlogIdInput) -> str:
    """Fetch a single blog by id. Read-only."""
    try:
        return json.dumps(await _request("GET", f"/blogs/{params.id}"), indent=2, ensure_ascii=False)
    except Exception as e:
        return _handle_error(e)


if __name__ == "__main__":
    # Streamable HTTP transport — the connector URL will be https://<your-domain>/mcp
    mcp.run(transport="streamable-http")

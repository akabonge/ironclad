#!/usr/bin/env python3
"""
Ironclad Home Services — MCP Server

Exposes Rex's scheduling and dispatch tools as an MCP server so any
MCP-compatible client (Claude Desktop, other agents) can connect.

Usage (local):
  python mcp_server.py

Claude Desktop config:
  {
    "mcpServers": {
      "ironclad-home": {
        "command": "python",
        "args": ["/absolute/path/to/ironclad_home_services/mcp_server.py"]
      }
    }
  }
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from mcp.server.fastmcp import FastMCP
from app.tools.mock_db import init_db
from app.tools.handlers import (
    handle_check_availability,
    handle_book_service_call,
    handle_get_quote,
    handle_check_ticket,
)

init_db()
mcp = FastMCP("Ironclad Home Services")


@mcp.tool()
def check_availability(service_type: str, preferred_date: str = "") -> dict:
    """Check open technician windows for a home service call."""
    return handle_check_availability(service_type, preferred_date)


@mcp.tool()
def book_service(
    name: str,
    address: str,
    phone: str,
    service_type: str,
    date: str,
    window: str,
    issue_description: str = "",
    is_emergency: bool = False,
) -> dict:
    """Book a service call with Ironclad Home Services. Window: '08:00-12:00' or '12:00-17:00'."""
    return handle_book_service_call(name, address, phone, service_type, date, window,
                                    issue_description, is_emergency)


@mcp.tool()
def service_quote(service_type: str) -> dict:
    """Get a price range estimate for a home service type."""
    return handle_get_quote(service_type)


@mcp.tool()
def lookup_ticket(lookup: str) -> dict:
    """Look up an existing service ticket by customer name, phone, or ticket number."""
    return handle_check_ticket(lookup)


if __name__ == "__main__":
    mcp.run()

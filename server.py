#!/usr/bin/env python3
"""MCP server answering questions about crime in Houston from HPD's public data.

Reads results/agent.json (aggregates by neighborhood and ZIP; no individual incidents). Run for stdio:

    python3 server.py
"""
from mcp.server.mcpserver import MCPServer

import crime

mcp = MCPServer(
    name="houston-crime",
    instructions=(
        "Answer questions about reported crime in the City of Houston by neighborhood or ZIP code, and compare "
        "Houston with its suburbs and unincorporated county areas (region_crime_rates). "
        "Areas accept everyday names (Montrose, Galleria, the Heights) and crimes accept everyday names "
        "(car break-ins, car theft, robbery). Always pass on each result's 'note': counts are reported "
        "offenses, not risk, and areas with many visitors show more offenses. Don't call areas dangerous or safe."
    ),
)

for fn in (crime.list_areas, crime.area_summary, crime.when_is_crime_highest, crime.compare_areas, crime.city_overview, crime.region_crime_rates):
    mcp.add_tool(fn)

if __name__ == "__main__":
    mcp.run()

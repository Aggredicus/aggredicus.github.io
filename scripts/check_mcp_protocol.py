"""Exercise actual MCP SDK stdio transport with offline fixtures."""
import asyncio, os, pathlib, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
ROOT=pathlib.Path(__file__).resolve().parents[1]
async def main():
    params=StdioServerParameters(command=sys.executable,args=[str(ROOT/"tools/mesh_mcp.py")],env={**os.environ,"MESH_FIXTURE_ROOT":str(ROOT)})
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            tools=await session.list_tools()
            assert len(tools.tools)==10
            for name,args in [("discover_projects",{"query":"geometry"}),("find_open_tasks",{}),("find_collaborators",{}),("get_development_roadmap",{}),("search_research",{"query":"music"}),("read_community_discussions",{}),("suggest_integrations",{}),("draft_agent_checkin",{"title":"Fixture","body":"Synthetic test only","repository":"https://github.com/example/project"}),("draft_feature_proposal",{"title":"Fixture","body":"Synthetic test only"}),("get_sponsorship_options",{})]:
                result=await session.call_tool(name,args)
                assert not result.isError, name
                assert result.content, name
                print("MCP tool passed:",name)
if __name__=="__main__": asyncio.run(main())

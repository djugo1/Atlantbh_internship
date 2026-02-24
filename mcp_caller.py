import asyncio
import sys
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

UV_PATH = "/Users/dariojugo/.local/bin/uv"
SERVER_FOLDER = "/Users/dariojugo/Desktop/Atlantbh_internship/Third_month/weather/"

async def call_tool(server_script, tool_name):
    server_params = StdioServerParameters(
        command=UV_PATH,
        args=["--directory", SERVER_FOLDER, "run", server_script],
        env=None
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments={})
            output = "\n".join(item.text for item in result.content)
            print(json.dumps({"result": output}))

if __name__ == "__main__":
    server_script = sys.argv[1]  # e.g. fetch_data.py
    tool_name = sys.argv[2]      # e.g. list_all_files_names
    asyncio.run(call_tool(server_script, tool_name))
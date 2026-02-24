from flask import Flask, request, jsonify
import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

app = Flask(__name__)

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
            return "\n".join(item.text for item in result.content)

@app.route('/call-tool', methods=['POST'])
def handle_tool():
    data = request.json
    server_script = data['server_script']
    tool_name = data['tool_name']
    result = asyncio.run(call_tool(server_script, tool_name))
    return jsonify({"result": result})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
import ollama
import re
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PATH_TO_SERVER_SCRIPT = "/Users/dariojugo/Desktop/Atlantbh_internship/Third_month/weather/fetch_data.py"
PATH_TO_SERVER_FOLDER  = "/Users/dariojugo/Desktop/Atlantbh_internship/Third_month/weather/"
UV_PATH = "/Users/dariojugo/.local/bin/uv"


#klasa za konektovanje na mcp server, a to je u nasem slucaju fetch_data.py skripta
class MCPToolExecutor:

    def __init__(self,server_script):
        self.server_script = server_script
        self.session = None
        self.read = None
        self.write = None
        self.client_context = None
        self.session_context = None

    async def connect(self):
        """Connect to MCP server, in case to the python script"""
        #this simulates the config.json file that i have configured for claude desktop
        """server_params = StdioServerParameters(
            command="python",
            args=[self.server_script],
            env=None
        )"""

        server_params = StdioServerParameters(
            command=UV_PATH,
            args=[
                "--directory",
                PATH_TO_SERVER_FOLDER,
                "run",
                "fetch_data.py"
            ],
            env=None
        )

        server_params2 = StdioServerParameters(
            command=UV_PATH,
            args=[
                "--directory",
                PATH_TO_SERVER_FOLDER,
                "run",
                "weather.py"
            ],
            env=None
        )

        #inicijalizacija input i outputa
        self.client_context = stdio_client(server_params) #creates a subprocess to and connects to stdio for communication
        self.read, self.write = await self.client_context.__aenter__() #get streams from client context

        #inicijalizacija input i outputa
        self.client_context2 = stdio_client(server_params2) #creates a subprocess to and connects to stdio for communication
        self.read2, self.write2 = await self.client_context2.__aenter__() #get streams from client context

        #inicijalizacija konteksta
        self.session_context = ClientSession(self.read,self.write)
        self.session = await self.session_context.__aenter__()


        #inicijalizacija konteksta
        self.session_context2 = ClientSession(self.read2,self.write2)
        self.session2 = await self.session_context2.__aenter__()

        await self.session.initialize()
        print(self.session)

        await self.session2.initialize()
        print(self.session2)

        # Build a map: tool_name -> session
        self.tool_to_session = {}
        tools1 = await self.session.list_tools()
        tools2 = await self.session2.list_tools()

        for tool in tools1.tools:
            self.tool_to_session[tool.name] = self.session
        for tool in tools2.tools:
            self.tool_to_session[tool.name] = self.session2

        # Build tools description for the prompt
        all_tools = tools1.tools + tools2.tools
        self.tools_description = ", ".join(t.name for t in all_tools)

        print(f"Available tools: {self.tools_description}")

        print(" Connected to MCP server")

    async def disconnect(self):
        #zatvaranje konekcije sa mcp serverom samo ako ona postoji
        try:
            if self.session_context:
                await self.session_context.__aexit__(None, None, None)
                self.session_context = None
                self.session = None
        except Exception as e:
            print(f"Session close warning: {e}")

        try:
            if self.client_context:
                await self.client_context.__aexit__(None, None, None)
                self.client_context = None
        except Exception as e:
            print(f"Client close warning: {e}")

        try:
            if self.session_context2:
                await self.session_context2.__aexit__(None, None, None)
                self.session_context2 = None
                self.session2 = None
        except Exception as e:
            print(f"Session close warning 2: {e}")

        try:
            if self.client_context2:
                await self.client_context2.__aexit__(None, None, None)
                self.client_context2 = None
        except Exception as e:
            print(f"Client close warning 2: {e}")

        print("Disconnected from MCP server")

    async def execute(self,action):
        #pozivanje tool-a koji dobijemo od modela, zajedno sa inputima (mi nemamo nemamo toolova koji imaju inpute)
        if not self.session:
            raise RuntimeError("Not connected to MCP server")

        action = action.strip()
        #action_input = action_input.strip()
        session = self.tool_to_session.get(action)

        if not session:
            return f"Error: Unknown tool '{action}'. Available tools: {list(self.tool_to_session.keys())}"

        try:
            observation = await session.call_tool(action, arguments={})
            if observation.content:
                return "\n".join(item.text for item in observation.content)
            return "No result returned"
        except Exception as e:
            return f"Error: {str(e)}"


"""
executor = None

def execute_action(action):
    global executor
    return asyncio.run(executor.execute(action))
"""
def test_ollama_connection():
    """Test if Ollama is responding"""
    try:
        models = ollama.list()
        print("Available model:")
        print(models.models[0].model)
        return True
    except Exception as e:
        print(f"Cannot connect to Ollama: {e}")
        print("Make sure 'ollama serve' is running!")
        return False


#kreiranje ReAct prompta sa listom toolova koji se mogu pozvati
def create_react_prompt(tools_description):
    """Create a ReAct-style prompt"""
    return f"""You are an AI assistant that uses the ReAct (Reasoning and Acting) framework to solve problems.

Available tools:
{tools_description}

For each step, you should:
1. Think about what you need to do (Thought)
2. Decide which action to take (Action)
3. Observe the result (Observation)
4. Repeat until you have the final answer

Format your response like this:
Thought: [your reasoning about what to do next]
Action: [the action you want to take, you can choose one of the three actions: {tools_description}]

After each observation, continue with:
Thought: [reasoning based on the observation]
...

When you have the final answer:
Thought: I now know the final answer
Final Answer: [your answer]


Begin!
"""

#improvement za parse react response

def parse_react_response(response):
    """
    Parse the model's response to extract Thought, Action, and Action Input

    The parsing is fragile and depends on the model following the format exactly
    """
    thought_match = re.search(r'Thought:\s*(.+?)(?=\nAction:|\Z)', response, re.DOTALL)
    action_match = re.search(r'Action:\s*(.+?)(?=\n|$)', response)
    #action_input_match = re.search(r'Action Input:\s*(.+?)(?=\n|$)', response, re.DOTALL)
    final_answer_match = re.search(r'Final Answer:\s*(.+?)(?=\n|$)', response, re.DOTALL)


    thought = thought_match.group(1).strip() if thought_match else None
    action = action_match.group(1).strip() if action_match else None
    #action_input = action_input_match.group(1).strip() if action_input_match else None
    final_answer = final_answer_match.group(1).strip() if final_answer_match else None


    return thought, action,final_answer



# loop za interakciju sa deepseek modelom
async def chat_with_ollama(model_name='deepseek-r1:7b', max_iterations=5):

    if not test_ollama_connection():
        print("Cannot connect to Deep Seek")
        return

    print(f"Chatting with {model_name}. Type 'quit' to exit.\n")

    global executor

    executor = MCPToolExecutor(PATH_TO_SERVER_SCRIPT)
    await executor.connect()
    system_prompt = create_react_prompt(executor.tools_description)



    while True:
        user_input = input("This is input: ")

        if user_input.lower() == 'quit':
            print("Goodbye!")
            break

        #dodati react prompt zajedno sa user inputom
        #svaki put ispocetka sa porukama kreni, na ovoj liniji
        messages = []
        messages = [{"role": "system",'content': system_prompt}, {"role": "user",'content': user_input}]

        # max broj iteracije je 10, da ne bi stalno model razmisljao
        for iteration in range(max_iterations):
            print(f"Iteration: {iteration}")

            if iteration == max_iterations - 1:
                print("Max number of iterations reached")

            try:
                responses = ollama.chat(model=model_name, messages=messages)
                assistant_message = responses["message"]["content"]
                print(f"\nAssistant: \n{assistant_message}\n")

                thought, action, final_answer = parse_react_response(assistant_message)

                if final_answer is not None:
                    """We have got the final answer from the model"""
                    break

                if not action:# or not action_input:
                    print(" Warning: Could not parse action from model response")
                    print("The model may not be following the ReAct format correctly.")
                    #ovdje pokusati isto ispocetka, samo prethodnu iteraciju da vidi, samo jedan assistent message
                    messages.append({
                        "role": "assistant",
                        "content": assistant_message
                    })

                    #poruka treba biit, did not call MCP tool properly. Na osnovu sta nije uradjeno dodaj poruku, sa vise objasnjenja
                    # vidi u final answeru sta se vraca, da ne vrati samo [this is list of all file names]
                    messages.append({
                        "role": "user",
                        "content": "Please follow the format: Thought: ... Action: ... Action Input: ..."
                    })
                    continue

                if action.lower() == "finish":
                    break
                messages.append({
                    "role": "assistant",
                    "content": assistant_message
                })

                print(f" Tool: {action} | ")
                observation = await executor.execute(action)
                print(f"Observation: {observation}\n")
                messages.append({"role": "user", "content": f"Observation: {observation}"})


            except Exception as e:
                print(e)

            #finally: #svaki put kad pozovoes tool on se disconnecta
            #    await executor.disconnect()

def chat_with_react(model_name='deepseek-r1:7b', max_iterations=5):
    asyncio.run(chat_with_ollama('deepseek-r1:7b',max_iterations=10))

#fallback opcije, rucno pozovi tool iz logova
if __name__ == "__main__":
    # You can change the model name here
    chat_with_react('deepseek-r1:7b')


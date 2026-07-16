import os
import time
import asyncio
from dotenv import load_dotenv
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()

model = ChatNVIDIA(
    model="nvidia/nemotron-3-ultra-550b-a55b",
    api_key=os.getenv("NVIDIA_API_KEY"),
    temperature=1,
    top_p=0.95,
    max_tokens=16_384,
    reasoning_budget=16_384,
    chat_template_kwargs={"enable_thinking": True},
    timeout=300,
)

# Tools that need explicit user confirmation before running
CONFIRM_TOOLS = {"execute_bash", "write_file"}


def confirm(tool_name: str, tool_args: dict) -> bool:
    preview = str(tool_args)
    if len(preview) > 300:
        preview = preview[:300] + "..."
    answer = input(f"Agent wants to run '{tool_name}' with args: {preview}\nProceed? (yes/no): ")
    return answer.lower() in ("y", "yes")


def extract_tool_text(result) -> str:
    """Normalize an MCP tool result (which may be a list of content blocks,
    or an object with a .content attribute) into a plain string for the model."""
    if isinstance(result, list):
        parts = []
        for item in result:
            if hasattr(item, "text"):
                parts.append(item.text)
            else:
                parts.append(str(item))
        return "\n".join(parts) if parts else "(no output)"
    if hasattr(result, "content"):
        return extract_tool_text(result.content)
    return str(result)


def safe_stream(model, messages, max_attempts=3, wait_seconds=15):
    for attempt in range(max_attempts):
        try:
            chunks = []
            printed_reasoning_header = False
            for chunk in model.stream(messages):
                if chunk.additional_kwargs.get("reasoning_content"):
                    if not printed_reasoning_header:
                        print("\n[thinking] ", end="", flush=True)
                        printed_reasoning_header = True
                    print(chunk.additional_kwargs["reasoning_content"], end="", flush=True)
                if chunk.content:
                    print(chunk.content, end="", flush=True)
                chunks.append(chunk)
            print()
            final = chunks[0]
            for c in chunks[1:]:
                final = final + c
            return final
        except Exception as e:
            print(f"\nError: {e}\nRetrying in {wait_seconds}s (attempt {attempt + 1}/{max_attempts})...")
            time.sleep(wait_seconds)
    raise RuntimeError("Failed after multiple retries.")


async def main():
    client = MultiServerMCPClient({
        "hardness_tools": {
            "command": "python",
            "args": ["mcp_server.py"],
            "transport": "stdio",
        }
    })

    tools = await client.get_tools()
    bound_model = model.bind_tools(tools)
    tools_by_name = {t.name: t for t in tools}

    messages = [
        SystemMessage(content=(
            "You are an AI coding agent that helps the user code locally on their machine. "
            "The user's OS is Windows, and shell commands run via cmd.exe (not bash/Unix). "
            "Use Windows-compatible commands only (e.g., 'dir' instead of 'ls', 'del' instead of 'rm'). "
            "To create or edit files, always use 'write_file' with full file content — "
            "never write file content via shell echo/redirection. "
            "Use 'read_file' to inspect existing file contents before editing them. "
            "For counting or listing files, prefer a dedicated tool like 'count_files' if available, "
            "over constructing shell pipelines. "
            "Use 'execute_bash' only for running commands, not for writing file contents."
        ))
    ]

    while True:
        user_input = input("You: ")
        if user_input.lower() in ("exit", "quit"):
            break

        messages.append(HumanMessage(content=user_input))
        print("AI agent: ", end="")
        response = safe_stream(bound_model, messages)

        while response.tool_calls:
            messages.append(response)  # record the assistant's tool-call message every iteration

            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]
                tool = tools_by_name.get(tool_name)

                if tool is None:
                    tool_response = f"Unknown tool: {tool_name}"
                elif tool_name in CONFIRM_TOOLS and not confirm(tool_name, tool_args):
                    tool_response = "Action cancelled by the user."
                else:
                    raw_result = await tool.ainvoke(tool_args)
                    tool_response = extract_tool_text(raw_result)

                messages.append(ToolMessage(
                    content=tool_response,
                    name=tool_name,
                    tool_call_id=tool_call["id"]
                ))

            print("AI agent: ", end="")
            response = safe_stream(bound_model, messages)

        messages.append(response)  # final answer, no tool calls
        print()


if __name__ == "__main__":
    asyncio.run(main())
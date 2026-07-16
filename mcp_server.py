import subprocess
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("HardnessAgentTools")


@mcp.tool()
def execute_bash(command: str) -> str:
    """Execute a shell command (for listing files, running scripts, etc. — NOT for writing file content)."""
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    output = result.stdout.strip()
    error = result.stderr.strip()

    if result.returncode != 0:
        return f"Command failed (exit code {result.returncode}).\nSTDOUT: {output}\nSTDERR: {error}"
    return output if output else "(command ran successfully but produced no output)"


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Write content to a file at the given path, creating or overwriting it."""
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote {len(content)} characters to {path}."
    except Exception as e:
        return f"Failed to write file: {e}"


@mcp.tool()
def read_file(path: str) -> str:
    """Read and return the contents of a file at the given path."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        return content if content else "(file is empty)"
    except FileNotFoundError:
        return f"File not found: {path}"
    except Exception as e:
        return f"Failed to read file: {e}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
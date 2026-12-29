"""The LangChain tools the chat can use. Add yours here.

To add one: write a function with @tool inside make_tools, give it a clear docstring (the AI model reads
it to decide when to call the tool), and add its name to the returned list. Tools that change something in
VI should ask the user to confirm first.
"""

from __future__ import annotations

from langchain_core.tools import BaseTool, tool

from .connection import ENTITIES, ConnectionProblem, VIConnection


def make_tools(vi: VIConnection) -> list[BaseTool]:
    @tool
    def list_entities() -> str:
        """List the entity types that exist in the connected SAS Visual Investigator."""
        try:
            found = vi.get(ENTITIES)
        except ConnectionProblem as error:
            return f"Failed: {error}"
        rows = [f"{e.get('label') or e.get('name')} ({e.get('name')})" for e in found if isinstance(e, dict)]
        return "\n".join(rows[:200]) or "No entities found"

    return [list_entities]

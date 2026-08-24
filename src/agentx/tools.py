"""Built-in local tools (no paid APIs). Same three tools in both runtimes."""

from __future__ import annotations

from typing import Any


class EchoTool:
    name = "echo"
    description = "Return the input text unchanged."

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        text = str(payload.get("text", ""))
        return {"ok": True, "tool": self.name, "text": text}


class WordCountTool:
    name = "wordcount"
    description = "Count whitespace-separated tokens in text."

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        text = str(payload.get("text", ""))
        count = len(text.split())
        return {"ok": True, "tool": self.name, "text": text, "count": count}


class ReverseTool:
    name = "reverse"
    description = "Reverse the input text."

    def invoke(self, payload: dict[str, Any]) -> dict[str, Any]:
        text = str(payload.get("text", ""))
        return {"ok": True, "tool": self.name, "text": text[::-1]}


def builtin_tools() -> list[EchoTool | WordCountTool | ReverseTool]:
    return [EchoTool(), WordCountTool(), ReverseTool()]

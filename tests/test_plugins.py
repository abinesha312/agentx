from agentx.plugins import ToolRegistry, default_registry
from agentx.tools import EchoTool, ReverseTool, WordCountTool


def test_builtin_names():
    names = set(default_registry().names())
    assert names == {"echo", "wordcount", "reverse"}


def test_register_and_invoke():
    reg = ToolRegistry()
    reg.register(EchoTool())
    out = reg.get("echo").invoke({"text": "ab"})
    assert out["ok"] is True
    assert out["text"] == "ab"


def test_unknown_tool():
    reg = ToolRegistry()
    try:
        reg.get("nope")
    except KeyError as exc:
        assert "unknown tool" in str(exc)
    else:
        raise AssertionError("expected KeyError")


def test_tools_are_deterministic():
    assert WordCountTool().invoke({"text": "a b c"})["count"] == 3
    assert ReverseTool().invoke({"text": "ab"})["text"] == "ba"

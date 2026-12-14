from app.core.memory import ConversationMemory


def fill(memory, session="s", turns=3):
    for i in range(turns):
        memory.add(session, "user", f"q{i}")
        memory.add(session, "assistant", f"a{i}")


def test_add_and_history_order():
    memory = ConversationMemory()
    fill(memory)
    assert [m["content"] for m in memory.history("s")] == ["q0", "a0", "q1", "a1", "q2", "a2"]


def test_window_respects_budget_and_starts_with_user():
    memory = ConversationMemory()
    fill(memory)
    window = memory.window("s", max_chars=7)
    assert [m["content"] for m in window] == ["q2", "a2"]


def test_sessions_are_isolated():
    memory = ConversationMemory()
    memory.add("a", "user", "x")
    memory.add("b", "user", "y")
    assert memory.history("a") == [{"role": "user", "content": "x"}]


def test_summary_roundtrip_and_clear():
    memory = ConversationMemory()
    assert memory.summary("s") == ""
    memory.set_summary("s", "hello")
    assert memory.summary("s") == "hello"
    memory.add("s", "user", "x")
    memory.clear("s")
    assert memory.summary("s") == ""
    assert memory.history("s") == []


def test_compact_replaces_old_messages_with_summary():
    memory = ConversationMemory()
    fill(memory)
    seen = {}

    def summarizer(previous, old):
        seen["old"] = [m["content"] for m in old]
        return "SUM"

    assert memory.compact("s", keep_last=2, summarizer=summarizer)
    assert seen["old"] == ["q0", "a0", "q1", "a1"]
    assert [m["content"] for m in memory.history("s")] == ["q2", "a2"]
    assert memory.summary("s") == "SUM"


def test_compact_keeps_messages_when_summarizer_fails():
    memory = ConversationMemory()
    fill(memory)

    def broken(previous, old):
        raise RuntimeError("boom")

    assert not memory.compact("s", keep_last=2, summarizer=broken)
    assert len(memory.history("s")) == 6

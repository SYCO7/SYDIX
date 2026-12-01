from sydix.memory.pattern_store import PatternStore


def test_pattern_store_persists_and_searches(tmp_path):
    database = tmp_path / "patterns.db"
    store = PatternStore(str(database))

    store.add("telephone history", "unsupported claim", "A false answer")
    entries = store.search("telephone")

    assert len(entries) == 1
    assert entries[0]["topic"] == "telephone history"
    assert entries[0]["reason"] == "unsupported claim"


def test_pattern_store_clear(tmp_path):
    store = PatternStore(str(tmp_path / "patterns.db"))
    store.add("topic", "reason")
    store.clear()
    assert store.all() == []


def test_pattern_store_in_memory():
    store = PatternStore(":memory:")
    store.add("topic", "reason")
    assert len(store.all()) == 1

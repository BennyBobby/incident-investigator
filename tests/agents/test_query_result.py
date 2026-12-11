from agents.sql_tool import MAX_CELL_CHARS, QueryResult


def test_long_cells_are_clipped():
    result = QueryResult(columns=["payload"], rows=[("x" * 1000,)], truncated=False)

    line = result.to_text().splitlines()[1]
    assert len(line) == MAX_CELL_CHARS + 1


def test_empty_and_truncated_messages():
    assert "(aucune ligne)" in QueryResult(["a"], [], truncated=False).to_text()
    assert "tronqué" in QueryResult(["a"], [(1,)], truncated=True).to_text()

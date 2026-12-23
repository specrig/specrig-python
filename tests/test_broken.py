import json
from pathlib import Path

import pytest
from test_harness import sample, suite


@pytest.mark.parametrize(
    ("old", "new", "code", "taken"),
    [
        ("if order.paid:", "if (order.paid) and False:", 1, True),
        ("if order.paid:", "if order.paid :", 0, True),
        ("if order.paid:", "if order.paid", 1, False),
        (None, None, 0, True),
    ],
    ids=["a break a case notices", "one none does", "one that does not compile", "no break"],
)
def test_the_service_runs_with_the_text_given_and_stays_as_it_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, old: str | None, new: str | None, code: int, taken: bool
) -> None:
    dir = sample("shop", tmp_path)
    (dir / "tests/flows.yaml").unlink()
    main = dir / "shop/main.py"
    source = main.read_text()
    broken = tmp_path / "break"
    broken.mkdir()
    replace = {}
    if old is not None and new is not None:
        assert source.count(old) == 1
        (broken / "main.py").write_text(source.replace(old, new))
        replace[str(main)] = str(broken / "main.py")
    (broken / "overlay.json").write_text(json.dumps({"Replace": replace}))
    monkeypatch.setenv("SPECRIG_BREAK", str(broken))

    got, out, _ = suite(dir)

    assert (got != 0) == (code != 0), out
    assert (broken / "taken").exists() == taken, out
    assert (broken / "flows.yaml").exists() == taken
    assert not (dir / "tests/flows.yaml").exists()
    assert main.read_text() == source

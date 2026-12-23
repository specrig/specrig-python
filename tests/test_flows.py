from pathlib import Path

from specrig import flows
from specrig.records import Record, Run


def opened(case: str) -> Run:
    return Run(
        case,
        [
            Record(1, "in", "http", "GET /orders/{id}", "Action"),
            Record(2, "out", "http", "GET /invoices/{orderId}", "Action"),
        ],
    )


def test_a_run_rewrites_the_record_whole(tmp_path: Path) -> None:
    file = tmp_path / "flows.yaml"
    flows.write(file, "shop", [opened("orders.feature: Seen")])
    written = file.read_text()
    file.write_text(written + "orphaned:\n  - anchor: http GET /gone\n    description: by hand\n")

    flows.write(file, "shop", [opened("orders.feature: Seen")])

    assert file.read_text() == written


def test_a_run_with_no_input_writes_no_record(tmp_path: Path) -> None:
    file = tmp_path / "flows.yaml"

    flows.write(file, "shop", [Run("boot.feature: Boots", [])])

    assert not file.exists()


def test_a_loop_is_one_pass_whatever_the_number_of_items() -> None:
    def reminded(case: str, orders: int) -> Run:
        sent = [Record(1, "in", "command", "SendReminders", "Action")]
        for i in range(orders):
            sent.append(Record(2 + i, "out", "http", "POST /reminders", "Action"))
        return Run(case, sent)

    doc = flows.build("reminders", [reminded("a.feature: One", 1), reminded("a.feature: Three", 3)])

    assert [b.sends for b in doc.inputs[0].branches] == [["http POST /reminders"]]

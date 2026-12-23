from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import _yaml
from .records import Run

FORMAT = "flows/2"

_HEADER = "# Generated from the component suite by specrig: every whole run rewrites it.\n"


@dataclass
class Branch:
    sends: list[str] | None = None
    refused: str | None = None
    sent: dict[str, list[str]] | None = None
    cases: list[str] = field(default_factory=list)
    answered: str | None = None

    def spelled(self) -> str:
        outcome = ""
        if self.refused is not None:
            outcome = f" (refused {self.refused})"
        elif self.answered is not None:
            outcome = f" (answered {self.answered})"
        return f"{', '.join(self.sends or [])}{outcome}"


@dataclass
class Input:
    message: str
    fields: list[str] | None = None
    needs: dict[str, list[str]] | None = None
    branches: list[Branch] = field(default_factory=list)


@dataclass
class Output:
    message: str
    fields: list[str] | None = None
    answers: list[str] | None = None


@dataclass
class Doc:
    service: str = ""
    specrig: str = FORMAT
    inputs: list[Input] = field(default_factory=list)
    outputs: list[Output] | None = None


@dataclass
class _Shape:
    every: set[str] | None = None
    any: set[str] = field(default_factory=set)


def build(service: str, runs: Iterable[Run]) -> Doc:
    inputs: dict[str, Input] = {}
    branches: dict[str, dict[str, Branch]] = {}
    fields: dict[str, set[str]] = {}
    outputs: dict[str, set[str]] = {}
    answers: dict[str, set[str]] = {}
    received: dict[int, _Shape] = {}
    sent_fields: dict[int, dict[str, set[str]]] = {}

    for run in sorted(runs, key=lambda r: r.case):
        records = sorted(run.records, key=lambda r: r.seq)
        marked = any(r.step != "" for r in records)

        def acting(r: Any, marked: bool = marked) -> bool:
            return not marked or r.step == "Action"

        last = -1
        sent: dict[int, list[str]] = {}
        carried: dict[int, dict[str, set[str]]] = {}
        for i, r in enumerate(records):
            message = f"{r.kind} {r.name}"
            if r.dir == "in" and acting(r):
                last = i
                sent[i] = []
                carried[i] = {}
                if message not in inputs:
                    inputs[message] = Input(message)
                    branches[message] = {}
                    fields[message] = set()
                _paths(r.request, fields[message])
            elif r.dir == "out":
                _paths(r.request, outputs.setdefault(message, set()))
                answers.setdefault(message, set()).update(a for a in (r.error, r.answered) if a)
                if last >= 0 and acting(r):
                    sent[last].append(message)
                    _paths(r.request, carried[last].setdefault(message, set()))
        for i in sorted(sent):
            r = records[i]
            message = f"{r.kind} {r.name}"
            passes = "\n".join(_passes(sent[i]))
            key = f"{passes}\0{r.answered or ''}\0{r.error or ''}"
            if key not in branches[message]:
                branch = Branch(
                    None if passes == "" else passes.split("\n"), r.error or None, answered=r.answered or None
                )
                branches[message][key] = branch
                received[id(branch)] = _Shape()
                sent_fields[id(branch)] = {}
            branch = branches[message][key]
            if run.case not in branch.cases:
                branch.cases.append(run.case)
            got: set[str] = set()
            _paths(r.request, got)
            shape = received[id(branch)]
            shape.every = set(got) if shape.every is None else shape.every & got
            shape.any |= got
            for to, carried_fields in carried[i].items():
                sent_fields[id(branch)].setdefault(to, set()).update(carried_fields)

    doc = Doc(service)
    for message in sorted(inputs):
        input = inputs[message]
        input.fields = sorted(fields[message]) or None
        answered = [b for b in branches[message].values() if b.refused is None]
        input.needs = _needs(received, answered)
        for branch in branches[message].values():
            branch.cases = sorted(branch.cases)
            kept = {to: sorted(set_) for to, set_ in sorted(sent_fields[id(branch)].items()) if set_}
            branch.sent = kept or None
        input.branches = sorted(branches[message].values(), key=Branch.spelled)
        doc.inputs.append(input)
    if outputs:
        doc.outputs = [
            Output(message, sorted(outputs[message]) or None, sorted(answers[message]) or None)
            for message in sorted(outputs)
        ]
    return doc


# A need splits the answered branches exactly, or fixtures naming a unit in most
# cases would make the unit a need of the promo redeemed in some of them.
def _needs(received: dict[int, _Shape], answered: list[Branch]) -> dict[str, list[str]] | None:
    needs: dict[str, list[str]] = {}
    messages = list(dict.fromkeys(m for b in answered for m in b.sends or []))
    for message in messages:
        with_ = [b for b in answered if message in (b.sends or [])]
        without = [b for b in answered if b not in with_]
        if not without:
            continue
        split = set(received[id(with_[0])].every or set())
        for b in with_[1:]:
            split &= received[id(b)].every or set()
        for b in without:
            split -= received[id(b)].any
        if split:
            needs[message] = sorted(split)
    return {m: needs[m] for m in sorted(needs)} or None


def _passes(sends: list[str]) -> list[str]:
    passes = list(sends)
    folded = True
    while folded:
        folded = False
        size = 1
        while size <= len(passes) // 2 and not folded:
            for i in range(len(passes) - 2 * size + 1):
                if passes[i : i + size] == passes[i + size : i + 2 * size]:
                    del passes[i + size : i + 2 * size]
                    folded = True
                    break
            size += 1
    return passes


def _paths(body: Any, into: set[str], prefix: str = "") -> None:
    if isinstance(body, dict):
        for key, child in body.items():
            _paths(child, into, str(key) if prefix == "" else f"{prefix}.{key}")
    elif isinstance(body, list):
        for child in body:
            _paths(child, into, f"{prefix}[]")
    elif body is not None and prefix != "":
        into.add(prefix)


def encode(doc: Doc) -> str:
    return _HEADER + _yaml.emit(
        {
            "specrig": doc.specrig,
            "service": doc.service,
            "inputs": [
                {
                    "message": input.message,
                    "fields": input.fields,
                    "needs": input.needs,
                    "branches": [
                        {
                            "sends": branch.sends,
                            "sent": branch.sent,
                            "answered": branch.answered,
                            "refused": branch.refused,
                            "cases": branch.cases,
                        }
                        for branch in input.branches
                    ],
                }
                for input in doc.inputs
            ],
            "outputs": [{"message": o.message, "fields": o.fields, "answers": o.answers} for o in doc.outputs or []],
        }
    )


def write(file: Path, service: str, runs: Iterable[Run]) -> None:
    doc = build(service, runs)
    if not doc.inputs and not file.is_file():
        return
    body = encode(doc)
    if not file.is_file() or file.read_text(encoding="utf-8") != body:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(body, encoding="utf-8")

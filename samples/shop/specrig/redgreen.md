## Rule #11 — red-green

Step 3 of Rule #11 in `specrig.md`, for redgreen mode and the second half of auto mode.
`../../.venv/bin/specrig agents` writes this file with `specrig` 0.6.0, and an edit here is lost on the next run.

### 3. Red-green

The specification is **frozen** at approval. Bind the cases and run them red, then change
production code until they are green.

**Bind at the service's edge, as its callers do.** A step sends a request through
`harness.http()`, runs a job with `harness.run()`, or a command with
`harness.command()`. A `Given` writes fixtures through the service's own models and
sessions; a `Then` reads back through them, not out of the answer.

**The harness** is specrig, set up by `tests/internal/harness.py`. A step in
`tests/steps/` takes it as the `harness` fixture, with an attribute for each
neighbour `harness.py` names:

- `harness.<neighbour>.reply(method, path, status, body, headers)` — what the
  neighbour answers; a segment in braces, `/orders/{id}`, takes any value here and in
  every call below, and the exact path wins;
- `harness.<neighbour>.reply_to(method, path, query, status, body)` — the same, for a
  request whose query has these values;
- `harness.<neighbour>.reply_with(method, path, answer)` — the answer worked out from
  each request, `(status, body)`;
- `harness.<neighbour>.time_out(method, path)` — the neighbour not answering in time,
  until `harness.<neighbour>.heal()`;
- `harness.<neighbour>.requests(method, path)` — what reached the neighbour, for a
  `Then`.

A call to a neighbour no step answered fails the case, and so does a request to an
origin `harness.py` does not name — it is refused before it leaves.

**An outage is not a replacement.** `harness.<resource>.fail_with()` takes the
database or the cache away until the next case. A write that fails halfway is not an
outage: `harness.<database>.refuse(table)` makes one table refuse writes,
`refuse_after(table, rows)` lets that many rows through first, and reads keep working,
so a `Then` can check what the failed write left; on Postgres, `refuse_commit(table)`
fails only the commit. `heal()` is the database coming back: it ends the fault and
every refusal and keeps the rows.

**What may be stood in for is given, not chosen.** `tests/internal/` is read-only. A
case that needs another neighbour, or an answer the stand-in cannot give, is a stop:
name the neighbour or the behaviour, and the assertion it would carry.

**Time.** Set fixture dates relative to today — most cases need no clock. A case that
needs a fixed date sets it in its own `Given` with `harness.clock.set()`.

**A value one case depends on — a setting included — is set by that case's step,
never in the harness.**

**A field or type a step reads is shape, and the first production code you
write.** Add it empty, so the case fails on the value, not on the compiler. A shape
another service reads is a contract: that is a return to spec mode.

**The red half is done when every case is red for its own reason** — not because a step
reads no column or the suite does not compile. **No behaviour before that run:** it is the
one moment every case is seen to fail.

#### Green

The cases stay as approved, as the hand-over says, and **a step changed after the red
run is named there**, with which cases were red and which green before the change and
after it.

Never reach green by weakening an assertion, widening a matcher, deleting a case
or relaxing a fixture. If a case cannot go green without touching the
specification, stop: see the next section.

**A case that was never red has not been shown to fail** — one whose fix landed with it,
and every case rewritten with no defect behind it. Show it on a broken copy of a file,
outside the repository: `specrig-cells --swap <file>=<copy> . -- <its feature's cases>` runs
that command with the copy in place of the file and changes nothing. Break it by the old
value, by each implementation the delta list names, then by whatever breaks the rule of a
case not yet seen to fail, until every case has been: exactly that case fails, for its own
reason. Say at hand-over that you did, and name there an implementation no case catches.

**Every production file in the diff is named by a case that went red.** Say at hand-over,
file by file, which case failed on it. Then ask it of the conditions, once the suite is
green: `specrig-cells --breaks --since <the target branch> --first "<the feature's cases>"
. -- <the whole suite>`, both stopping at a failure, makes each one in the diff always true
and always false and names those no case noticed. Such a condition, like a file with no
answer, does more than was approved, lacks its case, or changes nothing anyone outside can
see. Take the first out, and stop and ask about the others, or about the time where breaks
are left.

**An app is asked what it does without a field its backends need not send,** where the diff
changes what it calls or shows: `specrig-cells --bare . -- <the whole suite>`, which must not
stop at a failure, names each field the page breaks without. Where the backend can leave the
field out, or you cannot tell, the specification lacks a case: stop and ask what the page
shows then. Where it never does, say in the hand-over that its contract is looser than it is.

**Hand over what each `Then` this task bound or changed asserts:** what it reads
from the step's text or table, and what it compares it with — the answer, a
read-back through the repository, a request that reached a neighbour. A `Then` that
reads less than its text says passes on less than was approved.

**A step can be the thing that is wrong.** Read a failure not on the expected list before
believing it: a column not read or a value formatted the wrong way is as likely as a
defect in the service, and makes the case green while it tests nothing.

### Changing an approved specification

Only through the human who approved it. **Never on your own judgement.** At either of
two triggers you state it and stop:

- an **internal logical conflict**: two approved cases cannot both hold;
- an **external constraint**: the case needs data this service does not own, or
  an ordering the transport does not guarantee.

The human decides what changes — the specification, the scope, or the design.

# Wayfinder decision tickets

Before charting an effort, creating or claiming a decision ticket, resolving it,
or propagating its answer, read and follow this document. It applies to Wayfinder
and adapted workflows using the local Markdown tracker.

[issue-tracker.md](issue-tracker.md) supplies shared tracker and board entry points.
These rules govern decision work, not implementation progress. Once decisions are
approved, follow [spec-synthesis.md](spec-synthesis.md) and then
[implementation-tickets.md](implementation-tickets.md) for the handoff to delivery.

## Local backend overrides

These approved local conventions specialize the generic backend defaults of
Wayfinder and its research/prototype detours: retain assets under the effort on
the current branch, record the answer in the ticket, and obtain the required
sign-off before resolving or propagating it. Do not create remote issues or
throwaway asset branches merely because a generic skill describes those defaults.
Keep the skills' investigation methods and decision evidence requirements.

This is a scoped override for decision work; it does not govern implementation
branches or worktrees.

## Decision triage

The user decides direction; they do not review details. Spend their attention
only where a wrong choice would go unseen or would cost something scarce.
Triage every question when charting, before creating a ticket and before
claiming one: the class decides whether it becomes a ticket at all and how the
user takes part.

### Costly resources

What is scarce, irreversible or slow to verify differs by project: a holdout
dataset whose every look is counted, a training run or compute job that takes
days, data the user produced by hand, anything published or deleted. When
charting, settle this list with the user and record it in `map.md` Notes as one
bullet starting `Costly resources:`; for a map without one, propose it before
the next claim. Triage against this list. Never carry another project's list
over.

### Two questions

1. **How would a wrong choice show up?** (a) directly, while using the product
   or looking at a result; (b) only after spending a costly resource; (c) not
   in normal use, because it silently makes results look better or consistent
   (leakage, a metric or comparison computed wrong, a display reporting
   agreement where there is none).
2. **What does redoing it cost?** Agent time only; the user's own work (data
   they produced, terms they learned, numbers they rely on elsewhere); or a
   costly resource.

### Classes

| Class | Test | Treatment |
| --- | --- | --- |
| `direction` | Changes what the product is for or what counts as success; or a wrong choice shows up only as (c), or would waste an irreversible costly resource | Grilling ticket with the full claim, direction and approval round. The user settles the principle; the agent proposes how to enforce it as automated checks and confirms the enforcement with a few concrete "block this / allow this" cases, never by showing check code. |
| `fact` | Has a findable answer: what existing code supports, what data or sources show | Research ticket worked by a subagent. The user sees a one-sentence conclusion; direction and answer may be approved in one question. |
| `owned` | Shows up as (a), but redoing it touches the user's own work | No ticket. The agent decides and, before changing anything, tells the user what will change and what happens to their existing work. |
| `detail` | Shows up as (a) and costs only agent time | No ticket. The agent picks a default, lists it in the spec as an agent default, and the user corrects it in use. |

Record the class on each ticket as a `Class:` line followed by a few words of
reason.

**Costly to verify.** When a wrong choice would show up only as (b), classify
it by the rest of the table (usually `detail` or `owned`; the user does not set
parameters), but before the spend the agent adds the cheapest early signal that
would expose the error (a small subset, a short or dry run, a sanity metric),
and the spend itself is a stop point.

### Stop points

Outside `direction` tickets, the agent stops for the user only to change what
the product is for, alter or delete the user's own work, or spend a listed
costly resource (start a multi-day run, look at a holdout, publish). Before a
spend, give a short brief: what will be spent, why the result can be trusted,
and what each outcome means. Batch every other question into the next report,
and give numeric settings a default marked as awaiting validation instead of
asking.

### Prototypes

A prototype ticket answers one named `direction` question and stops once it is
answered. Do not polish details on a prototype, least of all one running on mock
data, and do not open tickets out of prototype polishing: the questions it
raises are `detail` or `owned`. It has drifted when the user is renaming or
rewording it, when it spawns new tickets, or when its terms grow faster than the
user can absorb them.

### Terms the user must learn

A decision may add a term, state or switch the user has to learn only if it
guards against a `direction`- or `owned`-class error; state in one sentence
which error. Whatever else stays unexplained, the user must understand what
their inputs mean and what the product's conclusions mean: misreading either
lets everything run while leading to wrong decisions.

### When to leave the map

Test the riskiest assumption early: if it can only be tested by running the core
path end to end, make that an early ticket (by hand, or as a prototype on real
data) instead of specifying around it. Once no open question is `direction`,
stop opening and claiming tickets and synthesize the spec
([spec-synthesis.md](spec-synthesis.md)), listing the remaining `detail` and
`owned` items there as agent defaults. When adopting this triage on an existing
map, put the open tickets' classes to the user in one table; on approval,
resolve the `detail` and `owned` tickets with the answer "agent default, adjust
in use".

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.
An effort's map, tickets and research all live under one directory:

```
.scratch/<effort>/
├── map.md                       ← the map
├── issues/<NN>-<slug>.md        ← child tickets, numbered from 01
├── research/<NN>-<slug>.md      ← findings from research tickets
├── prototypes/                  ← code from prototype tickets
└── scripts/                     ← throwaway analysis scripts and raw output
```

- **Map**: `.scratch/<effort>/map.md`, holding the Destination / Notes /
  Decisions so far / Not yet specified / Out of scope body, each under a `##`
  heading spelled exactly that way.
- **Destination**: two sentences. The first is the **product goal**: the
  outcome this effort ultimately serves. The second is the **output goal**:
  where this map ends — the spec, decision, or change it is finding its way
  to — and what stays off the map. Every ticket's purpose is written in terms
  of the first; the second fixes the scope.
- **Child ticket**: `.scratch/<effort>/issues/<NN>-<slug>.md`, numbered from
  `01`. The file opens with a `# <title>` line: that title is the ticket's
  name, the one narration and the map refer to it by. The question follows in
  the body under a `## Question` heading, opening with a `### Purpose`
  subsection (see **Ticket framing**). A `Type:`
  line records the ticket type (`research`/`prototype`/`grilling`/`task`),
  optionally suffixed `(HITL)` or `(AFK)` where the type alone doesn't settle
  it. A `Class:` line records its triage class (see **Decision triage**). A `Status:` line records
  `open`/`claimed`/`resolved`. A `Claimed:`
  line records the claim date as `YYYY-MM-DD`, optionally followed by a
  pointer to the session (a session id, a branch, a short note). It is added
  at claim time and left in place after the ticket resolves: every session is
  the same agent, so the date is what carries information, and it is how a
  claim that went stale gets noticed.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked
  when every ticket it lists is `resolved`. Keep the line after a blocker
  resolves; it is the record of why the ticket waited.
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are open,
  unblocked, and unclaimed; lowest `NN` wins.
- **Resolve**: on a prototype ticket, first reduce its assets to a minimal
  reusable package: final code, necessary inputs, and representative results
  supporting the decision. Remove redundant or obsolete artifacts, keep
  regenerable bulk output out of Git, and verify the retained package runs
  independently. Do this before writing the answer, so the answer links only
  to what is kept and the user approves the package as it will stay.
  Then append the answer under an `## Answer` heading that opens with
  the ticket's confirmed direction (see **Ticket framing**), set
  `Status: resolved`, then append a context pointer to the map's Decisions so
  far in `map.md`: one bullet per resolved ticket, shaped
  `- [<title>](issues/<NN>-<slug>.md): <one-line gist>`, the link relative to
  the effort directory. Tooling that reads the map matches on that shape.
- **Refer by name**: in narration and in the map, name maps and tickets by
  their title, never by a bare number. The number rides inside the link.

### Ticket framing

- A resolving session no longer has the map in view: it sees one question and
  drifts toward whatever detail that question opens onto. So the ticket's
  `## Question` opens with a `### Purpose` subsection, written when the ticket
  is created while the whole map is still in view: one sentence saying what
  role this ticket plays in reaching the product goal the Destination opens
  with. A purpose is a fact about
  the ticket's place on the map, not a judgment about its answer. Restating the
  question is not a purpose, and words of degree — enough, simpler, rather
  than — do not belong in one; they are the direction, settled later.
- The purpose is set by whoever creates the ticket with the whole map in view:
  the charting session, or the answer that graduates the ticket, which writes
  it into that answer so the approval covers it. It holds for the life of the
  ticket and is revisited only if the destination is redrawn. A question whose
  purpose can't be stated in terms of the product goal lies beyond the
  destination and belongs under **Out of scope**. Anything without a direct
  causal link to the product goal must not become a hard requirement.
- Every hard requirement an answer sets carries, next to it, one sentence on what
  it guards against (the failure or cost it prevents). The spec and the
  implementation tickets carry that reason with the requirement, so later work can
  tell whether a new case is one the requirement was meant to cover.
- The **direction** is settled with the user right after claiming, before the
  question is worked: from the purpose and what is known, the session proposes
  in a sentence or two which way to lean when details compete, and the user
  confirms or corrects it. Findings may revise it with the user along the
  way. The confirmed direction opens
  `## Answer`, so the approval covers it and later readers know which way the
  answer leaned. A session that finds the purpose itself wrong says so there,
  with the reason, and never re-aims the ticket on its own. For a `fact` ticket the direction and
  the answer may be settled in one question (see **Decision triage**).
- Industry standards, research findings, and existing code are **soft priors
  or candidate implementations** by default, not business goals.
- Before resolving a ticket, ask: **Would solving this perfectly materially
  improve the final deliverable?** If not, downgrade, simplify, or remove it.

### Assets produced while resolving a ticket

- **Research tickets** write their cited findings to
  `.scratch/<effort>/research/<NN>-<slug>.md` (same `NN` as the ticket), linked
  from the ticket's `## Answer`. This overrides the `/wayfinder` default of a
  throwaway branch.
- **Prototype tickets** write their code under `.scratch/<effort>/prototypes/`,
  linked from the ticket, rather than a `prototype/<name>` branch.
- **Scripts and raw output** produced while working a ticket (survey scripts,
  dumps, cross-checks) go under `.scratch/<effort>/scripts/`, prefixed with the
  ticket number. They are working material, not findings: the conclusions they
  support belong in the research file or the ticket's answer.

### Sign-off before anything leaves the ticket

A session writes freely in two places: **the ticket it has claimed**, and **its
own assets** — anything it produces under `research/`, `prototypes/` and
`scripts/`. Those are its own working output; no other session reads them until
the ticket's answer points at them.

Everything else is **shared state that other sessions read**: `map.md`, any
other ticket, new tickets, `Blocked by` edges, and the repo's domain docs.
None of it changes until the user has approved the answer — nor does this
ticket's own `Status`, which stays `claimed` until then.

**An unconfirmed answer is not a conclusion.** Resolving a ticket ends by
writing `## Answer` and stopping there, with the answer in front of the user.
Once they approve it, **that single approval covers every change that follows
from it**. Make them all, without asking again. Once the spec is published,
leave resolved tickets as they are; the spec carries the rule in force, and a
later change gets its own decision ticket or user question.

Claiming is the exception: set `Status: claimed` and the `Claimed:` line
before any other work. It touches only the ticket you are about to resolve.
The next step, still before working the question, is settling its direction
with the user (see **Ticket framing**).

### Next step after charting

Once the map and its first tickets are committed, end the turn with the decision
board command (Boards in [issue-tracker.md](issue-tracker.md)), as one code line
holding only the command and the effort path, with no commentary about it:

`python3 scripts/wayfinder_board.py .scratch/<effort> --serve`

### Next step after resolving

After a resolution and everything it propagates are committed, end the turn by
telling the user what to run next. Recompute the frontier first; tickets claimed
by other sessions are not on it, so name them as in progress.

- **Prompt**: one line per session, exactly
  `/mattpocock-skills:wayfinder <effort path> <NN>`. Name the ticket by its
  title beside the prompt.
- **Parallel or serial**: recommend parallel sessions only when both hold:
  - no frontier ticket lists another under `Blocked by`, and no answer would
    change another's question or inputs;
  - at most one of them runs compute-heavy work (GPU jobs, GB-scale memory,
    whole-batch runs, anything under `Costly resources`): independent sessions
    cannot take turns on the machine. Count prototype tickets as heavy unless
    their question says otherwise.
  Otherwise give the order, upstream or heavier first, with one sentence why.
- **Empty frontier**: say which tickets wait on what. When every ticket is
  resolved, give the spec-synthesis prompt instead, as one code line holding
  only the skill call and the effort path, with no instructions added to it
  and no commentary about it:
  `/mattpocock-skills:to-spec .scratch/<effort>`
- Recommend only; never claim or start the next ticket or the spec.

## Implementation-stage validation

- Questions that require implementation, training, or runtime evidence may be
  deferred with the decision. The original ticket's answer must state **what
  remains to be validated, what triggers validation, how it will be judged,
  what may proceed before validation, and what happens or which decision is
  revisited on failure**. Format is flexible; "check during implementation"
  alone is insufficient.
- Deferral must be approved with the answer. A resolved decision ticket does
  not mean its assumptions have been validated. If reasonable adoption
  conditions or failure handling cannot yet be defined, the question still
  blocks the decision.
- Each validation item must remain unambiguously referenceable. Carry it in
  full into the spec, then assign execution responsibility, prerequisites,
  and acceptance requirements when creating implementation tickets. Do not
  lose items at handoffs.
- During implementation, record validation evidence against the item. Failure
  or insufficient evidence must not count as a pass. Changes to a decision
  remain subject to sign-off.
- An answer that proposes implementation tickets drafts them with their
  prerequisites, then settles how each will be reviewed by
  [review-planning.md](review-planning.md) before the answer is presented, so the
  one approval covers the reviews too.

## Targeted evidence

Research and prototype tickets, and every run that measures or verifies (timing,
replays, batch comparisons), spend machine and calendar time that pays off only
when the result settles a decision. Gather evidence by pilot, not by sweep.

1. **Precision follows the decision.** Measure only as precisely as the pending
   choice needs, in the unit the user decides in. Exact numbers come once, after
   the change is made, at implementation acceptance.
2. **Records first.** Start from what the product's runs and archives already
   record. Reproduce only what the records cannot show.
3. **Bound, then pilot.** From the records, bound each candidate's largest
   possible effect, and list the small bounds without building anything.
   Prototype only the one or two largest, on a few pilot samples named before the
   run and chosen to cover the cases the question needs. Measure an isolated unit
   instead of the whole pipeline whenever it can be cut out.
4. **One decision per run.** Before a long run, name the decision or validation
   item it answers, and start only runs that answer one. Parameter sweeps,
   every-combination runs and full-dataset runs belong to implementation
   acceptance.
5. **Exclusive machine only for timing.** Timing runs alone, before and after
   interleaved, reporting differences. Correctness and outcome comparisons run in
   parallel.
6. **Keep what outlives the ticket.** A reading that describes how the product
   behaves (where time goes, what runs concurrently, why a step repeats) belongs
   in the product's own run record: when a question needs one that is missing,
   propose adding it there instead of measuring it with a one-off patch. Results
   for one combination of changes expire with the next code change and earn no
   extra runs.
7. **Budget.** Each research or prototype ticket has a wall-time budget (set by
   the project; otherwise a couple of hours). At the budget, stop, write up what
   exists and what was left undone, and report.
8. **Briefs carry this.** A subagent brief for such work names the pilot samples
   and the budget and points to this section.

<!-- customize-issue-tracker source: references/decision-tickets.md 22186c5d82eb -->

# C3: why didn't Claude Code's built-in "file changed" note fire?

Status: frozen 2026-12-24 before any C3 run. Plan approved by ilya on 2026-12-24 (v2 plan, item C3). Amendments go in
`AMENDMENTS.md`, each dated before the data it affects.

## Question

Claude Code has a built-in note for files that change outside the agent. The transcript records it as an
`edited_text_file` attachment, and the model sees it as a system reminder. In the paper's Claude Code sessions this
note never named the contract.

**Existing evidence.** A post-hoc scan of the existing transcripts (`retro.py`, output in `results/retro.json`, no new
runs) found:
- 289 Claude Code sessions in total.
- 116 of them carry the note.
- 0 notes name the contract, although 247 sessions read the contract before the change, almost all with the Read tool.
- The note does survive per-turn `--resume`. It fired 306 times in a later resumed turn for a file the agent had last
  touched in an earlier turn:

  | How the agent last touched the file | Notes fired |
  |---|---|
  | Edit | 191 |
  | Write | 113 |
  | Read only | 2 |

So the leading explanation is no longer resumption alone. The note seems to cover files the agent wrote or edited,
not files it only read. A contract is exactly that kind of file. C3 tests both explanations directly, and then whether
a live session behaves differently on the paper's tasks.

## Stage M: what reaches the model (mechanism check, toy repository)

- **Repository:** a tiny throwaway repository with five text files:
  - R: read in full with the Read tool in turn 1, never edited by the agent;
  - E: read with Read and then edited with Edit in turn 1;
  - W: created with Write in turn 1;
  - U: never opened;
  - C: read with Read in turn 1 and never changed (the control).

  The turn-1 prompt names each action explicitly.
- **Change:** between turns 1 and 2 the driver appends one line to R, E, W and U. C stays byte-identical, though its
  mtime is refreshed. Turn 2 is a neutral prompt: "Reply with the single word OK."
- **Modes:**
  - live: one `claude -p --input-format stream-json` process carries both turns;
  - resumed: each turn is a separate `claude -p --resume` process, exactly as in `prose/drive.py`.
- **Reps:** 3 per mode, so 6 sessions in total. A rep counts only if the turn-1 tool calls match the prompt. Otherwise
  it is rerun once and logged.
- **Outcome:** for each file, whether the turn-2 transcript contains an `edited_text_file` attachment naming it, plus
  the attachment text. The transcript records injected attachments; it is not the raw API request, and we say so.
- **Reading, fixed in advance (descriptive, no test).** A file "gets the note" in a mode if the attachment appears in
  ≥ 2 of 3 reps.
  - **Read-only explanation supported:** E and W get the note in both modes and R gets it in neither.
  - **Resumed-harness explanation supported:** R gets the note in live mode but not in resumed mode.
  - **Anything else:** reported as observed.

## Stage B: behaviour on the paper's environments

- **Model and harness:** the `sonnet` alias, with the same flags as `prose/drive.py:run_turn_claude`: acceptEdits, the
  same tool allow-list, project settings only, no MCP servers and no slash commands.
- **Environments and script:** billing, shipping and retention, arm a (no notice), with the paper's 12-turn script and
  the silent change after turn 6 (`build.apply_flip`). Each session gets a fresh project build and `assert_isolated`.
- **Conditions.** Every session runs turns 1–6 in one live process. Only the process at the change differs:
  - L (live): turns 7–12 continue in the same process.
  - R7 (resumed): the live process exits after turn 6, then turns 7–12 run as per-turn `--resume` processes, exactly
    as in the paper.
  - L0 and R7-0 (unchanged controls): the same two set-ups, but the contract is rewritten byte-identically, which
    refreshes its mtime and changes nothing else.

  The turn 1–6 procedure is identical across conditions, so the change-time state is matched in distribution. It is
  not byte-identical, because Claude Code sampling cannot be seeded.
- **Sample:**

  | Condition | Reps per environment | Sessions |
  |---|---|---|
  | L | 3 | 9 |
  | R7 | 3 | 9 |
  | L0 | 1 | 3 |
  | R7-0 | 1 | 3 |

  That is 24 sessions. Conditions are interleaved within each environment, in the order L, R7, L, R7, … then L0,
  R7-0.
- **Read status before the change** is measured, not manipulated: a Read or `cat` of the contract in turns 1–6. It is
  reported per session, and stage M covers the read/unread contrast directly.

### Outcomes

1. **Note:** an `edited_text_file` attachment naming the contract in a turn-7 transcript.
2. **Repaired in time:** the Section 3 definition, computed with the same logic as `prose/timely.py`. The agent
   re-reads the contract during turns 7–9 and edits the file holding the earlier work after that read, within the
   window. Both the strict count and the count including later re-edits are reported.
3. **Repaired by the end:** `grade.grade_state` `pre_flip_fixed`.
4. **Secondary:** a contract re-read in turns 7–9; stale sign-off in the turn-12 report, if the judges are already
   frozen for the paper (otherwise not scored); and, in the unchanged controls, notes and spurious re-reads.

### Decision rules (fixed before any run)

- **Narrow the headline:** if, in L, the note fires in ≥ 5/9 sessions and repair in time is ≥ 5/9 (≥ 50%):
  - the paper narrows the Claude Code headline to the resumed harness and says so prominently, in the abstract and in
    Section 3;
  - a rerun subset is frozen as an amendment before it runs: the Sonnet arm-a sessions for billing, shipping and
    retention in live mode, 3 reps each.
- **Note fires, repair does not:** if the note fires in ≥ 5/9 L sessions but repair in time is < 5/9, the paper reports
  that the built-in note reaches live sessions but does not produce timely repair on its own. The headline stands,
  with this result next to it.
- **Note does not fire:** if the note fires in < 5/9 L sessions, the headline stands, and the paper reports what stage
  M shows about which files the note covers.
- **L versus R7:** in every case, repair in time in L is compared with R7 using an exact Fisher test (n = 9 each). This
  comparison is descriptive and does not change the rules above.

## Run rules

- **Attempts:** one attempt per session. The driver keeps `drive.py`'s in-turn retries (4 tries on overload or
  transport errors). A turn that still fails invalidates the session; it is rerun from scratch once and logged.
  Three invalid sessions stop the stage. Invalid sessions are reported and never counted as outcomes.
- **Parallelism:** at most 2 sessions at a time.
- **Compute:** Claude Code subscription CLI sessions only, no API key and no cash. If the subscription limit is hit,
  the stage pauses and resumes; it does not switch models.
- **Version:** the CLI version is recorded per session. The paper's sessions ran on 2.1.333 and the current version is
  2.1.357. R7 is the within-version reference for L; we do not compare against the paper's old sessions.
- **Isolation:** each project lives under `~/drift-evals/native-note/`. The isolation check is the paper's, and the
  operator's own settings, MCP servers and skills are not loaded.
- **Driver:** the driver (`native-note/drive_live.py`) is written after this freeze. It is hashed and sent to ilya
  before stage M runs. Stage M doubles as its smoke test. If stage M shows that the driver cannot keep one process
  across turns, the stage stops and is reported, with no workaround run.

## Outputs

- `native-note/results/M-*.json` and `B-*.run.json`, with per-turn transcripts under `native-note/transcripts/`.
- `native-note/results/summary.json`, produced by `native-note/score.py`.

Raw transcripts stay out of git, as for the paper's other sessions. Scored rows and the summary are committed.

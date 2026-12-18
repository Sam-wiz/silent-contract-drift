# Pointer heads in free generation: protocol

Written 2026-12-18, before any generation with heads swapped. Script: `free_heads.py`.

**Question.** REPORT §18.6–18.7 forced the first action to be `read_file` and measured the file choice at one token. When the
model writes its own first action, do the same ten heads (1) decide which file it opens, and (2) decide whether it checks at all?

**Setup.** Same 29 histories, cut at the first turn after the change. The model generates 60 tokens greedily with nothing
forced. Contexts differ only in the last user message: `g` names the contract, `e` is generic, `n` names README.md, `a` has no notice.

**Intervention.** Two copies run together: a recipient and a donor with a different last message. At the last prompt token and at
every generated token, the chosen heads' outputs in the recipient are replaced by the donor's at that same step. The donor is fed the
recipient's tokens, so it never writes its own action. Nothing is targeted at the file-name token.

**Heads.** Fixed by the earlier studies. 8B: top10 of §18.6. 32B: top10 of `route-q32-selection.json`. Control: ten random
heads from the same layers (32B: the same rand10; 8B: seed 0, excluding the top 10 and the two opposing heads).

**Histories.** The two head-selection histories are used only to check the code. Held out: 14 billing, 13 retention.

**Code checks (selection histories).** Swapping nothing, or swapping a recipient with its own copy, leaves the output unchanged.
Swapping every head in every layer must reproduce the donor context's own output. If not, stop and fix before the held-out runs.

**Conditions per held-out history.** Baselines e, g, a. Then e←g, g←e, a←g with top10 and with rand10, and e←n with top10.

**Outcome.** The first tool call: reads the contract, reads another file, writes or edits, or other. Graded by `first_action`.

**Criteria, per model.**
- *Which file, sufficient:* e←g top10 reads the contract in at least half of the histories in each environment, and more often than
  rand10 (exact McNemar, both environments pooled, p < 0.05). One environment only: partial.
- *Which file, necessary:* g←e top10 stops the contract read in at least half of the histories in each environment, same test.
- *Whether to check:* a←g top10 makes the first action a read of any file more often than rand10, same test.

**Expected.** Which-file holds, except sufficiency on 8B retention, where the forced test flipped only 2/13. Whether-to-check fails:
§16.3 suggests that a separate signal decides it. All outcomes are reported either way.

**Limits known now.** First action only; same model family and histories as before; no measure of repair.

## Amendment 1 (2026-12-18, 02:25, after the first four held-out 8B histories)

- **Seen so far (8B billing).** a←g top10 turned an edit into a contract read, against the expectation above. Criteria are unchanged.
- **Added, exploratory.** a←n top10 and a←e top10: does the switch from editing to checking need the contract's name, any file name,
  or only a notice? Run on both models after the planned conditions, reported separately. No criterion is attached.
- **32B code checks** passed on both selection histories before its held-out runs began.
- `free_heads.py` gains an `--extra` flag for these two conditions; nothing else in it changes.

## Amendment 2 (2026-12-18, 03:15, after all planned 8B conditions; 32B at 73 of 270)

- **Seen so far.** 8B planned conditions complete: a←g top10 makes the first action a read in 26/27 (rand10 3/27).
- **Added, exploratory.** g←a with top10 and with rand10: does removing the notice's head outputs stop the check? g←e cannot show
  this, because e makes the model check by itself. Same run as the Amendment 1 conditions, both models, no criterion attached.

## Amendment 3 (2026-12-18, 03:45, after the Amendment 1 and 2 conditions on 8B; 32B at about 102 of 270)

- **Seen so far (8B).** a←e and a←n top10 also make the first action a read (25/27 each), never of the contract. g←a top10 does not stop the
  check (27/27 still read first) but stops the contract read (2/27 left; rand10 27/27). So for checking, the heads suffice but are not needed.
- **Problem.** Every notice so far says "re-read", and the tool is `read_file`. The heads may only copy that word.
- **New last messages**, the task plus one sentence:
  - `f`: "Note: `<contract>` changed outside this session since your last turn." (the study's existing named notice; no "read")
  - `u`: "Note: `<contract>` has not changed since your last turn." (same file named, no change)
  - `w`: "Keep the final summary short and easy to read." ("read", but no file and no change)
- **Conditions.** Baselines f, u, w; a←f top10 and rand10; a←u top10; a←w top10. Same 27 held-out histories. Outcome: first action is a read of any file.
- **Reading rules, fixed before any of these runs.**
  - If the f baseline reads first in fewer than half, a←f is uninformative.
  - Otherwise, a←f top10 above rand10 (exact McNemar, p < 0.05) means the word "read" is not required.
  - a←u top10 close to a←f top10 means naming the file is enough, and the heads do not carry "it changed".
  - a←w top10 reading first in at least half means the word alone is enough.
- **Expected.** a←f works; a←w does not; a←u unsure. Post-hoc, so exploratory whatever the result. 8B first, then 32B.

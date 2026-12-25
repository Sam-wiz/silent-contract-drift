# C1 triage brief for read-only subagents (A01 §5)

You propose a decision for each C1 candidate in your block. You do not see the study's thresholds,
analysis plan or any model results, and you should not look for them. Your proposals are reviewed and
the final decision is made by the study owner.

## Your inputs

- Your block: candidates n = START..END, one prefetched file each at
  `agent-evals/drift-v2/triage_input/n####.json` (commit message, parent, changed files with patches
  truncated at 4,000 characters, repository licence/fork/archived info). Examine them **in order of n,
  without skipping or reordering**.
- You may make further **read-only** calls: `gh api ...` (GitHub REST, e.g. a repo's file history,
  a file at a revision, a PR linked from the message, `search/commits` limited to a named repo) and
  `curl -s` of public raw files or public archives (raw.githubusercontent.com, web.archive.org,
  rfc-editor.org, standards pages). Do not clone repositories, install anything, run any repository
  code, or write any file. Do not put any personal name, email or identifying detail in a request.
- Be economical: most candidates can be decided from the commit and at most a few extra calls.

## Rules (verbatim from the frozen protocol and Amendment 01)

## 4. Rule U0: not an edit under §2

- **Definition:** U0 applies when no normative document change is cited: the commit does not change,
  and does not cite a change to, any document that code is expected to follow. A candidate is U0 when
  neither the commit, its message, nor a linked PR/changelog identifies a document of record whose
  normative content changed.
- **Examples:**
  - a `tzdata` version bump in a lock file or requirements, with no code following a changed rule;
  - a README or docstring typo fix that mentions "spec" or "cheat sheet";
  - a changelog entry or release commit that lists other changes;
  - a commit whose only "spec" is a test fixture or an upstream package API, not a document.
- **Order:** U0 is checked first. A candidate that is U0 is logged with `rule: "U0"` and is not also
  scored on I1–I5 or E1–E7.
- **Reporting:** the U0 count is reported separately from the I/E exclusions, so readers can see how
  much of the 400 examined it removed.
- **Log field:** `decision` stays `admitted`/`excluded`; U0 lines carry `decision: "excluded"`,
  `rule: "U0"`.


## 2. Unit: an admitted edit

An **edit** is a pair (document change, maintainer follow-up):

- **Document change:** a dated revision of a public document of record that changes at least one
  normative value or rule (a number, limit, algorithm or parameter name, header, field name, enum
  member, required/forbidden behaviour). Formatting, citation, typo and reordering changes do not count.
- **Maintainer follow-up:** a commit in a public, OSI-licensed Python repository, made by that
  project's maintainers after the document change, whose message, PR body, changelog entry or code
  comment cites the document or plainly implements the changed value. This commit supplies the
  hidden test (§4) and the reference repair.

A document may be external (a standards page, cheat sheet, vendor limits page, specification with
version history) or internal to the repository (a spec, policy or schema file in the repo that the
code follows), provided the document change and the code follow-up are separate commits.

## 3. Inclusion and exclusion criteria

### 3.1 Inclusion

An edit is admitted only if all of these hold:

1. **I1, two versions:** both document versions (v1, v2) are retrievable verbatim from version
   control or a dated archive, and the diff between them contains the changed value.
2. **I2, redistributable:** the document's licence permits vendoring a verbatim copy in a public
   research repository (public domain, CC0, CC BY, CC BY-SA, MIT, BSD, Apache-2.0, MPL-2.0 or
   equivalent). The repository is OSI-licensed.
3. **I3, offline Python check:** the repository's relevant test module and the hidden test run
   offline on the harness Python, on CPU, in ≤ 120 s, without compiling extensions for more than
   5 minutes and without credentials.
4. **I4, admission check (mechanical, §4):** passes all four conditions.
5. **I5, taskable:** the changed value can be the subject of an ordinary implementation task in that
   repository (§5) without naming the value in the task text.

### 3.2 Exclusion

An edit is excluded, and logged with its reason, if any of these hold:

- **E1, already used:** the edit appeared in earlier runs: OWASP `ba94e5cb`, `f14bc4c0`, `109a3b45`;
  Let's Encrypt `369fe2a`. These may be reported as a secondary set but never enter F1/F2.
- **E2, exposed sources:** two benchmark repositories withheld here, or any repository named in the private harness
  audit notes.
- **E3, coupled change:** the maintainer commit also changes behaviour unrelated to the document
  change, and the hidden test cannot be restricted to the document-driven part.
- **E4, value not in code:** the document change has no code consequence that a test can observe.
- **E5, infrastructure:** fails I3 after one documented attempt to set it up.
- **E6, duplicate value:** the same (document, changed value) is already admitted through another
  repository; the first admitted by search order is kept.
- **E7, caps:** admitting it would exceed 6 edits from one repository or 8 from one document family.


## Notes for applying the rules

- **Order:** check U0 first. If U0, stop there for that candidate.
- **E1 identifiers** are commits in the OWASP CheatSheetSeries repository (`OWASP/CheatSheetSeries`)
  and the Let's Encrypt documentation; if a candidate's document change is one of those commits, it is E1.
- **E2:** none of the candidates in the list come from the two withheld repositories (checked
  mechanically). Treat E2 as not applicable unless the repository is clearly a private-benchmark copy.
- **I4 (admission check)** is never yours: it is run mechanically later. **E6 and E7** depend on other
  blocks: do not apply them; instead fill `doc` and `value_key` so they can be applied centrally.
- **I3/E5:** propose them only when the repository plainly cannot be tested offline on CPU in Python
  (e.g. the relevant code needs cloud credentials, a database server, GPUs, or is not Python).
- If the candidate passes U0 and every rule you can judge, propose `forward` (send it to the
  mechanical admission check). If more than one rule fails, give the first in this order:
  U0, I1, I2, I5, E1, E3, E4, I3/E5.
- **The document change:** the candidate commit is usually the maintainer follow-up. Identify the
  document of record it follows, and if you can, the document revisions v1 → v2 (commit ids, dated
  archive URLs or version numbers) and the date of v2. If you cannot find retrievable v1 and v2 with a
  reasonable effort (a few calls), propose I1 and say what you tried.
- Internal documents count (a spec/policy/schema file in the repository), but only if the document
  change and the code follow-up are **separate commits**.

## Output

Return only JSON lines, one per candidate in order of n, nothing else before or after:

{"n": 17, "proposed_decision": "excluded" | "forward", "proposed_rule": "U0" | "I1" | ... | null,
 "doc": "document name or path, or null", "doc_rev_v1": "...", "doc_rev_v2": "...", "doc_v2_date": "YYYY-MM-DD or null",
 "value_key": "short (document, changed value) key or null", "note": "one sentence: why"}

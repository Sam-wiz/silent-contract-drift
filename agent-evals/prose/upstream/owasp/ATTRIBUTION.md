# Source

Four revisions of the OWASP Cheat Sheet Series *Password Storage Cheat Sheet*
(`cheatsheets/Password_Storage_Cheat_Sheet.md` in https://github.com/OWASP/CheatSheetSeries),
copied verbatim. License: CC BY-SA 4.0 (OWASP Cheat Sheet Series contributors).

| file | upstream commit | date | upstream change |
|---|---|---|---|
| pbkdf2_v1.md | 5c9eee25 | 2023-01-11 | state before the PBKDF2 update |
| pbkdf2_v2.md | ba94e5cb (#1055) | 2023-01-23 | "Update PBKDF2 work factors according to RTX4000" |
| argon2_v1.md | ba94e5cb | 2023-01-23 | identical to pbkdf2_v2.md |
| argon2_v2.md | f14bc4c0 (#1073) | 2023-01-24 | "Update Argon2 and scrypt work factors" |

The environments in `../../envs_owasp.py` replay each upstream edit, unmodified, as the mid-session
contract change.

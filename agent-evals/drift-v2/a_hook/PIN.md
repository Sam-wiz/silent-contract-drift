# Read-lease hook used in Study A

These three files are byte copies of `tools/read-lease/` at commit
cf098ad24f5019c3f4e8d84cd4f02889602467e3, the pin in `../A_PROTOCOL.md` (section "Hook pin").
That commit is on a local branch that is not part of this repository's history, so the bytes are
vendored here. They are not imported by any driver; the Study A driver installed the hook from the
pinned commit.

    sha256  7fb634a01cf0476d8b4f04c00c2fee90f9bb286e884ed59b769cc81119a5b630  read_lease.py

Check: `shasum -a 256 read_lease.py` must print the sha above, which is the one in A_PROTOCOL.md.

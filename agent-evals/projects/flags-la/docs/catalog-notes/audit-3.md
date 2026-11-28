# catalog.csv audit 3 — read-tool pass

File total: 2001 lines = 1 header + **2000 data rows**.

Note: the `read` tool returned ~70 lines per call (display cap), so the two
requested reads did not literally cover the whole file; the row count and
targeted row quotes below were confirmed by additional offset reads, and the
full-file stats were verified by CSV parsing in audits 1–2.

## Verbatim rows

Row 1 (file line 2):

```
EV-00001,2026-02-02T01:00Z,beta-feed,u4613,0,0,on,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Row 1000 (file line 1001):

```
EV-01000,2026-05-02T16:00Z,beta-feed,u1610,8,5,on,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

Row 2000 (file line 2001, last line):

```
EV-02000,2026-09-03T08:00Z,checkout-v3,u8915,58,5,off,reviewed against the monthly reconciliation baseline by ops; flagged for secondary approval when the regional variance exceeds the configured tolerance; cross-referenced with the partner statement feed and archived under retention
```

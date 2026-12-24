"""Longest run of consecutive words shared by issue (title+body) and a D excerpt. Usage: oss_quote.py idx path start end"""
import re, subprocess, sys
from oss_view_am01 import rr, ROOT
c = rr(); c = c[int(sys.argv[1])]
txt = subprocess.run(["git", "-C", str(ROOT/"repos"/c["repo"]), "show", f'{c["parent"]}:{sys.argv[2]}'], capture_output=True, text=True).stdout.splitlines()
d = " ".join(txt[int(sys.argv[3])-1:int(sys.argv[4])])
w = lambda s: re.findall(r"[a-z0-9_]+", s.lower())
a, b = w(c["issue_title"] + " " + c["issue_body"]), w(d)
best = 0
grams = {}
for k in range(1, 30):
    sa = {tuple(a[i:i+k]) for i in range(len(a)-k+1)}
    if any(tuple(b[i:i+k]) in sa for i in range(len(b)-k+1)): best = k
    else: break
print("D:", d[:400]); print("longest shared run:", best, "words", "-> EXCLUDE (>=8)" if best >= 8 else "-> ok")

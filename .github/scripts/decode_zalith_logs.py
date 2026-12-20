#!/usr/bin/env python3
"""Decode uploaded Zalith gzip logs and extract complete crash/mixin context."""
from pathlib import Path
import gzip, re

OUT=[]
def emit(s=""): OUT.append(str(s))
paths=sorted(Path(".").glob("*.log.gz")) + sorted(Path(".").glob("*.gz"))
seen=set()
for path in paths:
    if path in seen: continue
    seen.add(path)
    try:
        raw=gzip.decompress(path.read_bytes())
        data=raw.decode("utf-8","replace")
    except Exception as e:
        emit(f"===== {path.name}: DECODE FAILED: {type(e).__name__}: {e} =====")
        continue
    emit(f"===== {path.name}: {len(raw)} decoded bytes, {len(data.splitlines())} lines =====")
    lines=data.splitlines()
    # Print the tail and every exception/mixin failure with surrounding context.
    hits=[i for i,line in enumerate(lines) if re.search(
        r'(?i)(exception|error|caused by|mixin.*(fail|error)|failed.*mixin|level.?extractor|crash)',
        line)]
    selected=set(range(max(0,len(lines)-100),len(lines)))
    for i in hits:
        selected.update(range(max(0,i-8),min(len(lines),i+18)))
    for i in sorted(selected):
        emit(f"{i+1}: {lines[i]}")
    emit()
report="\n".join(OUT)
Path("decoded-zalith-log-report.txt").write_text(report,encoding="utf-8")
print(report)

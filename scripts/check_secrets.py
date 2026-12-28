"""Fail if likely hardcoded secrets are found in tracked files (AB#118)."""
import pathlib
import re
import subprocess
import sys

PATTERN = re.compile(
    r"(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]",
    re.IGNORECASE,
)
files = subprocess.check_output(["git", "ls-files"], text=True).splitlines()
bad = []
for name in files:
    if name.endswith(".env.example"):
        continue
    text = pathlib.Path(name).read_text(errors="ignore")
    if PATTERN.search(text):
        bad.append(name)
if bad:
    print("Possible hardcoded secrets in:", ", ".join(bad))
    sys.exit(1)
print("No hardcoded secrets found")

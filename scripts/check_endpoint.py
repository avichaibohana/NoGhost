"""Check that the backend public endpoint responds (AB#116).

Usage:
    python scripts/check_endpoint.py [base_url]

Defaults to http://localhost:8000. Exits non-zero if /health fails.
"""
import json
import sys
import urllib.request

base = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
with urllib.request.urlopen(f"{base}/health", timeout=5) as response:
    data = json.loads(response.read().decode("utf-8"))
print(data)
assert data.get("status") == "ok", "health endpoint did not return status ok"
print("Endpoint check passed")

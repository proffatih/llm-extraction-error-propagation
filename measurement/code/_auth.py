"""OAuth token (ant CLI) -> anthropic client. API anahtari dosyaya YAZILMAZ."""
import json, time
from pathlib import Path
import anthropic

CRED = Path.home() / ".config/anthropic/credentials/default.json"

def client():
    d = json.loads(CRED.read_text())
    if d.get("expires_at", 0) < time.time():
        raise SystemExit("OAuth token suresi doldu -> ~/.local/bin/ant auth login")
    return anthropic.Anthropic(auth_token=d["access_token"], max_retries=5, timeout=600.0)

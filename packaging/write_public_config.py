import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
PUBLISHABLE_KEY = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip()

if not SUPABASE_URL:
    raise SystemExit("Defina SUPABASE_URL nas variáveis do workflow.")
if not PUBLISHABLE_KEY.startswith("sb_publishable_"):
    raise SystemExit(
        "SUPABASE_PUBLISHABLE_KEY deve conter uma chave sb_publishable_ do Supabase."
    )

config_path = ROOT / "resources" / "supabase_config.json"
config_path.write_text(
    json.dumps(
        {
            "SUPABASE_URL": SUPABASE_URL,
            "SUPABASE_PUBLISHABLE_KEY": PUBLISHABLE_KEY,
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)

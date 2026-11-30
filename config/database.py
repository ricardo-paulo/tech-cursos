import os
import sys
from pathlib import Path
from typing import Optional

from supabase import Client, create_client
from supabase.lib.client_options import SyncClientOptions

_client_instance: Optional[Client] = None
_initialized: bool = False


def _local_env_path() -> Path:
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parent.parent / ".env"

    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        config_root = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return config_root / "Tech Cursos" / ".env"

    xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    config_root = Path(xdg_config_home) if xdg_config_home else Path.home() / ".config"
    return config_root / "tech-cursos" / ".env"


def _load_local_env() -> None:
    """Carrega configurações locais do projeto ou da pasta do usuário instalado."""
    env_path = _local_env_path()
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_supabase_client() -> Optional[Client]:
    """
    Retorna o cliente singleton do Supabase configurado por SUPABASE_URL e SUPABASE_KEY.
    Se não configurado, retorna None para permitir execução em modo offline/local.
    """
    global _client_instance, _initialized

    if _initialized:
        return _client_instance

    _load_local_env()
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()

    if url and key:
        try:
            _client_instance = create_client(
                url,
                key,
                SyncClientOptions(persist_session=False),
            )
        except Exception as exc:
            print(f"[Supabase] Falha ao conectar ({exc}). Usando modo local.")
            _client_instance = None
    else:
        print("[Supabase] SUPABASE_URL/SUPABASE_KEY não definidas. Executando em modo local.")
        _client_instance = None

    _initialized = True
    return _client_instance
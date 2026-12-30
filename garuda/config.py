"""Environment-only configuration. No credentials in code, ever."""
import os
from dataclasses import dataclass


@dataclass
class Config:
    host: str
    server: str
    login: int
    password: str
    state_dir: str
    demo_confirmed: bool

    @property
    def kill_file(self):
        return os.path.join(self.state_dir, "KILL")

    @property
    def log_file(self):
        return os.path.join(self.state_dir, "orders.log")

    @property
    def scalp_state_file(self):
        return os.path.join(self.state_dir, "scalp-state.json")

    @property
    def scalp_log_file(self):
        return os.path.join(self.state_dir, "scalp-trades.log")


def load_config(require_login=True):
    """Fail closed: refuse to run without explicit demo confirmation."""
    demo = os.environ.get("GARUDA_DEMO_CONFIRMED", "").strip().lower() == "yes"
    if not demo:
        raise SystemExit(
            "Refusing to run: set GARUDA_DEMO_CONFIRMED=yes only for a "
            "DEMO account. This bot is demo-only by design.")
    host = os.environ.get("MT5_HOST", "").strip()
    server = os.environ.get("MT5_SERVER", "").strip()
    login_raw = os.environ.get("MT5_LOGIN", "").strip()
    password = os.environ.get("MT5_PASSWORD", "")
    if require_login and not (host and server and login_raw and password):
        raise SystemExit(
            "Missing MT5_HOST / MT5_SERVER / MT5_LOGIN / MT5_PASSWORD "
            "environment variables (see .env.example).")
    state_dir = os.environ.get("GARUDA_STATE_DIR", "./state")
    os.makedirs(state_dir, exist_ok=True)
    return Config(host=host, server=server,
                  login=int(login_raw) if login_raw else 0,
                  password=password, state_dir=state_dir,
                  demo_confirmed=demo)

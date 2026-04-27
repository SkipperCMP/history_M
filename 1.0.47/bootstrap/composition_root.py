from __future__ import annotations
from bootstrap.modes import LaunchConfig
from ui.app import main as ui_main

def run(cfg: LaunchConfig) -> None:
    if cfg.mode == "ui":
        ui_main()
    else:
        raise RuntimeError(f"Mode not implemented: {cfg.mode}")

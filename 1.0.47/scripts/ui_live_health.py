from __future__ import annotations

"""
Thin wrapper for backward compatibility.
Delegates to scripts.ui_live (Health + Explain combined view).
"""

from typing import Optional


def render_live_health(runtime_root: Optional[str] = None) -> str:
    """
    Backward-compatible alias.
    Delegates to scripts.ui_live.render_live_ui.
    """
    from scripts import ui_live

    if runtime_root is None:
        return ui_live.render_live_ui("runtime", mode="health")
    return ui_live.render_live_ui(runtime_root=runtime_root, mode="health")


def main() -> None:
    from scripts import ui_live
    ui_live.main(argv=["--health-only"])


if __name__ == "__main__":
    main()

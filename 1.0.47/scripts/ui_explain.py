from __future__ import annotations

"""
Thin wrapper for backward compatibility.
Delegates to scripts.ui_live (Health + Explain combined view).
"""

from typing import Optional


def render_live_explain(runtime_root: Optional[str] = None, *, limit: int | None = None) -> str:
    """
    Backward-compatible alias.
    Delegates to scripts.ui_live.render_live_ui.
    """
    from scripts import ui_live

    if runtime_root is None:
        return ui_live.render_live_ui("runtime", mode="explain", limit=limit)
    return ui_live.render_live_ui(runtime_root=runtime_root, mode="explain", limit=limit)


def main() -> None:
    import sys
    from scripts import ui_live

    argv = ["--explain-only"] + sys.argv[1:]
    ui_live.main(argv=argv)


if __name__ == "__main__":
    main()

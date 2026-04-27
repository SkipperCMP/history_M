@echo off
echo == MontrixBot CI Gate ==

python scripts/tree_dump.py
python scripts\ci_gate.py
python -m ui.app

pause
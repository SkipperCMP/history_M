import subprocess
import sys


def run(cmd):
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print(f"\nFAILED: {' '.join(cmd)}")
        sys.exit(r.returncode)


print("== MontrixBot CI Gate ==")

run(["python", "-m", "compileall", "-q", "."])
print("compileall OK")

run(["pytest", "tests/test_import_boundaries.py", "-q"])
print("import boundaries OK")

run(["python", "scripts/docs_audit.py"])
print("docs audit OK")

run(["pytest", "-q"])

print("\nCI GATE PASSED")
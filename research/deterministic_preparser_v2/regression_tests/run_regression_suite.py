"""
Runner for all regression tests.
"""
import glob
import subprocess
import sys
from pathlib import Path

def main():
    reg_dir = Path(__file__).parent
    test_files = sorted(glob.glob(str(reg_dir / "test_*.py")))
    
    print(f"Discovered {len(test_files)} regression test files.")
    for f in test_files:
        p = Path(f)
        print(f"Executing: {p.name} ...")
        res = subprocess.run([sys.executable, str(p)], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[FAIL] {p.name}")
            print(res.stderr)
            sys.exit(1)
        else:
            print(f"[SUCCESS] {p.name}: {res.stdout.strip()}")
            
    print("\nAll regression test suites PASSED with 0 errors!")

if __name__ == "__main__":
    main()


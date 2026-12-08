"""Run every test script (mocked/simulated data only; no network, no Kite calls, no orders).
Usage: python3 tests/run_all.py     exit code 0 only if every script passes."""
import os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ["test_equity_calc.py", "test_v12.py", "test_v13.py", "test_manifest.py"]

def run(name):
    p = subprocess.run([sys.executable, "-I", os.path.join(H, name)], capture_output=True, text=True, cwd=H)
    m = re.search(r"SUMMARY: (\d+) PASS, (\d+) FAIL", p.stdout)
    return p.returncode, (int(m.group(1)), int(m.group(2))) if m else (0, -1), p.stdout + p.stderr

if __name__ == "__main__":
    tot_p = tot_f = 0; bad = []
    for s in SCRIPTS:
        rc, (np_, nf), out = run(s)
        print(f"{s}: {np_} PASS, {nf} FAIL, exit {rc}")
        tot_p += np_; tot_f += max(nf, 0)
        if rc or nf:
            bad.append(s); print("\n".join(l for l in out.splitlines() if l.startswith("FAIL") or "Error" in l))
    print(f"TOTAL: {tot_p} PASS, {tot_f} FAIL")
    sys.exit(1 if bad else 0)

"""Pre-push guard for the PUBLIC repo: fails if staged (or given) files look like broker/account data.
Usage: python3 tools/check_no_account_data.py            # checks `git diff --cached --name-only`
       python3 tools/check_no_account_data.py FILE ...   # checks the named files
Blocks: broker snapshots, holdings/orders/positions/trades files, dashboard data, panels, journal, signal logs,
and file contents with Kite account markers (user_id / order_id / tradingsymbol+quantity pairs)."""
import re, subprocess, sys

PATH_RX = re.compile(r"(broker-snapshots/|dryrun-inputs/|dashboard/data/|dashboard/snapshots/|(^|/)journal/|"
                     r"(^|/)holdings[^/]*\.json$|(^|/)orders[^/]*\.json$|(^|/)positions[^/]*\.json$|(^|/)trades[^/]*\.json$|"
                     r"signals/.*\.jsonl$|equity-bot/data/|corporate-actions/|ingestion/|(^|/)\.env)")
CONTENT_RX = [re.compile(r'"user_id"\s*:'), re.compile(r'"order_id"\s*:\s*"\d{6,}'),
              re.compile(r'"(api_key|access_token|api_secret|request_token)"\s*:'),
              re.compile(r'"average_price"\s*:.*"quantity"\s*:', re.S)]
DATA_EXT = (".json", ".jsonl", ".csv", ".txt", ".log")
ALLOW = ("equity-bot/plugin/tests/", "tools/check_no_account_data.py")

def main(files):
    bad = []
    for f in files:
        if f.startswith(ALLOW):
            continue
        if PATH_RX.search(f):
            bad.append((f, "path matches account/runtime data pattern")); continue
        if not f.endswith(DATA_EXT):
            continue                      # code/docs name these fields legitimately; only data files are scanned
        try:
            txt = open(f, errors="ignore").read()
        except OSError:
            continue
        for rx in CONTENT_RX:
            if rx.search(txt):
                bad.append((f, "content matches " + rx.pattern)); break
    for f, why in bad:
        print(f"BLOCKED {f}: {why}")
    print("OK: no account data detected" if not bad else f"{len(bad)} file(s) blocked")
    return 1 if bad else 0

if __name__ == "__main__":
    fs = sys.argv[1:] or subprocess.run(["git", "diff", "--cached", "--name-only"], capture_output=True, text=True).stdout.split()
    sys.exit(main(fs))

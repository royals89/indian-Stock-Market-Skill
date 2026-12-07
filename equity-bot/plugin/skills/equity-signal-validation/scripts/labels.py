"""Map validation results to the 8 research labels (APPROVED 07 Dec 2026). Stdlib only.
Input JSON: {"kind": "NEW_IDEA"|"HOLDING", "passed": [1,..14], "failed": [..],
             "setup_matched": bool, "trigger_pending": bool, "regime": "BULLISH", "exceptional_evidence": bool,
             "avoid_flags": ["RED_FLAG", ...], "holding_state": "OK"|"NEAR_STOP"|"EVENT_RISK"|"STOP_BREACHED"|"INVALIDATED",
             "evidence_confirmations": 4}
"""
import json, sys
DATA = {1, 3, 4, 5}

def label(i):
    failed = set(i.get("failed", [])); passed = set(i.get("passed", []))
    if i.get("kind") == "HOLDING":
        if failed & {1, 3, 4}:
            return {"label": "HOLD / MONITOR", "note": "data checks failed: no fresh levels; showing last valid plan as STALE"}
        st = i.get("holding_state", "OK")
        if st in ("STOP_BREACHED", "INVALIDATED"):
            return {"label": "EXIT REVIEW REQUIRED", "note": st}
        if st in ("NEAR_STOP", "EVENT_RISK") or i.get("regime") == "HIGH_VOLATILITY_UNCERTAIN":
            return {"label": "REDUCE RISK REVIEW REQUIRED", "note": st}
        return {"label": "HOLD / MONITOR", "note": "plan valid"}
    if failed & DATA or not (DATA <= passed | failed):
        return {"label": "NO TRADE", "note": f"data checks failed or missing: {sorted(DATA - passed)}"}
    if i.get("avoid_flags"):
        return {"label": "AVOID", "note": ", ".join(i["avoid_flags"])}
    grade = "A" if i.get("evidence_confirmations", 0) >= 4 else ("B" if i.get("evidence_confirmations", 0) == 3 else "C")
    bearish = i.get("regime") in ("BEARISH", "STRONG_BEARISH")
    hv = i.get("regime") == "HIGH_VOLATILITY_UNCERTAIN"
    if len(passed) == 14 and not failed and grade != "C" and not bearish and not hv:
        return {"label": "BUY CANDIDATE", "grade": grade}
    if i.get("setup_matched") and (i.get("trigger_pending") or (bearish and i.get("exceptional_evidence"))) and \
            failed <= {2, 7, 14} and not hv:
        return {"label": "WAIT FOR CONFIRMATION", "grade": grade, "note": f"pending: {sorted(failed)}"}
    if i.get("setup_matched") or failed & set(range(6, 12)):
        return {"label": "WATCHLIST", "grade": grade, "note": f"failed: {sorted(failed)}"}
    return {"label": "NO TRADE", "note": "no predefined setup"}

if __name__ == "__main__":
    print(json.dumps(label(json.loads(sys.stdin.read()))))

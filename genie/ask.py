"""Smoke-test the Genie space with the hero questions (or one passed as argv)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data_gen"))
import config as C  # noqa: E402
from databricks.sdk import WorkspaceClient  # noqa: E402

# --space-file space_id_v2.txt targets the v2 backend space (B07); default is the live space.
_args = [a for a in sys.argv[1:]]
_sf = "space_id.txt"
if "--space-file" in _args:
    i = _args.index("--space-file"); _sf = _args[i + 1]; del _args[i:i + 2]; sys.argv = [sys.argv[0], *_args]
SID = (Path(__file__).parent / _sf).read_text().strip()
HERO = [
    "How does the Corvane IMU delay affect our Lot 1 milestone?",
    "Find form-fit-function equivalents of IMU-T7 anywhere in the company using datasheets, NSN, and qualification records.",
    "Compare Corvane and Brightwater: on-time delivery last 24 months, quality escapes, company size, how many HDS programs they support, and financial stress.",
]
w = WorkspaceClient(profile=C.PROFILE)


def ask(q: str):
    t0 = time.time()
    r = w.api_client.do("POST", f"/api/2.0/genie/spaces/{SID}/start-conversation", body={"content": q})
    cid, mid = r["conversation_id"], r["message_id"]
    while True:
        m = w.api_client.do("GET", f"/api/2.0/genie/spaces/{SID}/conversations/{cid}/messages/{mid}")
        if m["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
            break
        time.sleep(1.5)
    print(f"\n=== {q}\n[{m['status']} in {time.time() - t0:.0f}s]")
    for a in m.get("attachments", []):
        if "text" in a:
            print("TEXT:", a["text"]["content"][:900])
        if "query" in a:
            print("SQL :", a["query"]["query"][:400].replace("\n", " "))
            res = w.api_client.do("GET", f"/api/2.0/genie/spaces/{SID}/conversations/{cid}/messages/{mid}/query-result/{a['attachment_id']}")
            rows = res.get("statement_response", {}).get("result", {}).get("data_array", [])
            cols = [c["name"] for c in res.get("statement_response", {}).get("manifest", {}).get("schema", {}).get("columns", [])]
            print("COLS:", cols)
            for row in rows[:6]:
                print("ROW :", row)


if __name__ == "__main__":
    for q in (sys.argv[1:] or HERO):
        ask(q)

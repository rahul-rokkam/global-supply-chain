"""B04 schedule impact engine.

For each supply scenario in schedule_scenarios, runs a forward (early-date) pass over the Primavera P6 network
(silver_p6_activities + silver_p6_relationships) with the scenario's IMU receipt date, then walks back along the
driving predecessors to find the critical path to the milestone.

Writes (overwrite, idempotent):
  milestone_impact     one row per scenario; the columns the app's milestone.sql and Genie read, plus critical_path
  schedule_projection  one row per scenario x activity on the milestone's network (early dates, driving link, path flag)

Usage (job task): schedule_engine.py --catalog rahul_rokkam --schema halcyon_scm_v2
Prints a one-line JSON summary.
"""
import argparse
import json
from datetime import date, timedelta

from pyspark.sql import SparkSession

p = argparse.ArgumentParser()
p.add_argument("--catalog", required=True)
p.add_argument("--schema", required=True)
args = p.parse_args()
S = f"`{args.catalog}`.`{args.schema}`"

spark = SparkSession.builder.getOrCreate()

acts = {r.activity_id: r.asDict() for r in spark.table(f"{S}.silver_p6_activities").collect()}
rels = [r.asDict() for r in spark.table(f"{S}.silver_p6_relationships").collect()]
scenarios = [r.asDict() for r in spark.table(f"{S}.schedule_scenarios").orderBy("milestone_id", "sort_order").collect()]
milestones = {r.milestone_id: r.asDict() for r in spark.table(f"{S}.milestones").collect()}

preds = {}
for r in rels:
    preds.setdefault(r["successor"], []).append(r)


def ancestors(node):
    """All activities upstream of node (the network that can move the milestone)."""
    seen, stack = set(), [node]
    while stack:
        n = stack.pop()
        if n in seen:
            continue
        seen.add(n)
        stack.extend(r["predecessor"] for r in preds.get(n, []))
    return seen


def topo(nodes):
    """Kahn's algorithm restricted to nodes; raises on a cycle (quality rule R11 should prevent one)."""
    indeg = {n: sum(1 for r in preds.get(n, []) if r["predecessor"] in nodes) for n in nodes}
    succs = {}
    for n in nodes:
        for r in preds.get(n, []):
            if r["predecessor"] in nodes:
                succs.setdefault(r["predecessor"], []).append(n)
    ready = sorted(n for n, d in indeg.items() if d == 0)
    order = []
    while ready:
        n = ready.pop(0)
        order.append(n)
        for s in sorted(succs.get(n, [])):
            indeg[s] -= 1
            if indeg[s] == 0:
                ready.append(s)
        ready.sort()
    if len(order) != len(nodes):
        raise RuntimeError(f"cycle in P6 network: {sorted(set(nodes) - set(order))}")
    return order


def forward_pass(nodes, driver, driver_date):
    """Early start/finish for every node. Returns {node: (start, finish, driving_pred)}."""
    out = {}
    for n in topo(nodes):
        a = acts[n]
        dur = timedelta(days=int(a["duration_days"] or 0))
        incoming = [r for r in preds.get(n, []) if r["predecessor"] in nodes]
        if a["activity_type"] == "MaterialReceipt":
            fin = driver_date if n == driver else a["target_finish"]
            out[n] = (fin, fin, None)
            continue
        if not incoming:  # no logic ties: already in work or planned, keep its planned dates
            out[n] = (a["planned_start"], a["planned_finish"], None)
            continue
        best_start, best_pred = None, None
        for r in incoming:
            ps, pf, _ = out[r["predecessor"]]
            lag = timedelta(days=int(r["lag_days"] or 0))
            t = r["link_type"]
            if t == "SS":
                cand = ps + lag
            elif t == "FF":
                cand = pf + lag - dur
            else:  # FS (P6 default)
                cand = pf + lag
            # latest constraint drives; ties broken by activity id so reruns are identical
            if best_start is None or cand > best_start or (cand == best_start and r["predecessor"] < best_pred):
                best_start, best_pred = cand, r["predecessor"]
        out[n] = (best_start, best_start + dur, best_pred)
    return out


impact_rows, proj_rows, summary = [], [], {}
for sc in scenarios:
    ms = sc["milestone_id"]
    if sc["imu_receipt_date"] is None:
        raise RuntimeError(f"scenario {sc['scenario_id']} has no receipt date ({sc['receipt_basis']})")
    nodes = ancestors(ms)
    if sc["driver_activity_id"] not in nodes:
        raise RuntimeError(f"{sc['driver_activity_id']} is not on the {ms} network")
    res = forward_pass(nodes, sc["driver_activity_id"], sc["imu_receipt_date"])

    path, n = [], ms
    while n is not None:
        path.append(n)
        n = res[n][2]
    path.reverse()

    due = milestones[ms]["due_date"]
    proj = res[ms][1]
    margin = (due - proj).days
    impact_rows.append(dict(
        milestone_id=ms, scenario_id=sc["scenario_id"], scenario=sc["scenario"],
        imu_receipt_date=sc["imu_receipt_date"], projected_lot1_completion=proj, milestone_due_date=due,
        days_late=max(0, -margin), schedule_margin_days=margin, meets_milestone=margin >= 0,
        critical_path=" > ".join(path), notes=sc["notes"], receipt_basis=sc["receipt_basis"], sort_order=sc["sort_order"],
    ))
    for node, (st, fi, dp) in res.items():
        a = acts[node]
        proj_rows.append(dict(
            milestone_id=ms, scenario_id=sc["scenario_id"], activity_id=node, activity_name=a["activity_name"],
            activity_type=a["activity_type"], duration_days=a["duration_days"], early_start=st, early_finish=fi,
            planned_finish=a["planned_finish"] or a["target_finish"], driving_predecessor=dp,
            on_critical_path=node in path, path_seq=path.index(node) + 1 if node in path else None,
        ))
    summary[sc["scenario_id"]] = margin

IMPACT_SCHEMA = """milestone_id STRING, scenario_id STRING, scenario STRING, imu_receipt_date DATE,
  projected_lot1_completion DATE, milestone_due_date DATE, days_late BIGINT, schedule_margin_days BIGINT,
  meets_milestone BOOLEAN, critical_path STRING, notes STRING, receipt_basis STRING, sort_order INT"""
PROJ_SCHEMA = """milestone_id STRING, scenario_id STRING, activity_id STRING, activity_name STRING, activity_type STRING,
  duration_days INT, early_start DATE, early_finish DATE, planned_finish DATE, driving_predecessor STRING,
  on_critical_path BOOLEAN, path_seq INT"""


def write(rows, schema, name, comment, cols):
    df = spark.createDataFrame(rows, schema)
    exists = bool(spark.sql(f"SHOW TABLES IN {S} LIKE '{name}'").collect())
    if exists and [f.name for f in spark.table(f"{S}.{name}").schema.fields] == df.columns:
        df.createOrReplaceTempView("_out")  # keep keys, tags and grants (B07 adds the keys)
        spark.sql(f"INSERT OVERWRITE {S}.{name} SELECT * FROM _out")
    else:
        df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{S}.{name}")
    q = lambda t: "'" + t.replace("\\", "\\\\").replace("'", "\\'") + "'"
    spark.sql(f"COMMENT ON TABLE {S}.{name} IS {q(comment)}")
    for c, txt in cols.items():
        spark.sql(f"ALTER TABLE {S}.{name} ALTER COLUMN {c} COMMENT {q(txt)}")


write(impact_rows, IMPACT_SCHEMA, "milestone_impact",
      "Projected Lot 1 completion per supply scenario, computed by the B04 schedule engine (P6 forward pass).",
      {"days_late": "Days the projected Lot 1 completion falls after the milestone due date (0 if on time).",
       "schedule_margin_days": "Positive = days of margin before the milestone; negative = days late.",
       "critical_path": "Driving path from the IMU receipt to the milestone, in order (P6 activity ids).",
       "receipt_basis": "Where the scenario IMU receipt date comes from."})
write(proj_rows, PROJ_SCHEMA, "schedule_projection",
      "Early start and finish of every activity on the milestone network, per supply scenario (B04 schedule engine).",
      {"driving_predecessor": "The predecessor whose link sets this activity's early start.",
       "path_seq": "Position on the critical path (1 = IMU receipt); NULL if not on it."})

print(json.dumps({"task": "schedule_engine", "scenarios": len(impact_rows), "projection_rows": len(proj_rows),
                  "margin_by_scenario": summary}))

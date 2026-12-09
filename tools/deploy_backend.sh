#!/bin/zsh
# Deploy the root bundle, then unpause the rebuild job's file-arrival trigger (DECISIONS.md #41).
# Development mode pauses triggers on every deploy and refuses to set UNPAUSED in the bundle.
set -euo pipefail
P=fevm-global-supply-chain
databricks bundle deploy -p $P
JOB=$(databricks jobs list -p $P -o json | jq -r '.[] | select(.settings.name | endswith("halcyon-backend-job")) | .job_id')
TRIGGER=$(databricks jobs get "$JOB" -p $P -o json | jq -c '.settings.trigger | .pause_status = "UNPAUSED"')
databricks jobs update -p $P --json "{\"job_id\": $JOB, \"new_settings\": {\"trigger\": $TRIGGER}}"
databricks jobs get "$JOB" -p $P -o json | jq -c '{job_id: .job_id, trigger: .settings.trigger.pause_status, url: .settings.trigger.file_arrival.url, queue: .settings.queue.enabled}'

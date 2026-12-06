#!/bin/sh
# Runs on the Docker host (cron). Senders of the mails labelled "Bloquer" in Gmail
# are added to the forwarder blocklist. Neither container gets new access.
# Needs: a Gmail container exposing `gmail-tri bloques` (id<TAB>address lines).
set -eu
GMAIL_FILTER=${GMAIL_FILTER:?name filter of the Gmail container}
FORWARDER_FILTER=${FORWARDER_FILTER:-mailo-forwarder}
STATE=${STATE:-/var/lib/gmail-blocklist-sync.ids}

gmail=$(docker ps -q --filter "name=$GMAIL_FILTER" | head -n1)
forwarder=$(docker ps -q --filter "name=$FORWARDER_FILTER" | head -n1)
[ -n "$gmail" ] && [ -n "$forwarder" ] || exit 0
touch "$STATE"
list=$(docker exec "$gmail" gmail-tri bloques)

# Each message is handled once, so that a rule removed by hand stays removed
new=$(printf '%s\n' "$list" | awk -F'\t' 'FILENAME != "-" {seen[$1]=1; next} NF==2 && !seen[$1]' "$STATE" -)
[ -n "$new" ] || exit 0
printf '%s\n' "$new" | cut -f2 | docker exec -i "$forwarder" python -c '
import sys, filters
for address in sys.stdin.read().split():
    rule = filters.rule_for(address)
    if rule and rule not in filters.load_rules()[0]:
        with open(filters.BLOCKLIST_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n{rule}\n")
        print("New block rule:", rule)
'
printf '%s\n' "$new" | cut -f1 >> "$STATE"

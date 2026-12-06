# Spam filtering

Blocked mail is moved to the Mailo spam folder (`unsolbox`) instead of being forwarded.

**Add a rule:** move a spam into the `Bloquer` folder (webmail or any IMAP client).
At the next cycle its sender is added to the blocklist (the whole domain, or only
the address for shared providers such as gmail.com).

**Edit rules by hand:** `logs/blocklist.txt` on the persistent volume, re-read on
every cycle. Prefix a line with `!` to always forward a sender.

Built-in rules (`.shop`/`.online` domains, IPTV wording) are in `filters.py`.

**From Gmail:** `gmail-blocklist-sync.sh`, run by cron on the Docker host, reads the
mails labelled `Bloquer` and adds their original sender (`X-Original-From`).

"""Anti-spam filtering applied before forwarding.

Personal block rules are NOT stored in this repository: they live in a text file
on the persistent volume (BLOCKLIST_FILE), one rule per line:
    example.com          block a domain and its subdomains
    someone@example.com  block a single address
    !example.shop        always forward (wins over every other rule)
"""
import logging
import os
import re

logger = logging.getLogger(__name__)

BLOCKLIST_FILE = os.getenv('BLOCKLIST_FILE', '/app/logs/blocklist.txt')
BLOCK_FOLDER = os.getenv('BLOCK_FOLDER', 'Bloquer')  # drag a spam here to block its sender
SPAM_FOLDER = os.getenv('SPAM_FOLDER', 'unsolbox')   # blocked mail is moved here, never deleted

BLOCKED_TLDS = ('.shop', '.online')
SPAM_TEXT = re.compile(
    r'[il1]ptv|premium\s+tv|smart\s*tv\s*plus|\d[\d.,\s]*\+?\s*(channels|cha[iî]nes)',
    re.IGNORECASE,
)
# Providers shared by many people: block the full address, never the whole domain
SHARED_DOMAINS = {
    'gmail.com', 'googlemail.com', 'outlook.com', 'outlook.fr', 'hotmail.com', 'hotmail.fr',
    'hotmail.es', 'live.com', 'live.fr', 'msn.com', 'yahoo.com', 'yahoo.fr', 'yahoo.es',
    'icloud.com', 'me.com', 'orange.fr', 'wanadoo.fr', 'free.fr', 'sfr.fr', 'laposte.net',
    'proton.me', 'protonmail.com', 'aol.com', 'gmx.com', 'gmx.fr', 'mailo.com', 'mailo.es',
    'netc.fr', 'net-c.fr', 'netcourrier.com', 'privaterelay.appleid.com',
}


def load_rules():
    """Return (blocked, allowed) sets. Read on every cycle so edits apply without restart."""
    blocked, allowed = set(), set()
    try:
        with open(BLOCKLIST_FILE, encoding='utf-8') as f:
            for line in f:
                rule = line.split('#', 1)[0].strip().lower()
                if rule.startswith('!'):
                    allowed.add(rule[1:].strip())
                elif rule:
                    blocked.add(rule)
    except FileNotFoundError:
        pass
    return blocked, allowed


def _matches(address, rules):
    domain = address.rpartition('@')[2]
    return any(
        address == r if '@' in r else domain == r or domain.endswith('.' + r)
        for r in rules
    )


def spam_reason(address, name, subject, rules):
    """Return why a message is spam, or None if it should be forwarded."""
    blocked, allowed = rules
    address = (address or '').lower()
    if _matches(address, allowed):
        return None
    if _matches(address, blocked):
        return 'blocklist'
    domain = address.rpartition('@')[2]
    if domain.endswith(BLOCKED_TLDS):
        return 'extension de domaine'
    if SPAM_TEXT.search(f'{name} {subject} {domain}'):
        return 'mots-clés'
    return None


def rule_for(address):
    """Rule to learn from a message the user dropped in BLOCK_FOLDER."""
    address = (address or '').strip().lower()
    local, _, domain = address.rpartition('@')
    if not local or not domain:
        return None
    return address if domain in SHARED_DOMAINS else domain


def learn_from_folder(mailbox):
    """Add the senders of messages in BLOCK_FOLDER to the blocklist, then file them as spam."""
    if not mailbox.folder.exists(BLOCK_FOLDER):
        mailbox.folder.create(BLOCK_FOLDER)
        logger.info(f"📁 Created folder '{BLOCK_FOLDER}'")
        return
    mailbox.folder.set(BLOCK_FOLDER)
    try:
        for msg in list(mailbox.fetch(mark_seen=False, headers_only=True)):
            rule = rule_for(msg.from_)
            if rule and rule not in load_rules()[0]:
                with open(BLOCKLIST_FILE, 'a', encoding='utf-8') as f:
                    f.write(f'\n{rule}\n')
                logger.info(f"🚫 New block rule: {rule}")
            mailbox.move(msg.uid, SPAM_FOLDER)
    finally:
        mailbox.folder.set('INBOX')

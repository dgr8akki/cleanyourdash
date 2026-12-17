"""Find and remove personal identifiers before anything leaves the owner's computer."""
import ipaddress
import re

IPV4 = re.compile(r"(?<![\w.])(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})(?![\w]|\.\d)")
MAC = re.compile(r"(?<![0-9A-Fa-f:])((?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2})(?![0-9A-Fa-f:])")
ACCOUNT = re.compile(r"(?<![\w.+-])([\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
DOCUMENTATION = ipaddress.ip_network("192.0.2.0/24")

# Property and setting names whose values identify a unit, an owner or a network.
SECRET_KEYS = re.compile(r"serial|mac|ssid|account|imei|android_id|device_name|bluetooth_name|bluetooth_address|ipaddress|wifi_name|hostname", re.I)


def find(text, allow_documentation=True):
    """Every identifier in text, as (kind, value)."""
    found = []
    for match in IPV4.finditer(text):
        try:
            address = ipaddress.ip_address(match.group(1))
        except ValueError:
            continue
        if allow_documentation and address in DOCUMENTATION:
            continue
        found.append(("IP address", match.group(1)))
    found += [("MAC address", m.group(1)) for m in MAC.finditer(text)]
    found += [("account", m.group(1)) for m in ACCOUNT.finditer(text)]
    return found


def secrets_from(*tables):
    """Values of identifying properties or settings, to remove wherever they appear."""
    values = set()
    for table in tables:
        for key, value in table.items():
            if SECRET_KEYS.search(key) and value and len(value) >= 3:
                values.add(value)
    return sorted(values, key=len, reverse=True)


def clean(text, secrets=()):
    for value in secrets:
        text = text.replace(value, "<removed>")
    for kind, value in find(text, allow_documentation=False):
        text = text.replace(value, "<removed>")
    return text

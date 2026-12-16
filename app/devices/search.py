"""Search the nightly copy for anything a technician might have in hand: part
of a tag or serial, a name, an email, a MAC, an IP or Google's asset ID. No
outside calls, so it answers in milliseconds; Device 360 and Person 360 then
ask the live systems about the one picked."""

import re
from dataclasses import dataclass

from django.db.models import Q

from integrations.network import ago, mac_plain
from reports.models import Device, Person

LIMIT = 50
IP = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


@dataclass
class Hit:
    device: Device
    matched: str  # why it matched, for a person

    @property
    def seen(self):
        return ago(self.device.last_seen_anywhere)


def _mac_digits(query):
    """The hex digits of a whole or partial MAC typed with separators (aa:bb:cc), else ""."""
    if not re.fullmatch(r"[0-9a-fA-F]{2}([:\-.][0-9a-fA-F]{2}){2,5}|[0-9a-fA-F]{4}(\.[0-9a-fA-F]{4}){1,2}", query):
        return ""
    return mac_plain(query) or re.sub(r"[^0-9a-f]", "", query.lower())


def find_people(query, limit=LIMIT):
    """People whose name, email, username or ID matches."""
    if len(query) < 2:
        return []
    return list(
        Person.objects.filter(
            Q(email__iexact=query) | Q(username__iexact=query) | Q(school_id__iexact=query)
            | Q(name__icontains=query) | Q(email__icontains=query)
        ).order_by("-active", "name")[:limit]
    )


def find_devices(query, limit=LIMIT):
    """Devices matching the query, each with why it matched, exact tags and serials first."""
    if len(query) < 2:
        return []
    mac = "" if IP.match(query) else _mac_digits(query)
    if IP.match(query):
        where = Q(lan_ip=query)
    elif mac:
        where = Q(macs__contains=mac)
    else:
        where = (
            Q(asset_tag__icontains=query) | Q(serial__icontains=query) | Q(google_asset_id__iexact=query)
            | Q(recent_user__icontains=query) | Q(owner__name__icontains=query) | Q(owner__email__iexact=query)
        )
    found = Device.objects.filter(where).select_related("owner")[: limit * 2]
    low = query.lower()
    hits = [Hit(d, _why(d, low, mac)) for d in found]
    hits.sort(key=lambda h: (low not in (h.device.asset_tag.lower(), h.device.serial.lower()), h.device.asset_tag or h.device.serial))
    return hits[:limit]


def _why(device, low, mac):
    if mac:
        return "MAC address"
    if device.lan_ip and device.lan_ip == low:
        return "IP address (Google's last known)"
    if low in device.asset_tag.lower():
        return "Asset tag"
    if low in device.serial.lower():
        return "Serial"
    if device.google_asset_id.lower() == low:
        return "Asset ID in Google"
    if device.owner and low in f"{device.owner.name} {device.owner.email}".lower():
        return f"Assigned to {device.owner.name or device.owner.email}"
    return f"Last Google sign-in {device.recent_user}"


def search(query):
    """(people, device hits) for a query."""
    query = query.strip()
    return find_people(query), find_devices(query)

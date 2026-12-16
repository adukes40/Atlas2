from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import tabs
from core.models import Organization

from reports.models import DeviceChange
from reports.sync import sync_zone

from .models import LookupLog
from .service import lookup


@login_required
def device360(request):
    query = request.GET.get("q", "").strip()[:100]
    context = {"section": "device360", "query": query}

    if query:
        result = lookup(query)
        device = result.device
        LookupLog.objects.create(
            user=request.user,
            username=request.user.get_username(),
            query=query,
            found=bool(result.devices),
            key=device.key if device else "",
            label=device.label[:200] if device else "",
        )
        if device:
            tabs.open_tab(request.session, device.key, device.label)
        context.update(result=result, device=device, current_key=device.key if device else "")
        if device:
            context["history"] = _history(device.serial, request.GET.get("history", ""))
        if result.chromebook:
            context["wan_on_network"] = Organization.load().on_network(result.chromebook.wan_ip)

    context["open_lookups"] = tabs.opened(request.session)
    return render(request, "devices/device360.html", context)


HISTORY_ROWS = 300  # shortcut: newest 300 changes only; add paging if a device ever needs more


def _history(serial, group):
    """The device's recorded changes, newest first, grouped by day, with a count per filter chip."""
    changes = list(DeviceChange.objects.filter(serial=serial)[:HISTORY_ROWS])
    counts = {name: sum(c.field in fields for c in changes) for name, fields in DeviceChange.GROUPS.items()}
    shown = [c for c in changes if c.field in DeviceChange.GROUPS.get(group, (c.field,))]
    days, zone = [], sync_zone()
    for change in shown:
        day = change.at.astimezone(zone).date()
        if not days or days[-1][0] != day:
            days.append((day, []))
        days[-1][1].append(change)
    return {"days": days, "total": len(changes), "counts": counts, "group": group if group in counts else "",
            "since": changes[-1].at if changes else None, "keep_days": Organization.load().history_days,
            "this_year": timezone.localdate(timezone=zone).year}


@require_POST
@login_required
def close_lookup(request):
    key = request.POST.get("key", "")
    tabs.close_tab(request.session, key)
    remaining = tabs.opened(request.session)
    # Closing the one being viewed moves to the next open one, if any.
    if request.POST.get("current") == key or not request.POST.get("current"):
        if remaining:
            return redirect(f"{reverse('device360')}?{urlencode({'q': remaining[-1]['key']})}")
        return redirect("device360")
    return redirect(f"{reverse('device360')}?{urlencode({'q': request.POST['current']})}")

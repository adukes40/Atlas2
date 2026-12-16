from urllib.parse import urlencode

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from . import tabs
from core.models import Organization

from .models import LookupLog
from .person import person360 as build_person
from .search import find_devices, find_people, search
from .service import FOUND, NOT_FOUND, LookupResult, lookup


def _looks_like_tag(query):
    """One word with no @, which Incident IQ may know as a whole tag or serial."""
    return " " not in query and "@" not in query and ":" not in query


@login_required
def device360(request):
    query = request.GET.get("q", "").strip()[:100]
    context = {"section": "device360", "query": query}

    if query:
        # A scanned or typed tag or serial goes straight to the live lookup, as before.
        result = lookup(query) if _looks_like_tag(query) else LookupResult(query, NOT_FOUND)
        if result.state != FOUND:
            people, hits = search(query)
            # An exact email, username or ID is that person, whatever devices also mention them.
            exact = [p for p in people if query.lower() in (p.email.lower(), p.username.lower(), p.school_id.lower())]
            if len(exact) == 1:
                people, hits = exact, []
            # One match opens it, unless it is the device just asked for (Google may have dropped it since).
            if len(people) + len(hits) == 1 and not (hits and hits[0].device.key.lower() == query.lower()):
                if people:  # a device is logged by the lookup it opens
                    LookupLog.objects.create(user=request.user, username=request.user.get_username(), query=query,
                                             found=True, label=people[0].name[:200])
                    return redirect("person360", user_id=people[0].user_id)
                return redirect(f"{reverse('device360')}?{urlencode({'q': hits[0].device.key})}")
            if people or hits:
                result.state = FOUND
                context.update(people=people, hits=hits, matches=len(people) + len(hits))
        device = result.device
        LookupLog.objects.create(
            user=request.user,
            username=request.user.get_username(),
            query=query,
            found=bool(result.devices or context.get("hits") or context.get("people")),
            key=device.key if device else "",
            label=device.label[:200] if device else "",
        )
        if device:
            tabs.open_tab(request.session, device.key, device.label)
        context.update(result=result, device=device, current_key=device.key if device else "")
        if result.chromebook:
            context["wan_on_network"] = Organization.load().on_network(result.chromebook.wan_ip)

    context["open_lookups"] = tabs.opened(request.session)
    return render(request, "devices/device360.html", context)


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


@login_required
def person360(request, user_id):
    result = build_person(user_id[:64])
    context = {"section": "device360", "query": "", "result": result, "person": result.person,
               "open_lookups": tabs.opened(request.session)}
    return render(request, "devices/person360.html", context)


@login_required
def suggest(request):
    """The menu under the search box as someone types: a few people and devices."""
    query = request.GET.get("q", "").strip()[:100]
    return render(request, "devices/suggest.html",
                  {"query": query, "people": find_people(query, limit=5), "hits": find_devices(query, limit=5)})

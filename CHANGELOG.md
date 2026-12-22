# What's new in Atlas

The version number is shown on the System page. To update, run
`git pull && sudo ./install.sh` in `/opt/atlas`; database changes are applied
automatically.

## 0.6.0

### A new layout for Device 360

The page now opens with one picture: the person, the device, the access point
and the switch port, joined by a line.

- The line turns amber and dashed where something needs a look, such as
  someone else signing in last or an access point that is offline. It is grey
  when Atlas does not know, or last saw the device more than a week ago.
- A wired device skips the access point and goes straight to its switch port.
- Fees and open tickets moved from the bottom of the page to just under the
  picture, with recent sign-ins below them and History alongside.
- Each fact shows once. The last access point used to appear up to four times.
- Labels sit next to their values.

A long History scrolls inside its own card.

## 0.5.1

### Times show in your time zone

Every time Atlas shows (Device 360's last seen and last sync, the connection
pages, Person 360, device history, the System page) is now in the time zone
set by `ATLAS_TIME_ZONE` in `.env`, the same one the sync schedules use. It
defaults to `America/New_York`, so Eastern with daylight saving. Before, some
of these were shown in UTC. Reports and CSV downloads already used it.

Dates that come from Incident IQ with no time (such as Google's last sign-in
date) now show as that day instead of sometimes the day before.

## 0.5.0

Two new parts in this release.

### One search box for devices and people, and Person 360

The search box at the top of every page now takes whatever a technician has
in hand:

- a whole asset tag or serial (looked up live in Incident IQ, as before)
- part of a tag or serial
- a person's name, email, username or ID
- a MAC address, whole or part
- Google's last known IP for a Chromebook
- Google's asset ID

While you type, a menu under the box suggests up to five people and five
devices. Arrow keys pick one and Enter opens it. Nothing is picked until you
press an arrow key, so scanning a tag and pressing Enter still looks up
exactly what was scanned. One match opens straight away; several show a
People table and a Devices table that say what each row matched on.

A Chromebook that Google has but Incident IQ does not now opens in Device 360,
with a warning that Incident IQ is missing it.

**Person 360** shows one person on one page: assigned and past devices, the
Chromebooks they signed in to (with dates), open and recent tickets, classes,
and fees. The assigned person's name on Device 360 links to it.

Good to know:

- Everything except a whole tag or serial is searched in the nightly copy,
  so name and IP search fill in after the first sync following the update.
- "Signed in to" needs a Google Workspace connection and builds up night by
  night.

### Device history on Device 360

Each sync now records what changed for every device, and Device 360 shows it
in a History card, newest first and grouped by day. Filter chips narrow it to
one kind of change. Atlas records changes to:

- the assigned person, Incident IQ status and location
- Google status, OU and last Google user
- the school on Wi-Fi and the access point
- a device being added to or removed from Incident IQ or Google

Good to know:

- History starts with the second sync after the update, because the first
  has nothing to compare with. Earlier changes are not filled in.
- A sync that covers only some systems, fails or is cancelled records nothing
  for the systems it did not fetch, so no false changes appear.
- Settings, Organization, "Keep device history (days)" sets how long changes
  are kept. The default is 365; 0 keeps everything.

## 0.4.0 and earlier

Device 360 lookups from Incident IQ, Google Workspace, Mist and Meraki;
reports and network gear from a scheduled nightly copy; Users; ClassLink
sign-in; HTTPS; and district theme upload. These came before this list was
kept.

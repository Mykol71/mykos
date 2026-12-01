# Architecture and deployed paths

[Documentation index](README.md)

<!-- contents:start -->
**Contents**

- [OS inventory panes](#os-inventory-panes)
- [Private pane notes and shared customer notes](#private-pane-notes-and-shared-customer-notes)
- [Host performance history](#host-performance-history)
- [Components and trust boundaries](#components-and-trust-boundaries)
- [Files and owners](#files-and-owners)
- [systemd inventory](#systemd-inventory)
- [Staging workflow](#staging-workflow)

<!-- contents:end -->

## OS inventory panes

The dashboard groups available images and ID-specific containers by OS family,
including native Red Hat, Rocky, Alma, Oracle, CentOS, Scientific, Springdale,
Fedora, Debian, Arch, SUSE BCI, Amazon, Alpine and SQL Server, plus Windows,
Windows Server, Ubuntu, macOS, Fedora GNOME, Android and EL Server/GNOME VMs.
The stage-images helper discovers prepared native images directly from the local
image store, including images with no running generic base, and ready captured VM
images. An unfinished installer is not an available prepared image. See the
[complete catalog](IMAGE_BUILDS.md#all-supported-instance-types).
Existing containers remain associated with their collected OS metadata. Footer
leaf previews can display disabled sample choices without creating an image or
container. Preview visibility grants no operational permission.

Native containers share the host kernel. VM images use QEMU through their
Podman wrappers, with private disks and paired RAM/device startup captures.
Managed Ubuntu/Fedora/EL guest operations use their private guest agent where
supported, rather than the wrapper's shell. Windows/macOS do not expose direct native VPN controls; their wrapper
traffic can participate in an explicitly selected shared gateway. See
[networking](NETWORKING.md) and [image lifecycle](IMAGE_BUILDS.md).

## Private pane notes and shared customer notes

Pane change-request notes are private to the authenticated `mgreen` browser
session. Both browser and v2 notes routes require that named session; API keys
identify scopes and cannot prove note ownership. Writes require the configured
Origin and current revision; stale revisions return 409. These notes are limited
to 20,000 characters and stored in `pane_notes` in the identity database. The
installer preserves pane notes and separate private `personal_notes` during
updates. An owner-authorized maintenance workflow may use either note type as
input; private note text must not enter public artifacts. Automated completion
cleanup must be explicitly authorized, preserve unfinished items and refuse a
changed revision. Note text cannot override deployment or data-preservation
safeguards. Ordinary owner editing remains available.

Business-specific integration is provided by a separately installed local extension.

## Host performance history

The dashboard plots six colored series (CPU, Memory, Load, Disk, Containers, and
VPNs) across a five-minute window. The first
reading starts in the middle, and readings advance to the right as time elapses.
After two and a half minutes the graph scrolls to retain the most recent five minutes.
The host-history collector records one sample per second, independently of heavier
inventory polling. The live metrics stream shares that cached collector output;
fallback browser polling does not create a separate guest-monitoring path. The timeline uses animation frames capped at 20 redraws per
second while visible. New line readings ease into place over one second; recorded
samples, tooltips, count bars and alerts retain their actual values. Reduced-motion
preferences disable easing and limit timeline redraws to once per second.
Dashboard reloads share the same sampling limit, so they cannot add extra host polls.
Only one host-metrics request runs at a time; requests time out after five seconds.
History is collected independently of an open browser and retained for65 minutes (one hour of recall plus five minutes of window context)
in the host SQLite history store. Reloading or logging out does not clear it;
no synthetic readings are backfilled before collection began. CPU, memory and root disk use percentage values.
Load is normalized by CPU count. Containers and VPNs use downward bars from the
100% line: all running/up reaches 50%, half reaches 75%, and none reaches 100%.
Actual counts remain in the legend. No bar is drawn when there are no eligible
configured resources or their totals are unavailable. Graph denominators come
from the installed `/usr/local/share/mykos/pos` folder: top-level
`.[eight-digit instance ID].container` regular files for Containers, and all regular
`*.conn.conf` files recursively for VPNs. Symlink files and directories are ignored.
The root node collector publishes these counts in `status.json`; host metrics
exposes them as `graph_totals` while the collector snapshot is at most 120 seconds
old. Neither inventory nor pane visibility uses these file totals. Running/up
numerators retain their existing container-status source (VPN up counts containers
with an up VPN, not individual established tunnels).
CPU, Memory, Load, and Disk remain line series.
Labels toggle individual lines, and pointer or keyboard inspection shows samples.

CPU, memory, disk and normalized load receive amber emphasis at 75% and red at
90%, including legend highlights, point rings and a textual status message. Healthy
100% availability counts do not trigger resource alerts. Gaps and unavailable
readings remain visible instead of being interpolated across missing polls.
Chart readings expire after 25 seconds. Backups and Repos remain in their own
management panes and are excluded from the performance chart.

The chart consumes the existing browser endpoints. API clients can retrieve the
same current readings through `/mykos/api/v2/host/metrics`, `/backups`, `/repos`
and `/nodes` under the API v2 prefix. `/host/history` exposes the retained
one-hour recall history through read/admin API keys.

The host row below the graph uses the container row's typography, columns and icon
sizes. Its Host field is the hostname. Version is the host OS version, IP is the host's
internal IPv4, memory/uptime use host metrics, and VPN status comes from the root
collector's host `ipsec status` check. The hostname opens host details, memory opens host
processes, VPN opens host IPsec status, and the green log icon opens the host
journal. The blue terminal opens `su - root` on the host and retains the existing
admin/session/Origin/terminal-enabled checks. The red reboot icon requires a user
confirmation and administrator authorization, then a helper exact-hostname check
before scheduling reboot after five seconds. Reboot and terminal tests use mocks;
verification never reboots the host. These host actions have API v2 equivalents.

The footer's green leaf link previews the EL OS panes (RedHat, Rocky Linux,
AlmaLinux, Oracle Linux and CentOS Stream) and utility panes, including their
navigation links. Fedora, Ubuntu, Windows, Windows Server, macOS and SQL Server
retain support and normal visibility when images, builds or containers are
available; the leaf does not reveal their empty preview panes. The preference is
stored locally in the browser; turning it off restores automatic visibility.
It does not change permissions or enable staging when images are unavailable.
Empty preview panes show disabled example choices and two labeled sample rows.
Samples exist only in the browser, never enter inventory/graph/API counts, and
disappear when real rows arrive or the preview is turned off.

Vendor pane icons use recognizable brand silhouettes in the dashboard's blue.
Red Hat, Ubuntu and Apple SVG outlines are inlined from the Simple Icons project
(CC0): https://github.com/simple-icons/simple-icons/tree/develop/icons. Windows
uses the modern four-equal-pane mark. Assets are bundled in the HTML and require
no external icon requests at runtime.

## Components and trust boundaries

![Service boundaries between clients, Apache, the web application, collectors, root helpers, and Podman.](diagrams/architecture.svg)

[Editable Mermaid source](diagrams/architecture.mmd)

The operator CLI (`mykos`) changes directory into `/usr/local/share/mykos` and opens
`MENU`. The `back`, `pos`, `repo`, and `data` submenus invoke the legacy scripts.
The scripts assume Linux administration rights and conventional host directories;
they are not a portable desktop application.

The web service is a separate, unprivileged FastAPI/Uvicorn application. Apache
terminates HTTPS and proxies `/mykos/` to `127.0.0.1:8000/`. Internal route paths omit
`/mykos`; FastAPI advertises `/mykos` as its public root. The supplied Apache file is a
VirtualHost **example**, deliberately not installed into an existing shared server.

Business-specific integration is provided by a separately installed local extension.

Privileged actions use two separate Unix sockets. The app authenticates sessions,
API keys, and roles before contacting them. systemd owns socket permissions and
starts one root helper per connection; helpers check the peer UID, validate ASCII
instance IDs, enumerate real Podman targets, and execute fixed argument arrays.
The separate scheduled-command API accepts admin-key-authorized root shell and
Windows guest PowerShell scripts. Its queue and results are root-private, and a
30-second systemd timer dispatches isolated workers. The `mykosweb` service identity is nevertheless
trusted to invoke privileged operations: do not grant interactive access to it.

The terminal socket additionally requires `terminal_enabled: true`. It opens a PTY
inside the selected container as its default user (normally container root). Browser
access requires an administrator role, a valid session, and the configured Origin.
API keys cannot open terminals. A terminal grants powerful access to a privileged
container and its mounts; enable it only when that access is intended.

## Files and owners

| Path | Owner / purpose |
|---|---|
| `/usr/local/share/mykos/` | root; menus, toolkit, maintained source copy, docs |
| `/usr/bin/mykos` (also `/bin/mykos` on RHEL) | root; executable operator launcher |
| `/opt/mykos-web/` | root:`mykosweb`; application code, inventory, venv |
| `/opt/mykos-web/data/` | `mykosweb`:`mykosweb`, 0700; identities and snapshots |
| `/etc/mykos/web.env` | root:`mykosweb`, 0640; Origin and cookie settings |
| `/etc/mykos/config.json` | root, 0600; staging image, host NIC, terminal toggle |
| `/etc/mykos/pos.env` | root, 0600; legacy POS repo and VPN credentials |
| `/usr/local/sbin/mykos-*`, `mykos_runtime.py` | root; managers and fixed-operation helpers |
| `/run/mykos-container-admin.sock` | root:`mykosweb`, 0660; JSON request/reply |
| `/run/mykos-terminal.sock` | root:`mykosweb`, 0660; JSON shop handshake then raw PTY bytes |
| `/var/lib/mykos/jobs/` | root, 0700; per-shop staging locks and job state |
| `/var/lib/mykos-installer/installed.json` | root, 0600; managed file manifest |
| `/var/backups/mykos-installer/` | root, 0700; rollback snapshots, archives 0600 |
| `/backups/backup-SHOP/` | backup account; POS data, SSH access, subscriber marker |
| `/var/www/html/` | host Apache content; repository mirrors and optional TSR copies |

Application files are not writable by the web user. Only its data directory is
writable in `mykos-web.service`. Collectors and privileged helpers run as host root
and inspect **rootful** Podman storage. Rootless containers belonging to other
accounts are outside their inventory. Historical rootless descriptions do not
describe the current privileged launch commands.

## systemd inventory

Business-specific integration is provided by a separately installed local extension.

Timers start about 20 seconds after boot and do not overlap their own service.
Their effective refresh rate includes execution time, which grows with node count.
No repository sync, billing email, TSR publication, blacklist, or backup-account cron
job is enabled by the global installer.

Canonical service names remain `mykos-*` because the extracted app and deployed
socket paths use them. Toolkit files remain under `mykos`. Legacy `mykos-*` unit files
are preserved by deployment; inspect and disable any site-specific duplicates
manually rather than blindly renaming unrelated units.

## Staging workflow

Business-specific integration is provided by a separately installed local extension.

Business-specific integration is provided by a separately installed local extension.

Business-specific integration is provided by a separately installed local extension.

### Dashboard refresh and static delivery (release293)

A single-flight, bounded browser request reads the authorized `/api/web/inventory` cache snapshot instead of requesting each row separately. The response contains inventory, filtered details, extended values, collection ages and a revision. `/api/web/inventory/{shop}` reconciles one created ID using the same read-only caches and authorization. These routes never launch collectors or guest operations. Last known OS details survive transient stale/missing responses; delayed data is identified to the operator. Keyed rows update changed cells and retain action controls until action state or permissions change.

The server converts maintained inline dashboard resources into content-addressed JS/CSS URLs while preserving execution order. The theme bootstrap stays early. Only valid hashed static resources use immutable public caching; HTML/session/API responses remain no-store. HTML and hashed text assets negotiate gzip with explicit q=0 respected. Peer views insert their existing bootstrap into the uncompressed shell before delivery. No credentials or collected data enter static bundles.


### Read-only VM build observation

VM jobs combine managed-unit state with the existing per-OS build lock. Terminal workers are recognized by matching the root-owned regular lock file's device/inode to an exclusive kernel FLOCK entry in `/proc/locks`; observers never acquire a probe lock or read credentials. Missing/unreadable proof remains conservative. Active status records can populate an installing-image row before registry/container creation, without exposing a console or making the unfinished image startable. Retry is fenced while a terminal worker still owns the build, including cleanup after a failed status. VM execution, disk assembly, capture and restore behavior are unchanged.

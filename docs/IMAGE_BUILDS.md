# OS image builds and recovery

[Documentation index](README.md)

The image catalog contains 34 native selections and 52 VM-backed selections.
Native images use one of three build engines; EL VMs add a signed kernel to a copy of their matching native image; other modern desktop VMs use unattended
installation, while six legacy VM selections require interactive setup.
The tables below describe accepted choices, not blanket certification of every
new installation, host, application or snapshot combination.

For Windows VMs, installation and a reusable MYKOS image are separate milestones. After
installation completes, MYKOS captures startup RAM and commits the installed disk
and memory together. If that capture fails, the installed disk stays available:
rerun Build to finish it without reinstalling. The image builder briefly pauses
during this startup capture so busy Windows guests cannot keep dirtying RAM faster
than it can be compressed. The builder resumes on capture success or failure.
Ordinary VM snapshots start with live precopy. If a busy guest keeps dirtying
RAM for 30 seconds, MYKOS pauses only that guest and allows 60 seconds to
finish the RAM capture, then flushes and copies matching disks. Failure cancels the capture and resumes the source;
an incomplete snapshot is never published. Incomplete
compressed streams are removed and never published as valid checkpoints.

<!-- contents:start -->
**Contents**

- [Start or resume a build](#start-or-resume-a-build)
  - [All supported instance types](#all-supported-instance-types)
    - [Native EL and other Linux containers](#native-el-and-other-linux-containers)
    - [All supported VM types](#all-supported-vm-types)
  - [Android-x86 legacy installer](#android-x86-legacy-installer)
- [Instance startup hooks](#instance-startup-hooks)
- [Build output and instance storage](#build-output-and-instance-storage)
- [Memory and host dependencies](#memory-and-host-dependencies)
  - [Running-container limit](#running-container-limit)
  - [Release memory from idle image bases](#release-memory-from-idle-image-bases)
- [Build credentials](#build-credentials)
- [Fedora GNOME desktop VMs](#fedora-gnome-desktop-vms)
- [Ubuntu provisioning](#ubuntu-provisioning)
- [Windows provisioning](#windows-provisioning)
- [macOS provisioning](#macos-provisioning)
- [Images containers and snapshots](#images-containers-and-snapshots)
- [API](#api)
- [SQL Server on native Linux](#sql-server-on-native-linux)
- [Retrying a failed image commit](#retrying-a-failed-image-commit)
- [Rocky Linux and AlmaLinux native images](#rocky-linux-and-almalinux-native-images)
  - [Update an existing image](#update-an-existing-image)
  - [Base console sessions](#base-console-sessions)
- [Lifecycle checks and recovery](#lifecycle-checks-and-recovery)
  - [Native build workspace ownership](#native-build-workspace-ownership)
- [Select image and instance RAM](#select-image-and-instance-ram)
- [Legacy Enterprise Linux guests](#legacy-enterprise-linux-guests)
- [Legacy repository mirrors](#legacy-repository-mirrors)
- [Native build troubleshooting](#native-build-troubleshooting)

<!-- contents:end -->

## Start or resume a build

From the main menu, use **1. Containers → c. Build image**. An already-open
terminal menu keeps its loaded shell functions: exit and reopen it after an
upgrade before starting another build. The pane's **+** creates an instance from
an available image; it does not build a missing image.

For one native build without menu prompts, use the installed entry point:

```bash
sudo bash /usr/local/share/mykos/pos/pos --build-image centos6
```

Substitute one native identifier from the table. An existing image is reused;
this command does not replace it. Inspect and explicitly manage an old image
through the image controls before rebuilding it. Select only the needed image;
never use the bulk `all` build as application or documentation validation.

Full local administrators can open **Jobs** for tracked native builds and syncs,
plus observed VM builder state. History begins when tracking was installed;
older native builds are not reconstructed. A saved VM status can be older than
the recorded native history. A successful command may have reused an existing
image. See [Jobs & Recovery](UI_GUIDE.md#jobs--recovery).

For an unattended VM build, run one command as root, with no account/password
or Finish prompts:

```bash
sudo /usr/local/sbin/mykos-image-build ubuntu22.04
sudo /usr/local/sbin/mykos-image-build win10
sudo /usr/local/sbin/mykos-image-build wns2022
sudo /usr/local/sbin/mykos-image-build mac15
```

### All supported instance types

MYKOS supports both native Linux containers and VM-backed instances. Legacy
EL6/EL7 entries and current native choices appear beside the VM types. Host
support is separate: RHEL 9 is the stable target, RHEL 10 is preview-only, and
EL6/EL7/EL8 guest availability does not add those releases as host platforms.
These are the current accepted image/instance selections, not a claim that every
fresh guest installation has been retested on every host.

#### Native EL and other Linux containers

Run `sudo mykos`, choose **1. Containers**, then **c. Build image** and enter one OS identifier from
this table. Native builds use vendor RPM assembly, Kickstart/rootfs creation, or official OCI bases and Podman, rather than
`pos/vm build` or the VM-only `mykos-image-build` command.

| Native guest/image type | OS identifier entered at the menu |
| --- | --- |
| Red Hat Enterprise Linux 6.10 (legacy) | `rh6` |
| Red Hat Enterprise Linux 7.9 (legacy) | `rh7` |
| Red Hat Enterprise Linux 8 | `rh8` |
| Red Hat Enterprise Linux 9 | `rh9` |
| Red Hat Enterprise Linux 10 | `rh10` |
| Rocky Linux 8 | `rocky8` |
| Rocky Linux 9 | `rocky9` |
| Rocky Linux 10 | `rocky10` |
| AlmaLinux 8 | `alma8` |
| AlmaLinux 9 | `alma9` |
| AlmaLinux 10 | `alma10` |
| Oracle Linux 6.10 / 7.9 (legacy) | `oracle6`, `oracle7` |
| Oracle Linux 8 | `oracle8` |
| Oracle Linux 9 | `oracle9` |
| Oracle Linux 10 | `oracle10` |
| CentOS 6.10 / 7.9.2009 (legacy) | `centos6`, `centos7` |
| Scientific Linux 6.10 / 7.9 (legacy) | `scientific6`, `scientific7` |
| Springdale Linux 6.10 / 7.9 (legacy) | `springdale6`, `springdale7` |
| CentOS Stream 8 | `centos8` |
| CentOS Stream 9 | `centos9` |
| CentOS Stream 10 | `centos10` |
| Fedora 43 | `fedora43` |
| Fedora 44 | `fedora44` |
| SQL Server 2022 on native Linux | `mssql2022` |
| SQL Server 2025 on native Linux | `mssql2025` |
| Debian 13 | `debian13` |
| Arch Linux (rolling) | `archlinux` |
| SUSE Linux Enterprise BCI Init 15 SP7 | `sles15sp7` |
| Amazon Linux 2023 | `amazon2023` |
| Alpine Linux 3.24 (OpenRC) | `alpine` |

For final archived EL6/EL7 releases, see [legacy native guests](#legacy-enterprise-linux-guests)
and [LAN-only legacy mirrors](#legacy-repository-mirrors). These include archived
userspaces; the selection list does not imply current vendor security maintenance.

The five additional native selections use official vendor OCI bases with a
recorded digest and vendor package verification. Existing locally cached upstream
tags are preserved. They use managed NAT networking; distro-specific VPN creation
is not yet qualified and is unavailable. These images default to UTC. Custom guest
timezone changes have not been qualified for memory snapshot restoration;
snapshot preflight rejects changed timezone files without modifying the guest.
SUSE uses the SLE BCI Init base; it does not include a full SLES subscription or
paid vendor support. Guest support does not add Debian, Arch, SUSE, Amazon or
Alpine as MYKOS host platforms.
These OCI builds produce an image without keeping a generic base running;
its base console opens on demand, and instances start from the stored image.

For a new instance, choose **s. ID**, enter its eight-digit ID and OS selection,
then use **2. Start/Stop**. Build the required base image first if it is not yet
available. Repository access, installation media and applicable vendor licenses
are still required for the chosen guest.

The menu's `all` selection covers the **16 EL images**: RHEL 7–10 plus Rocky,
AlmaLinux, Oracle and CentOS Stream 8–10. Fedora, SQL Server and the five additional native families are individual
selections. Each example is an alternative; do not start a full image batch just
to check application or documentation changes.

#### All supported VM types

Each row is an alternative example. Run only the build you need.
The commands below use the installed toolkit path.

| Guest type | Unattended build command |
| --- | --- |
| Windows 11 | `sudo /usr/share/mykos/pos/vm build win11` |
| Windows 10 | `sudo /usr/share/mykos/pos/vm build win10` |
| Windows 8.1 Enterprise | `sudo /usr/share/mykos/pos/vm build win8e` |
| Windows Server 2025 | `sudo /usr/share/mykos/pos/vm build wns2025` |
| Windows Server 2022 | `sudo /usr/share/mykos/pos/vm build wns2022` |
| Windows Server 2019 | `sudo /usr/share/mykos/pos/vm build wns2019` |
| Windows Server 2016 | `sudo /usr/share/mykos/pos/vm build wns2016` |
| RHEL 8 Server | `sudo /usr/share/mykos/pos/vm build rh8vm` |
| RHEL 8 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build rh8desktopvm` |
| RHEL 9 Server | `sudo /usr/share/mykos/pos/vm build rh9vm` |
| RHEL 9 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build rh9desktopvm` |
| RHEL 10 Server | `sudo /usr/share/mykos/pos/vm build rh10vm` |
| RHEL 10 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build rh10desktopvm` |
| Rocky Linux 8 Server | `sudo /usr/share/mykos/pos/vm build rocky8vm` |
| Rocky Linux 8 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build rocky8desktopvm` |
| Rocky Linux 9 Server | `sudo /usr/share/mykos/pos/vm build rocky9vm` |
| Rocky Linux 9 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build rocky9desktopvm` |
| Rocky Linux 10 Server | `sudo /usr/share/mykos/pos/vm build rocky10vm` |
| Rocky Linux 10 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build rocky10desktopvm` |
| AlmaLinux 8 Server | `sudo /usr/share/mykos/pos/vm build alma8vm` |
| AlmaLinux 8 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build alma8desktopvm` |
| AlmaLinux 9 Server | `sudo /usr/share/mykos/pos/vm build alma9vm` |
| AlmaLinux 9 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build alma9desktopvm` |
| AlmaLinux 10 Server | `sudo /usr/share/mykos/pos/vm build alma10vm` |
| AlmaLinux 10 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build alma10desktopvm` |
| Oracle Linux 8 Server | `sudo /usr/share/mykos/pos/vm build oracle8vm` |
| Oracle Linux 8 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build oracle8desktopvm` |
| Oracle Linux 9 Server | `sudo /usr/share/mykos/pos/vm build oracle9vm` |
| Oracle Linux 9 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build oracle9desktopvm` |
| Oracle Linux 10 Server | `sudo /usr/share/mykos/pos/vm build oracle10vm` |
| Oracle Linux 10 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build oracle10desktopvm` |
| CentOS Stream 8 Server | `sudo /usr/share/mykos/pos/vm build centos8vm` |
| CentOS Stream 8 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build centos8desktopvm` |
| CentOS Stream 9 Server | `sudo /usr/share/mykos/pos/vm build centos9vm` |
| CentOS Stream 9 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build centos9desktopvm` |
| CentOS Stream 10 Server | `sudo /usr/share/mykos/pos/vm build centos10vm` |
| CentOS Stream 10 GNOME Desktop | `sudo /usr/share/mykos/pos/vm build centos10desktopvm` |
| Fedora 43 GNOME desktop | `sudo /usr/share/mykos/pos/vm build fedora43vm` |
| Fedora 44 GNOME desktop | `sudo /usr/share/mykos/pos/vm build fedora44vm` |
| Ubuntu 20.04 | `sudo /usr/share/mykos/pos/vm build ubuntu20.04` |
| Ubuntu 22.04 | `sudo /usr/share/mykos/pos/vm build ubuntu22.04` |
| Ubuntu 24.04 | `sudo /usr/share/mykos/pos/vm build ubuntu24.04` |
| macOS 12 Monterey | `sudo /usr/share/mykos/pos/vm build mac12` |
| macOS 13 Ventura | `sudo /usr/share/mykos/pos/vm build mac13` |
| macOS 14 Sonoma | `sudo /usr/share/mykos/pos/vm build mac14` |
| macOS 15 Sequoia | `sudo /usr/share/mykos/pos/vm build mac15` |

Legacy Windows versions use interactive setup. Open the returned console, finish
installation and reach the installed desktop, then run the matching Finish command.
These selections use `create` and `prepare`, rather than the unattended builder.

| Guest type | Create image | Finish after setup |
| --- | --- | --- |
| Windows 7 Ultimate | `sudo /usr/share/mykos/pos/vm create win7u` | `sudo /usr/share/mykos/pos/vm prepare win7u` |
| Windows XP | `sudo /usr/share/mykos/pos/vm create winxp` | `sudo /usr/share/mykos/pos/vm prepare winxp` |
| Windows Me | `sudo /usr/share/mykos/pos/vm create winme` | `sudo /usr/share/mykos/pos/vm prepare winme` |
| Windows 2000 | `sudo /usr/share/mykos/pos/vm create win2k` | `sudo /usr/share/mykos/pos/vm prepare win2k` |
| Windows 98 | `sudo /usr/share/mykos/pos/vm create win98` | `sudo /usr/share/mykos/pos/vm prepare win98` |
| Android-x86 9.0-r2 | `sudo /usr/share/mykos/pos/vm create android9` | `sudo /usr/share/mykos/pos/vm prepare android9` (two Finish steps; see below) |

From the text administration directory, `./vm build OS` and the existing
Create Image menu use the same pipeline. Repeating the command resumes an
unfinished unattended build using its existing disks and credentials. `--replace` explicitly archives a
stopped previous attempt before building again. An active base builder is
never stopped automatically by replacement. Existing ID-specific containers
are not modified by an image build.

Native OCI builds started from the text menu appear in their OS pane as
**Installing**, even before an image or generic base exists. These builds need
no installation console. After the next inventory refresh, a completed build
appears as a prepared image.

### Android-x86 legacy installer

Android-x86 9.0-r2 is an older compatibility guest, not a current Android release.
The installer is fetched from the upstream project over HTTPS, checked against
its published SHA-1 and a pinned SHA-256, and kept in private build storage.
See the [publisher release notes](https://www.android-x86.org/releases/releasenote-9-0-r2.html)
and [installation guide](https://www.android-x86.org/installhowto.html).

Run `sudo mykos`, choose **1. Containers**, then **c. Build image**, `android9` and the required RAM.
For the direct CLI, run:

```bash
sudo /usr/share/mykos/pos/vm create android9 --ram-mib 2048
```

Open the returned installation console and install to the new virtual disk.
Disk formatting inside that installer erases the selected virtual disk. Finish
setup and reach the Android desktop, then run:

```bash
sudo /usr/share/mykos/pos/vm prepare android9
```

The first Finish removes installer media from the boot path and restarts the
installed disk. Wait for the installed desktop to appear, then run the same
Finish command again to capture matching disk and RAM. New instances inherit
the selected image memory. No ADB, guest SSH or guest-agent access is enabled;
use the graphical console. Keep this legacy guest isolated and apply all
applicable vendor licensing terms.

## Instance startup hooks

Optional ID-specific host scripts live at `/etc/mykos/instance-hooks/OS`. They
run once after the new instance restores its base state, before startup is
reported successful. Hooks must be executable root-owned files without
group/world write access. Arguments are INSTANCE_ID and INSTANCE_ID.hostname;
MYKOS_INSTANCE_ID, MYKOS_CONTAINER_NAME and MYKOS_OS are also set in the environment.
The running generic base is never passed to these hooks.

## Build output and instance storage

A successful **unattended VM build** installs and provisions the OS, verifies the installed
system, detaches installation-only devices, captures matching RAM/device/disk
state, commits the installed disk payload under the readable local OS image
name. A completed generic base is eligible for the idle-base timer described
below; it is not a permanently required running VM. The image payload is
in `/opt/mykos-image/golden.tar.gz` as a compressed sparse archive, with an
`image.json` manifest; it is not just the small VM wrapper. Commit temporary
files use the VM storage filesystem instead of filling `/var/tmp`. Fast
ID-specific startup clones the immutable prepared state into private storage
and restores RAM. Container names remain `INSTANCE_ID.hostname`, for example
`12345678.prod.myk.sh`. Changes made by an instance do not modify the base.

## Memory and host dependencies

### Running-container limit

MYKOS currently allows at most **50 running customer instances and snapshot
previews combined**. The container graph reaches 100% at 50. Saved/stopped
containers and captured images do not consume a running slot; image-building and
generic base containers are excluded. A preview consumes a slot until it closes.

Native Linux creation/restart, desktop creation/restart, stopped-container snapshot
restore, and preview startup enforce the limit on the server. Workers check live
Podman inventory while holding the shared lifecycle lock, so simultaneous requests
cannot both claim the last slot. At the limit, stop an instance or close a preview
before starting another. Repeating Start on an already-running instance remains
allowed, and replacing that running instance from its snapshot reuses its slot.
Existing workloads are never stopped automatically to enforce this ceiling.

The ceiling applies to MYKOS-managed start paths; root-level Podman operations
outside MYKOS remain administrative operations. RAM and disk readiness checks still
apply below the count limit; 50 is a ceiling, not a promise that any mixture of
50 guests fits a particular host.

### Release memory from idle image bases

Captured images remain available without keeping their generic base containers
running. `mykos-idle-bases.timer` checks once per minute and stops a completed base
after five minutes without console activity. Opening its base console starts it
again from the saved capture; this does not reinstall the OS. Native images remain
listed and usable for new instances even when their auto-remove base is gone.

Cleanup checks the exact base name, managed labels and saved image identity.
Unfinished builds, active console connections, terminal ownership, image operations,
and captures/restores holding the registry lock prevent cleanup. ID-specific
instances, saved images, golden disks, and intentional snapshots remain intact.
Capture edits you want to keep before leaving a base console; uncaptured base edits
are discarded when its captured state is reopened, as with the normal session reset.

To inspect candidates without stopping them:

```bash
sudo /usr/local/sbin/mykos-idle-bases --dry-run
sudo systemctl status mykos-idle-bases.timer
sudo journalctl -u mykos-idle-bases.service
```

This reclaims unused base RAM without rebooting the host or stopping customer
instances. It does not promise a fixed memory reduction: the amount depends on
which bases were running and their resident memory.

EL VMs use configurable image/new-instance RAM: Server defaults to2048 MiB and
GNOME to4096 MiB. Each saved capture keeps its recorded hardware size. Other
VM guests and startup captures use image-selected RAM, default2048 MiB. Unattended macOS installation temporarily uses at least4096 MiB for its second-stage filesystem, then boots at the selected runtime size before capture. Windows and Ubuntu use 12 GiB pagefile/swap. macOS manages its own swap. New native ID-specific containers use `--memory=2g` and a read-only
`/sys/fs/cgroup` mount. The temporary native image-start helper uses 4 GiB;
existing containers retain their creation-time limits. The QEMU image already supplies the ISO tools, and the
macOS package generator uses Python's standard library. EL disk construction additionally requires `guestfs-tools`, `libguestfs` and
`qemu-img`; see the EL build prerequisites. Other unattended installer-based
profiles retain their existing dependency workflow.

## Build credentials

The following account automation applies to unattended VM builds. Native guest
root accounts are locked in the prepared images and use the native console or
explicit operator provisioning; manual legacy VM installers have their own setup.

Accounts default to `mykos` with a generated complex password. Credentials are
stored, root-only, in `/var/lib/mykos/image-builds/OS/credentials.json` and reused
for that OS on subsequent builds. They are not printed in progress messages.
The authenticated API can optionally supply a different local account/password.

## EL Server and GNOME Desktop VMs

Public MYKOS includes separate Server and GNOME Desktop VM profiles for RHEL,
Rocky Linux, AlmaLinux, Oracle Linux and CentOS Stream, each at major versions
8, 9 and 10. These are independent-kernel VMs alongside the existing native
containers; creating one never converts an existing instance. EL6/EL7 remain
native profiles and are outside this VM feature.

| Family | Server identifiers | GNOME Desktop identifiers |
| --- | --- | --- |
| RHEL | `rh8vm`, `rh9vm`, `rh10vm` | `rh8desktopvm`, `rh9desktopvm`, `rh10desktopvm` |
| Rocky Linux | `rocky8vm`, `rocky9vm`, `rocky10vm` | `rocky8desktopvm`, `rocky9desktopvm`, `rocky10desktopvm` |
| AlmaLinux | `alma8vm`, `alma9vm`, `alma10vm` | `alma8desktopvm`, `alma9desktopvm`, `alma10desktopvm` |
| Oracle Linux | `oracle8vm`, `oracle9vm`, `oracle10vm` | `oracle8desktopvm`, `oracle9desktopvm`, `oracle10desktopvm` |
| CentOS Stream | `centos8vm`, `centos9vm`, `centos10vm` | `centos8desktopvm`, `centos9desktopvm`, `centos10desktopvm` |

Build the matching native image first (for example `rh9` before `rh9vm`).
The builder copies that image into an owned worker, verifies its vendor/major,
and installs the vendor-signed kernel, bootloader and guest tools. The new disk
gets labels from its selected guest SELinux policy; mode/type configuration is
preserved, and the original native image is unchanged. Desktop
profiles additionally install the vendor GNOME graphical-server environment;
Server profiles boot to a text login. Community profiles use official vendor
BaseOS/AppStream repositories, including the CentOS Stream 8 archive. RHEL
requires an authorized configured repository mirror. Vendor access, licensing,
CPU and repository availability still apply; a listed profile does not certify
every vendor/host combination.

```bash
sudo bash /usr/local/share/mykos/pos/pos --build-image rh9
sudo /usr/local/sbin/mykos-image-build rh9vm --ram-mib 3072
sudo /usr/local/sbin/mykos-image-build rh9desktopvm --ram-mib 6144
sudo python3 /usr/local/share/mykos/pos/vm start 01234567 rh9vm --ram-mib 5120
```

RAM is configurable in **256 MiB increments**, up to **65536 MiB**. Server
images default to **2048 MiB**, also their minimum. GNOME Desktop images default
to **4096 MiB**, also their minimum. The terminal build prompts for RAM, the
build API accepts integer `ram_mib`, and the pane's **+** prompts for RAM when
creating a new EL VM instance. Without an override, new instances inherit the
image size. Host available-memory and storage checks still apply; a large
allowed value is not a guarantee that the host can run it. Larger RAM choices also require more free VM staging space; the preflight reports the required amount before guest allocation.
These values specify allocated virtual hardware RAM. Linux may report less usable memory after kernel, crash-kernel and graphics reservations.

New instances cold-boot their own disks with a new machine identity, allowing
the chosen RAM to differ from the source image. An existing instance or saved
RAM snapshot retains its recorded hardware size; starting or restoring it does
not resize it. Create a new instance to choose another size. Intentional VM
snapshots save **RAM, device state and matching guest disks**, then resume the
source. Restore returns to that saved running state, including its RAM size.
A short guest pause may be needed to complete a busy capture. These semantics
are separate from native Linux filesystem/CRIU snapshots.

Use the normal guest account at serial or graphical login; root is locked and
there is no automatic root desktop. Generated build credentials are stored in
the protected host-local build credential file and are not included in public
source or release notes. GNOME and Server profiles may coexist. Host dependencies
include `guestfs-tools`, `libguestfs` and `qemu-img`; builders use isolated disks
and never mount a host block device as the guest root.
The MYKOS RPM declares these dependencies. For an installation made directly from source, install them before the first EL VM build:

```bash
sudo dnf install guestfs-tools libguestfs qemu-img
```

## Fedora GNOME desktop VMs

Use `fedora43vm` or `fedora44vm` for a GNOME desktop with X11 applications
through Xwayland. These are separate KVM VM choices: existing native `fedora43`
and `fedora44` images, kickstarts and instances remain unchanged.

```bash
sudo /usr/share/mykos/pos/vm build fedora43vm
sudo /usr/share/mykos/pos/vm build fedora44vm
```

Run only the version you need. The builder downloads the matching official
[Fedora Cloud Generic disk](https://fedoraproject.org/cloud/download/), checks its
SHA256 against Fedora's checksum file over HTTPS, and installs explicit GNOME,
GDM, Xwayland and QEMU guest-agent packages without weak dependencies. A private
NoCloud seed provisions the account and 12 GiB swap. The VM uses its image-selected RAM (2 GiB by default),
2 vCPUs, standard 2D VGA and a 64 GiB sparse disk; no host GPU is required.
Installation-only seed media is detached before
capturing the startup state.

The Fedora pane lists both native and desktop VM choices. On a desktop VM,
**Console** opens the authenticated browser graphical console at Fedora's login
screen. Use the image account credentials kept in the root-only
`/var/lib/mykos/image-builds/fedora43vm/credentials.json` (or `fedora44vm`). The
separate guest terminal uses a normal login prompt. An idle graphical console
may be blank or locked: wake it and unlock the account; the saved applications
remain in the session. Root login remains locked,
and the provisioner does not enable automatic desktop or serial login.

Desktop snapshots use QEMU RAM/device state paired with the matching disks,
including separate snapshot previews. Running GNOME inside a native container
cannot reliably pass the current CRIU profile, which is why the GNOME choice is
a VM. Native Fedora's existing shell, VPN and snapshot paths are unchanged.
The Ubuntu-specific direct guest VPN setup is not enabled for Fedora desktop
VMs.

## Ubuntu provisioning

Ubuntu uses Canonical live-server media with autoinstall and installs the
minimal desktop on its first installed boot, avoiding installer-chroot Snap
setup failures. This supports 20.04, 22.04 and 24.04 consistently. Provisioning
includes the direct `su - root` serial console, swap, Libreswan and QEMU guest
agent. The ISO checksum is checked against Canonical's SHA256SUMS before use.

## Windows provisioning

Windows uses the official version-specific Dockur XML asset, with MYKOS account
settings, through its normal Autounattend.xml/media-generation pipeline.
Driver, OEM and first-logon hooks are retained. QEMU Guest Agent is extracted
from the `virtio-win` data RPM available in the configured RHEL repositories,
after verifying its signature against the host RPM key database. The data RPM
is downloaded but never installed on the host. Guest-side hashes bind the staged
installer to that authenticated payload; there is no unsigned-download fallback. A complex Administrator
password and non-expired local account prevent mandatory password-change
screens. Current unattended builds support Windows 10/11/8.1 and Server
2016/2019/2022/2025. Older Windows releases retain their legacy creation path;
XML is not the setup format for Windows 98/ME/2000/XP.

## macOS provisioning

macOS uses Apple's `startosinstall` from Recovery with a pinned MIT-licensed
Dockur bootstrap (see `pos/install/macos/UPSTREAM` and `LICENSE`). Account
packages are generated privately for each build. The bootstrap is passed through
`startosinstall --installpackage`, so setup suppression and first-boot files are
applied after Apple creates the final system/data volumes. A scoped, expiring completion
token reports that the installed OS has reached WindowServer after account
setup and again after the clean boot before capture. The one-use build daemon
removes itself; this token grants no administrative API access. The configured
HTTPS public origin must be reachable from the guest. For a private CA or
self-signed endpoint, place the trusted PEM certificate in
`/etc/mykos/image-build-ca.pem` (root-owned, not group/world writable). The guest
uses it for certificate and hostname verification; TLS verification stays enabled.

## Images containers and snapshots

![A generic base becomes a prepared image, which starts a private container. An intentional snapshot captures the container while it remains running.](diagrams/image-lifecycle.svg)

[Editable Mermaid source](diagrams/image-lifecycle.mmd)

## API

For supported unattended VM selections, use an admin API key for `PUT /mykos/api/v2/images/OS/build` with optional
`username`, `password`, `replace` and `ram_mib` JSON fields. The request starts the build
in `mykos-image-build@OS.service`. Read progress with an API key at
`GET /mykos/api/v2/images/OS/build` or from the command:

```bash
sudo /usr/local/sbin/mykos-image-build OS --status
sudo journalctl -u mykos-image-build@OS.service --no-pager
```

This VM build endpoint is not the native EL/OCI image builder and is not the
interactive Android/older-Windows installation workflow.

Image build workers are included in maintenance checks and explicit Purge.
RPM upgrades do not start builds, remove stored images, or restart guests.

## SQL Server on native Linux

Operator kickstarts such as `pos/ks/mssql2022.ks` use the existing native
Linux image build and commit workflow in the text menu. The Microsoft SQL
Server pane recognizes `mssql2022` and `mssql2025`, showing only available
images by default. The pane uses native Linux lifecycle, root console and
snapshot operations; it does not create a Windows VM. SQL product versions
come from the image name, without probing the running guest. The show-all
leaf includes disabled choices and sample rows when no SQL images exist.

## Retrying a failed image commit

If saving or committing an image fails after its disk/RAM capture completes,
MYKOS retains the matching capture and the existing installed builder. Resolve
the reported storage or Podman error, then repeat the same image build command.
The retry continues the saved commit without reinstalling, rebooting the guest,
or capturing its memory again. A previous prepared image remains available
until the replacement commit succeeds. Do not use `--replace` for this retry.

The capture and embedded installed-disk archive need sufficient free space on
their respective filesystems. Check both the MYKOS VM storage and Podman image
storage when diagnosing an out-of-space error. Changing Podman storage is a
separate operator task; an RPM update does not move existing images or disks.

## Rocky Linux and AlmaLinux native images

The text menu accepts `rocky8`, `rocky9`, `rocky10`, `alma8`, `alma9`, and
`alma10`. These use the same kickstart → livemedia-creator rootfs → Podman
build/commit → running generic base workflow as RedHat. Recipes live in
`pos/ks/OS.ks`; each EL vendor recipe derives from the corresponding operator
`rh8.ks`, `rh9.ks`, or `rh10.ks`, preserving its package list and post-install
customizations. The original RedHat kickstarts remain unchanged. Use an
Anaconda/Lorax build environment that accepts the prepared kickstart. All native
Linux selections run on a supported RHEL 9 or RHEL 10 MYKOS host; guest/image
versions are separate from host support. Temporary build copies adapt timesource and
weak-dependency option spellings to the installed parser; saved kickstarts stay
unchanged. Actual installer and repository compatibility is checked during the build.

Rocky sources BaseOS and AppStream directly from
`https://dl.rockylinux.org/pub/rocky/MAJOR/REPOSITORY/x86_64/os/`.
AlmaLinux uses its published installation trees at
`https://repo.almalinux.org/almalinux/MAJOR/REPOSITORY/x86_64/kickstart/`.
Vendor release packages, repository definitions, and signing keys remain in the
installed filesystem. These recipes do not use the private RHEL mirror or
download its update script. No Pipework/eth1/DHCP-client dependency is added.

Once built, separate Rocky Linux and AlmaLinux panes appear. They support the
same native Linux lifecycle, root terminal, VPN and snapshot actions. The
show-all leaf supplies disabled 8/9/10 choices and sample rows when no image
is available. The staging API advertises the same OS identifiers; snapshot OS
identity and full minor versions come from image metadata, without guest probes.

Oracle Linux uses `oracle8`, `oracle9`, and `oracle10`, from Oracle's public
`https://yum.oracle.com/repo/OracleLinux/OLMAJOR/baseos/latest/x86_64/` and
`.../OLMAJOR/appstream/x86_64/` repositories. Kernel and UEK packages are
excluded: native containers share the host kernel.

CentOS uses `centos8`, `centos9`, and `centos10`, meaning CentOS **Stream**. Stream 9 and 10 use
`https://mirror.stream.centos.org/MAJOR-stream/{BaseOS,AppStream}/x86_64/os/`.
Stream 8 uses the archived official BaseOS/AppStream trees at
`https://vault.centos.org/8-stream/`, including saved runtime repo definitions
with RPM signature checks enabled. This archive receives no further updates.
CentOS Linux is not included. Fedora uses
`fedora43` and `fedora44`, the two newest stable releases in the official
release feed when added. The beta release is excluded. Its Everything install
tree and matching updates repository come from `https://dl.fedoraproject.org/`.
Fedora kickstarts are prepared and validated with the installed local parser, without requiring a Fedora host. The existing Anaconda/Lorax build performs the actual repository/package compatibility checks.

RedHat's `updateos` script is downloaded and syntax-checked on the build host,
then copied into the image with executable permissions. Minimal kickstarts do
not need a guest `curl` package for this step. Download or validation failures
stop before Podman builds the image.

In the text menu, choose `c`, then enter `all` to build the 16 EL images
sequentially: RedHat 7–10 and Rocky Linux, AlmaLinux, Oracle Linux and CentOS
Stream 8–10. Existing local images are reused. A failed build stops the batch
before another installer starts; completed images remain available. Correct the
reported error and clear any failed installer workspace before retrying `all`.
Fedora, SQL Server and desktop VM images remain individual selections.
Image installation runs at nice +1 (slightly below normal CPU priority); the menu and regular containers retain their
normal priority. VM image builders reset their build-priority setting for regular
instances.


### Update an existing image

Administrators can use **Connect to running base image** on a prepared image row.
This connects to the generic base itself: `su - root` for native Linux, the direct
Ubuntu guest serial terminal, PowerShell for Windows, or the macOS SSH shell.
The base must be running; connecting does not create an instance or restart it.

After making changes, keep the console connected and select **f. Capture image**
in a separate text-menu session, enter the image OS, and confirm its exact name.
Wait for capture to finish before logging out or closing the console. Native Linux commits
the base filesystem with a brief pause and leaves it running. VM images refresh
their paired disk/RAM startup capture, commit the installed disk, and restart the
generic base from the saved state. Existing ID-specific containers and intentional
snapshots retain their original state. Capture native images after package updates
have completed; external mounted data is not part of a Podman filesystem commit.


### Base console sessions

Base-image logins guard common shutdown and reboot commands. These are session
safeguards against accidental power actions, not a security sandbox for an
administrator with root access. Regular ID-specific console sessions are unchanged.
Only one base-image console can be open for an OS at a time.

**Capture changes before logging out or closing the console.** The server queues
a reset when the console disconnects, including browser-window closure. Reset
recreates only the generic base from its latest captured image and, for VMs, the
matching saved disks/RAM. It never commits uncaptured edits. Capture is serialized
with reset, so a completed capture becomes the reset source. Existing ID-specific
containers, intentional snapshots and OS images are preserved. Reset failures
appear on the image row and can be retried using **Reset base to captured image**.

## Lifecycle checks and recovery

An **image** is the reusable installed OS plus startup device/memory state where
needed. A **container** is an ID-specific instance with its own IP/hostname and
private writable state. A **snapshot** deliberately captures live instance state
and leaves that instance running. Automatic startup captures are required runtime
artifacts, separate from intentional snapshots; do not prune intentional snapshots
as though they were temporary build files.

Stop/start of an existing container preserves its existing writable filesystem;
it does not refresh it from a newly captured image. To use a changed image for a
new instance, preserve customer data first and deliberately recreate the intended
instance. Never delete/recreate a customer container merely to test documentation.
A snapshot restore is an explicit state-changing operation; inspect the source ID,
OS, capture and storage requirements before confirmation.

In release146, the base resolver requires the exact generic base to be running and
unpaused with the expected labels/image. A failed or busy base console is not a
reason to replace an image or an ID-specific instance. Inspect the image job and
helper errors first. Capture failures preserve the previous captured image; resolve
the reported error and retry the intended operation. Disconnect reset failures
remain visible on the image row and can be retried explicitly. Root-console power
guards are accidental-operation safeguards, not an authorization boundary.

Generated native build copies add `-linux-firmware`, `-*-firmware` and
`-microcode_ctl` exclusions and add `--exclude-prefix=/run/nologin` and
`--exclude-prefix=/var/run/nologin` to boot tmpfiles commands. Native containers share the host kernel and
must not perform hardware firmware updates or leave root console logins blocked.
These edits apply to generated copies in `pos/prepare_ks.py`; retain the operator's
original kickstarts, including local repository and application fixes.

### Native build workspace ownership

Native image creation holds a single admission lock through rootfs installation,
Podman build, base startup and final commit. A second native build exits with a
busy message before modifying a kickstart or archive. Each job uses its own
private generated kickstart, rootfs output and Docker context; original source
kickstarts are not edited. The owned job workspace is removed on success, failure
or interruption. Installer diagnostics remain in the printed diagnostic location.

## Select image and instance RAM

EL Server/Desktop builds and new instances support custom RAM in 256 MiB increments; see [EL VM RAM settings](#el-server-and-gnome-desktop-vms) for defaults, bounds and examples. Other modern VM image commands retain runtime RAM choices of2048 (default),4096 or8192 MiB. Legacy Windows selections retain2048 for compatibility. Native Linux container builds do not use this VM prompt. The CLI equivalent is `sudo ./vm create mac12 --ram-mib 4096`; `build` accepts the same option. The chosen size is preserved through installed boot, checkpoint capture, packaged image metadata and new instances. Resuming an existing image preserves its original selection; changing it requires an explicit replacement build. Installer-only RAM allowances do not change the selected runtime size.

Larger image allocations require available host RAM for the selected guest plus4 GiB of host headroom. A missing or mismatched RAM checkpoint is rejected rather than resumed at another size.


## Legacy Enterprise Linux guests

Final x86_64 EL6/EL7 native userspaces are available through explicit image
selections: `rh6` (RHEL 6.10), `centos6` (6.10), `centos7` (7.9.2009),
`oracle6`/`oracle7` (6.10/7.9), `scientific6`/`scientific7` (6.10/7.9), and
`springdale6`/`springdale7` (6.10/7.9). `rh7` builds final RHEL7.9 through the same signed-package worker.
AlmaLinux and Rocky Linux do not have EL6/EL7 releases.

Use the normal Create image menu and select one OS explicitly. The newly added
legacy selections are excluded from the bulk image build; the existing `rh7`
selection remains in that batch. The bounded worker installs signed RPMs
from the selected distribution with pinned public signing keys and verified
HTTPS. RHEL builds require the builder host's valid existing entitlement; its
certificates and private keys are mounted read-only into the disposable worker
and are never copied into the guest. Guests use locked root passwords and
create their own SSH host keys at startup.

These are native userspaces sharing the MYKOS host kernel, not historical
vendor-kernel virtual machines. EL6 uses its vendor Upstart with a container
startup profile: SSH, unique host keys and optional `/etc/rc.d/rc.local`;
hardware/network boot jobs are retained inactive under
`/usr/share/mykos/legacy-init.disabled`. Podman owns devices and networking.
Custom Upstart jobs can be added under `/etc/init`; traditional services can be
managed with `service`. EL7 uses the existing isolated systemd/cgroup
compatibility profile. Legacy selections are labeled in the dashboard.

MYKOS host installation remains supported on EL9/EL10 only. These legacy guest
selections do not extend vendor security maintenance. Guest VPN and application
workload compatibility must be qualified separately; adding an archived
userspace does not imply those integrations support it.

## Legacy repository mirrors

Run `repo/bin/sync_repos 6` for the entitled RHEL6 server, optional and extras
repositories. Explicit clone selections are accepted, for example
`repo/bin/sync_repos centos6`, `oracle7`, `scientific6` or `springdale7`.
The no-argument default remains RHEL7 through RHEL10. Legacy syncs use the same
shared sync/delete lock, bounded low-priority workers, signature and complete
metadata/package checksum validation, immutable old package URLs and atomic
per-repository publication. A failed component is not published.

All legacy mirrors are LAN-only, including direct `/repos/` aliases. Only the
MYKOS EL9/EL10 host-package trees are public; `updateos` remains LAN-only.
Mirror publication on the maintained hosts goes to production's
`/home/mykos-repositories` via its trusted `/var/www/html` alias.

EL6 native userspace requires an x86_64 host kernel with legacy vsyscall emulation. An explicit `vsyscall=none` host is rejected without changing kernel settings; incompatible guest startup also fails the build before an image is accepted.

EL7 memory captures require background programs to be managed by guest systemd.
Use a service unit or `systemd-run` for long-lived programs, and close exec
terminals before capture. A process outside the instance's private legacy
cgroup is rejected before capture; MYKOS leaves the container running and does
not move the process or change host cgroup settings.

## Native build troubleshooting

| Symptom | Check or next step |
| --- | --- |
| A newly added image is absent from a selector | Build that exact native identifier first; refresh inventory after it finishes. Pane + starts an instance, not an installer. |
| An old CentOS6 build is missing from Jobs | Tracking does not backfill pre-update native attempts. Reopen an old POS terminal after upgrade and distinguish observed VM status from recorded native attempts. |
| An older builder reports `hashlib.file_digest` missing | The current legacy builder uses bounded streaming SHA256 compatible with console Python3.9. Verify/update the installed MYKOS builder rather than editing vendor RPM/signature checks or guessing that the image completed. |
| Vendor RPM, HTTPS or repository metadata fails | Keep signature and TLS verification enabled. Check the selected final-release archive or RHEL entitlement, inspect the reported failure, and retry explicitly after repair. |
| EL6 fails a legacy ABI check | Review the x86_64 host kernel's vsyscall capability. MYKOS does not change host kernel settings to force an old userspace to run. |
| EL7 capture rejects a background process | Use guest systemd ownership for long-lived services and close exec terminals; do not move host processes/cgroups as a shortcut. |

An Installing row or imported image tag alone is not proof of a usable prepared
instance. Verify the actual image result and guest workflow on dev, and clean only
the disposable resources created by that check. The [validation record](VALIDATION.md)
distinguishes earlier live qualifications from this documentation-only review.


### Instance identifier conventions

Setup hooks receive the eight-digit ID as their first argument and in
`MYKOS_INSTANCE_ID`. Update operator-owned hooks to use this environment variable
when upgrading to release 306. The CLI keeps its current selection in
`pos/.instance_id`; select an instance once after upgrading if no selection is
saved there. Existing numbered instance files, containers and disks retain their
names. Kickstart hostname templates use `INSTANCE_ID.HOSTNAME`.

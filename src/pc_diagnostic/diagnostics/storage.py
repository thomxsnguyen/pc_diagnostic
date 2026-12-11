"""System-volume selection and capacity thresholds shared by diagnostic clients."""

import os

from pc_diagnostic.models import Snapshot

DISK_WARNING_PERCENT = 95.0
DISK_CRITICAL_PERCENT = 99.0


def system_disk_percent(snapshot: Snapshot) -> float:
    """Prefer the writable macOS data volume, POSIX root or Windows system drive."""
    volumes = {
        r.tags.get("mountpoint", "").replace("\\", "/").casefold(): r.value
        for r in snapshot.readings
        if r.metric == "disk.usage.percent" and 0 <= r.value <= 100
    }
    drive = os.environ.get("SystemDrive", "C:").casefold()
    for mount in ("/system/volumes/data", "/", f"{drive}/"):
        if mount in volumes:
            return volumes[mount]
    return -1.0

#!/usr/bin/env python3
"""Install only over the exact existing WiCAN lifecycle patch, with rollback."""
import argparse
import os
from pathlib import Path
import tempfile
from patch_sensor import patch_source, blob_id, UPSTREAM_BLOB

ANCHOR = "    # Restore PID sensors from config entry\n"
FILES = ("lilygo_diagnostic_fields.py", "lilygo_diagnostics.py")
def candidate(source, poll):
    if source.count(ANCHOR) != 1:
        raise ValueError("Unexpected sensor setup anchor")
    hook = ("    from .lilygo_diagnostics import async_setup_diagnostics\n"
            "    async_setup_diagnostics(hass, config_entry, async_add_entities, "
            f"poll_http={poll!r})\n\n")
    result = source.replace(ANCHOR, hook + ANCHOR, 1)
    compile(result, "sensor.py", "exec")
    return result

def atomic_write(path, data, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(data)
    try:
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--enable-http-polling", action="store_true")
    args = parser.parse_args()
    folder = args.directory
    source_path = folder / "sensor.py"
    backup_path = folder / "sensor.py.upstream-f7f0b20.bak"
    before = source_path.read_bytes()
    if not backup_path.is_file():
        parser.exit(2, "Existing lifecycle patch backup not found. No changes.\n")
    original = backup_path.read_bytes()
    if blob_id(original) != UPSTREAM_BLOB:
        parser.exit(2, "Unexpected original sensor.py revision. No changes.\n")
    baseline = patch_source(original.decode("utf-8"))
    accepted = {baseline.encode(), candidate(baseline, False).encode(),
                candidate(baseline, True).encode()}
    if before not in accepted:
        parser.exit(2, "Installed sensor.py differs from known patch. No changes.\n")
    after = candidate(baseline, args.enable_http_polling).encode()
    runtime = {}
    for filename in FILES:
        data = (Path(__file__).parent / filename).read_bytes()
        compile(data, filename, "exec")
        target = folder / filename
        if target.exists() and target.read_bytes() != data:
            parser.exit(2, f"Existing {filename} differs. No changes.\n")
        runtime[target] = data
    backup = folder / "sensor.py.pre-lilygo-diagnostics.bak"
    if backup.exists() and backup.read_bytes() != baseline.encode():
        parser.exit(2, "Unexpected diagnostic backup. No changes.\n")
    if args.check:
        print("Exact installed lifecycle patch matched; candidates compile. No changes.")
        return
    if not backup.exists():
        with backup.open("xb") as handle:
            handle.write(baseline.encode())
    for target, data in runtime.items():
        atomic_write(target, data, 0o644)
    atomic_write(source_path, after, source_path.stat().st_mode & 0o777)
    print("Diagnostics installed. Restart HA Core once. Periodic GET enabled:",
          args.enable_http_polling)

if __name__ == "__main__":
    main()

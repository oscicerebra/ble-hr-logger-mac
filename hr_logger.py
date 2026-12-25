#!/usr/bin/env python3
"""Scan, inspect and record a Bluetooth LE heart-rate chest strap (COOSPO, Polar, Garmin) on macOS."""
import argparse
import asyncio
import csv
import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# ============================================================================
# YOUR STRAP
# 1. Run the scan (menu choice 3) and find your strap marked HEART RATE.
# 2. Paste its identifier between the quotes below, then save this file.
#    Example: DEVICE_ID = "12345678-ABCD-1234-ABCD-1234567890AB"
# Leave it empty ("") if you prefer to choose the strap with setup (choice 1).
# The service UUIDs further down are Bluetooth standards. Do not change them.
DEVICE_ID = ""
# ============================================================================

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "my_strap.json"
DATA = ROOT / "data"

def full_uuid(short):
    return f"0000{short}-0000-1000-8000-00805f9b34fb"

HR_SERVICE = full_uuid("180d")
HR_MEASUREMENT = full_uuid("2a37")


def decode(packet):
    """Decode a Heart Rate Measurement (0x2A37) notification."""
    if not packet:
        raise ValueError("empty packet")
    flags, i = packet[0], 1
    if flags & 0xE0:
        raise ValueError("reserved flag bits set")

    def take(n):
        nonlocal i
        if i + n > len(packet):
            raise ValueError("packet too short")
        i += n
        return int.from_bytes(packet[i - n:i], "little")

    hr = take(2 if flags & 0x01 else 1)
    contact = ("yes" if flags & 0x02 else "no") if flags & 0x04 else "unknown"
    energy = take(2) if flags & 0x08 else None
    rr = []
    if flags & 0x10:
        if i == len(packet):
            raise ValueError("RR flag set but no RR data")
        while i < len(packet):
            rr.append(take(2))  # units of 1/1024 second
    elif i != len(packet):
        raise ValueError("unexpected extra bytes")
    return {"hr": hr, "contact": contact, "energy_kj": energy, "rr_ticks": rr}


def quality(reading):
    """Return 'ok' or 'review'. Nothing is ever removed or corrected."""
    plausible = (25 <= reading["hr"] <= 240
                 and reading["contact"] != "no"
                 and all(256 <= t <= 2560 for t in reading["rr_ticks"]))
    return "ok" if plausible else "review"


async def scan(seconds=15):
    """Return [(device, advertisement)], heart-rate devices first, then by signal."""
    from bleak import BleakScanner
    print(f"Scanning for {seconds} seconds. Wear the strap so that it wakes up...")
    found = await BleakScanner.discover(timeout=seconds, return_adv=True)
    return sorted(found.values(),
                  key=lambda p: (HR_SERVICE not in p[1].service_uuids, -p[1].rssi))


async def choose():
    devices = await scan()
    named = [(d, a) for d, a in devices
             if d.name or a.local_name or HR_SERVICE in a.service_uuids]
    if not named:
        raise RuntimeError("No devices found. See Troubleshooting in README.md.")
    print("\n  #  Signal    Heart rate?  Name / identifier")
    for n, (d, a) in enumerate(named, 1):
        mark = "YES" if HR_SERVICE in a.service_uuids else "-"
        print(f"{n:3}  {a.rssi:4} dBm  {mark:11}  {d.name or a.local_name or '(unnamed)'}  {d.address}")
    answer = input("\nNumber of your strap (Return to cancel): ").strip()
    if not answer:
        raise RuntimeError("Cancelled.")
    if not answer.isdigit() or not 1 <= int(answer) <= len(named):
        raise RuntimeError("That number is not in the list.")
    d, a = named[int(answer) - 1]
    return d, d.name or a.local_name


async def setup():
    """Pick a strap, list its services, verify heart-rate data and remember it."""
    from bleak import BleakClient
    device, name = await choose()
    readings, problems = [], []

    def receive(_, data):
        try:
            readings.append(decode(bytes(data)))
        except ValueError as error:
            problems.append(str(error))

    async with BleakClient(device, timeout=30) as client:
        print(f"\nConnected to {name}\nServices and characteristics:")
        properties = {}
        for service in client.services:
            print(f"  Service {service.uuid}  ({service.description})")
            for c in service.characteristics:
                properties[c.uuid] = c.properties
                print(f"    {c.uuid}  {', '.join(c.properties)}  ({c.description})")
        if "notify" not in properties.get(HR_MEASUREMENT, []):
            raise RuntimeError("This device has no standard Heart Rate Measurement (2A37).")
        print("\nListening for 15 seconds...")
        await client.start_notify(HR_MEASUREMENT, receive)
        await asyncio.sleep(15)
        await client.stop_notify(HR_MEASUREMENT)

    if not readings:
        raise RuntimeError(f"Connected, but no readable data arrived {problems[:3]}")
    has_rr = any(r["rr_ticks"] for r in readings)
    print(f"Received {len(readings)} readings. Latest heart rate: {readings[-1]['hr']} BPM")
    print("RR intervals:", "YES" if has_rr else "NOT SEEN (HRV cannot be computed without them)")
    print(f'To put it in the script instead: DEVICE_ID = "{device.address}"')
    CONFIG.write_text(json.dumps({
        "name": name, "identifier": device.address,
        "service_uuid": HR_SERVICE, "measurement_uuid": HR_MEASUREMENT,
        "rr_seen": has_rr}, indent=2))
    print(f"\nSaved to {CONFIG.name}. You can now record.")


def saved_strap():
    """The identifier typed into DEVICE_ID wins over the one saved by setup."""
    typed = DEVICE_ID.strip()
    if typed:
        return {"identifier": typed, "name": None}
    if CONFIG.exists():
        return json.loads(CONFIG.read_text())
    raise RuntimeError("No strap chosen. Run setup, or fill in DEVICE_ID in hr_logger.py.")


def matches(saved, address, *names):
    return (address.upper() == saved["identifier"].upper()
            or (saved["name"] is not None and saved["name"] in names))


async def record(seconds):
    from bleak import BleakClient, BleakScanner
    saved = saved_strap()
    print(f"Looking for {saved['name'] or saved['identifier']}...")
    device = await BleakScanner.find_device_by_filter(
        lambda d, a: matches(saved, d.address, d.name, a.local_name), timeout=60)
    if device is None:
        raise RuntimeError("Strap not found. Wear it, then check DEVICE_ID or run setup again.")

    folder = DATA / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    folder.mkdir(parents=True)
    rates, ticks = [], []
    counts = {"notifications": 0, "review": 0}
    status = "incomplete"
    lost = asyncio.Event()

    try:
        with (folder / "heart_rate.csv").open("x", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["seq", "arrival_monotonic_ns", "arrival_utc", "payload_hex",
                             "hr_bpm", "contact", "energy_kj", "rr_ms", "quality"])

            def receive(_, data):
                arrived = time.monotonic_ns()
                utc = datetime.now(timezone.utc).isoformat()
                counts["notifications"] += 1
                try:
                    r = decode(bytes(data))
                    flag = quality(r)
                    rates.append(r["hr"])
                    ticks.extend(r["rr_ticks"])
                except ValueError as error:
                    r = {"hr": "", "contact": "", "energy_kj": "", "rr_ticks": []}
                    flag = f"unreadable: {error}"
                counts["review"] += flag != "ok"
                writer.writerow([counts["notifications"], arrived, utc, data.hex(), r["hr"],
                                 r["contact"], r["energy_kj"],
                                 ";".join(str(t * 1000 / 1024) for t in r["rr_ticks"]), flag])
                stream.flush()

            async with BleakClient(device, timeout=30,
                                   disconnected_callback=lambda _: lost.set()) as client:
                if client.services.get_characteristic(HR_MEASUREMENT) is None:
                    raise RuntimeError("This device has no Heart Rate Measurement (2A37). Check DEVICE_ID.")
                await client.start_notify(HR_MEASUREMENT, receive)
                print(f"Recording for {seconds} seconds. Press Control-C to stop early.")
                start, last, seen = time.monotonic(), time.monotonic(), 0
                while time.monotonic() - start < seconds:
                    await asyncio.sleep(1)
                    if lost.is_set():
                        raise RuntimeError("The strap disconnected.")
                    if counts["notifications"] != seen:
                        seen, last = counts["notifications"], time.monotonic()
                    elif time.monotonic() - last > 10:
                        raise RuntimeError("No data for 10 seconds. Check skin contact.")
                    print(f"\r{int(time.monotonic() - start):5} s   HR {rates[-1] if rates else '--':>3}"
                          f"   RR intervals {len(ticks)}   ", end="", flush=True)
                await client.stop_notify(HR_MEASUREMENT)
                status = "complete"
    finally:
        summary = {
            "status": status, "requested_seconds": seconds, **counts,
            "rr_intervals": len(ticks),
            "mean_hr_bpm": round(statistics.mean(rates), 2) if rates else None,
            "min_hr_bpm": min(rates, default=None),
            "max_hr_bpm": max(rates, default=None),
        }
        (folder / "summary.json").write_text(json.dumps(summary, indent=2))
        print(f"\nRecording {status}. Saved in {folder}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["scan", "setup", "record"])
    parser.add_argument("--seconds", type=int, default=300, help="recording length")
    args = parser.parse_args(argv)
    os.umask(0o077)  # recordings are health data: readable by you only
    command, seconds = args.command, args.seconds
    if not command:
        print("1  Set up my strap (first time)\n2  Record\n3  Scan only")
        command = {"1": "setup", "2": "record", "3": "scan"}.get(input("Choose 1, 2 or 3: ").strip())
        if not command:
            return 1
        if command == "record":
            seconds = int(input("Seconds to record [300]: ").strip() or 300)
    if seconds < 1:
        parser.error("--seconds must be at least 1")
    try:
        if command == "scan":
            async def show():
                for d, a in await scan():
                    mark = "HEART RATE" if HR_SERVICE in a.service_uuids else ""
                    print(f"{a.rssi:4} dBm  {d.address}  {d.name or a.local_name or '(unnamed)'}  {mark}")
            asyncio.run(show())
        else:
            asyncio.run(setup() if command == "setup" else record(seconds))
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130
    except Exception as error:
        print(f"\nError: {error or type(error).__name__}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

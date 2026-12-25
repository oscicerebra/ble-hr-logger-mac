# COOSPO heart-rate logger for Apple silicon Macs

Find your own chest strap, see its Bluetooth identifiers, and record heart rate (HR) and RR intervals to CSV. No code editing needed.

It uses the standard Bluetooth Heart Rate Service, so other straps that follow the standard may also work.

## What has been tested

| Item | Status |
|---|---|
| Mac | Mac mini M4, macOS 27.3.1 |
| Strap | One COOSPO model (advertised as `808S ...`): HR and RR received |
| Libraries | Python 3.13, Bleak 2.1.1 |
| Other straps, Macs, macOS versions | Not tested |

The live test covered setup and a 30-second recording with `hr_logger.py`. Double-clicking `Start.command` in Finder and the ZIP download route have not been tested.

## You need

- An Apple silicon Mac with Bluetooth on
- [Python 3.10 or newer](https://www.python.org/downloads/macos/)
- A heart-rate chest strap

## Quick start

1. On this page choose **Code > Download ZIP**, then unzip it. (Or `git clone` the repository.)
2. Moisten the strap electrodes and wear the strap. Close phone and watch apps that may be connected to it.
3. Double-click `Start.command`. If macOS blocks it, open **System Settings > Privacy & Security** and choose **Open Anyway**. Only do this for code you trust.
4. Allow Bluetooth when asked.
5. Choose **1** to set up. Pick your strap (look for `YES` under Heart rate).
6. Run `Start.command` again and choose **2** to record.

If double-clicking does not work, open Terminal in the folder and run:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python hr_logger.py setup
.venv/bin/python hr_logger.py record --seconds 300
```

## Your identifiers

Setup prints every service and characteristic on your strap and saves the choice to `my_strap.json`.

| Name | UUID | Same for everyone? |
|---|---|---|
| Heart Rate Service | `0000180d-0000-1000-8000-00805f9b34fb` | Yes, Bluetooth standard |
| Heart Rate Measurement | `00002a37-0000-1000-8000-00805f9b34fb` | Yes, Bluetooth standard |
| Device identifier | shown by the scan | **No** |

macOS does not show a Bluetooth MAC address. It shows its own identifier, which differs between computers and can change. So do not copy someone else's: run setup on your Mac.

The Measurement characteristic is normally **notify only**. Trying to read it directly fails.

## Output

Each recording creates `data/<UTC time>/`.

`heart_rate.csv`, one row per Bluetooth notification:

| Column | Meaning |
|---|---|
| `seq` | Notification number |
| `arrival_monotonic_ns` | Mac monotonic clock at arrival, nanoseconds |
| `arrival_utc` | Wall-clock arrival time |
| `payload_hex` | Raw bytes, unchanged |
| `hr_bpm` | Heart rate, beats per minute |
| `contact` | Skin contact: yes, no or unknown |
| `energy_kj` | Energy expended, if sent |
| `rr_ms` | RR intervals in milliseconds, separated by `;` |
| `quality` | `ok`, `review` or `unreadable: ...` |

`summary.json` holds counts, mean, minimum and maximum HR, and whether the recording completed.

`review` means HR outside 25-240 BPM, an RR interval outside 250-2500 ms, or lost contact. Nothing is removed or corrected.

## Troubleshooting

| Problem | Try |
|---|---|
| Strap not listed | Wear it with damp electrodes, move closer, check the battery |
| Listed but will not connect | Disconnect it from phones, watches and gym equipment |
| Bluetooth permission error | System Settings > Privacy & Security > Bluetooth: allow Terminal |
| No RR intervals | Your strap may not send them. Do not derive them from BPM |
| Saved strap not found | Run setup again |

## Limitations

- Arrival time is not the time of the heartbeat. One notification can carry several RR intervals.
- This is not ECG, and it does not calculate HRV. For HRV, apply artefact checking and suitable windows.
- Research and educational use only. **Not a medical device.** Do not use it for diagnosis or monitoring.

## Privacy

Recordings are health data and stay on your Mac. `data/` and `my_strap.json` are excluded from Git. Do not post them in issues. Remove device identifiers from any output you share.

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
```

## Licence

[MIT](LICENSE). This is an independent project, not affiliated with or endorsed by COOSPO.

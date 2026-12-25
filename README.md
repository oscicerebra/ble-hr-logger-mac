# Bluetooth heart-rate strap logger for Apple silicon Macs

For COOSPO, Polar, Garmin and other chest straps.

Find your own chest strap, see its Bluetooth identifiers, and record heart rate (HR) and RR intervals to CSV. No code editing needed.

It works with straps that use the standard Bluetooth Heart Rate Service. ANT+ only straps will not work.

## Supported straps

| Strap | Expected to work | Bluetooth connections at once | Tested here |
|---|---|---|---|
| COOSPO chest strap (advertised as `808S ...`) | Yes | Not checked | Yes |
| Polar H10 | Yes | 2 | No |
| Polar H9 | Yes | 1 | No |
| Garmin HRM-Dual | Yes | 2 | No |
| Garmin HRM-Pro, HRM-Pro Plus, HRM 200, HRM 600 | Yes | 3 | No |
| Garmin HRM-Run, HRM-Tri | No (ANT+ only) | - | No |

"Expected" is based on maker specifications ([Polar H10](https://support.polar.com/e_manuals/h10-heart-rate-sensor/polar-h10-user-manual-english/manual.pdf), [Garmin strap list](https://support.garmin.com/hr-HR/?faq=Zj1947s6pqAHzBCAhLhrC9), [Garmin HRM-Dual](https://www.garmin.com/en-ZA/p/649059/)), not on a test by this project.

- **Polar H9:** disconnect your watch or phone first, because it allows only one connection.
- **Garmin HRM 200 / HRM 600:** these also offer a secure, encrypted mode. Use the open (unsecured) mode, set in the Garmin Connect app.

## What has been tested

| Item | Status |
|---|---|
| Mac | Mac mini M4, macOS 27.3.1 |
| Strap | One COOSPO model (advertised as `808S ...`): HR and RR received |
| Libraries | Python 3.13, Bleak 2.1.1 |
| Polar, Garmin, other Macs, other macOS versions | Not tested |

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

## Scan, then put your identifier in the script

This is optional: menu choice **1** does the same job without editing. Use these steps if you want the strap fixed inside the script.

1. Wear the strap. Double-click `Start.command` and choose **3** (Scan only).
2. Find your strap in the list. It is marked `HEART RATE` and usually shows the brand name, such as `Polar H10 ...`, `HRM...` or `808S ...`.
3. Select the long code on that line and press Command-C. It looks like `12345678-ABCD-1234-ABCD-1234567890AB`.
4. In Finder, right-click `hr_logger.py` and choose **Open With > TextEdit**. In TextEdit, open **Edit > Substitutions** and make sure **Smart Quotes** is off.
5. Near the top, find `DEVICE_ID = ""` and paste the code between the quotes:

   ```python
   DEVICE_ID = "12345678-ABCD-1234-ABCD-1234567890AB"
   ```

6. Press Command-S. Keep it as plain text with the `.py` ending.
7. Double-click `Start.command` and choose **2** to record.

To switch straps, replace the code. To go back to setup, leave the quotes empty.

Do not paste a service UUID (`0000180d-...`) here. `DEVICE_ID` is the code for your own strap. Remove it before sharing your copy of the file.

## Your identifiers

Setup prints every service and characteristic on your strap and saves the choice to `my_strap.json`. A code typed into `DEVICE_ID` takes priority over it.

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

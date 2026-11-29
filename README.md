# GoF2 Remake Save Editor

Give yourself credits, items and ships in a **single-player** save of the
[Galaxy on Fire 2 Unity Remake](https://github.com/Sintax/Galaxy-on-Fire-2-Unity-Remake).
A small text-menu tool for Windows and Linux. Pick a save, move through tabs with the arrow keys,
type an amount on an item's line, save.

```
 GoF2 Remake Save Editor  -  slot_00.json
 [Credits]  Primary   Secondary   Turret   Equipment   Commodity   Ships
 -----------------------------------------------------------------------------
  228  M6 A4 "Raccoon"                 Laser                  [40_]
  229  Dark Matter Laser               Laser                      0
 Changes: credits 10,000,000,000, 4 item type(s), 1 ship(s)
 Type digits = amount to add   Left/Right = tabs   S = save   Q = quit
```

## Download

Get the newest version from **[Releases](../../releases/latest)**:

- **Windows:** `GoF2-Save-Editor-<version>.zip`, unzip, double-click `Run Save Editor.bat`
- **Linux / Mac:** `GoF2-Save-Editor-<version>.tar.gz`, then `tar xzf` it and run `sh run_save_editor.sh`

You need [Python 3.8 or newer](https://www.python.org/downloads/) (Linux Mint and Ubuntu already have it).
Nothing else to install.

## What it does

- **Credits:** set a new total (up to 1 trillion).
- **Items:** any of the game's items, up to 100,000 each, put into the Kaamo Club storage.
- **Ships:** any ship a player can own, parked in the Kaamo Club.
- The Kaamo Club is unlocked for you if you don't own it yet.

## Safety

- Refuses to run while the game is open (a running dedicated server is fine).
- Backs up a save before changing it (`Saves/EditorBackups/<date>/`).
- Never overwrites an exported `.gof2saves` file: it writes a new `... EDITED` copy.
- Checks every edit against the same rules the game uses before writing, then reads it back.
- Refuses saves from a newer game version instead of guessing.

The safest way: export your saves in the game (Options > Gameplay), edit the export, import it back.
The game checks the file again on import and keeps your old saves in `Saves/BeforeImport`.

Full instructions are in `README.txt` inside the download.

## Notes

- Single player only. It does not touch multiplayer profiles or servers.
- Made for the remake's save format version 18.
- This is a fan-made tool, not made or supported by the remake's developers. Back up your saves.

Copyright (c) 2026 Sintax. All rights reserved.

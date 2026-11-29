#!/usr/bin/env python3
"""
GoF2 Remake Save Editor  -  give yourself credits, items and ships.

Works on the single-player saves of the Galaxy on Fire 2 Unity Remake (save format version 1 to 18).
Items and ships go into the Kaamo Club storage (the club is unlocked for you), credits go to your wallet.

Safety:
  * refuses to touch a save while the game is running
  * copies every save it changes into a backup folder first
  * never overwrites an export file (.gof2saves); it writes a new "... EDITED" file next to it
  * checks the result with the same rules the game uses before writing, then reads it back

Needs Python 3.8 or newer. No extra packages.
"""

import copy
import datetime
import glob
import json
import os
import platform
import shutil
import subprocess
import sys

TOOL_VERSION = "1.3"
MAX_SAVE_VERSION = 18           # SaveData.CurrentVersion of the game this was built against
MAX_CREDITS = 1_000_000_000_000 # 1 trillion: far below the game's limit, keeps a safety margin
MAX_STACK = 100_000             # per item, per edit (the game stores amounts as 32-bit numbers)
KAAMO_OWNED = 3
NOT_OWNABLE_SHIPS = {13, 14, 15, 50, 53}   # freighters, the battleship and two hulls with no model

TYPE_NAMES = {"P": "Primary weapon", "S": "Secondary (missiles, mines...)", "T": "Turret", "E": "Equipment", "C": "Commodity"}

# Shop.ShipRace: the race stored with a ship in the Kaamo Club
SHIP_RACE = [
    3, 0, 8, 3, 2, 0, 3, 0, 9, 1, 0, 8, 2, 0, 0, 0, 2, 0, 2, 3, 3, 2, 0, 8, 8, 8, 0, 0, 0, 8, 3, 2,
    8, 0, 0, 2, 0, 0, 0, 1, 0, 1, 1, 2, 1, 3, 3, 3, 3, 1, 1, 0, 8, 1, 1, 0, 3, 2, 0, 0, 8, 1, 3, 1,
]

# (number, type, name, category) of the game's own items
ITEMS = [
    (0, 'P', "Nirai Impulse EX 1", "Laser"),
    (1, 'P', "Nirai Impulse EX 2", "Laser"),
    (2, 'P', "Nirai Charged Pulse", "Laser"),
    (3, 'P', "V'skorr", "Laser"),
    (4, 'P', "Sh'koom", "Laser"),
    (5, 'P', "Berger Focus I", "Laser"),
    (6, 'P', "Berger Focus II A1", "Laser"),
    (7, 'P', "Berger Retribution", "Laser"),
    (8, 'P', "Berger Converge IV", "Laser"),
    (9, 'P', "M6 A1 \"Wolf\"", "Laser"),
    (10, 'P', "M6 A2 \"Cougar\"", "Laser"),
    (11, 'P', "M6 A3 \"Wolverine\"", "Laser"),
    (12, 'P', "N'saan", "Blaster"),
    (13, 'P', "K'booskk", "Blaster"),
    (14, 'P', "Sh'gaal", "Blaster"),
    (15, 'P', "H'nookk", "Blaster"),
    (16, 'P', "Luna EMP Mk I", "Blaster"),
    (17, 'P', "Sol EMP Mk II", "Blaster"),
    (18, 'P', "Dia EMP Mk III", "Blaster"),
    (19, 'P', "Gram Blaster", "Blaster"),
    (20, 'P', "Ridil Blaster", "Blaster"),
    (21, 'P', "Tyrfing Blaster", "Blaster"),
    (22, 'P', "Micro Gun MK I", "Auto-cannon"),
    (23, 'P', "Micro Gun MKII", "Auto-cannon"),
    (24, 'P', "64MJ Railgun", "Auto-cannon"),
    (25, 'P', "128MJ Railgun", "Auto-cannon"),
    (26, 'P', "Scram Cannon", "Auto-cannon"),
    (27, 'P', "Mass Driver MD 10", "Auto-cannon"),
    (28, 'P', "Thermic o5", "Thermo"),
    (29, 'P', "ReHeat o10", "Thermo"),
    (30, 'P', "MaxHeat o20", "Thermo"),
    (31, 'S', "G'liissk", "Rocket"),
    (32, 'S', "Jet Rocket", "Rocket"),
    (33, 'S', "Amour Rocket", "Rocket"),
    (34, 'S', "EMP Rocket Mk I", "Rocket"),
    (35, 'S', "EMP Rocket Mk II", "Rocket"),
    (36, 'S', "Edo", "Missile"),
    (37, 'S', "Intelli Jet", "Missile"),
    (38, 'S', "S'koonn", "Missile"),
    (39, 'S', "Mamba EMP", "Missile"),
    (40, 'S', "Dephase EMP", "Missile"),
    (41, 'S', "EMP GL I", "EMP bomb"),
    (42, 'S', "EMP GL II", "EMP bomb"),
    (43, 'S', "EMP GL DX", "EMP bomb"),
    (44, 'S', "AMR Tormentor", "Nuke"),
    (45, 'S', "AMR Oppressor", "Nuke"),
    (46, 'S', "AMR Extinctor", "Nuke"),
    (47, 'T', "Hammerhead D1", "Turret"),
    (48, 'T', "Hammerhead D2A2", "Turret"),
    (49, 'T', "L'ksaar", "Turret"),
    (50, 'E', "Targe Shield", "Shield"),
    (51, 'E', "Riot Shield", "Shield"),
    (52, 'E', "H'Belam", "Shield"),
    (53, 'E', "Beamshield II", "Shield"),
    (54, 'E', "Fluxed Matter Shield", "Shield"),
    (55, 'E', "E2 Exoclad", "Armor"),
    (56, 'E', "E4 Ultra Lamina", "Armor"),
    (57, 'E', "E6 D-X Plating", "Armor"),
    (58, 'E', "D'iol", "Armor"),
    (59, 'E', "T'yol", "Armor"),
    (60, 'S', "AMR Saber", "Mine"),
    (61, 'S', "Neétha EMP", "Mine"),
    (62, 'S', "Ksann'k", "Mine"),
    (63, 'E', "ZMI Optistore", "Compression"),
    (64, 'E', "Autopacker 2", "Compression"),
    (65, 'E', "Ultracompact", "Compression"),
    (66, 'E', "Shrinker BT", "Compression"),
    (67, 'E', "Rhoda Blackhole", "Compression"),
    (68, 'E', "AB-1 \"Retractor\"", "Tractor beam"),
    (69, 'E', "AB-2 \"Glue Gun\"", "Tractor beam"),
    (70, 'E', "AB-3 \"Kingfisher\"", "Tractor beam"),
    (71, 'E', "Linear Boost", "Booster"),
    (72, 'E', "Cyclotron Boost", "Booster"),
    (73, 'E', "Synchrotron Boost", "Booster"),
    (74, 'E', "Me'al", "Booster"),
    (75, 'E', "Ketar Repair Bot", "Repair bot"),
    (76, 'E', "Static Thrust", "Steering nozzle"),
    (77, 'E', "Pendular Thrust", "Steering nozzle"),
    (78, 'E', "D'ozzt Thrust", "Steering nozzle"),
    (79, 'E', "Mp'zzzm Thrust", "Steering nozzle"),
    (80, 'E', "Pulsed Plasma Thrust", "Steering nozzle"),
    (81, 'E', "Telta Quickscan", "Scanner"),
    (82, 'E', "Telta Ecoscan", "Scanner"),
    (83, 'E', "Hiroto Proscan", "Scanner"),
    (84, 'E', "Hiroto Ultrascan", "Scanner"),
    (85, 'E', "Khador Drive", "Jump drive"),
    (86, 'E', "IMT Extract 1.3", "Mining laser"),
    (87, 'E', "IMT Extract 2.7", "Mining laser"),
    (88, 'E', "K'yuul", "Mining laser"),
    (89, 'E', "IMT Extract 4.0X", "Mining laser"),
    (90, 'E', "Gunant's Drill", "Mining laser"),
    (91, 'E', "Small Cabin", "Cabin"),
    (92, 'E', "Medium Cabin", "Cabin"),
    (93, 'E', "Large Cabin", "Cabin"),
    (94, 'E', "Sight Suppressor II", "Cloak"),
    (95, 'E', "U'tool", "Cloak"),
    (96, 'E', "Yin Co. Shadow Ninja", "Cloak"),
    (97, 'C', "Drinking Water", "Commodity"),
    (98, 'C', "Medical Supplies", "Commodity"),
    (99, 'C', "Space Waste", "Commodity"),
    (100, 'C', "Artefacts", "Commodity"),
    (101, 'C', "Rare Animals", "Commodity"),
    (102, 'C', "Rare Plants", "Commodity"),
    (103, 'C', "Drugs", "Commodity"),
    (104, 'C', "Luxury", "Commodity"),
    (105, 'C', "Premium Food", "Commodity"),
    (106, 'C', "Basic Food", "Commodity"),
    (107, 'C', "Organs", "Commodity"),
    (108, 'C', "Vossk Organs", "Commodity"),
    (109, 'C', "Buskat", "Commodity"),
    (110, 'C', "Collectible Figure", "Commodity"),
    (111, 'C', "Digital Watch", "Commodity"),
    (112, 'C', "Towels", "Commodity"),
    (113, 'C', "Implants", "Commodity"),
    (114, 'C', "Explosives", "Commodity"),
    (115, 'C', "Documents", "Commodity"),
    (116, 'C', "Secure Container", "Commodity"),
    (117, 'C', "Secure Cabin", "Commodity"),
    (118, 'C', "Electronics", "Commodity"),
    (119, 'C', "Chemicals", "Commodity"),
    (120, 'C', "Plastics", "Commodity"),
    (121, 'C', "Nanotech", "Commodity"),
    (122, 'C', "Energy Cells", "Commodity"),
    (123, 'C', "Biowaste", "Commodity"),
    (124, 'C', "Radioactive Goods", "Commodity"),
    (125, 'C', "Mechanical Supplies", "Commodity"),
    (126, 'C', "Noble Gas", "Commodity"),
    (127, 'C', "Microchips", "Commodity"),
    (128, 'C', "Com. Devices", "Commodity"),
    (129, 'C', "Optics", "Commodity"),
    (130, 'C', "Hydraulics", "Commodity"),
    (131, 'C', "Alien Remains", "Commodity"),
    (132, 'C', "Suteo Liqueur", "Commodity"),
    (133, 'C', "Pan Whiskey", "Commodity"),
    (134, 'C', "Behén Wine", "Commodity"),
    (135, 'C', "V'ikka Moonshine", "Commodity"),
    (136, 'C', "Eanya Tonic", "Commodity"),
    (137, 'C', "S'kolptorr Rum", "Commodity"),
    (138, 'C', "Wolf-Reiser Brandy", "Commodity"),
    (139, 'C', "Aquila Cocktail", "Commodity"),
    (140, 'C', "Buntta Apéritif", "Commodity"),
    (141, 'C', "Weymire Punch", "Commodity"),
    (142, 'C', "Y'mirr Schnaps", "Commodity"),
    (143, 'C', "Union Draught", "Commodity"),
    (144, 'C', "Oom'bak Gin", "Commodity"),
    (145, 'C', "Vulpes Soup", "Commodity"),
    (146, 'C', "Magnetar Juice", "Commodity"),
    (147, 'C', "Mido Distillate", "Commodity"),
    (148, 'C', "Prospero Flip", "Commodity"),
    (149, 'C', "Nesla Brandy", "Commodity"),
    (150, 'C', "Pescal Inartu Brew", "Commodity"),
    (151, 'C', "Augmenta Fizz", "Commodity"),
    (152, 'C', "K'ontrr Dishwater", "Commodity"),
    (153, 'C', "Ni'mrrod Muck", "Commodity"),
    (154, 'C', "Gold", "Ore"),
    (155, 'C', "Titanium", "Ore"),
    (156, 'C', "Iron", "Ore"),
    (157, 'C', "Orichalzine", "Ore"),
    (158, 'C', "Pyresium", "Ore"),
    (159, 'C', "Sodil", "Ore"),
    (160, 'C', "Doxtrite", "Ore"),
    (161, 'C', "Cesogen", "Ore"),
    (162, 'C', "Perrius", "Ore"),
    (163, 'C', "Hypanium", "Ore"),
    (164, 'C', "Void Crystals", "Ore"),
    (165, 'C', "Golden Core", "Ore core"),
    (166, 'C', "Titanium Core", "Ore core"),
    (167, 'C', "Iron Core", "Ore core"),
    (168, 'C', "Orichalzin Core", "Ore core"),
    (169, 'C', "Pyresium Core", "Ore core"),
    (170, 'C', "Sodil Core", "Ore core"),
    (171, 'C', "Doxtrit Core", "Ore core"),
    (172, 'C', "Cesogen Core", "Ore core"),
    (173, 'C', "Perrius Core", "Ore core"),
    (174, 'C', "Hypanium Core", "Ore core"),
    (175, 'C', "Void Essence", "Ore core"),
    (176, 'P', "Nirai .50AS", "Scatter gun"),
    (177, 'P', "Berger FlaK 9-9", "Scatter gun"),
    (178, 'P', "Icarus Heavy AS", "Scatter gun"),
    (179, 'S', "Liberator", "Nuke"),
    (180, 'T', "Berger AGT 20mm", "Turret"),
    (181, 'T', "Skuld AT XR", "Turret"),
    (182, 'T', "HH-AT \"Archimedes\"", "Turret"),
    (183, 'P', "Disruptor Laser", "Laser"),
    (184, 'E', "Rhoda Vortex", "Time Extender"),
    (185, 'E', "Emergency System", "Emergency System"),
    (186, 'E', "Nirai Overdrive", "Weapon Mod"),
    (187, 'E', "Nirai Overcharge", "Weapon Mod"),
    (188, 'E', "Ketar Repair Bot II", "Repair bot"),
    (189, 'E', "Signature: Terran", "Signature"),
    (190, 'E', "Signature: Vossk", "Signature"),
    (191, 'E', "Signature: Nivelian", "Signature"),
    (192, 'E', "Signature: Midorian", "Signature"),
    (193, 'P', "SunFire o50", "Thermo"),
    (194, 'E', "AB-4 \"Octopus\"", "Tractor beam"),
    (195, 'E', "Polytron Boost", "Booster"),
    (196, 'E', "Spectral Filter SA-1", "Spectral filter"),
    (197, 'S', "Ion Lambda Mk1", "Ionizing missile"),
    (198, 'T', "PE Proton", "Plasma collector"),
    (199, 'T', "PE Ambipolar-5", "Plasma collector"),
    (200, 'T', "PE Fusion H2", "Plasma collector"),
    (201, 'C', "Green Plasma", "Plasma"),
    (202, 'C', "Blue Plasma", "Plasma"),
    (203, 'C', "Purple Plasma", "Plasma"),
    (204, 'C', "Red Plasma", "Plasma"),
    (205, 'E', "Gamma Shield I", "Gamma shield"),
    (206, 'E', "Gamma Shield II", "Gamma shield"),
    (207, 'E', "Nirai SPP-C1", "Repair beam"),
    (208, 'E', "Nirai SPP-M50", "Repair beam"),
    (209, 'C', "K'mirkk Toad Mutagen", "Commodity"),
    (210, 'C', "Chromo Plasma", "Commodity"),
    (211, 'S', "Berger SG-100", "Sentry Gun"),
    (212, 'S', "Berger SG-400", "Sentry Gun"),
    (213, 'S', "T'Suum", "Sentry Gun"),
    (214, 'S', "Shesha", "Cluster missile"),
    (215, 'S', "Garuda-IV", "Cluster missile"),
    (216, 'S', "Patala", "Cluster missile"),
    (217, 'C', "Novanium", "Ore"),
    (218, 'C', "Novanium Core", "Ore core"),
    (219, 'E', "Spectral Filter ST-X", "Spectral filter"),
    (220, 'E', "Spectral Filter Omega", "Spectral filter"),
    (221, 'S', "Ion Lambda Mk2", "Ionizing missile"),
    (222, 'E', "Crimson Drain", "Transfusion beam"),
    (223, 'E', "Pandora Leech", "Transfusion beam"),
    (224, 'T', "Matador TS", "Turret"),
    (225, 'E', "Particle Shield", "Shield"),
    (226, 'S', "Shock Blast", "Shock Blast"),
    (227, 'E', "Phoenix SIS", "Shield Injector"),
    (228, 'P', "M6 A4 \"Raccoon\"", "Laser"),
    (229, 'P', "Dark Matter Laser", "Laser"),
    (230, 'P', "Mass Driver MD 12", "Auto-cannon"),
    (231, 'P', "Mimung Blaster", "Blaster"),
    (232, 'S', "Fireworks", "Nuke"),
]

SHIPS = [
    (0, "Betty"),
    (1, "Teneta"),
    (2, "Hiro"),
    (3, "Badger"),
    (4, "Dace"),
    (5, "Inflict"),
    (6, "Hector"),
    (7, "Anaan"),
    (8, "VoidX"),
    (9, "H'Soc"),
    (10, "Phantom"),
    (11, "Hernstein"),
    (12, "Type 43"),
    (13, "-"),
    (14, "-"),
    (15, "-"),
    (16, "Kinzer"),
    (17, "Ward"),
    (18, "Hatsuyuki"),
    (19, "Nuyang II"),
    (20, "Cicero"),
    (21, "Aegir"),
    (22, "Groza"),
    (23, "Azov"),
    (24, "Velasco"),
    (25, "Tyrion"),
    (26, "Hera"),
    (27, "Taipan"),
    (28, "Veteran"),
    (29, "Mantis"),
    (30, "Berger CrossXT"),
    (31, "Salvéhn"),
    (32, "Wasp"),
    (33, "Furious"),
    (34, "Razor 6"),
    (35, "Night Owl"),
    (36, "Cormorant"),
    (37, "Cronus"),
    (38, "Typhon"),
    (39, "S'Kanarr"),
    (40, "Nemesis"),
    (41, "K'Suukk"),
    (42, "Vol Noor"),
    (43, "Wraith"),
    (44, "Specter"),
    (45, "Bloodstar"),
    (46, "Blue Fyre"),
    (47, "Gator Custom"),
    (48, "Amboss"),
    (49, "Scimitar"),
    (50, "-"),
    (51, "Rhino"),
    (52, "Gryphon"),
    (53, "-"),
    (54, "Na'srrk"),
    (55, "Groza Mk II"),
    (56, "Berger Cross Special"),
    (57, "Kinzer RS"),
    (58, "Phantom XT"),
    (59, "Teneta R.E.D."),
    (60, "Darkzov"),
    (61, "Ghost"),
    (62, "Dark Angel"),
    (63, "N'Tirrk"),
]

# Items the remake itself adds through its built-in "gof2" mod (their number differs per save, so it's read from the save)
KNOWN_MOD_NAMES = {"gof2:khador_slipstream": "Khador Slipstream"}

ITEM_BY_ID = {i: (t, n, c) for i, t, n, c in ITEMS}
SHIP_NAME = dict(SHIPS)


# ---------------------------------------------------------------------------------------------------------------
# small helpers

def say(text=""):
    print(text)


def ask(prompt):
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        say("\nBye. Nothing was saved.")
        sys.exit(0)


def ask_number(prompt, lo, hi, default=None):
    while True:
        raw = ask(prompt).replace(",", "").replace("_", "").replace(" ", "")
        if raw == "" and default is not None:
            return default
        if raw.lower() in ("q", "b", "back"):
            return None
        try:
            v = int(raw)
        except ValueError:
            say("  Please type a whole number (or B to go back).")
            continue
        if v < lo or v > hi:
            say(f"  Please pick a number from {lo:,} to {hi:,}.")
            continue
        return v


def yes(prompt):
    return ask(prompt + " (y/n): ").lower().startswith("y")


def money(n):
    return f"{n:,}"


# ---------------------------------------------------------------------------------------------------------------
# where the saves are

def default_data_folder():
    home = os.path.expanduser("~")
    sysname = platform.system()
    if sysname == "Windows":
        return os.path.join(os.environ.get("USERPROFILE", home), "AppData", "LocalLow", "JoppieToppie", "Galaxy on Fire 2")
    if sysname == "Darwin":
        return os.path.join(home, "Library", "Application Support", "JoppieToppie", "Galaxy on Fire 2")
    return os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(home, ".config")), "unity3d", "JoppieToppie", "Galaxy on Fire 2")


def is_server(cmdline):
    """A dedicated server (the same program started with -server / -batchmode) never touches single-player saves."""
    args = [a.lower() for a in cmdline]
    return "-server" in args or "-batchmode" in args


def game_running():
    """True when the game (not a dedicated server) is running; False; None when it can't be told."""
    try:
        sysname = platform.system()
        if sysname == "Windows":
            try:   # command lines, so a dedicated server can be told apart
                ps = ("Get-CimInstance Win32_Process -Filter \"Name='GoF2Remake.exe'\" | "
                      "ForEach-Object { $_.CommandLine }")
                r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                                   capture_output=True, text=True, timeout=30)
                if r.returncode == 0:
                    lines = [l for l in r.stdout.splitlines() if l.strip()]
                    return any(not is_server(l.split()) for l in lines)
            except Exception:
                pass
            out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq GoF2Remake.exe", "/NH"],
                                 capture_output=True, text=True, timeout=15).stdout
            return "GoF2Remake.exe".lower() in out.lower()
        if os.path.isdir("/proc"):   # Linux: every process's program and arguments
            me = os.getpid()
            for pid in os.listdir("/proc"):
                if not pid.isdigit() or int(pid) == me:
                    continue
                try:
                    with open(f"/proc/{pid}/cmdline", "rb") as f:
                        argv = f.read().decode("utf-8", "ignore").split("\0")
                except OSError:
                    continue
                if argv and os.path.basename(argv[0]).startswith("GoF2Remake") and not is_server(argv):
                    return True
            return False
        out = subprocess.run(["pgrep", "-lf", "GoF2Remake"], capture_output=True, text=True, timeout=15)
        return any("GoF2Remake" in l and "gof2_save_editor" not in l and not is_server(l.split())
                   for l in out.stdout.splitlines())
    except Exception:
        return None


# ---------------------------------------------------------------------------------------------------------------
# reading and checking a save (mirrors the game's own SaveGame.Check for everything this tool touches)

def mod_items(save):
    """Items added by mods that this save knows: {number: key}."""
    return {k["index"]: k["key"] for k in save.get("modKeys", []) or [] if k.get("kind") == "item"}


def item_name(save, i):
    if i in ITEM_BY_ID:
        return ITEM_BY_ID[i][1]
    key = mod_items(save).get(i)
    if key in KNOWN_MOD_NAMES:
        return KNOWN_MOD_NAMES[key]
    return f"{key} (mod item)" if key else f"item #{i}"


def check_save(save):
    """None when the save is fine, else the problem in plain words."""
    if not isinstance(save, dict):
        return "this is not a save file"
    v = save.get("version")
    if not isinstance(v, int) or v < 1:
        return "this is not a save file (no version)"
    if v > MAX_SAVE_VERSION:
        return f"this save is from a newer game version ({v}); this tool knows up to {MAX_SAVE_VERSION}. Get a newer tool."
    for key in ("credits", "kaamoState", "kaamoItems", "kaamoShips", "ship", "equipment", "cargo"):
        if key not in save:
            return f"the save has no '{key}' field, so its layout is unknown to this tool"
    c = save["credits"]
    if not isinstance(c, int) or c < 0 or c > 2**63 - 1:
        return "broken credits"
    known = set(ITEM_BY_ID) | set(mod_items(save))
    for what in ("equipment", "cargo", "kaamoItems"):
        for st in save[what] or []:
            if not isinstance(st, dict) or st.get("item") not in known or not isinstance(st.get("amount"), int) \
                    or st["amount"] < 0 or st["amount"] > 2**31 - 1:
                return f"an unknown item or a broken amount in the {what}"
    seen = set()
    for k in save["kaamoShips"] or []:
        if not isinstance(k, dict) or not isinstance(k.get("ship"), int):
            return "a broken ship in the Kaamo Club"
        if k["ship"] in seen:
            return "the same ship twice in the Kaamo Club"
        seen.add(k["ship"])
        for st in k.get("equipment") or []:
            if st.get("item") not in known:
                return "an unknown item on a Kaamo Club ship"
    return None


def summary(save):
    secs = int(save.get("playSeconds", 0) or 0)
    when = (save.get("savedAtUtc") or "?")[:16].replace("T", " ")
    ship = SHIP_NAME.get(save.get("ship"), f"ship #{save.get('ship')}")
    kaamo = "owned" if save.get("kaamoState", 0) >= KAAMO_OWNED else "not owned"
    return (f"saved {when} UTC, played {secs // 3600}h{secs % 3600 // 60:02d}m, "
            f"{money(save.get('credits', 0))} credits, flying {ship}, Kaamo Club {kaamo}")


# ---------------------------------------------------------------------------------------------------------------
# the edits

class Plan:
    def __init__(self):
        self.credits = None          # new total, or None
        self.items = {}              # number -> amount to add
        self.ships = []              # numbers

    def empty(self):
        return self.credits is None and not self.items and not self.ships

    def describe(self, save):
        lines = []
        if self.credits is not None:
            lines.append(f"Credits: {money(save['credits'])} -> {money(self.credits)}")
        for i, n in sorted(self.items.items()):
            lines.append(f"+{money(n)} x {item_name(save, i)}  (into Kaamo Club storage)")
        for s in self.ships:
            lines.append(f"Ship: {SHIP_NAME[s]}  (parked in the Kaamo Club)")
        if (self.items or self.ships) and save.get("kaamoState", 0) < KAAMO_OWNED:
            lines.append("Kaamo Club: unlocked and owned (skips its siege and purchase)")
        return lines or ["(nothing yet)"]


def apply(plan, save):
    """Returns an edited copy; the original is left alone."""
    s = copy.deepcopy(save)
    if plan.credits is not None:
        s["credits"] = plan.credits
        if isinstance(s.get("highestCredits"), int):
            s["highestCredits"] = max(s["highestCredits"], plan.credits)
    if plan.items or plan.ships:
        s["kaamoState"] = max(s.get("kaamoState", 0), KAAMO_OWNED)
    storage = s["kaamoItems"]
    for i, n in plan.items.items():
        row = next((r for r in storage if r.get("item") == i), None)
        if row:
            row["amount"] = min(row["amount"] + n, 2**31 - 1)
        else:
            storage.append({"item": i, "amount": n, "builtIn": False, "slot": 0})
    storage.sort(key=lambda r: r["item"])   # the game keeps the storage in item order
    for sh in plan.ships:
        if sh != s["ship"] and not any(k.get("ship") == sh for k in s["kaamoShips"]):
            s["kaamoShips"].append({"ship": sh, "race": SHIP_RACE[sh], "mods": [], "equipment": []})
    return s


def only_planned_changes(before, after):
    allowed = {"credits", "highestCredits", "kaamoState", "kaamoItems", "kaamoShips"}
    if list(before.keys()) != list(after.keys()):
        return False
    return all(k in allowed or before[k] == after[k] for k in before)


# ---------------------------------------------------------------------------------------------------------------
# menus

def pick_item(save):
    unsaleable = set(save.get("unsaleable") or [])
    while True:
        q = ask("  Item name or number (part of a name is fine, L = list by type, B = back): ")
        if q.lower() in ("b", "back", ""):
            return None
        if q.lower() == "l":
            list_items(save)
            continue
        if q.isdigit():
            hits = [int(q)] if int(q) in ITEM_BY_ID or int(q) in mod_items(save) else []
        else:
            ql = q.lower().replace('"', "").replace("'", "")
            norm = lambda n: n.lower().replace('"', "").replace("'", "")
            hits = [i for i, _, n, _ in ITEMS if ql in norm(n)]
            hits += [i for i, k in mod_items(save).items() if ql in norm(k) or ql in norm(item_name(save, i))]
        hits = [h for h in hits if h not in unsaleable]
        if not hits:
            say("  No item matches that (story items the game made unsellable are left out).")
            continue
        if len(hits) == 1:
            return hits[0]
        for h in hits[:40]:
            t = ITEM_BY_ID.get(h, ("?", "", "mod"))
            say(f"    {h:>4}  {item_name(save, h):<32} {t[2]}")
        if len(hits) > 40:
            say(f"    ... and {len(hits) - 40} more: type more of the name")
        n = ask_number("  Type the number of the one you want (B = back): ", 0, 100000)
        if n is not None and n in hits:
            return n
        if n is not None:
            say("  That number is not in the list above.")


def list_items(save):
    for code, label in TYPE_NAMES.items():
        say(f"\n  -- {label} --")
        for i, t, n, c in ITEMS:
            if t == code:
                say(f"    {i:>4}  {n:<32} {c}")
    mods = mod_items(save)
    if mods:
        say("\n  -- Mod items this save knows --")
        for i, k in sorted(mods.items()):
            say(f"    {i:>4}  {item_name(save, i)}")
    say()


def menu_items(plan, save):
    while True:
        i = pick_item(save)
        if i is None:
            return
        t = ITEM_BY_ID.get(i, ("E",))[0]
        hint = " (for missiles/mines this is the number of shots)" if t == "S" else ""
        n = ask_number(f"  How many {item_name(save, i)}{hint}? (1 - {MAX_STACK:,}): ", 1, MAX_STACK)
        if n is None:
            continue
        plan.items[i] = min(plan.items.get(i, 0) + n, MAX_STACK)
        say(f"  Added: {money(plan.items[i])} x {item_name(save, i)}")


def menu_ships(plan, save):
    stored = {k.get("ship") for k in save["kaamoShips"]}
    while True:
        say("\n  Ships you can own:")
        own = [i for i, _ in SHIPS if i not in NOT_OWNABLE_SHIPS]
        for i in own:
            mark = "  (already in Kaamo)" if i in stored else "  (you fly this one)" if i == save["ship"] else \
                   "  (picked)" if i in plan.ships else ""
            say(f"    {i:>3}  {SHIP_NAME[i]}{mark}")
        n = ask_number("  Ship number to add (B = back): ", 0, 63)
        if n is None:
            return
        if n in NOT_OWNABLE_SHIPS:
            say("  The game doesn't let players own that one.")
        elif n in stored or n in plan.ships:
            say("  The Kaamo Club holds one ship of each type, and that one is already there.")
        elif n == save["ship"]:
            say("  You are flying that ship. The club holds one of each type, so pick another.")
        else:
            plan.ships.append(n)
            say(f"  Added: {SHIP_NAME[n]}")


def menu_credits(plan, save):
    say(f"  You have {money(save['credits'])} credits now.")
    n = ask_number(f"  New total credits (0 - {MAX_CREDITS:,}, B = back): ", 0, MAX_CREDITS)
    if n is not None:
        plan.credits = n
        say(f"  Credits will be {money(n)}.")


def edit_loop(save, label):
    plan = Plan()
    while True:
        say(f"\n=== Editing {label} ===")
        say("  1. Set credits")
        say("  2. Add items (into the Kaamo Club storage)")
        say("  3. Add ships (parked in the Kaamo Club)")
        say("  4. Show what will change")
        say("  5. Clear all changes")
        say("  6. Save and finish")
        say("  0. Quit without saving")
        c = ask("Choose: ")
        if c == "1":
            menu_credits(plan, save)
        elif c == "2":
            menu_items(plan, save)
        elif c == "3":
            menu_ships(plan, save)
        elif c == "4":
            say("\n  " + "\n  ".join(plan.describe(save)))
        elif c == "5":
            plan = Plan()
            say("  Cleared.")
        elif c == "6":
            if plan.empty():
                say("  Nothing to save yet.")
                continue
            say("\n  This will change:\n  " + "\n  ".join(plan.describe(save)))
            if yes("  Write it?"):
                return plan
        elif c == "0":
            if plan.empty() or yes("  Throw away your changes?"):
                return None


# ---------------------------------------------------------------------------------------------------------------
# the arrow-key menu (plain Python: msvcrt on Windows, termios on Linux / Mac; ANSI codes for drawing)

TAB_ORDER = [("credits", "Credits"), ("P", "Primary"), ("S", "Secondary"), ("T", "Turret"), ("E", "Equipment"),
             ("C", "Commodity"), ("M", "Mod items"), ("ships", "Ships")]

# How the remake's own mod items are sorted into the tabs (others go to "Mod items")
KNOWN_MOD_TABS = {"gof2:khador_slipstream": ("E", "Khador drive")}


class Row:
    def __init__(self, kind, ident, name, info="", enabled=True, note=""):
        self.kind, self.ident, self.name, self.info, self.enabled, self.note = kind, ident, name, info, enabled, note


class Editor:
    """The whole interactive screen. handle(key) changes it, render(w, h) draws it, so it can be tested without a
    terminal. Keys are names ('up', 'enter', ...) or single characters."""

    def __init__(self, save, label):
        self.save, self.label, self.plan = save, label, Plan()
        self.mode = "edit"          # edit / confirm_save / confirm_quit
        self.message = ""
        unsaleable = set(save.get("unsaleable") or [])
        tabs = {k: [] for k, _ in TAB_ORDER}
        tabs["credits"].append(Row("credits", 0, "Credits", f"you have {money(save['credits'])} now"))
        for i, t, n, c in ITEMS:
            if i not in unsaleable:
                tabs[t].append(Row("item", i, n, c))
        for i, key in sorted(mod_items(save).items()):
            if i in unsaleable or i in ITEM_BY_ID:
                continue
            t, c = KNOWN_MOD_TABS.get(key, ("M", key))
            tabs[t].append(Row("item", i, item_name(save, i), c))
        for t in tabs.values():
            t.sort(key=lambda r: r.ident)
        stored = {k.get("ship") for k in save["kaamoShips"]}
        for i, n in SHIPS:
            if i in NOT_OWNABLE_SHIPS:
                continue
            note = "already in Kaamo" if i in stored else "you fly this one" if i == save["ship"] else ""
            tabs["ships"].append(Row("ship", i, n, "", enabled=not note, note=note))
        self.tabs = [(k, name, tabs[k]) for k, name in TAB_ORDER if tabs[k]]
        self.tab = 0
        self.cursor = [0] * len(self.tabs)
        self.scroll = [0] * len(self.tabs)
        self.page = 10

    # -- state helpers --------------------------------------------------------------------------------------

    def rows(self):
        return self.tabs[self.tab][2]

    def row(self):
        r = self.rows()
        return r[self.cursor[self.tab]] if r else None

    def value_text(self, r):
        if r.kind == "credits":
            return "" if self.plan.credits is None else str(self.plan.credits)
        if r.kind == "item":
            n = self.plan.items.get(r.ident, 0)
            return str(n) if n else ""
        return ""

    def set_value(self, r, text):
        if r.kind == "credits":
            if text == "":
                self.plan.credits = None
                return
            n = int(text)
            if n > MAX_CREDITS:
                n, self.message = MAX_CREDITS, f"The most is {money(MAX_CREDITS)} credits."
            self.plan.credits = n
        elif r.kind == "item":
            n = int(text) if text else 0
            if n > MAX_STACK:
                n, self.message = MAX_STACK, f"The most is {money(MAX_STACK)} per item."
            if n:
                self.plan.items[r.ident] = n
            else:
                self.plan.items.pop(r.ident, None)

    def move(self, d):
        n = len(self.rows())
        if n:
            self.cursor[self.tab] = max(0, min(n - 1, self.cursor[self.tab] + d))

    def counts(self):
        parts = []
        if self.plan.credits is not None:
            parts.append(f"credits {money(self.plan.credits)}")
        if self.plan.items:
            parts.append(f"{len(self.plan.items)} item type(s)")
        if self.plan.ships:
            parts.append(f"{len(self.plan.ships)} ship(s)")
        return ", ".join(parts) or "none yet"

    # -- keys -------------------------------------------------------------------------------------------------

    def handle(self, key):
        """Returns 'save' or 'quit' when the screen is done, else None."""
        self.message = ""
        if self.mode == "confirm_save":
            if key in ("y", "Y"):
                return "save"
            self.mode = "edit"
            return None
        if self.mode == "confirm_quit":
            if key in ("y", "Y"):
                return "quit"
            self.mode = "edit"
            return None

        r = self.row()
        if key in ("up", "down"):
            self.move(-1 if key == "up" else 1)
        elif key in ("pgup", "pgdn"):
            self.move(-self.page if key == "pgup" else self.page)
        elif key == "home":
            self.cursor[self.tab] = 0
        elif key == "end":
            self.cursor[self.tab] = max(0, len(self.rows()) - 1)
        elif key in ("right", "tab"):
            self.tab = (self.tab + 1) % len(self.tabs)
        elif key in ("left", "btab"):
            self.tab = (self.tab - 1) % len(self.tabs)
        elif r and len(key) == 1 and key.isdigit() and r.kind in ("credits", "item"):
            self.set_value(r, (self.value_text(r) + key).lstrip("0"))
        elif r and key == "backspace" and r.kind in ("credits", "item"):
            self.set_value(r, self.value_text(r)[:-1])
        elif r and key == "delete" and r.kind in ("credits", "item"):
            self.set_value(r, "")
        elif r and key in ("space", "enter") and r.kind == "ship":
            if not r.enabled:
                self.message = f"{r.name}: {r.note}. The Kaamo Club holds one of each type."
            elif r.ident in self.plan.ships:
                self.plan.ships.remove(r.ident)
            else:
                self.plan.ships.append(r.ident)
        elif r and key == "enter":
            self.move(1)
        elif key in ("s", "S"):
            if self.plan.empty():
                self.message = "Nothing to save yet."
            else:
                self.mode = "confirm_save"
        elif key in ("q", "Q", "esc"):
            if self.plan.empty():
                return "quit"
            self.mode = "confirm_quit"
        return None

    # -- drawing ----------------------------------------------------------------------------------------------

    def render(self, width, height):
        """The screen as (text, style) lines; style: '' normal, 'hi' highlighted, 'dim', 'bold'."""
        out = []
        add = lambda text, style="": out.append((text[:width - 1], style))
        add(f" GoF2 Remake Save Editor  -  {self.label}", "bold")
        add(f" {summary(self.save)}", "dim")
        bar = " "
        for i, (_, name, _) in enumerate(self.tabs):
            bar += f"[{name}] " if i == self.tab else f" {name}  "
        add(bar, "bold")
        add(" " + "-" * (width - 3))

        if self.mode in ("confirm_save", "confirm_quit"):
            if self.mode == "confirm_save":
                add(" This will change:", "bold")
                for line in self.plan.describe(self.save):
                    add("   " + line)
                add("")
                add(" Write it?  Y = yes, any other key = back", "bold")
            else:
                add(" Quit and throw away your changes?  Y = yes, any other key = back", "bold")
            while len(out) < height - 1:
                add("")
            return out

        kind = self.tabs[self.tab][0]
        footer = {
            "credits": " Type digits = new total   Backspace = erase   Del = no change",
            "ships": " Space / Enter = pick or unpick a ship",
        }.get(kind, " Type digits = amount to add   Backspace = erase   Del = clear")
        footer += "   Left/Right = tabs   S = save   Q = quit"
        list_h = max(3, height - len(out) - 4)
        self.page = max(1, list_h - 1)
        rows, cur = self.rows(), self.cursor[self.tab]
        top = self.scroll[self.tab]
        if cur < top:
            top = cur
        elif cur >= top + list_h:
            top = cur - list_h + 1
        self.scroll[self.tab] = top
        name_w = max(16, min(34, width - 40))
        for idx in range(top, min(len(rows), top + list_h)):
            r = rows[idx]
            sel = idx == cur
            if r.kind == "ship":
                box = "[x]" if r.ident in self.plan.ships else "[ ]" if r.enabled else " - "
                line = f" {box} {r.ident:>3}  {r.name:<{name_w}} {r.note}"
                style = "hi" if sel else "" if r.enabled else "dim"
            else:
                v = self.value_text(r)
                if r.kind == "credits":
                    box = f"[{money(int(v)) if v else ''}_]" if sel else money(int(v)) if v else "-"
                    line = f" {r.name:<12} {box:>22}   {r.info}{'' if v else ', no change'}"
                else:
                    shown = money(int(v)) if v else "0"
                    amount = f"[{shown}_]" if sel else shown
                    line = f" {r.ident:>4}  {r.name:<{name_w}} {r.info[:20]:<20} {amount:>10}"
                style = "hi" if sel else "bold" if v else ""
            add(line, style)
        while len(out) < height - 4:
            add("")
        add(f" Changes: {self.counts()}", "bold")
        add(self.message and " " + self.message or "", "bold")
        add(footer, "dim")
        return out[:height - 1]


class Terminal:
    """Raw key input and full-screen drawing for Windows and Linux / Mac."""

    def __enter__(self):
        self.win = platform.system() == "Windows"
        if self.win:
            import msvcrt
            self.msvcrt = msvcrt
            try:   # turn on ANSI drawing codes in the classic Windows console
                import ctypes
                k = ctypes.windll.kernel32
                h = k.GetStdHandle(-11)
                mode = ctypes.c_uint32()
                if k.GetConsoleMode(h, ctypes.byref(mode)):
                    k.SetConsoleMode(h, mode.value | 0x0004)
            except Exception:
                pass
        else:
            import termios
            import tty
            self.termios = termios
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        # own screen, cursor hidden, no line wrapping (a too-long line can then never scroll the screen)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l")
        sys.stdout.flush()
        return self

    def __exit__(self, *exc):
        sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        if not self.win:
            self.termios.tcsetattr(self.fd, self.termios.TCSADRAIN, self.old)

    def size(self):
        s = shutil.get_terminal_size((100, 30))
        return max(20, s.columns), max(10, s.lines)

    def draw(self, lines, width, height):
        """The whole screen from the top: every line cut to the width and erased to its end, nothing past the last
        row (so the screen never scrolls), then the rest of the screen cleared."""
        styles = {"": "", "hi": "\x1b[7m", "dim": "\x1b[2m", "bold": "\x1b[1m"}
        rows = [styles[style] + text[:width - 1] + "\x1b[0m\x1b[K" for text, style in lines[:height - 1]]
        sys.stdout.write("\x1b[H" + "\r\n".join(rows) + "\r\n\x1b[J")
        sys.stdout.flush()

    def run(self, screen):
        """Draws 'screen' and feeds it keys until it is done; redraws when the window changes size, too."""
        last = None
        dirty = True
        while True:
            size = self.size()
            if dirty or size != last:
                if size != last:
                    sys.stdout.write("\x1b[2J")   # a resize can leave old text behind
                self.draw(screen.render(*size), *size)
                last, dirty = size, False
            try:
                k = self.key(timeout=0.25)
            except KeyboardInterrupt:
                k = "esc"
            if k is None:
                continue
            dirty = True
            r = screen.handle(k)
            if r is not None:
                return r

    def key(self, timeout=None):
        """The next key's name, or None when 'timeout' seconds pass without one."""
        if self.win:
            if timeout is not None:
                import time
                end = time.monotonic() + timeout
                while not self.msvcrt.kbhit():
                    if time.monotonic() >= end:
                        return None
                    time.sleep(0.02)
            c = self.msvcrt.getwch()
            if c in ("\x00", "\xe0"):
                return {"H": "up", "P": "down", "K": "left", "M": "right", "I": "pgup", "Q": "pgdn",
                        "G": "home", "O": "end", "S": "delete", "\x0f": "btab"}.get(self.msvcrt.getwch(), "")
            return {"\r": "enter", "\x1b": "esc", "\x08": "backspace", "\t": "tab", " ": "space",
                    "\x03": "esc"}.get(c, c)
        import select
        if timeout is not None and not select.select([self.fd], [], [], timeout)[0]:
            return None
        c = os.read(self.fd, 1).decode("utf-8", "ignore")
        if c == "\x1b":
            seq = ""
            while select.select([self.fd], [], [], 0.03)[0]:
                seq += os.read(self.fd, 1).decode("utf-8", "ignore")
            return {"[A": "up", "[B": "down", "[D": "left", "[C": "right", "[5~": "pgup", "[6~": "pgdn",
                    "[H": "home", "[F": "end", "[1~": "home", "[4~": "end", "[3~": "delete", "[Z": "btab",
                    "OH": "home", "OF": "end"}.get(seq, "esc" if not seq else "")
        return {"\n": "enter", "\r": "enter", "\x7f": "backspace", "\x08": "backspace", "\t": "tab",
                " ": "space"}.get(c, c)


class Picker:
    """An arrow-key list: Up / Down to move, Enter to choose, Esc / Q to cancel. Testable like Editor."""

    def __init__(self, title, options, intro=()):
        self.title, self.options, self.intro = title, options, list(intro)
        self.cursor, self.scroll, self.page = 0, 0, 10

    def handle(self, key):
        """Returns the chosen index, -1 for cancelled, else None."""
        n = len(self.options)
        if key in ("up", "down"):
            self.cursor = max(0, min(n - 1, self.cursor + (-1 if key == "up" else 1)))
        elif key in ("pgup", "pgdn"):
            self.cursor = max(0, min(n - 1, self.cursor + (-self.page if key == "pgup" else self.page)))
        elif key == "home":
            self.cursor = 0
        elif key == "end":
            self.cursor = n - 1
        elif key in ("enter", "space"):
            return self.cursor
        elif len(key) == 1 and key.isdigit() and 1 <= int(key) <= min(n, 9):
            self.cursor = int(key) - 1
            return self.cursor
        elif key in ("esc", "q", "Q"):
            return -1
        return None

    def render(self, width, height):
        out = []
        add = lambda text, style="": out.append((text[:width - 1], style))
        add(f" GoF2 Remake Save Editor {TOOL_VERSION}", "bold")
        for line in self.intro:
            add(" " + line, "dim")
        add("")
        add(" " + self.title, "bold")
        add(" " + "-" * (width - 3))
        list_h = max(3, height - len(out) - 3)
        self.page = max(1, list_h - 1)
        if self.cursor < self.scroll:
            self.scroll = self.cursor
        elif self.cursor >= self.scroll + list_h:
            self.scroll = self.cursor - list_h + 1
        for i in range(self.scroll, min(len(self.options), self.scroll + list_h)):
            num = f"{i + 1}." if i < 9 else "  "
            add(f" {'>' if i == self.cursor else ' '} {num:<3} {self.options[i]}", "hi" if i == self.cursor else "")
        while len(out) < height - 2:
            add("")
        add(" Up/Down = move   Enter = choose   1-9 = choose that line   Esc/Q = cancel", "dim")
        return out[:height - 1]


def pick(title, options, intro=()):
    """The chosen option's index, or None when cancelled. Arrow keys when possible, else a typed number."""
    if not interactive_ok():
        for line in intro:
            say(line)
        say(title)
        for i, o in enumerate(options, 1):
            say(f"  {i:>2}. {o}")
        raw = ask("Choose a number: ")
        return int(raw) - 1 if raw.isdigit() and 1 <= int(raw) <= len(options) else None
    with Terminal() as term:
        r = term.run(Picker(title, options, intro))
    return None if r < 0 else r


def interactive_ok():
    return "--simple" not in sys.argv and sys.stdin.isatty() and sys.stdout.isatty()


def choose_changes(save, label):
    """The changes the player wants (a Plan), or None for none. The arrow-key screen when possible, else the
    typed menu (also with --simple)."""
    if not interactive_ok():
        return edit_loop(save, label)
    ed = Editor(save, label)
    with Terminal() as term:
        done = term.run(ed)
    return ed.plan if done == "save" else None


# ---------------------------------------------------------------------------------------------------------------
# writing

def dump(save):
    return json.dumps(save, indent=4, ensure_ascii=False)


def make_edit(plan, save):
    edited = apply(plan, save)
    problem = check_save(edited)
    if problem:
        raise RuntimeError("the edited save failed its check: " + problem)
    if not only_planned_changes(save, edited):
        raise RuntimeError("the edit touched more than it should have")
    text = dump(edited)
    if json.loads(text) != edited:
        raise RuntimeError("the edited save doesn't read back the same")
    return text


def write_atomic(path, text):
    tmp = path + ".editing"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    with open(tmp, encoding="utf-8") as f:
        if f.read() != text:
            raise RuntimeError("the written file doesn't match")
    os.replace(tmp, path)


def edit_slot_file(path):
    with open(path, encoding="utf-8-sig") as f:
        save = json.load(f)
    problem = check_save(save)
    if problem:
        say(f"Can't edit this save: {problem}")
        return
    plan = choose_changes(save, os.path.basename(path))
    if plan is None:
        say("Nothing was changed.")
        return
    if game_running():
        say("\nThe game is running. Close it completely first, or it may overwrite your edit. Nothing was changed.")
        return
    text = make_edit(plan, save)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    backup_dir = os.path.join(os.path.dirname(path), "EditorBackups", stamp)
    os.makedirs(backup_dir, exist_ok=True)
    backup = os.path.join(backup_dir, os.path.basename(path))
    shutil.copy2(path, backup)
    write_atomic(path, text)
    with open(path, encoding="utf-8") as f:
        if check_save(json.load(f)) is not None:
            shutil.copy2(backup, path)
            raise RuntimeError("the saved file failed its check after writing; the original was put back")
    say(f"\nDone. {os.path.basename(path)} is updated.")
    say(f"The original is backed up at:\n  {backup}")
    say("Start the game and load that slot.")


def edit_export_file(path):
    with open(path, encoding="utf-8-sig") as f:
        bundle = json.load(f)
    if bundle.get("format") != "gof2remake-saves" or bundle.get("formatVersion") != 1 or not bundle.get("slots"):
        say("This is not a save export this tool understands.")
        return
    saves = {}
    for sl in bundle["slots"]:
        s = json.loads(sl["json"])
        problem = check_save(s)
        if problem:
            say(f"Slot {sl['slot']}: {problem}. Stopping; nothing was changed.")
            return
        saves[sl["slot"]] = s
    keys = list(saves)
    options = [f"{'Auto-save' if k == 0 else 'Save ' + str(k)}: {summary(saves[k])}" for k in keys]
    options.append("All of them (the same changes to every slot)")
    choice = pick("Which save in this file do you want to edit?", options, [os.path.basename(path)])
    if choice is None:
        say("Nothing was changed.")
        return
    targets = keys if choice == len(keys) else [keys[choice]]
    plan = choose_changes(saves[targets[0]], "slot " + ", ".join(map(str, targets)))
    if plan is None:
        say("Nothing was changed.")
        return
    for sl in bundle["slots"]:
        if sl["slot"] in targets:
            sl["json"] = make_edit(plan, saves[sl["slot"]])
    root, ext = os.path.splitext(path)
    out = root + " EDITED" + ext
    n = 2
    while os.path.exists(out):
        out = f"{root} EDITED {n}{ext}"
        n += 1
    write_atomic(out, json.dumps(bundle, indent=4, ensure_ascii=False))
    say(f"\nDone. Your original file is untouched. The edited one is:\n  {out}")
    say("In the game's main menu: Options > Gameplay > import saves, and pick that file.")
    say("(Importing replaces all your save slots; the game keeps the old ones in Saves/BeforeImport.)")


# ---------------------------------------------------------------------------------------------------------------

def main():
    say(f"GoF2 Remake Save Editor {TOOL_VERSION}")
    say("Gives credits, items and ships to a single-player save. Close the game before you start.\n")
    running = game_running()
    if running:
        say("The game is running. Please close it completely and start this tool again.")
        ask("Press Enter to exit.")
        return
    if running is None:
        say("(Couldn't check whether the game is running. Please make sure it is closed.)\n")

    args = [a for a in sys.argv[1:] if a != "--simple"]
    if args:
        target = args[0]
    else:
        saves_dir = os.path.join(default_data_folder(), "Saves")
        slots = sorted(glob.glob(os.path.join(saves_dir, "slot_*.json")))
        options = []
        for p in slots:
            try:
                with open(p, encoding="utf-8-sig") as f:
                    info = summary(json.load(f))
            except Exception:
                info = "(can't be read)"
            name = os.path.basename(p)
            num = name[5:-5]
            label = ("Auto-save" if int(num) == 0 else f"Save {int(num)}") if num.isdigit() else name
            options.append(f"{label}: {info}")
        options.append("Another file: type or paste the path of a save or an exported .gof2saves file")
        intro = [f"Your saves: {saves_dir}" if slots else f"No saves found in {saves_dir}",
                 "Tip: the safest way is to export your saves in the game first and pick that file."]
        choice = pick("What do you want to edit?", options, intro)
        if choice is None:
            say("Nothing was changed.")
            return
        target = slots[choice] if choice < len(slots) else ask("Path of the file: ").strip('"')
    target = os.path.expanduser(target.strip('"'))
    if not os.path.isfile(target):
        say(f"There is no file at: {target}")
        return
    try:
        if target.lower().endswith(".gof2saves"):
            edit_export_file(target)
        else:
            edit_slot_file(target)
    except json.JSONDecodeError:
        say("That file isn't readable as a save (it may be damaged). Nothing was changed.")
    except Exception as e:
        say(f"Stopped: {e}. Nothing was changed.")


if __name__ == "__main__":
    main()
    if not [a for a in sys.argv[1:] if a != "--simple"] and sys.stdin.isatty():
        ask("\nPress Enter to close.")

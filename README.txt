GoF2 Remake Save Editor
=======================

Gives you credits, items and ships in a single-player save of the
Galaxy on Fire 2 Unity Remake. You pick which save, and how much of what.

  - Credits go to your wallet (up to 1 trillion).
  - Items and ships go into the Kaamo Club storage, in the Shima system.
    The tool unlocks the Kaamo Club for you if you don't own it yet.


WHAT YOU NEED
-------------
Python 3.8 or newer (free): https://www.python.org/downloads/
While installing it on Windows, tick "Add python.exe to PATH".


HOW TO USE IT (the safest way: through the game's export)
---------------------------------------------------------
1. In the game's main menu: Options > Gameplay > export saves.
   This makes a .gof2saves file with all your save slots.
2. Close the game completely.
3. Windows: double-click "Run Save Editor.bat".
   Linux / Mac: open a terminal in this folder and run
       sh run_save_editor.sh
4. A list appears. Up/Down to move, Enter to choose (or press the line's
   number). Choose "Another file" at the bottom, then paste the full path
   of the .gof2saves file and press Enter.
5. Pick a save from the next list, or "All of them".
6. Use the menu. It has tabs along the top:
     Credits, Primary, Secondary, Turret, Equipment, Commodity, Ships

     Left / Right (or Tab)   switch tabs
     Up / Down               move the highlight
     PgUp / PgDn, Home/End   jump through long lists
     Type digits             set the amount on the highlighted line
                             (on the Credits tab: your new total)
     Backspace               erase the last digit
     Del                     clear the line
     Space or Enter          on the Ships tab: pick or unpick a ship
     S                       review your changes, then Y to write them
     Q or Esc                quit (asks first if you made changes)

   Lines you changed show in bold, and the bottom of the screen counts
   your changes.
   If the arrow keys don't work in your window, start the tool with
   --simple for the older typed menu.
7. The tool writes a NEW file next to yours, ending in "EDITED".
   Your original export is never changed.
8. Start the game: Options > Gameplay > import saves, pick the EDITED file.
   The game checks the file first and refuses it if anything is wrong.
   If it accepts it, it keeps your old saves in Saves\BeforeImport.


QUICKER WAY: EDIT A SAVE SLOT DIRECTLY
--------------------------------------
Close the game, run the tool, and pick one of your saves from the first
list (they are listed by slot, with credits, ship and play time). Before it changes anything, the tool copies that save into
Saves\EditorBackups\<date and time>\. To undo, copy that file back.


GOOD TO KNOW
------------
- Close the game first. The tool refuses to run while the game is open,
  because the game would overwrite your changes on its next save.
- For missiles, mines and other secondaries, the amount is the number of
  shots.
- The Kaamo Club holds one ship of each type. The tool won't add a ship
  type that is already there, or the ship you are flying right now.
- Story items the game marked as "can't be sold" are left out, because the
  Kaamo storage doesn't accept them.
- Single player only. It does not touch multiplayer profiles.
- Made for save version 18. A save from a newer game version is refused
  without changes. Get a newer copy of the tool instead.
- If you use the game's "Save folder" sync (Google Drive, Syncthing...),
  the edited save is copied there the next time you start the game.

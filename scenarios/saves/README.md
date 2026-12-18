# scenarios/saves

Save-folder fixtures for replay scenarios that start from a save. A scenario
whose header says `# saves: load` is run with `--load <this folder>`:

    python3 tools/oracle.py replay compare scenarios/store.txt \
        --load "scenarios/saves/000000004-Docks Save"
    python3 tools/rig/replay.py compare --run /data/replay-runs/store \
        --scenario scenarios/store.txt \
        --load "scenarios/saves/000000004-Docks Save"

(oracle.py copies the folder into the game copy's `mpsave` under its own
name, so it is the load screen's first slot; see tools/oracle.py's saves
section.)

| folder | bytes (files) | made by | content |
|--------|---------------|---------|---------|
| `000000004-Docks Save` | 5 files, 68 KB | `scenarios/pending/store_fixture.txt`, recorded on marvin (seed 1, `store14-fixture`) from `# saves: empty` | Probe, level-1 Moon Elf fighter, in The Weeping Widow (AR1104) common room at (600,410); `Dock_Goblin_Quest` and `Know_Guthe_Trade` = 1; 50036 party gold; five 00POTN01 potions, spare 00STAF02 quarterstaff, two 00HBGA01/00HBGA02 bags; world map shows AR1003/AR1104 visited. |

`000000004-Docks Save` is the fixture for the #219 store scenarios
(`scenarios/store.txt`, `scenarios/store_tail.txt`). The producer creates the character as `save_load.txt` does, ends the opening dialog, sets the globals and items from the cheat console (the globals gate Gohar's and Guthewulfe's store replies), moves to AR1104 with `MOVETOAREA`, uses the `HANS` console command to step out of the locked back store into the common room, and saves into the save screen's empty slot. The committed save folder is the original engine's own output from recording the producer on marvin (run `store14-fixture`, seed 1); its `ICEWIND2.GAM`/`.SAV`/bitmaps are that run's files. Run the producer headless or on the rig with `# saves: empty`; it is not part of the suites.

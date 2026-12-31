# Contributing to iwd2r

Thanks for wanting to help. iwd2r rebuilds Icewind Dale II's engine from the original program, so that the game runs on today's systems exactly as it always did, with better graphics as an option.

**One rule stands above the others: the original `iwd2.exe` decides.** If our game does something different, ours is wrong, even when ours seems better. Missing is better than guessed.

You don't need to be a programmer to help, and you may use AI tools ([the rules for that](#using-ai)).

## Pick something

| You can... | A good start | What you need |
|---|---|---|
| **Play** | Play iwd2r and [report what goes wrong](#report-a-bug). Hours past the first chapter are worth the most. | The game |
| **Try your mods** | Which popular IWD2 mods work? ([T17](docs/TODO.md#compatibility-and-robustness)) | The game, the mods |
| **Read another language** | Does your French, German, Spanish... copy run and show its text correctly? ([T18](docs/TODO.md#compatibility-and-robustness)) | That copy |
| **Make art** | Sharper maps, creatures and portraits, in the separate [HD pack](https://github.com/thierbig/iwd2r-hd-pack) repository | See its README |
| **Write a little code** | Record a scene in the original and replay it in ours ([T3](docs/TODO.md#engine-verification-project-3-the-bulk-of-the-work)) | The game, Windows with WSL |
| **Read x86, or learn to** | Prove a function against the original ([how](#prove-a-function)) | The game, Windows with WSL |

The full list of open work is [docs/TODO.md](docs/TODO.md).

**Before you start, say so.** Comment on the item's issue, or [open one](https://github.com/thierbig/iwd2r/issues/new) titled `Claim: T17` (the item's number). We answer there, and nobody does the same work twice. Say so too if you stop. If you don't know where to begin, open an issue with what you like doing and we'll suggest something.

Not wanted: multiplayer ([it was removed for good](docs/adr/0002-single-player-only.md)), and changes to the original's rules or balance.

## Set up

You need your own copy of Icewind Dale II, patch 2.01 ([GOG](https://www.gog.com/en/game/icewind_dale_2) sells it), without mods. iwd2r never contains game files.

1. Install the build tools for your system, listed under [Build](docs/building.md#build).
2. Get the code, build it and run its tests:

   ```
   git clone https://github.com/thierbig/iwd2r
   cd iwd2r
   cmake --preset linux-gcc
   cmake --build --preset linux-gcc
   ctest --preset linux-gcc
   ```

   On Windows use `windows-msvc-x64` in place of `linux-gcc`, on a Mac `macos-clang`. Tests that need the game are skipped until you set `IWD2_DATA` to its folder.
3. Play it:

   ```
   IWD2_DATA="/path/to/Icewind Dale II" ./build/linux-gcc/iwd2r
   ```

   [docs/building.md](docs/building.md#run) has the Windows form and the best-looking settings.

Keep a backup of your saved games. iwd2r writes into the game folder you give it.

## Report a bug

Look through the [open issues](https://github.com/thierbig/iwd2r/issues) first, then open one with:

- **What happened**, and what you expected. If you can, check whether the original does the same: if it does, it isn't a bug here.
- **How to get there**: the area, what you clicked, and whether it happens every time.
- **Your saved game** from just before, zipped, if there is one (its folder in `mpsave`).
- **What the game printed** in the terminal, from the start to the end.
- Your system, your screen size, and the commit (`git rev-parse --short HEAD`).
- A screenshot if it is something you can see.

Never attach the game's own files.

## Prove a function

Most of the engine is written. The work now is showing that each function does what the original does, and fixing it when it doesn't. That is where most bugs are found.

Reading the original (steps 1 to 3) works on Linux or WSL. Running both side by side (step 4) also needs Windows, with WSL and Visual Studio 2022, because it uses our 32-bit Windows build. Without Windows, do steps 1 to 3 and ask us to run the rest.

Set up once. The game's `iwd2.exe` must be the untouched 2.01 one:

```
tools/ghidra/setup.sh
python3 tools/ghidra/make_project.py --exe "/path/to/Icewind Dale II/iwd2.exe"
python3 -I tools/ghidra/export_callgraph.py
tools/parity/setup.sh
tools/emu/setup.sh
```

The first one installs Ghidra, a program that takes programs apart. It needs Java 21 and tells you if that is missing. If a step fails, open an issue with what it printed. [docs/maintaining.md](docs/maintaining.md#what-you-need) has the details.

Every function carries its address in the original as a comment, such as `// 0x5D1100`. That address is its name in all the tools.

1. **Choose one and claim it.** This lists the functions nobody has run against the original yet:

   ```
   grep -l "^kind: read-only" docs/evidence/*.md
   ```

2. **Read the original.** This prints its instructions, with the names we know:

   ```
   ~/.local/share/iwd2r/parity-venv/bin/python -I tools/parity/annotate.py 0x5D1100
   ```

3. **Compare it with ours**, branch by branch: conditions, constants, signs, the order of arguments, loop ends.
4. **Run both on the same inputs.** A test case is a small file in `tools/emu/cases/`; copy one from a similar function. Commit your work first, since the build takes only what is committed.

   ```
   python3 tools/oracle.py emu 0x5D1100 --build
   ```

   `EQUAL` means both did the same. `DIFF` shows where they part.
5. **If ours is wrong, fix ours.** Commit the fix, then record the proof:

   ```
   python3 tools/oracle.py emu 0x5D1100 --build --write-evidence
   ```

   Keep a case that was `DIFF` before the fix, so the bug can't come back.

A function that resists after an honest try is still a result: write down what stopped you.

## Send your change

1. Work on a branch of your fork. One subject per pull request; small ones land sooner.
2. Run the checks:

   ```
   python3 -I tools/gen_map.py
   tools/gates.sh --base origin/main
   ```

   The first updates a generated map of the code. The second builds and tests everything; on a fast PC it takes about 20 minutes, less for a change to documents only. Steps that need the game or Windows are skipped when you don't have them, and we run them for you.
3. Open the pull request against `main`. Say what changed, what a player would notice, and how you know it is right.

We review every change to the engine line by line against the original. Expect questions; they are about the code, not about you.

**What an engine change (`src/`) needs:**

- **Proof.** Each changed function with an address needs its file in `docs/evidence/` ([format](docs/evidence/README.md)). The checks refuse the change without it.
- **The addresses that show it**, in the commit message: "the original compares with 5, not 4 (0x5D1174)".
- **The fix and nothing else.** No renaming, reformatting or tidying along the way.
- **Safe code.** Copy what the original does, never its memory errors: keep our null checks, bounds checks and starting values.
- **A comment starting with `DEVIATION:`** wherever ours differs on purpose.

New code outside `src/` follows `.clang-format`; the checks tell you when it doesn't.

## Using AI

Much of iwd2r is written with AI, so you're welcome to use it. The same rules hold:

- **You answer for the result.** Read it before you send it, and be ready to explain it.
- **Proof counts, not confidence.** AI writes engine code that looks right and is subtly wrong. Run it against the original. Use a strong model for engine code; keep weaker ones to tests, documents and reports.
- **Point it at this file** and at [docs/TODO.md](docs/TODO.md) first. One item per person or agent at a time.

## What must stay out

- **Game files**: no art, sound, text, maps, saves or parts of `iwd2.exe`. Upscaled art goes to the HD pack's repository.
- **Code from elsewhere**, unless its licence allows it and you name the source. Tell us first. Other rebuilds of this engine are good hints, but the original has to confirm what you take from them.
- **Keys, passwords and personal data.**

Your contribution comes under the repository's licence, the [Sustainable Use License](LICENSE.md). We credit contributors in the [README](README.md#credits).

## Going further

- [docs/TODO.md](docs/TODO.md): open work
- [docs/verification.md](docs/verification.md): how each checking tool works
- [docs/deviations.md](docs/deviations.md): where iwd2r differs on purpose
- [docs/hd-plan.md](docs/hd-plan.md): the graphics plan
- [docs/maintaining.md](docs/maintaining.md): the full pipeline, for maintainers

Questions? [Open an issue](https://github.com/thierbig/iwd2r/issues/new). There are no silly ones.

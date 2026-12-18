#!/usr/bin/env python3
"""Triage of the exe patch sites in IWD2EE's IEex Lua (phase P0 of the
IWD2EE plan).

One row per site where the Lua changes the exe's code: every hook call and
IEex_WriteAssembly with an exe address (a literal, a local holding a literal,
or each address of an `ipairs({...})` loop around the call), and every
IEex_WriteByte/Word/Dword into the exe's code section. For each site: the
containing exe function (Ghidra export), the iwd2r function that carries that
address's `// 0xADDR` marker, whether it is in Bart's lane, and a verdict with
the phase it belongs to. Verdicts come from RULES below (per Lua file and line
range, read off the Lua's own comments and code); `inferred=yes` marks the ones
that rest on judgement rather than on what the Lua says.

    python3 -I tools/ieex/site_triage.py [--iwd2ee DIR] [--exports DIR]
        [--out docs/ieex/site-triage.tsv]

Reads the original IWD2EE checkout (default ~/.local/share/iwd2r/refs/IWD2EE,
commit 60de546), so the line numbers are the originals'; mod/iwd2ee holds the
same files byte for byte (mod/iwd2ee/MANIFEST.tsv). Prints the counts that
docs/ieex/site-triage.md quotes.
"""
import argparse
import bisect
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import lualex  # noqa: E402

HOME = os.path.expanduser('~')
TEXT_LO, TEXT_HI = 0x401000, 0x8468F1

HOOK_FUNCS = {
    'IEex_WriteAssembly', 'IEex_HookBeforeCall', 'IEex_HookAfterCall',
    'IEex_HookBeforeAndAfterCall', 'IEex_HookReturnNOPs', 'IEex_HookRestore',
    'IEex_HookAfterRestore', 'IEex_AttemptHook',
    'IEex_HookReplaceFunctionMaintainOriginal', 'IEex_HookJump',
    'IEex_HookJumpOnFail', 'IEex_HookJumpOnSuccess', 'IEex_HookJumpAutoFail',
    'IEex_HookJumpNoReturn', 'IEex_HookJumpToAutoReturn',
    'IEex_HookChangeRel32', 'IEex_HookChangeRel32Auto',
    'IEex_HookChangeRel32AutoReturn',
}
POKE_FUNCS = {'IEex_WriteDword', 'IEex_WriteWord', 'IEex_WriteByte'}
# The hook library itself: its `address` parameters are not sites.
LIBRARY_FILES = {'IEex_Common_State.lua'}
SKIP_FILES = {'IEex_Trace.lua'}  # generated debug tracer, not loaded by default

# Rule 3 of the agent rules: Bart's lane, by class prefix, plus the MP screen.
BART = ('CGameSprite', 'CGameEffect', 'IcewindCGameEffect', 'CPersistantEffect',
        'CScreen', 'CUIControl', 'CInfButtonArray', 'CButtonArray_', 'CRuleTables',
        'CDerivedStats', 'CInfGame', 'CAIObjectType', 'CItem', 'CStore', 'CTimerWorld')
MP_LO, MP_HI = 0x640000, 0x652E50

N, NN, F = 'NEEDED', 'NOT-NEEDED', 'IWD2R-FEATURE'
# (file, first line, last line, verdict, phase, inferred, why). First match wins.
# Lines are those of the Lua at 60de546. Phases follow the plan: P1 tolerate
# data, P2 runtime, P3 effects and creatures, P4 rules and scripts, P5 UI as
# native features, never.
RULES = [
    # -- the optional rules modules (install-dependent, see IEex_INI.lua) --
    ('EX_FAVCL.LUA', 1, 99, N, 'P4', 'no', 'rules option "no favored class" (off by default; the file is MindChild\'s and not imported): an iwd2r switch'),
    ('EX_LVADJ.LUA', 1, 99, N, 'P4', 'no', 'rules option "no level adjustment" (enabled by the no_ecl components; MindChild\'s file, not imported): an iwd2r switch'),
    ('EX_SKLPT.LUA', 1, 99, N, 'P4', 'no', 'rules option: skill points saved for the next level (enabled by default in IEex_INI.lua; MindChild\'s file, not imported)'),
    ('EX_XPCAP.lua', 1, 99, N, 'P4', 'no', 'rules option: level and XP cap (xp_cap_40/50 components): constants in CRuleTables and the character screen'),
    # -- actions and triggers --
    ('IEex_Action_Patch.lua', 1, 999, N, 'P4', 'yes', 'script actions: IEex_Lua (326) and the action definitions; string parameters keep their whitespace and closing parens'),
    ('IEex_Trigger_Patch.lua', 1, 999, N, 'P4', 'no', 'script trigger IEex_LuaTrigger (0x40F9), used 455 times in IWD2EE\'s scripts'),
    # -- core --
    ('IEex_Core_Patch.lua', 130, 260, N, 'P2', 'no', 'runtime bootstrap: create the async Lua state, run IEex_Async.lua, sync tick'),
    ('IEex_Core_Patch.lua', 261, 390, NN, 'never', 'no', 'exe assertion and crash reporting; iwd2r has its own'),
    ('IEex_Core_Patch.lua', 391, 460, N, 'P2', 'no', 'runtime bootstrap: startup stages 0-2 (resource indexing)'),
    ('IEex_Core_Patch.lua', 461, 495, N, 'P4', 'yes', 'level-up with a non-player animation must not crash (IWD2EE NPCs)'),
    ('IEex_Core_Patch.lua', 496, 522, N, 'P2', 'no', 'debug console runs Lua: the P2 test entry point (IEex_GetActorName from the console)'),
    ('IEex_Core_Patch.lua', 523, 590, N, 'P3', 'no', 'feats apply their spells when taken (IEex_Extern_FeatHook)'),
    ('IEex_Core_Patch.lua', 591, 625, N, 'P3', 'no', 'unequipping an item runs the opcode OnRemove functions'),
    ('IEex_Core_Patch.lua', 626, 696, N, 'P4', 'no', 'spell writability follows scroll usability'),
    ('IEex_Core_Patch.lua', 697, 740, N, 'P3', 'no', 'SPECIAL_1 and TEAM scripts persist'),
    ('IEex_Core_Patch.lua', 741, 900, N, 'P4', 'no', 'races (names, favoured class, out-of-range races levelling up) and NPC JoinParty/LeaveParty'),
    ('IEex_Core_Patch.lua', 950, 960, NN, 'never', 'yes', 'cheat keys on by default when cheats are enabled: a debug convenience'),
    ('IEex_Core_Patch.lua', 961, 975, F, 'never', 'no', 'load-screen hint text at widescreen resolutions: iwd2r centres the 800x600 UI'),
    ('IEex_Core_Patch.lua', 976, 1100, N, 'P4', 'yes', 'inventory must not crash on a non-standard character animation'),
    ('IEex_Core_State.lua', 770, 830, N, 'P4', 'no', 'feats in character generation and level-up (extended feat table)'),
    ('IEex_Core_State.lua', 831, 1028, N, 'P3', 'no', 'feats on the creature: extended feat count table, Lua getters/setters/requirements, the 26 max-count asserts disabled'),
    ('IEex_Core_State.lua', 1029, 1035, N, 'P4', 'no', 'level-up summon popup reads the extended feat table'),
    ('IEex_Core_State.lua', 1036, 1050, N, 'P3', 'no', 'more than 16 skills in SKILLS.2DA'),
    # -- creatures, effects, projectiles --
    ('IEex_Creature_Patch.lua', 1, 999, N, 'P3', 'no', 'creature lifecycle, derived stats, effect lists, item usability, actionbar (P3 in the plan)'),
    ('IEex_Opcode_Patch.lua', 560, 999, N, 'P1', 'no', 'opcodes 500-502 enter at the DecodeEffect default case: inert in P1, live in P3'),
    ('IEex_Opcode_Patch.lua', 1, 559, N, 'P3', 'no', 'opcode behaviour: weapon damage metadata, regenerated effects, DAMAGEBONUS cap, screen effects, summon limit'),
    ('IEex_Projectile_Patch.lua', 155, 999, N, 'P4', 'no', 'negative coordinates must not index out of bounds; iwd2r\'s GetLOSCost has the same hole (see site-triage.md)'),
    ('IEex_Projectile_Patch.lua', 1, 154, N, 'P4', 'no', 'projectile decode and effects added to projectiles'),
    ('IEex_MiscFixes_Patch.lua', 1, 999, N, 'P4', 'no', 'bought store items keep their identified state'),
    # -- UI: native features in P5, or already in iwd2r --
    ('IEex_Gui_Patch.lua', 1, 120, N, 'P5', 'yes', 'IEex\'s custom UI controls and panels (quickloot, options): rebuilt natively'),
    ('IEex_Gui_Patch.lua', 121, 470, N, 'P5', 'no', 'quickloot and container highlight: rebuilt natively'),
    ('IEex_Gui_Patch.lua', 471, 550, N, 'P5', 'yes', 'record-screen descriptions: rebuilt natively'),
    ('IEex_Gui_Patch.lua', 551, 605, N, 'P5', 'no', 'dialog without cooldown, Space continues, options ESC: small native features'),
    ('IEex_Gui_Patch.lua', 606, 770, F, 'never', 'yes', 'world viewport under the GUI at widescreen; iwd2r lays the world view out natively'),
    ('IEex_Gui_Patch.lua', 771, 830, N, 'P5', 'yes', 'actionbar state, right-click and ESC handling for IEex\'s UI: rebuilt natively'),
    ('IEex_Gui_Patch.lua', 831, 895, F, 'never', 'no', 'resolution, widescreen GUI (GUIW10) and its constants: iwd2r Resolution/Scale'),
    ('IEex_Gui_Patch.lua', 896, 902, NN, 'never', 'yes', 'DirectDraw cursor drawn outside buffer flips; iwd2r presents its own frames'),
    ('IEex_Gui_Patch.lua', 903, 918, NN, 'never', 'yes', 'IEex debug console open/close notifications'),
    ('IEex_Gui_Patch.lua', 919, 948, F, 'never', 'yes', 'blank back buffer and load screen at widescreen: iwd2r\'s presenter'),
    ('IEex_Gui_Patch.lua', 949, 954, N, 'P5', 'no', 'Tab always forces tooltips: small native feature'),
    ('IEex_Gui_Patch.lua', 955, 970, N, 'P5', 'yes', 'no gamma correction on the main-screen MOS (new menu art)'),
    ('IEex_Gui_Patch.lua', 971, 1000, NN, 'never', 'yes', 'lock around the spellbook popup stack against the second thread; a source port synchronises in its own code'),
    ('IEex_Gui_Patch.lua', 1001, 1030, F, 'never', 'yes', 'dialog auto-scroll at widescreen'),
    ('IEex_Gui_Patch.lua', 1031, 1072, F, 'never', 'yes', 'panel coordinates read signed, for panels placed by the widescreen layout'),
    ('IEex_Gui_Patch.lua', 1073, 1150, N, 'P5', 'no', 'tooltips refresh instead of dying: small native feature'),
    ('IEex_Gui_Patch.lua', 1151, 1215, N, 'P5', 'no', 'green overlay on scrolls the character can learn: small native feature'),
    ('IEex_Gui_Patch.lua', 1216, 1228, N, 'P4', 'no', 'elves can be raised by stores'),
    ('IEex_Gui_Patch.lua', 1229, 1240, NN, 'never', 'yes', 'chargen animation preview speed under the uncapped frame rate'),
    ('IEex_Gui_Patch.lua', 1241, 1262, N, 'P5', 'no', 'key bindings screen and tooltips handed to IEexHelper\'s C++: rebuilt natively'),
    ('IEex_Gui_Patch.lua', 1263, 1400, N, 'P4', 'no', 'spontaneous casting'),
    ('IEex_Gui_State.lua', 1480, 1495, F, 'never', 'yes', 'dialog auto-scroll range at widescreen'),
    ('IEex_Gui_State.lua', 1530, 1550, F, 'never', 'no', 'screens without the common panels (widescreen GUI)'),
    ('IEex_Key_Patch.lua', 150, 200, N, 'P5', 'no', 'key bindings and buff automation: input check hooks, rebuilt natively'),
    ('IEex_Key_Patch.lua', 201, 205, F, 'never', 'yes', 'window-edge scrolling in windowed mode'),
    ('IEex_Key_Patch.lua', 206, 215, NN, 'never', 'no', 'fullscreen minimise under DirectDraw'),
    ('IEex_Key_Patch.lua', 216, 330, F, 'never', 'yes', 'viewport scrolling and auto-scroll at widescreen'),
    ('IEex_Key_Patch.lua', 331, 375, NN, 'never', 'no', 'window creation, GetAsyncKeyState and GetCursorPos wrappers: iwd2r\'s platform input'),
    ('IEex_Key_Patch.lua', 376, 999, N, 'P5', 'no', 'hardcoded world-screen keys can be suppressed (key bindings)'),
    ('IEex_LoadTimes_Patch.lua', 1, 14, NN, 'never', 'no', 'faster sscanf in the C runtime'),
    ('IEex_LoadTimes_Patch.lua', 15, 999, F, 'never', 'yes', 'load times: redundant progress-bar redraws, sleeps and script reloads removed'),
    ('IEex_Render_Patch.lua', 1, 30, NN, 'never', 'no', 'after DirectDrawCreate (cnc-ddraw / WineD3D)'),
    ('IEex_Render_Patch.lua', 31, 84, N, 'P5', 'no', 'non-flickering fog of war: renderer work'),
    ('IEex_Render_Patch.lua', 85, 100, N, 'P4', 'yes', 'dithered sprite effect at large posZ must not crash: a clip fix iwd2r needs in its own code'),
    ('IEex_Render_Patch.lua', 101, 260, NN, 'never', 'no', 'cnc-ddraw window mode and options screen'),
    ('IEex_Render_Patch.lua', 261, 999, N, 'P5', 'no', 'container highlight: renderer work'),
    ('IEex_Render_State.lua', 1, 999, NN, 'never', 'no', 'patches GOG\'s WineD3D DLL for logging (not an exe address)'),
    ('IEex_Sound_Patch.lua', 1, 999, NN, 'never', 'yes', 'sound-system crash workarounds (uninitialised members, IEexHelper\'s sound hook); iwd2r initialises its own'),
    ('IEex_Debug_Patch.lua', 1, 999, NN, 'never', 'no', 'debug options (compress time, stutter, invalidation logs)'),
    ('IEex_Dev_State.lua', 1, 999, NN, 'never', 'no', 'developer assert replacement'),
    ('IEex_Resource_State.lua', 1, 999, NN, 'never', 'no', 'developer dump of CRes vtables'),
    ('IEex_UncapFPS_Patch.lua', 165, 190, F, 'never', 'yes', 'scrolling moved to Lua under the uncapped frame rate'),
    ('IEex_UncapFPS_Patch.lua', 1, 999, NN, 'never', 'no', 'uncapped frame rate: replaced thread loops, sync-thread signals, smooth cursor, the freezes that follow'),
]

# The site's purpose where the Lua has no comment for it (read off the code).
WHAT = {
    ('EX_XPCAP.lua', 6): 'level cap constant (level_cap) in CRuleTables::GetNextLevel',
    ('EX_XPCAP.lua', 7): 'level cap constant (level_cap) in CRuleTables::GetNextLevel',
    ('EX_XPCAP.lua', 8): 'level cap constant (level_cap) on the character screen',
    ('EX_XPCAP.lua', 9): 'XP cap constant (xp_cap) in CRuleTables::GetXPCap',
    ('IEex_Opcode_Patch.lua', 406): 'summon limit check through Lua',
    ('IEex_Opcode_Patch.lua', 475): 'summon counted against the Lua limit',
    ('IEex_Trigger_Patch.lua', 41): 'trigger 0x40F9 IEex_LuaTrigger evaluates its string as Lua (CGameAIBase::EvaluateStatusTrigger)',
    ('IEex_Dev_State.lua', 65): 'IEex_Dev_DumpControlVFTables: assert handler swapped while dumping',
    ('IEex_Dev_State.lua', 174): 'developer resource check: assert handler swapped while running',
    ('IEex_Gui_Patch.lua', 1209): 'icon rendering through IEexHelper, for the green overlay on learnable scrolls',
    ('IEex_Render_State.lua', 10): 'WineD3D logging patch inside GOG\'s wined3d.dll (address 0x6FEC1F6F is in that DLL, not iwd2.exe)',
}
for _a in range(145, 153):
    WHAT[('IEex_Projectile_Patch.lua', _a)] = 'call redirected to the hook that runs OnAddEffectToProjectile (effects added to a projectile)'

# Functions the Ghidra export does not define, read off the exe by hand: start,
# end (exclusive, approximate) and the name iwd2r's headers give the slot.
GAP_FUNCS = [
    (0x533F40, 0x534140, 'CProjectileFollowUp::Fire (vtable slot 0x6C, src/CProjectileBAM.h:457; not ported)'),
    (0x580E10, 0x581060, 'CProjectile851554::OnArrival (vtable slot 0x70, src/CProjectileSingleTarget.h:379; not ported; body continues past the ret at 0x580ECA)'),
]


def read_funcs(exports):
    funcs = []
    for line in open(os.path.join(exports, 'functions.tsv'), encoding='utf-8', errors='replace'):
        p = line.rstrip('\n').split('\t')
        try:
            funcs.append((int(p[0], 16), p[1], int(p[2])))
        except (ValueError, IndexError):
            continue
    funcs.sort()
    return funcs


def containing(funcs, starts, addr):
    i = bisect.bisect_right(starts, addr) - 1
    if i >= 0 and funcs[i][0] <= addr < funcs[i][0] + max(funcs[i][2], 1):
        return funcs[i]
    return None


def src_markers():
    """{addr: (file:line, function name)} for standalone `// 0xADDR` lines."""
    marker = re.compile(r'^\s*//\s*0x([0-9A-Fa-f]{6})\s*$')
    name = re.compile(r'((?:[A-Za-z_]\w*::)*operator\s*[^\s(]+|(?:[A-Za-z_]\w*::)*~?[A-Za-z_]\w*)\s*\(')
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, 'src', '**', '*.*'), recursive=True)):
        if not path.endswith(('.cpp', '.h')):
            continue
        rel = os.path.relpath(path, ROOT)
        lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
        for ln, line in enumerate(lines, 1):
            m = marker.match(line)
            if not m:
                continue
            a = int(m.group(1), 16)
            if a in out:
                continue
            sig = ''
            for j in range(ln, min(ln + 60, len(lines))):
                t = lines[j].strip()
                if t and not t.startswith('//'):
                    sig = t
                    break
            mm = name.search(sig)
            out[a] = (f'{rel}:{ln}', mm.group(1).replace(' ', '') if mm else '')
    return out


def close_of(ts, i):
    """Index of the token closing the parenthesis at ts[i]."""
    depth = 0
    for j in range(i, len(ts)):
        if ts[j][0] == 'op' and ts[j][1] == '(':
            depth += 1
        elif ts[j][0] == 'op' and ts[j][1] == ')':
            depth -= 1
            if depth == 0:
                return j
    return len(ts) - 1


def callees(ts, i):
    """The Lua externs and IEexHelper exports named inside the call at ts[i]."""
    found = set()
    for k, v, _ in ts[i + 1:close_of(ts, i + 1) + 1]:
        if k in ('string', 'name'):
            found |= set(re.findall(r'IEex_Extern_(\w+)', v))
            found |= set(re.findall(r'>(IEex_Helper_\w+)', v))
    return sorted(found)


def sites(override):
    out = []
    for fn in sorted(os.listdir(override)):
        if not fn.lower().endswith('.lua') or fn in SKIP_FILES:
            continue
        ts = list(lualex.tokens(open(os.path.join(override, fn), encoding='utf-8', errors='replace').read()))
        lits = {}
        for i, (k, v, ln) in enumerate(ts):
            if (k == 'name' and i + 2 < len(ts) and ts[i - 1][1] == 'local' and ts[i + 1][1] == '='
                    and ts[i + 2][0] == 'number' and ts[i + 2][1].lower().startswith('0x')):
                lits[v] = int(ts[i + 2][1], 16)
        for i, (k, v, ln) in enumerate(ts):
            if k != 'name' or i + 2 >= len(ts) or ts[i + 1][1] != '(' or ts[i - 1][1] == 'function':
                continue
            arg = ts[i + 2]
            if v in HOOK_FUNCS or v in POKE_FUNCS:
                if arg[0] == 'number' and arg[1].lower().startswith('0x'):
                    a = int(arg[1], 16)
                    if v in POKE_FUNCS:
                        if not (TEXT_LO <= a < TEXT_HI):
                            continue
                        out.append((fn, ln, 'poke', v, 'literal', a, []))
                    else:
                        out.append((fn, ln, 'patch' if v == 'IEex_WriteAssembly' else 'hook', v, 'literal', a, callees(ts, i)))
                    continue
            if v not in HOOK_FUNCS or fn in LIBRARY_FILES or arg[0] != 'name':
                continue
            kind = 'patch' if v == 'IEex_WriteAssembly' else 'hook'
            if arg[1] in lits:
                out.append((fn, ln, kind, v, f'local {arg[1]}', lits[arg[1]], callees(ts, i)))
            elif arg[1] == 'address':
                j = i
                while j > i - 400 and ts[j][1] != 'ipairs':
                    j -= 1
                if ts[j][1] != 'ipairs':
                    raise SystemExit(f'site_triage: unresolved loop address at {fn}:{ln}')
                j += 3
                while ts[j][1] != '}':
                    if ts[j][0] == 'number':
                        out.append((fn, ts[j][2], kind, v, f'loop at line {ln}', int(ts[j][1], 16), callees(ts, i)))
                    j += 1
            else:
                raise SystemExit(f'site_triage: unresolved address {arg[1]} at {fn}:{ln}')
    return out


BANNER = re.compile(r'^\s*--\s+(\S.*?)\s+--\s*$')
# Lines that may stand between a site and the comment that names it.
FILLER = re.compile(r'^(if .* then|else|local \w+ = .*|IEex_(Dis|En)ableCodeProtection\(\)|\(function\(\)|do)?$')


def describe(lines, ln, prev_ln, prev_what):
    """The Lua's own words for a site: the comment block above it (skipping
    `if not IEex_Vanilla then` and similar), or the one carried from the
    previous site of the same block."""
    com = []
    j = ln - 2
    skipped = 0
    while j >= 0 and len(com) < 4:
        t = lines[j].strip()
        if t.startswith('--'):
            t = t.strip('-').strip()
            if t:
                com.insert(0, t)
            j -= 1
        elif not com and FILLER.match(t) and skipped < 6:
            skipped += 1
            j -= 1
        else:
            break
    if com:
        return ' '.join(com)
    lo = prev_ln if prev_ln is not None else 0
    banner = nearest_banner(lines, ln, lo)
    if banner:
        return banner
    if prev_ln is not None and ln - prev_ln <= 25:
        return prev_what
    banner = nearest_banner(lines, ln, max(ln - 160, 0))
    return banner


def nearest_banner(lines, ln, lo):
    """The text of the closest `-- Title --` banner block above line ln and
    below line lo."""
    for j in range(ln - 2, lo - 1, -1):
        if BANNER.match(lines[j]):
            a = j
            while a > 0 and BANNER.match(lines[a - 1]):
                a -= 1
            b = j
            parts = [BANNER.match(lines[k]).group(1) for k in range(a, b + 1)]
            return 'section: ' + ' '.join(parts)
    return ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--iwd2ee', default=os.path.join(HOME, '.local/share/iwd2r/refs/IWD2EE'))
    ap.add_argument('--exports', default=os.path.join(HOME, '.local/share/iwd2r/ghidra-exports'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'docs', 'ieex', 'site-triage.tsv'))
    a = ap.parse_args()
    override = os.path.join(a.iwd2ee, 'iwd2ee', 'ieex_override')
    funcs = read_funcs(a.exports)
    starts = [f[0] for f in funcs]
    marks = src_markers()
    texts = {}
    rows = []
    last = {}
    found = sites(override)
    for fn, ln, kind, call, via, addr, ext in found:
        if fn not in texts:
            texts[fn] = open(os.path.join(override, fn), encoding='utf-8', errors='replace').read().split('\n')
        L = texts[fn]
        pl, pw = last.get(fn, (None, ''))
        what = describe(L, ln, pl, pw)
        last[fn] = (ln, what)
        what = WHAT.get((fn, ln), what)
        if not what:
            what = ('calls ' + ', '.join(ext)) if ext else f'{call} (no comment in the Lua)'
        elif ext and 'IEex_Extern' not in what:
            what += ' [calls ' + ', '.join(ext[:3]) + (', ...' if len(ext) > 3 else '') + ']'
        f = containing(funcs, starts, addr) if TEXT_LO <= addr < TEXT_HI else None
        if f is None:
            gap = next((g for g in GAP_FUNCS if g[0] <= addr < g[1]), None)
            if gap:
                f = (gap[0], gap[2], gap[1] - gap[0])
        fstart = f[0] if f else None
        mark, ours = marks.get(fstart, ('', '')) if f else ('', '')
        exe = f'0x{fstart:06X} {f[1]}+0x{addr - fstart:X}' if f else ('not in iwd2.exe' if not (TEXT_LO <= addr < TEXT_HI) else '')
        cls = ours or (f[1] if f else '')
        srcfile = os.path.splitext(os.path.basename(mark.split(':')[0]))[0] if mark else ''
        bart = bool(f) and (cls.startswith(BART) or (f[1] if f else '').startswith(BART)
                            or srcfile.startswith(BART) or MP_LO <= fstart < MP_HI)
        rule = next((r for r in RULES if r[0] == fn and r[1] <= ln <= r[2]), None)
        if rule is None:
            raise SystemExit(f'site_triage: no rule for {fn}:{ln}')
        _, _, _, verdict, phase, inferred, why = rule
        rows.append({
            'address': f'0x{addr:06X}', 'kind': kind, 'lua_site': f'{fn}:{ln}', 'address_from': via,
            'what': what.replace('\t', ' '), 'exe_function': exe,
            'iwd2r_function': ours if f else '', 'iwd2r_marker': mark,
            'ported': ('yes' if mark else 'no') if f else 'n/a',
            'lane': 'bart' if bart else 'open', 'verdict': verdict, 'phase': phase,
            'inferred': inferred, 'why': why,
        })
    cols = ['address', 'kind', 'lua_site', 'address_from', 'what', 'exe_function', 'iwd2r_function',
            'iwd2r_marker', 'ported', 'lane', 'verdict', 'phase', 'inferred', 'why']
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, 'w', encoding='utf-8') as fo:
        fo.write('\t'.join(cols) + '\n')
        for r in rows:
            fo.write('\t'.join(str(r[c]) for c in cols) + '\n')

    def show(title, key):
        print(title)
        for k, v in sorted(collections.Counter(key(r) for r in rows).items()):
            print(f'  {k}\t{v}')
    print(f'{len(rows)} sites -> {os.path.relpath(a.out, ROOT)}')
    show('by kind', lambda r: r['kind'])
    show('by address source', lambda r: r['address_from'].split()[0])
    show('by verdict', lambda r: r['verdict'])
    show('by verdict and phase', lambda r: (r['verdict'], r['phase']))
    show('by verdict and lane', lambda r: (r['verdict'], r['lane']))
    show('by lane', lambda r: r['lane'])
    show('inferred by verdict', lambda r: (r['verdict'], r['inferred']))
    show('ported', lambda r: r['ported'])
    show('by file and verdict', lambda r: (r['lua_site'].split(':')[0], r['verdict']))
    print('distinct addresses', len({r['address'] for r in rows}),
          'distinct exe functions', len({r['exe_function'].split('+')[0] for r in rows if r['exe_function']}))


if __name__ == '__main__':
    main()

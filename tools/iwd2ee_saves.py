"""Load each IWD2EE save in iwd2r headless, save it again, and compare the
effect lists.

Usage (from WSL, in the repository):

  python3 -I tools/iwd2ee_saves.py [--exe EXE] [--game DIR] [--scratch DIR]
                                   [--save NAME ...] [--jobs N]
                                   [--timeout S] [--keep]

P1 of the IWD2EE plan (docs/iwd2ee.md): an IWD2EE save loads to the world
screen in a build made with -DIWD2R_IWD2EE=ON (the linux-gcc-iwd2ee preset,
the default --exe), and the effects its creatures carry come back unchanged
when the game is saved again.

--game is an IWD2EE install (default: the frozen copy
${IWD2R_HOME:-~/.local/share/iwd2r}/iwd2ee-game). It is never written: each
save runs on a private data view of it (tools/dataview.py: links to the
install, real private mpsave/temp/cache/INI files) under --scratch (default
~/.cache/iwd2r-iwd2ee-scratch), whose mpsave holds only the game's own
default folder and that one save, so it is the load screen's first slot.
Every folder of the install's mpsave whose ICEWIND2.GAM is a save is run
(--save NAME, repeatable, picks some); one without a game file is listed and
skipped.

The engine runs headless in the deterministic replay mode, as oracle.py
replay compare runs ours (SDL dummy drivers, IWD2R_AUDIO=null, Resolution=800
and Full Screen=0 as INI overrides, IWD2R_STATE_DUMP), under SCENARIO below:
main menu, Load Game, the first slot's Load, then Options, Save Game, the
empty second slot's Save, the name "Resave", Save, quit. The checkpoints'
"screen" field (oracle/replay/schema.json) says where it got; "loads" is the
loaded_settled checkpoint on the world screen.

The comparison: the CRE V2.2 blocks of ICEWIND2.GAM (the party and the
global creatures, tools/savediff.py gam_entries / cre_regions) and of every
area in ICEWIND2.SAV (the ARE V9.1 actors' embedded creatures), creature by
creature, effect record (0x108 bytes, the effect-file V2 block). The last
0x3C bytes of a record (CGameEffectBase m_pad) are left out: IEex keeps a
random effect ID in their first dword (+0xCC, the same hook as below), and
CGameEffect::CopyFromBase 0x48C670, which Unmarshal 0x4C0E00 calls for
every saved effect, copies the record only up to m_secondaryType (+0xC8),
for every opcode, in the original as in iwd2r, so those bytes never
survive a load in either; the table counts the records whose tail was not
zero.

Creature by creature, the records are compared as multisets and what
differs is classified (classify): local-variable (the 187 records the
engine rewrites at every save: script values, and IEex's runtime stamps
that iwd2r does not redo with the rules not active), expired (an
absolute-duration effect whose time ran out while the game ran), added
(applied while the game ran), other. The IWD2EE opcodes' records
(500/501/502) pass when every one of the original's comes back unchanged
and in order, unless it expired; an original creature that carries one
and is missing from the re-save fails. Each run's effects.txt lists the
differences; savediff.txt holds tools/savediff.py --scope cre.

The table: save, loads (world screen reached), effects (the original's
count of effect records, opcodes 500/501/502 among them), 500-502 equal,
the other differences by category, notes. Exit 0 when every save loads
and its IWD2EE records come back equal; "other" differences are shown, not
failed on (they are not IWD2EE records).
Runs go to runs/iwd2ee-saves-<stamp>/<n>/ (log.txt, the checkpoints, the
shots, the re-save); the data views are removed unless --keep.

Standard library only.
"""

import argparse
import concurrent.futures
import datetime
import json
import os
import shutil
import struct
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dataview  # noqa: E402
import savediff  # noqa: E402

IWD2R_HOME = os.environ.get('IWD2R_HOME') or os.path.expanduser(
    '~/.local/share/iwd2r')
DEFAULT_GAME = os.path.join(IWD2R_HOME, 'iwd2ee-game')
DEFAULT_EXE = os.path.join(ROOT, 'build', 'linux-gcc-iwd2ee', 'iwd2r')
DEFAULT_SCRATCH = os.path.expanduser('~/.cache/iwd2r-iwd2ee-scratch')

# Coordinates for Resolution=800 (scenarios/pending/load_game.txt and
# scenarios/save_load.txt's buttons).
SCENARIO = """\
wait 60
checkpoint menu
# Load Game on the main menu, then the first slot's Load.
click 645 295
wait 60
checkpoint load_screen
shot 01_load_screen
click 685 102
wait 400
checkpoint loaded
shot 02_loaded
wait 150
checkpoint loaded_settled
# Options on the wheel, Save Game, the empty second slot's Save, a name,
# the popup's Save.
click 690 568
wait 60
click 612 111
wait 60
checkpoint save_screen
shot 03_save_screen
click 685 203
wait 60
type Resave
wait 15
click 464 320
wait 300
checkpoint saved
shot 04_saved
quit
"""
OVERRIDES = ['Program Options/Resolution=800', 'Program Options/Full Screen=0',
             'Program Options/Original Movies=0',
             'Program Options/Main Menu=original']
OWN = 'default'
SAVE_SIGNATURE = b'GAMEV2.2'
EFFECT_SIZE = 0x108
# CopyFromBase 0x48C670 copies up to and including m_secondaryType
# (base +0xC8, the store at 0x48C7EE); the rest of the record is m_pad.
EFFECT_KEPT = 0xCC
IWD2EE_OPCODES = (500, 501, 502)
# ARE V9.1: the V1.0 header with 16 bytes more at 0x54 (savediff.are_summary),
# so the actors' (offset, count) are at 0x64 / 0x68; an actor is 0x110 bytes
# with its embedded creature's (offset, size) at +0x88 / +0x8C.
ARE_ACTORS = (0x64, 0x68)
ARE_ACTOR_SIZE = 0x110
ARE_ACTOR_CRE = 0x88


def file_named(folder, name):
    try:
        for entry in os.listdir(folder):
            if entry.lower() == name.lower():
                return os.path.join(folder, entry)
    except OSError:
        pass
    return os.path.join(folder, name)


def is_save(folder):
    try:
        with open(file_named(folder, 'ICEWIND2.GAM'), 'rb') as f:
            return f.read(len(SAVE_SIGNATURE)) == SAVE_SIGNATURE
    except OSError:
        return False


def writable(folder):
    """Adds the owner's write bit to folder and everything in it: the frozen
    install is read-only, and copies keep its modes."""
    for top, dirs, files in os.walk(folder):
        for entry in [top] + [os.path.join(top, n) for n in dirs + files]:
            if not os.path.islink(entry):
                os.chmod(entry, os.stat(entry).st_mode | 0o200)


def effects_of(cre):
    """The effect records of a CRE V2.2 block."""
    out = []
    for first, end, name in savediff.cre_regions(cre):
        if name.startswith('effects['):
            out.append(cre[first:end])
    return out


def are_creatures(name, data):
    """[(label, CRE bytes)] of an area's actors with an embedded creature,
    labelled by area and name (and the occurrence among same-named
    actors): the actor order can change between saves."""
    out = []
    seen = {}
    try:
        offset, = struct.unpack_from('<I', data, ARE_ACTORS[0])
        count, = struct.unpack_from('<H', data, ARE_ACTORS[1])
        for i in range(count):
            actor = offset + i * ARE_ACTOR_SIZE
            cre_off, cre_size = struct.unpack_from('<II', data,
                                                   actor + ARE_ACTOR_CRE)
            if cre_size and data[cre_off:cre_off + 4] == b'CRE ':
                actor_name = savediff._printable(data[actor:actor + 32])
                k = seen.get(actor_name, 0)
                seen[actor_name] = k + 1
                label = '%s %s' % (name, actor_name)
                if k:
                    label += ' #%d' % (k + 1)
                out.append((label, data[cre_off:cre_off + cre_size]))
    except struct.error:
        pass
    return out


def creatures(folder):
    """{label: CRE bytes} of a save's GAM creatures and its areas' actors."""
    out = {}
    with open(file_named(folder, 'ICEWIND2.GAM'), 'rb') as f:
        gam = f.read()
    for e in savediff.gam_entries(gam) or []:
        if e['creatureSize']:
            label = 'GAM %s[%d] %s' % (e['table'], e['index'], e['name'])
            out[label] = gam[e['creatureOffset']:
                             e['creatureOffset'] + e['creatureSize']]
    sav = file_named(folder, 'ICEWIND2.SAV')
    if os.path.exists(sav):
        with open(sav, 'rb') as f:
            entries = savediff.read_sav(f.read())
        for name, data in sorted(entries.items()):
            if name.upper().endswith('.ARE'):
                for label, cre in are_creatures(name, data):
                    out[label] = cre
    return out


def _desc(rec):
    op, _target, _power, p1, p2, timing, duration = struct.unpack_from(
        '<IIIiIII', rec, 8)
    return 'opcode %d p1=%d p2=%d timing=%d duration=%d res=%s' % (
        op, p1, p2, timing, duration,
        rec[0x28:0x30].split(b'\0')[0].decode('latin-1'))


def classify(only_a, only_b):
    """[((category, line), record)] for one creature's effect records that are only
    in the original (only_a) or only in the re-save (only_b), each a list
    of the records' first EFFECT_KEPT bytes. Categories:

    local-variable  a SetLocalVariable (187) record: a creature's local
                    variables, which the engine writes as fresh 187 records
                    on every save (CVariableHash MarshalToCharacter). Their
                    values change as scripts run, and IEex stamps
                    m_effectAmount4/5 (+0x60/+0x64: the source's constant ID
                    and the game tick) on every effect it sees added
                    (IEex_Extern_OnCheckAddScreenEffectsHook,
                    IEex_Opcode_State.lua:166-174), which iwd2r does not do
                    with the rules not active
    expired         an absolute-duration (4096) record gone from the
                    re-save: its time ran out while the game ran
    added           a record only in the re-save: applied while the game
                    ran (a script's spell, an item)
    other           anything else: a record gone from the re-save that
                    had not expired"""
    out = []
    b_left = list(only_b)

    def name(rec):
        return rec[0xA0:0xC0].split(b'\0')[0].decode('latin-1')

    def opcode(rec):
        return struct.unpack_from('<I', rec, 8)[0]
    for x in only_a:
        timing, = struct.unpack_from('<I', x, 0x1C)
        if opcode(x) == 187:
            match = next((y for y in b_left if opcode(y) == 187
                          and name(y) == name(x)), None)
            if match is not None:
                b_left.remove(match)
                p1a, = struct.unpack_from('<i', x, 0x14)
                p1b, = struct.unpack_from('<i', match, 0x14)
                out.append((('local-variable', '%s: value %d / %d, '
                            '+0x60/+0x64 %s / %s' % (
                                name(x), p1a, p1b, x[0x60:0x68].hex(),
                                match[0x60:0x68].hex())), x))
            else:
                out.append((('local-variable', '%s: only in the '
                             'original (%s)' % (name(x), _desc(x))), x))
        elif timing == 4096:
            out.append((('expired', 'gone: ' + _desc(x)), x))
        else:
            out.append((('other', 'only in the original: ' + _desc(x)), x))
    for y in b_left:
        if opcode(y) == 187:
            out.append((('local-variable', '%s: set while the game ran '
                         '(%s)' % (name(y), _desc(y))), y))
        else:
            out.append((('added', 'only in the re-save: ' + _desc(y)), y))
    return out


def compare_effects(orig, resave):
    """(summary dict, [difference lines]) of two saves' effect lists.

    Creature by creature, the records (first EFFECT_KEPT bytes) are
    compared as multisets and what differs is classified (classify). The
    IWD2EE opcodes' records pass (iwd2ee_equal) when every one of the
    original's is in the re-save unchanged, in the same order, except one
    that expired; one only in the re-save was added while the game ran. An
    original creature missing from the re-save fails the check when it
    carries any IWD2EE record."""
    a, b = creatures(orig), creatures(resave)
    lines = []
    total = ieex = tails = 0
    opcodes = {}
    counts = {'local-variable': 0, 'expired': 0, 'added': 0, 'other': 0}
    ieex_equal = True

    def is_ieex(rec):
        return struct.unpack_from('<I', rec, 8)[0] in IWD2EE_OPCODES
    for label, cre in a.items():
        for rec in effects_of(cre):
            total += 1
            if is_ieex(rec):
                ieex += 1
                op, = struct.unpack_from('<I', rec, 8)
                opcodes[op] = opcodes.get(op, 0) + 1
            if any(rec[EFFECT_KEPT:]):
                tails += 1
    for label in sorted(set(a) | set(b)):
        if label not in b and any(is_ieex(r) for r in effects_of(a[label])):
            # An original creature carrying IWD2EE records that the re-save
            # lost: its records did not come back, so they cannot pass.
            ieex_equal = False
            lines.append('%s: [IWD2EE other] missing in the re-save, with '
                         'its IWD2EE records' % label)
            counts['other'] += 1
            continue
        if label not in b or label not in a:
            # A creature without IWD2EE records that left the area, or one
            # that joined it, while the game ran; its records are not
            # compared.
            lines.append('%s: [other] %s' % (label, 'missing in the re-save'
                                             if label not in b else
                                             'new in the re-save'))
            counts['other'] += 1
            continue
        ea = [r[:EFFECT_KEPT] for r in effects_of(a[label])]
        eb = [r[:EFFECT_KEPT] for r in effects_of(b[label])]
        only_a, only_b = list(ea), []
        for r in eb:
            if r in only_a:
                only_a.remove(r)
            else:
                only_b.append(r)
        kept_a = list(ea)
        for r in only_a:
            kept_a.remove(r)
        kept_b = list(eb)
        for r in only_b:
            kept_b.remove(r)
        if [r for r in kept_a if is_ieex(r)] != \
                [r for r in kept_b if is_ieex(r)]:
            ieex_equal = False
            lines.append('%s: [IWD2EE] the records kept are in another '
                         'order' % label)
        for (category, line), rec in classify(only_a, only_b):
            counts[category] += 1
            if category == 'other' and is_ieex(rec):
                ieex_equal = False
                category = 'IWD2EE ' + category
            lines.append('%s: [%s] %s' % (label, category, line))
    summary = {'creatures': len(a), 'effects': total, 'iwd2ee': ieex,
               'opcodes': opcodes, 'tails': tails,
               'iwd2ee_equal': ieex_equal, 'differences': counts}
    return summary, lines


def run_one(n, name, args, run_root):
    """Runs one save; returns a result dict for the table."""
    src = os.path.join(args.game, 'mpsave', name)
    out = os.path.join(run_root, '%02d' % n)
    os.makedirs(out)
    result = {'save': name, 'loads': False, 'equal': None, 'notes': [],
              'out': out}
    view = os.path.join(args.scratch, os.path.basename(run_root),
                        '%02d-data' % n)
    try:
        dataview.make_view(args.game, view)
        for entry in os.listdir(view):
            path = os.path.join(view, entry)
            if not os.path.islink(path):
                writable(path)
        mpsave = file_named(view, 'mpsave')
        for entry in os.listdir(mpsave):
            if entry.lower() != OWN:
                shutil.rmtree(os.path.join(mpsave, entry))
        shutil.copytree(src, os.path.join(mpsave, name))
        writable(os.path.join(mpsave, name))
        script = os.path.join(out, 'scenario.txt')
        with open(script, 'w') as f:
            f.write(SCENARIO)
        env = dict(os.environ)
        for var in ('IWD2R_SMOKE_FRAMES', 'IWD2R_CONTROL_DIR'):
            env.pop(var, None)
        env.update({'IWD2_DATA': view,
                    'IWD2R_INI_OVERRIDE': ';'.join(OVERRIDES),
                    'IWD2R_SHOT_DIR': out, 'IWD2R_AUDIO': 'null',
                    'SDL_VIDEO_DRIVER': 'dummy', 'SDL_AUDIO_DRIVER': 'dummy',
                    'IWD2R_SCRIPT': script, 'IWD2R_STATE_DUMP': out,
                    'IWD2R_SEED': '1', 'IWD2R_DUMP_EVERY': '0',
                    'IWD2R_IWD2EE_OPCODES': args.opcodes})
        with open(os.path.join(out, 'log.txt'), 'w') as log:
            proc = subprocess.Popen([os.path.abspath(args.exe)], cwd=ROOT,
                                    env=env, stdout=log,
                                    stderr=subprocess.STDOUT)
            try:
                code = proc.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                code = None
        if code != 0:
            result['notes'].append('timed out' if code is None
                                   else 'exit code %d' % code)
        screens = {}
        for cp in ('menu', 'load_screen', 'loaded', 'loaded_settled',
                   'save_screen', 'saved'):
            path = os.path.join(out, 'checkpoint-%s.json' % cp)
            try:
                with open(path) as f:
                    screens[cp] = json.load(f).get('screen')
            except (OSError, ValueError):
                screens[cp] = None
        result['screens'] = screens
        result['loads'] = screens.get('loaded_settled') == 'world'
        if not result['loads']:
            result['notes'].append('screens %s' % ', '.join(
                '%s=%s' % kv for kv in screens.items()))
        with open(os.path.join(out, 'log.txt'), errors='replace') as f:
            log_text = f.read()
        result['detected'] = \
            'IWD2EE content detected, rules not active' in log_text
        made = [e for e in os.listdir(mpsave)
                if e.lower() not in (OWN, name.lower())
                and is_save(os.path.join(mpsave, e))]
        if len(made) != 1:
            result['notes'].append(
                '%d new saves%s' % (len(made), ' (the game did not save: '
                                    'see 03_save_screen.png)'
                                    if not made and result['loads']
                                    else ''))
            if not made:
                summary, _ = compare_effects(src, src)
                result['summary'] = summary
                return result
        resave = os.path.join(out, 'resave')
        shutil.copytree(os.path.join(mpsave, sorted(made)[-1]), resave)
        writable(resave)
        summary, lines = compare_effects(src, resave)
        result['summary'] = summary
        result['equal'] = summary['iwd2ee_equal']
        with open(os.path.join(out, 'effects.txt'), 'w') as f:
            f.write('\n'.join(lines) + '\n')
        diff_lines, _ = savediff.compare_saves(src, resave, scope='cre')
        with open(os.path.join(out, 'savediff.txt'), 'w') as f:
            f.write('\n'.join(diff_lines) + '\n')
    except Exception as e:  # reported in the table, the other saves go on
        result['notes'].append('error: %s' % e)
    finally:
        if not args.keep:
            dataview.remove_view(view)
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--exe', default=DEFAULT_EXE)
    p.add_argument('--game', default=DEFAULT_GAME)
    p.add_argument('--scratch', default=DEFAULT_SCRATCH)
    p.add_argument('--save', action='append', default=[])
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--timeout', type=int, default=300)
    p.add_argument('--keep', action='store_true')
    p.add_argument('--opcodes', default='none',
                   help='opcode 500 functions to run: none (default; the '
                        'records must come back), ready or all')
    args = p.parse_args(argv)
    if not os.path.isfile(args.exe):
        sys.exit('iwd2ee_saves: no engine at %s (cmake --preset '
                 'linux-gcc-iwd2ee && cmake --build --preset '
                 'linux-gcc-iwd2ee)' % args.exe)
    root = os.path.join(args.game, 'mpsave')
    names, skipped = [], []
    for name in sorted(os.listdir(root)):
        if args.save and name not in args.save:
            continue
        (names if is_save(os.path.join(root, name)) else skipped).append(name)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    run_root = os.path.join(ROOT, 'runs', 'iwd2ee-saves-' + stamp)
    os.makedirs(run_root)
    with concurrent.futures.ThreadPoolExecutor(max(1, args.jobs)) as pool:
        futures = [pool.submit(run_one, n, name, args, run_root)
                   for n, name in enumerate(names, 1)]
        results = [f.result() for f in futures]
    rows = [('save', 'loads', 'effects (500/501/502)', '500-502 equal',
             'other effect differences', 'notes')]
    ok = True
    for r in results:
        s = r.get('summary') or {}
        ops = s.get('opcodes', {})
        effects = '%s (%s)' % (s.get('effects', '?'), '/'.join(
            str(ops.get(op, 0)) for op in IWD2EE_OPCODES))
        notes = list(r['notes'])
        if s.get('tails'):
            notes.append('%d record tails not zero (dropped by 0x48C670)'
                         % s['tails'])
        # The game says so only when no rule runs.
        if r.get('loads') and s.get('iwd2ee') \
                and bool(r.get('detected')) != (args.opcodes == 'none'):
            notes.append('%s "IWD2EE content detected" line'
                         % ('a' if r.get('detected') else 'no'))
        d = s.get('differences') or {}
        other = ', '.join('%d %s' % (d[k], k) for k in
                          ('local-variable', 'expired', 'added', 'other')
                          if d.get(k)) \
            if r['equal'] is not None else '-'
        rows.append((r['save'], 'yes' if r['loads'] else 'NO', effects,
                     {True: 'yes', False: 'NO', None: '-'}[r['equal']],
                     other or 'none', '; '.join(notes)))
        ok = ok and r['loads'] and r['equal'] is True
    for name in skipped:
        rows.append((name, '-', '-', '-', '-', 'the game\'s own folder '
                     '(the game in progress), not a save' if name.lower()
                     == OWN else 'not a save (no GAMEV2.2 game file), '
                     'skipped'))
    widths = [max(len(str(row[i])) for row in rows) for i in range(5)]
    for row in rows:
        print('  '.join(str(c).ljust(w) for c, w in zip(row, widths))
              + '  ' + row[5])
    print('runs in %s' % os.path.relpath(run_root, ROOT))
    with open(os.path.join(run_root, 'results.json'), 'w') as f:
        json.dump(results, f, indent=1, default=str)
    return 0 if ok and results else 1


if __name__ == '__main__':
    sys.exit(main())

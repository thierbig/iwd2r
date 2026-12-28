#!/usr/bin/env python3
"""The IWD2EE rules runtime inside the engine, on a real save, headless.

Usage: iwd2ee_boot.py [--exe PATH] [--game DIR] [--saves DIR] [--save NAME ...]
                      [--all] [--eval EXPR ...] [--opcodes none|ready|all]
                      [--timeout SECONDS] [--keep] [--windows]

Needs an engine built with IWD2R_IWD2EE=ON (preset linux-gcc-iwd2ee) and an
IWD2EE install (default ~/.local/share/iwd2r/iwd2ee-game, or the folder in
IWD2R_TEST_IWD2EE). The install is only read: the game runs on a private
data view (tools/dataview.py), as in tools/iwd2ee_saves.py.

Each save is loaded from the Load Game screen. IEex's Lua is started by the
engine itself, in both of its states; when the world has settled the sync
state is asked, for every party member,

    IEex_GetActorName(IEex_GetActorIDCharacter(N))

and the answer must be the name in the save's own party table (character 0
is the leader). The async state is asked the leader's name too. The run
fails as well when the Lua raised an error, or read or wrote an address that
stands for nothing (anything but HARMLESS below).

Then the leader hurts the second party member through opcode 500's
EXDAMAGE, and the engine's state dump must show the hit points gone (the
damage less the victim's crushing resistance).

Last, the inventory, the record, the spells, the map and the journal are
opened: IEex's Lua answers there too, above all who may use which item. A
line typed into the console must have run as Lua.

--windows runs the Windows build (preset windows-msvc-x64-iwd2ee, built by
`play.py --iwd2ee`) through `play.py --headless`, on that tool's copy of the
install; the checks are the same.

--eval adds an expression, printed and not checked (`@async EXPR` for the
game thread's state). Without --save the first save is used, with --all
every one. Exit 0: all pass; 77: no install there (a skipped test).

Standard library only.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dataview  # noqa: E402
import iwd2ee_saves as saves  # noqa: E402
import play  # noqa: E402
import savediff  # noqa: E402

SCENARIO = """\
wait 60
checkpoint menu
click 645 295
wait 60
click 685 102
wait 400
checkpoint loaded
wait 150
checkpoint loaded_settled
shot loaded_settled
wait 30
checkpoint after_damage
key I
wait 60
shot inventory
key R
wait 60
shot record
key S
wait 60
key M
wait 60
key J
wait 60
key G
wait 60
key CTRL+TAB
wait 15
type typed_line="Console"
key RETURN
wait 15
key CTRL+TAB
wait 15
checkpoint screens
quit
"""
# The gap list's kinds (ieex/log.h) that are no fault: opcode 500's count,
# a dword read for one of its bytes, and features of IEexHelper that iwd2r
# rebuilds natively. Any other entry - an address that stands for nothing, an
# unbound engine call, a view used after its object may be gone, a Lua
# error - fails the run.
HARMLESS = ('opcode-called', 'opcode-inert', 'padding-read', 'native-missing',
            'view-last')


# Opcode 500's EXDAMAGE: the leader deals DAMAGE points of crushing damage to
# the second party member, as an item's or a spell's effect would.
DAMAGE = 20
# STATS.IDS 22: what the victim's crushing resistance takes off.
RESISTANCE = 'IEex_GetActorStat(IEex_GetActorIDCharacter(1), 22)'
HIT = ('@async IEex_ApplyEffectToActor(IEex_GetActorIDCharacter(1), {'
       '["opcode"] = 500, ["target"] = 2, ["timing"] = 1, '
       '["parameter1"] = %d, ["resource"] = "EXDAMAGE", '
       '["source_id"] = IEex_GetActorIDCharacter(0)})' % DAMAGE)


def party(folder):
    with open(saves.file_named(folder, 'ICEWIND2.GAM'), 'rb') as f:
        entries = savediff.gam_entries(f.read()) or []
    return [e['name'] for e in entries if e['table'] == 'party']


def hit_points(out, checkpoint):
    with open(os.path.join(out, 'checkpoint-%s.json' % checkpoint)) as f:
        return [c['hp'] for c in json.load(f)['world']['party']]


def move_to_own_cpu(pid):
    """The engine binds itself to CPU 0, as the original does. Runs side by
    side would all share that one: each keeps a CPU of its own."""
    try:
        cpus = sorted(os.sched_getaffinity(0))
        cpu = {cpus[pid % len(cpus)]}
        for tid in os.listdir('/proc/%d/task' % pid):
            if os.sched_getaffinity(int(tid)) == {0}:
                os.sched_setaffinity(int(tid), cpu)
    except (OSError, AttributeError):
        pass  # no such thing here, or the run has just ended


def make_root(prefix, windows):
    """A new folder for a tool's runs; a Windows game reads and writes on the
    Windows drive."""
    top = os.path.join(os.path.dirname(play.IWD2EE_COPY) if windows
                       else saves.ROOT, 'runs')
    os.makedirs(top, exist_ok=True)
    return tempfile.mkdtemp(prefix=prefix, dir=top)


def start_windows(name, args, view, script, env, out, log_path):
    """The run through play.py --headless; returns the game's exit code. The
    game ends by itself (the script's quit, else --frames): there is no safe
    way to stop one of several iwd2r.exe from here."""
    cmd = [sys.executable, '-I', os.path.join(HERE, 'play.py'), '--iwd2ee',
           '--headless', '--no-build', '--data', view, '--script', script,
           '--frames', str(args.timeout * 100),
           '--new-attempt', 'iwd2ee_boot.py: ' + name]
    for override in env['IWD2R_INI_OVERRIDE'].split(';'):
        cmd += ['--set', override]
    for var in ('IWD2R_STATE_DUMP', 'IWD2R_SEED', 'IWD2R_DUMP_EVERY',
                'IWD2R_IWD2EE_EVAL', 'IWD2R_IWD2EE_ECHO', 'IWD2R_IWD2EE_LOG',
                'IWD2R_IWD2EE_OPCODES', 'IWD2R_IWD2EE_DUMP'):
        if var in env:
            value = env[var]
            if value.startswith(out):
                value = play.wslpath('-w', out) + value[len(out):].replace(
                    '/', '\\')
            cmd += ['--env', '%s=%s' % (var, value)]
    with open(log_path, 'w') as log:
        return subprocess.run(cmd, cwd=saves.ROOT, stdout=log,
                              stderr=subprocess.STDOUT).returncode


# What the line typed into the console left behind (the console needs CHEATS).
TYPED = '@async tostring(typed_line)'
CHEATS = 'Game Options/Cheats=1'


def start(name, args, root, scenario, evals, extra=None):
    """Plays `scenario` on one save with the lines of `evals` (`CHECKPOINT
    EXPR`); returns the run's folder, the log's lines and the exit code."""
    src = os.path.join(args.saves, name)
    out = tempfile.mkdtemp(prefix='run.', dir=root)
    view = os.path.join(out, 'data')
    dataview.make_view(args.game, view)
    try:
        for entry in os.listdir(view):
            path = os.path.join(view, entry)
            if not os.path.islink(path):
                saves.writable(path)
        # The Load screen lists saves by folder order: only this one stays.
        mpsave = saves.file_named(view, 'mpsave')
        os.makedirs(mpsave, exist_ok=True)
        aside = os.path.join(out, 'other-saves')
        os.makedirs(aside)
        for entry in os.listdir(mpsave):
            if entry.lower() not in (saves.OWN, name.lower()):
                os.rename(os.path.join(mpsave, entry),
                          os.path.join(aside, entry))
        if not os.path.isdir(os.path.join(mpsave, name)):
            shutil.copytree(src, os.path.join(mpsave, name))
            saves.writable(os.path.join(mpsave, name))
        script = os.path.join(out, 'scenario.txt')
        with open(script, 'w') as f:
            f.write(scenario)
        evals_path = os.path.join(out, 'eval.txt')
        with open(evals_path, 'w') as f:
            f.write(''.join(e + '\n' for e in evals))
        env = dict(os.environ)
        for var in ('IWD2R_SMOKE_FRAMES', 'IWD2R_CONTROL_DIR',
                    'IWD2R_IWD2EE_LUA', 'IWD2R_IWD2EE_DUMP'):
            env.pop(var, None)
        env.update({'IWD2_DATA': view,
                    'IWD2R_INI_OVERRIDE': ';'.join(saves.OVERRIDES),
                    'IWD2R_SHOT_DIR': out, 'IWD2R_AUDIO': 'null',
                    'SDL_VIDEO_DRIVER': 'dummy', 'SDL_AUDIO_DRIVER': 'dummy',
                    'IWD2R_SCRIPT': script, 'IWD2R_STATE_DUMP': out,
                    'IWD2R_SEED': '1', 'IWD2R_DUMP_EVERY': '0',
                    'IWD2R_IWD2EE_EVAL': evals_path, 'IWD2R_IWD2EE_ECHO': '1',
                    'IWD2R_IWD2EE_LOG': os.path.join(out, 'gaps.jsonl'),
                    'IWD2R_IWD2EE_OPCODES': args.opcodes})
        env.update({k: v.replace('@OUT@', out)
                    for k, v in (extra or {}).items()})
        log_path = os.path.join(out, 'log.txt')
        if args.windows:
            code = start_windows(name, args, view, script, env, out, log_path)
            with open(log_path, errors='replace') as f:
                return out, f.read().splitlines(), code
        with open(log_path, 'w') as log:
            proc = subprocess.Popen([os.path.abspath(args.exe)],
                                    cwd=saves.ROOT, env=env, stdout=log,
                                    stderr=subprocess.STDOUT)
            deadline = time.monotonic() + args.timeout
            while (code := proc.poll()) is None:
                if time.monotonic() > deadline:
                    proc.kill()
                    proc.wait()
                    code = 'timeout'
                    break
                hang = os.path.join(out, 'hang-1.txt')
                if (os.path.exists(hang)
                        and time.time() - os.path.getmtime(hang) > 20):
                    proc.kill()
                    proc.wait()
                    code = 'a hang, see ' + hang
                    break
                move_to_own_cpu(proc.pid)
                time.sleep(0.25)
    finally:
        if not args.keep:
            dataview.remove_view(view)
    with open(log_path, errors='replace') as f:
        return out, f.read().splitlines(), code


def run(name, args, root):
    """Runs one save; returns the list of what is wrong."""
    names = party(os.path.join(args.saves, name))
    asks = ['IEex_GetActorName(IEex_GetActorIDCharacter(%d))' % i
            for i in range(len(names))]
    want = dict(zip(asks, names))
    want['@async ' + asks[0]] = names[0]
    out, lines, code = start(
        name, args, root, SCENARIO,
        ['loaded_settled ' + e for e in
         list(want) + args.eval + [RESISTANCE, HIT]] + ['screens ' + TYPED],
        {'IWD2R_INI_OVERRIDE': ';'.join(saves.OVERRIDES + [CHEATS])})
    gaps_path = os.path.join(out, 'gaps.jsonl')
    wrong = []
    if code != 0:
        wrong.append('the engine ended with %s' % code)
    if 'IEex startup completed successfully!' not in '\n'.join(lines):
        wrong.append('IEex did not say it started')
    prefix = 'iwd2ee-eval: loaded_settled: '
    answers = [ln[len(prefix):] for ln in lines if ln.startswith(prefix)]
    for ask, name_wanted in want.items():
        line = '%s = %s' % (ask, name_wanted)
        ok = line in answers
        print('  %s  %s' % ('ok  ' if ok else 'FAIL', line))
        if not ok:
            wrong.append('%s: wanted %r, got %r' % (ask, name_wanted, [
                a for a in answers if a.startswith(ask + ' ')]))
    for answer in answers:
        if any(answer.startswith(e + ' ') for e in args.eval):
            print('        ' + answer)
    still = False
    if args.opcodes != 'none':
        # Read from the engine's own state dumps, not through the Lua.
        try:
            before, after = [hit_points(out, c) for c in
                             ('loaded_settled', 'after_damage')]
            resisted = int([a for a in answers if a.startswith(RESISTANCE)]
                           [0].rsplit(' ', 1)[1])
            # A weak character may be left with 1 hit point.
            taken = [x - y for x, y in zip(before, after)]
            print('        EXDAMAGE %d, resistance %d: hit points lost %s' % (
                DAMAGE, resisted, taken))
            with open(gaps_path) as f:
                called = '"opcode-called","key":"EXDAMAGE"' in f.read()
            if args.all and not called and not any(taken):
                # A save made in a dialogue opens in it: effects wait.
                print('        (not applied yet: the game stands still)')
                still = True
            elif [t for t in zip(taken, before) if t[0]] not in [
                    [(min(DAMAGE - resisted, hp - floor), hp)]
                    for hp in before for floor in (0, 1)]:
                wrong.append('EXDAMAGE took the wrong hit points')
        except (OSError, ValueError, IndexError, KeyError) as e:
            wrong.append('EXDAMAGE: no hit points to compare (%s)' % e)
    # A dialogue leaves no room for the console.
    if (not still
            and 'iwd2ee-eval: screens: %s = Console' % TYPED not in lines):
        wrong.append('the line typed into the console did not run as Lua')
    counts = {}
    try:
        with open(gaps_path) as f:
            for ln in f:
                e = json.loads(ln)
                counts[e['kind']] = counts.get(e['kind'], 0) + e['count']
                if e['kind'] not in HARMLESS:
                    wrong.append('%s x%d: %s | %s | %s' % (
                        e['kind'], e['count'], e['key'], e['detail'],
                        e['site']))
                elif e['kind'].startswith('opcode-'):
                    print('        %s %s x%d' % (e['kind'], e['key'],
                                                 e['count']))
    except OSError:
        wrong.append('no gap list was written')
    print('  gap list: ' + (', '.join('%s %d' % kv for kv in
                                      sorted(counts.items())) or 'empty'))
    print('  run in %s' % out)
    return wrong


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('--exe', default=saves.DEFAULT_EXE)
    p.add_argument('--game')
    p.add_argument('--windows', action='store_true',
                   help='the Windows build, headless, through play.py')
    p.add_argument('--saves', default=os.environ.get('IWD2R_TEST_IWD2EE_SAVES'),
                   help="the saves' folder (default: the install's mpsave; "
                        'also IWD2R_TEST_IWD2EE_SAVES)')
    p.add_argument('--save', action='append', default=[])
    p.add_argument('--all', action='store_true')
    p.add_argument('--eval', action='append', default=[])
    p.add_argument('--opcodes', default='ready')
    p.add_argument('--timeout', type=int, default=300)
    p.add_argument('--keep', action='store_true')
    p.add_argument('--from-test', action='store_true',
                   help='skip (77) unless IWD2R_TEST_IWD2EE is set')
    args = p.parse_args(argv)
    if args.from_test and not os.environ.get('IWD2R_TEST_IWD2EE'):
        print('[iwd2r-skip] IWD2R_TEST_IWD2EE names no IWD2EE install')
        return 77
    args.game = args.game or (
        play.iwd2ee_copy(os.environ) if args.windows
        else os.environ.get('IWD2R_TEST_IWD2EE') or saves.DEFAULT_GAME)
    root = args.saves = args.saves or os.path.join(args.game, 'mpsave')
    if not os.path.isdir(root):
        print('[iwd2r-skip] no IWD2EE install at %s' % args.game)
        return 77
    names = args.save or [n for n in sorted(os.listdir(root))
                          if n.lower() != saves.OWN
                          and saves.is_save(os.path.join(root, n))]
    if not args.save and not args.all:
        names = names[:1]
    run_root = make_root('iwd2ee-boot-', args.windows)
    failed = 0
    for name in names:
        print(name)
        wrong = run(name, args, run_root)
        for w in wrong[:40]:
            print('  WRONG  ' + w[:300])
        failed += bool(wrong)
    print('%d of %d saves pass' % (len(names) - failed, len(names)))
    return 1 if failed or not names else 0


if __name__ == '__main__':
    sys.exit(main())

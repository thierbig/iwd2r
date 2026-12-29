#!/usr/bin/env python3
"""Opcode 500's and 502's functions, one by one, against the engine's state.

Usage: iwd2ee_rules.py [FUNCTION ...] [--save NAME] [--list] [--exe PATH]
                       [--game DIR] [--saves DIR] [--opcodes all|ready]
                       [--quiet-diff] [--timeout SECONDS]

Needs an engine built with IWD2R_IWD2EE=ON and an IWD2EE install, as
tools/iwd2ee_boot.py does. One run loads a save and then plays every case of
CASES in turn: the effect is put on a creature the way an item's or a
spell's is, some game time passes, and the creatures' state from before is
compared with the state after. The state is ieex/engine_dump.cpp's: read
from the engine's own objects under their C++ names, not through the Lua.

What a case expects is written from what the function's Lua says it does
(mod/iwd2ee/ieex_override/IEex_IWD2_State.lua), by exe offset into the
creature, or as an effect that must or must not be on it. A case passes when
all of it is so. The other values that changed are printed (--quiet-diff
leaves them out); a gap in the Lua's runtime (an address that stands for
nothing, an engine call iwd2r does not have, a Lua error) fails the run.

Exit 0: every case passes; 77: no install there.

Standard library only.
"""

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import iwd2ee_boot as boot  # noqa: E402
import iwd2ee_saves as saves  # noqa: E402
from iwd2ee_rule_cases import CASES, SAVE  # noqa: E402

NO_AUTO_PAUSE = 'Game Options/Auto Pause State=0'
LAYOUT = os.path.join(saves.ROOT, 'ieex', 'generated', 'layout_members.inc')
LOAD = """\
wait 60
checkpoint menu
click 645 295
wait 60
click 685 102
wait 400
checkpoint loaded
wait 90
"""


# IWD2EE's own: MEBLEED puts MECURERM on with opcode 500, but it is one of
# opcode 502's (three arguments), so there it stops at once in IEex as well.
LUA_BUGS = {'MECURERM'}

# MESOULBI ends its own effect and then puts another one on the creature, which
# goes through the same list of opcode 502's functions. In IEex the function
# reads the deleted effect there; here it reads zero and does nothing. The same
# for MEPROJIS once the projected image's own effect is over.
READS_DELETED = {'MESOULBI', 'MEPROJIS'}


def function_at(site):
    """The name of the Lua function a gap's "FILE:LINE" lies in."""
    name, line = site.rsplit(':', 1)
    path = os.path.join(saves.ROOT, 'mod', 'iwd2ee', 'ieex_override', name)
    with open(path, encoding='latin-1') as f:
        found = [re.match(r'function (\w+)', x) for x in list(f)[:int(line)]]
    return ([m.group(1) for m in found if m] or [''])[-1]


def layout():
    """{class: [(exe offset, size, member)]} of the generated table."""
    out = {}
    with open(LAYOUT) as f:
        for line in f:
            m = re.match(r'IEEX_(?:OWN|MEMBER)\((\w+), (\w+), (?:"[^"]*", )?'
                         r'0x([0-9A-F]+), 0x([0-9A-F]+)\)', line)
            if m:
                out.setdefault(m.group(1), []).append(
                    (int(m.group(3), 16), int(m.group(4), 16), m.group(2)))
    return out


# The members the dump writes with their own members, and their classes.
NESTED = {'m_derivedStats': 'CDerivedStats', 'm_tempStats': 'CDerivedStats',
          'm_bonusStats': 'CDerivedStats', 'm_baseStats': 'CCreatureFileHeader',
          'm_typeAI': 'CAIObjectType', 'm_liveTypeAI': 'CAIObjectType',
          'm_startTypeAI': 'CAIObjectType', 'm_curAction': 'CAIAction'}


def path_of(table, cls, offset, state):
    """The dump's name for the exe offset; the array element when the name
    alone is not in `state`."""
    for at, size, name in table[cls]:
        if at <= offset < at + max(size, 1):
            if name in NESTED:
                return name + '.' + path_of(
                    table, NESTED[name], offset - at,
                    {k[len(name) + 1:]: v for k, v in state.items()
                     if k.startswith(name + '.')})
            if name in state or offset == at and name + '[0]' not in state:
                return name
            if name + '.x' in state:
                return name + ('.x' if offset == at else '.y')
            n = sum(1 for k in state if k.startswith(name + '['))
            return '%s[%d]' % (name, (offset - at) // (size // n))
    raise KeyError('%s+0x%X' % (cls, offset))


def lua(value):
    if isinstance(value, dict):
        return '{%s}' % ', '.join('["%s"] = %s' % (k, lua(v))
                                  for k, v in value.items())
    if isinstance(value, str):
        # `=EXPR` is Lua, any other text a string.
        return value[1:] if value.startswith('=') else '"%s"' % value
    return str(value)


def who(n):
    return 'IEex_GetActorIDPortrait(%d)' % n


def apply(case):
    e = {'opcode': 500, 'target': 2, 'timing': 0, 'duration': 1,
         'resource': case['fn'], 'parent_resource': 'IWD2RTST',
         'casterlvl': 10, 'source_id': '=' + who(case.get('source', 0))}
    e.update(case.get('effect', {}))
    return 'IEex_ApplyEffectToActor(%s, %s)' % (who(case.get('on', 1)), lua(e))


class State(list):
    """The creatures of one dump: the party by their portrait, then the
    others; an index above those is a creature's id."""

    def __getitem__(self, n):
        if isinstance(n, int) and n >= 1000:
            return next((x for x in self[:-1] if x['m_id'] == n), {
                'timed': [], 'equipped': []})
        return list.__getitem__(self, n)


def compare(case, table, before, after):
    """[what is wrong], [the paths the case explains]."""
    wrong, known = [], []
    for key, want in case.get('expect', {}).items():
        who_, offset = key if isinstance(key, tuple) else (case.get('on', 1), key)
        a, b = before[who_], after[who_]
        word = isinstance(offset, str) and offset.startswith('word ')
        if word:  # part of a wider member
            offset = int(offset[5:], 16)
            path, skip = path_of(table, 'CGameSprite', offset & ~3, a), offset & 3
        else:
            path = offset if isinstance(offset, str) else path_of(
                table, 'CGameSprite', offset, a)
        known.append((who_, path))
        x, y = a.get(path, 0), b.get(path, 0)
        if word:
            x, y = (v >> 8 * skip & 0xFFFF for v in (x, y))
        if callable(want):
            ok, text = want(x, y, b), 'the rule in the case'
        elif isinstance(want, str) and not re.fullmatch('.-?(0x[0-9A-Fa-f]+|[0-9]+)', want):
            ok, text = y == want[1:], want[1:]
        elif isinstance(want, str):  # '=N', '|N', '&N'
            n = int(want[1:], 0)
            goal = {'=': n, '|': x | n, '&': x & n}[want[0]]
            ok, text = y == goal, str(goal)
        else:
            ok, text = y == x + want, str(x + want)
        if not ok:
            wrong.append('character %d, %s: was %s, is %s, wanted %s' % (
                who_, path, x, y, text))
    if case.get('same'):
        on = case.get('on', 1)
        for k in sorted(set(before[on]) | set(after[on])):
            if (k not in LISTS and not RESTLESS.search(k)
                    and before[on].get(k, 0) != after[on].get(k, 0)):
                wrong.append('%s changed: %s to %s' % (
                    k, before[on].get(k, 0), after[on].get(k, 0)))
    for add, key in ((True, 'effects'), (False, 'gone')):
        for want in case.get(key, []):
            want = dict(want)
            on = want.pop('on', case.get('on', 1))

            def match(e):
                return all((v(e.get(k, 0)) if callable(v) else e.get(k, 0) == v)
                           for k, v in want.items())
            count = [sum(match(e) for e in d[on]['timed'] + d[on]['equipped'])
                     for d in (before, after)]
            if (count[1] <= count[0]) if add else (count[1] >= count[0]):
                wrong.append('character %d: effect %s %s (%d before, %d after)'
                             % (on, want, 'did not come' if add else 'is still'
                                ' there', count[0], count[1]))
    # What there is of now and was not before: new projectiles by their place
    # in the list (it only grows), new creatures and objects by their id.
    a, b = (d['made'] for d in (before[0], after[0]))
    old = {x.get('m_id') for x in a['creatures'] + a['objects']}
    new = {'shots': b['projectiles'][len(a['projectiles']):],
           'creatures': [x for x in b['creatures'] if x['m_id'] not in old],
           'objects': [x for x in b['objects'] if x.get('m_id') not in old]}

    def fits(e, want):
        return all(
            any(fits(x, v) for x in e['effects'] + e.get('timed', [])
                + e.get('equipped', [])) if k == 'effect'
            else v(e.get(k, 0)) if callable(v) else e.get(k, 0) == v
            for k, v in want.items())
    for key, there in new.items():
        for x in there:
            x.setdefault('effects', [])
        for want in case.get(key, []):
            want = dict(want)
            n, count = want.pop('n', None), None
            count = sum(fits(x, want) for x in there)
            if (count == 0) if n is None else (count != n):
                wrong.append('%s: %d new ones are %s, of %s' % (
                    key, count, want, [(x.get('return'), x.get('asked'), x.get(
                        'm_projectileType'), x.get('class')) for x in there]))
    # An object that was there already, by some of its values before.
    for find, want in case.get('objects_are', []):
        ids = [x.get('m_id') for x in a['objects'] if fits(dict(x, effects=[]), find)]
        got = [x for x in b['objects'] if x.get('m_id') in ids]
        if not got or not any(fits(dict(x, effects=[]), want) for x in got):
            wrong.append('object %s: %s, wanted %s' % (
                find, [{k: x.get(k, 0) for k in want} for x in got], want))
    for want in case.get('absent', []):
        on = after[case.get('on', 1)]
        if any(all(e.get(k, 0) == v for k, v in want.items())
               for e in on['timed'] + on['equipped']):
            wrong.append('effect %s is there' % want)
    return wrong, known


# What changes by itself from one moment to the next.
RESTLESS = re.compile(r'field_(44A|54C|70F\w|72E\w)$|m_canBeSeen|m_rand|AUCounter'
                      r'|m_lastRegen|m_nBounceC|m_noActionC|CommandPause'
                      r'|m_modalCounter|m_tempStats'
                      # which of its armour's sounds comes next, by chance
                      r'|animation\.field_3F2|m_sndArmor\[\d\]\.cResRef')


LISTS = ('timed', 'equipped', 'made', 'effects')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('functions', nargs='*')
    p.add_argument('--exe', default=saves.DEFAULT_EXE)
    p.add_argument('--windows', action='store_true',
                   help='the Windows build, headless, through play.py (name '
                   'its --game too)')
    p.add_argument('--game', default=os.environ.get('IWD2R_TEST_IWD2EE_FINAL')
                   or os.path.expanduser('~/.local/share/iwd2r/iwd2ee-game-final'))
    p.add_argument('--saves', default=os.environ.get('IWD2R_TEST_IWD2EE_SAVES')
                   or os.path.join(saves.DEFAULT_GAME, 'mpsave'))
    p.add_argument('--save', default=SAVE)
    p.add_argument('--opcodes', default='all')
    p.add_argument('--timeout', type=int, default=900)
    p.add_argument('--jobs', type=int, default=2, help='engines at once')
    p.add_argument('--run', type=int, help=argparse.SUPPRESS)
    p.add_argument('--keep', action='store_true')
    p.add_argument('--quiet-diff', action='store_true')
    p.add_argument('--list', action='store_true')
    args = p.parse_args(argv)
    cases = [c for c in CASES if not args.functions or c['fn'] in args.functions]
    if args.list:
        for c in cases:
            print('%-9s %s' % (c['fn'], c['what']))
        print('%d functions' % len({c['fn'] for c in cases}))
        return 0
    table, failed = layout(), 0
    # One engine per save and `run`, each in a process of its own.
    runs = {}
    for c in cases:
        runs.setdefault((c.get('save', args.save), c.get('run')), []).append(c)
    for save in {save for save, _ in runs}:
        if not os.path.isdir(os.path.join(args.saves, save)):
            print('[iwd2r-skip] no save %s in %s' % (save, args.saves))
            return 77
    if args.run is not None:
        (save, _), some = list(runs.items())[args.run]
        return min(play(args, table, save, some), 125)

    def one(n):
        return subprocess.run(
            [sys.executable, '-u', os.path.abspath(__file__), '--run', str(n)]
            + (sys.argv[1:] if argv is None else list(argv)),
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with concurrent.futures.ThreadPoolExecutor(max(1, args.jobs)) as pool:
        done = list(pool.map(one, range(len(runs))))
        for n, r in enumerate(done):
            if r.returncode != 0:
                # A wait counts pictures and the engine's clock is the real
                # one: on a busy machine a spell comes too late for its case.
                print('%s\n-- once more, on its own' % '\n'.join(
                    x for x in r.stdout.splitlines() if not x.startswith('ok')))
                r = one(n)
            print(r.stdout, end='', flush=True)
            failed += r.returncode
    print('%d cases, %d wrong' % (len(cases), failed))
    return 1 if failed or not cases else 0


def on_game_thread(expr):
    """A line that starts with @ says itself what it is for."""
    return expr if expr.startswith('@') else '@async ' + expr


def play(args, table, save, cases):
    """One run of the engine: how many things were wrong."""
    scenario, evals = LOAD, ['%s @async IEex_IsGamePaused()' % c for c in
                             ('loaded', 's0', 'b0')]
    for i, c in enumerate(cases):
        # An effect that is just over has left its values behind until the
        # effects are gone through once more, in the original too: any new
        # effect makes the engine do that.
        for n in sorted({c.get('on', 1), c.get('source', 0)}):
            evals.append('s%d @async IEex_ApplyEffectToActor(%s, %s)' % (
                i, who(n), lua({'opcode': 0, 'target': 2, 'timing': 0,
                                'parent_resource': 'IWD2RTS0'})))
        for e in c.get('before', []):
            evals.append('s%d %s' % (i, on_game_thread(e)))
        evals.append('b%d %s' % (i, on_game_thread(
            apply(c) if 'effect' in c or not c.get('call') else c['call'])))
        for e in [x for x, _ in c.get('lua', [])] + c.get('after', []):
            evals.append('a%d %s' % (i, on_game_thread(e)))
        scenario += 'checkpoint s%d\nwait %d\ncheckpoint b%d\nwait %d\n%s' \
            'checkpoint a%d\nwait %d\n' % (
                i, c.get('settle', 4), i, c.get('wait', 12),
                c.get('clicks', ''), i, c.get('rest', 70))
    scenario += 'quit\n'
    root = boot.make_root('iwd2ee-rules-', args.windows)
    out, lines, code = boot.start(save, args, root, scenario, evals,
                                  {'IWD2R_IWD2EE_DUMP': '@OUT@',
                                   'IWD2R_INI_OVERRIDE': ';'.join(
                                       saves.OVERRIDES + [NO_AUTO_PAUSE])})
    prefix, failed = 'iwd2ee-eval: ', 0
    if code != 0:
        print('WRONG  the engine ended with %s' % code)
        failed += 1
    for i, c in enumerate(cases):
        try:
            before, after = State(), State()
            for tag, to in (('b%d', before),
                            ('b%d-evaluated' if c.get('now') else 'a%d', after)):
                with open(os.path.join(out, 'creatures-%s.json' % (tag % i))) as f:
                    d = json.load(f)
                to += sorted((x for x in d['creatures'] if x['portrait'] >= 0),
                             key=lambda x: x['portrait'])
                to += [x for x in d['creatures'] if x['portrait'] < 0]
                for x in to:
                    x['made'] = d
                    x.update(('global:' + k, v) for k, v in d['globals'].items())
                to.append(d['time'])
            wrong, known = compare(c, table, before, after)
            for expr, want in c.get('lua', []):
                said = [x[len(prefix):] for x in lines if x.startswith(
                    '%sa%d: %s = ' % (prefix, i, on_game_thread(expr)))]
                got = said[0].rpartition(' = ')[2].strip() if said else None
                if got != want:
                    wrong.append('%s is %s, wanted %s' % (expr, got, want))
        except (OSError, ValueError, KeyError) as e:
            wrong, known = ['no state to compare: %r' % e], []
            before, after = [], []
        print('%s  %-9s %s' % ('WRONG' if wrong else 'ok   ', c['fn'], c['what']))
        for w in wrong:
            print('         ' + w)
        failed += bool(wrong)
        if (before and after and before[-1] == after[-1]
                and not c.get('now') and not c.get('pauses')):
            print('WRONG    no game time passed')
            failed += 1
        if args.quiet_diff:
            continue
        for n, (a, b) in enumerate(zip(before[:-1], after[:-1])):
            if n not in (c.get('on', 1), c.get('source', 0)):
                continue
            changed = ['%s %s>%s' % (k, a.get(k, 0), b.get(k, 0))
                       for k in sorted(set(a) | set(b))
                       if k not in LISTS and (n, k) not in known
                       and not RESTLESS.search(k)
                       and a.get(k, 0) != b.get(k, 0)]
            if changed:
                print('         %d also: %s' % (n, ', '.join(changed)[:600]))
    for line in lines:
        if line.startswith(prefix) and ' ERROR ' in line:
            print('WRONG  ' + line)
            failed += 1
    failing = {x for c in cases for x in c.get('fails', [])}
    with open(os.path.join(out, 'gaps.jsonl')) as f:
        for line in f:
            e = json.loads(line)
            if e['kind'] in ('lua-error', 'lua-syntax') and e['key'] in failing:
                failing.discard(e['key'])
                continue
            if (e['kind'] == 'lua-error'
                    and e['key'].split(':')[0] in LUA_BUGS):
                continue
            if (e['kind'] in ('view-stale', 'view-gone')
                    and function_at(e['site']) in READS_DELETED):
                continue
            if e['kind'] not in boot.HARMLESS:
                print('WRONG  %s x%d: %s | %s | %s' % (
                    e['kind'], e['count'], e['key'], e['detail'][:400], e['site']))
                failed += 1
    for key in failing:
        print('WRONG  no error was logged for %s' % key)
        failed += 1
    print('run in %s' % out)
    return failed


if __name__ == '__main__':
    sys.exit(main())

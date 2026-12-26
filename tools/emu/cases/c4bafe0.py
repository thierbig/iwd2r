"""0x4BAFE0 CGameEffectPetrification::ApplyEffect(this, CGameSprite*).

A Death effect (flags 0x10) goes to the creature as a message, except in a cut
scene.  The original sends a copy of the effect and deletes the first one
(0x4BB089, 0x4BB0E7) and gives it the source of this effect (0x4BB098); ours
sends the first one.  The planted copy is the effect
itself, so that both messages name the same block.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BAFE0, 'CGameEffectPetrification')


def tune(m, inp, addrs):
    for spec in m.stubs.values():
        if spec['name'] in ('Copy', 'Delete'):
            spec['action'] = lambda mc, raw: (raw[0], None)
            spec['inline_ok'] = True


build = t.builder(CASE, tune)

SETS = {f'cut{c}-{n}': {**s, 'game': {'cutscene': c}} for c in (0, 1, 2) for n, s in t.grid(amounts=(5,), state=('clear',)).items()}

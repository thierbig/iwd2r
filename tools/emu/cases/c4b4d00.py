"""0x4B4D00 CGameEffectSexChange::ApplyEffect(this, CGameSprite*).

Flags 0 swaps the gender, 1 sets it; bit 0x10 of the animation is the female one.
The second gender test of the start type reads the current, already swapped type
(0x4B4E8A).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4D00, 'CGameEffectSexChange')


def tune(m, inp, addrs):
    """The new animation object is what 0x6A1800 returns."""
    spec = next(s for s in m.stubs.values() if s['name'] == 'SetAnimationType')
    act = spec['action']
    spec['action'] = lambda mc, raw: (mc.new_anim, act(mc, raw)[1])


build = t.builder(CASE, tune)

SETS = {
    f'{n}-gender{a}{b}-anim{x:x}-seq{q}': {
        **s, 'sraw': {0x34: (1, a), 0x3E0E: (1, b), 0x5C4: (4, x), 0x5348: (2, q), 0x5380: (2, 7)}}
    for a, b in ((1, 1), (2, 2), (1, 2), (2, 1), (4, 4)) for x, q in ((0x6000, 0), (0x6110, 5))
    for n, s in t.grid(flags=(0, 1, 2), amounts=(1, 2, 4), secondary=(1,), state=('clear',)).items()
}

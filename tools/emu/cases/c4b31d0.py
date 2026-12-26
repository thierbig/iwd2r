"""0x4B31D0 CGameEffectAnimationChange::ApplyEffect(this, CGameSprite*).

The creature becomes the animation in the amount: equipment off, out of the
search map, a new animation object, back in, equipment on.  A permanent effect
stores the whole dword in the header (0x4B31FD); ours stores its low word, so
the amounts stay below 0x10000 like every animation number.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B31D0, 'CGameEffectAnimationChange')


def tune(m, inp, addrs):
    """The new animation object is what 0x6A1800 returns."""
    spec = next(s for s in m.stubs.values() if s['name'] == 'SetAnimationType')
    act = spec['action']
    spec['action'] = lambda mc, raw: (mc.new_anim, act(mc, raw)[1])


build = t.builder(CASE, tune)

SETS = {
    f'{n}-area{r}-list{y}-path{p}-old{o:x}': {**s, 'area': r, 'raw': {0x188: (4, b), 0x18C: (4, o)},
                                            'sraw': {0x5C4: (4, 0x6000), 0x5382: (4, p), 0x5380: (2, 7), 0x54A8: (4, 1)},
                                            'ret': {'GetListType': y}}
    for r, y, p, b, o in ((True, 1, 0, 0, 0xFFFFFFFF), (True, 3, 1, 1, 0x6000), (False, 1, 1, 0, 0xFFFFFFFF),
                          (True, 2, 0, 5, 0), (True, 0, 0, 0, 1))
    for n, s in t.grid(flags=(0,), amounts=(0xE410, 0x6100), secondary=(1,), state=('clear',)).items()
}

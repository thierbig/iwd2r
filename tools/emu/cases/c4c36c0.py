"""0x4C36C0 CGameEffectDisguise::ApplyEffect(this, CGameSprite*).

The animation in the amount, or with 0 a commoner of the creature's gender and
race; as animation change (0x4B31D0), then a jump on the spot and the idle
sequence.  Ours asks for the object type once more.

The exe stores the animation DWORD-wide (0x4c3789), clearing the WORD after
the ID (CCreatureFileHeader field_22, the character-screen changed marker) --
the decide-field22* sets plant it non-zero to see that store.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C36C0, 'CGameEffectDisguise')


def tune(m, inp, addrs):
    """The new animation object is what 0x6A1800 returns."""
    spec = next(s for s in m.stubs.values() if s['name'] == 'SetAnimationType')
    act = spec['action']
    spec['action'] = lambda mc, raw: (mc.new_anim, act(mc, raw)[1])
    t.uncompared(m, 'GetAIType')


build = t.builder(CASE, tune)

SETS = {
    **{f'{n}-gender{g}-race{r}-area{b}-load{u}': {
        **s, 'area': b, 'raw': {0x188: (4, u), 0x18C: (4, 0xFFFFFFFF if u else 7)},
        'sraw': {0x5C4: (4, 0x6000), 0x5382: (4, u), 0x5380: (2, 7), 0x54A8: (4, 1), 0x72B6: (4, u),
                 0x34: (1, g), 0x26: (1, r)}}
       for b, u in ((True, 0), (True, 1), (False, 0)) for g in range(4) for r in range(9)
       for n, s in t.grid(flags=(0,), amounts=(0, 0xE410), secondary=(1,), state=('clear',)).items()},
    **{f'decide-field22{tag}': {
        **s, 'area': False, 'raw': {0x188: (4, 0), 0x18C: (4, 7)},
        'sraw': {0x5C4: (4, 0x12346000), 0x5382: (4, 0), 0x5380: (2, 7), 0x54A8: (4, 1), 0x72B6: (4, 0),
                 0x34: (1, 1), 0x26: (1, 1)}}
       for tag, amount in (('amt', 0xE410), ('commoner', 0), ('high', 0x1E410))
       for n, s in t.grid(flags=(0,), amounts=(amount,), durations=(1,), secondary=(1,),
                          state=('clear',)).items()},
}

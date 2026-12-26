"""0x569BD0 IcewindCGameEffectUnconsciousness::ApplyEffect(this, CGameSprite*).

Helpless and asleep, icon 88; the first application queues a wake-up sequence for
the time that is left; the sleep sequence starts unless one of 5, 14, 15 runs.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x569BD0, 'IcewindCGameEffectUnconsciousness')
build = t.builder(CASE)

SETS = {
    f'{n}-seq{q}': {**s, 'sraw': {0x5348: (2, q)}}
    for q in range(0, 20) for n, s in t.grid(amounts=(5,), durations=(1,), state=('clear',)).items()
}

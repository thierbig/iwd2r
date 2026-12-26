"""0x4B1430 CGameEffectSleep::ApplyEffect(this, CGameSprite*).

Asleep and helpless, permanently in the header or with icon 14; the first
application of a limited one queues a wake-up sequence for the time that is left;
the sleep sequence starts unless one of 5, 14, 15 runs.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B1430, 'CGameEffectSleep')
build = t.builder(CASE)

SETS = {
    f'{n}-seq{q}': {**s, 'sraw': {0x5348: (2, q)}}
    for q in range(0, 20) for n, s in t.grid(amounts=(5,), state=('clear',)).items()
}

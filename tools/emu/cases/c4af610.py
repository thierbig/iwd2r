"""0x4AF610 CGameEffectPoison::ApplyEffect(this, CGameSprite*).

Text, icon 6, poisoned; flags 2 to 7 choose the damage and its period (3 is one
point every amount of seconds, 7 takes the period from the second amount), 6 also
holds the creature; 8 is a constitution loss sent by message, whose resref is not
compared: the original leaves it unset.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4AF610, 'CGameEffectPoison')
build = t.builder(CASE)

SETS = {
    n: {**s, 'res': b'', 'raw': {0x5C: (4, 77), 0x90: (4, 0x49575053), 0x94: (4, 0x323137)}}
    for n, s in t.grid(flags=(1, 2, 3, 4, 5, 6, 7, 8, 9), amounts=(5, 3), durations=(1, 0x1000)).items()
}

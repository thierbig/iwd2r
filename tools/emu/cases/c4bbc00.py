"""0x4BBC00 CGameEffectSetSequence::ApplyEffect(this, CGameSprite*).

The sequence in the flags, unless the creature is dead.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BBC00, 'CGameEffectSetSequence')
build = t.builder(CASE)

SETS = {
    f'{n}-dead{d:x}': {**s, 'spr': {**s['spr'], ('temp', 0, 4): d}}
    for d in (0, 0x800, 0xFFFFF7FF, 0x400)
    for n, s in t.grid(flags=(0, 5, 0x105), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)).items()
}

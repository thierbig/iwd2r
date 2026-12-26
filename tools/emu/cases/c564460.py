"""0x564460 IcewindCGameEffectAnimationRemove::ApplyEffect(this, CGameSprite*).

The creature vanishes; in a network game a message tells the others.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x564460, 'IcewindCGameEffectAnimationRemove')
build = t.builder(CASE)

SETS = t.control(t.grid(amounts=(5,), durations=(1,), secondary=(1,), state=('clear',)))

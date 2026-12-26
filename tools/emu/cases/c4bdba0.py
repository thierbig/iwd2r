"""0x4BDBA0 CGameEffectRestoreMovementRate::ApplyEffect(this, CGameSprite*).

The animation gets its own speed back; movement rate effects go from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BDBA0, 'CGameEffectRestoreMovementRate')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))

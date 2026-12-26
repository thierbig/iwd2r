"""0x4B8A90 CGameEffectImmuneToWeapon::ApplyEffect(this, CGameSprite*).

Flags 0 to 11 choose the item flags and enchantment the creature is immune to.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8A90, 'CGameEffectImmuneToWeapon')
build = t.builder(CASE)

SETS = t.grid(flags=tuple(range(14)), amounts=(5, -1), durations=(1,), secondary=(1,), state=('clear',))

"""0x4BE930 CGameEffectRestrictEquipItemType::ApplyEffect(this, CGameSprite*).

Flags 0 forbids to equip, others to use, the item type in the flags with the message in the amount.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BE930, 'CGameEffectRestrictEquipItemType')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 30), amounts=(5, -1), durations=(1,), secondary=(1,), state=('clear',))

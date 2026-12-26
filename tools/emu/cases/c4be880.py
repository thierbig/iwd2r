"""0x4BE880 CGameEffectRestrictEquipItem::ApplyEffect(this, CGameSprite*).

Flags 0 forbids to equip, others to use, the item named in the effect with the message in the amount.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BE880, 'CGameEffectRestrictEquipItem')
build = t.builder(CASE)

SETS = {n: {**s, 'res': b'00HALB13'} for n, s in t.grid(flags=(0, 1), amounts=(5, -1), durations=(1,), secondary=(1,), state=('clear',)).items()}

"""0x4B1340 CGameEffectSilence::ApplyEffect(this, CGameSprite*).

Text 14676, icon 34, silenced in the derived state and, when permanent, in the header.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B1340, 'CGameEffectSilence')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))

"""0x4B2560 CGameEffectStun::ApplyEffect(this, CGameSprite*).

Flags 2 is power word stun (0x4B2680, runs for real); otherwise text 1280, icon 44, stunned and helpless.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B2560, 'CGameEffectStun')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2), amounts=(5,))

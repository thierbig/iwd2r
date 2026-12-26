"""0x56AAE0 IcewindCGameEffectTortoiseShell::ApplyEffect(this, CGameSprite*).

Once: text 17063, spell state, visual effect, icon 125, held and helpless, the damage it absorbs; a second one ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56AAE0, 'IcewindCGameEffectTortoiseShell')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))

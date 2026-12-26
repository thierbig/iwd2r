"""0x4B53A0 CGameEffectBlindness::ApplyEffect(this, CGameSprite*).

Text 14674; once: blind, icon 8, -2 armor class unless the creature has Blind-Fight.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B53A0, 'CGameEffectBlindness')
build = t.builder(CASE)

SETS = {f'{n}-feat{f}': {**s, 'ret': {'HasFeat': f}} for f in (0, 1) for n, s in t.grid(amounts=(5,)).items()}

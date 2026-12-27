"""0x5601E0 IcewindCGameEffectVisualSpellHit::ApplyEffect, in a made-up world (tools/emu/world.py).

5 sets: 3 drawn by the search in that module plus 2 deciding sets --
draw-1 drives pSprite->m_pArea == NULL (exe 0x560205: m_done = TRUE,
return FALSE) and draw-2 plants m_sourceRes so byte[2] == 'P'
(exe 0x56023d: bPriest = TRUE).  They reach 16 of the 17 basic blocks
of the original; the last (0x560297) is the je-target of new(0x24)
== NULL, a failed new.
"""
import world

CASE = world.case(0x5601E0, 296, 'IcewindCGameEffectVisualSpellHit', 'IcewindCGameEffectVisualSpellHit::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'arg0.m_pArea': 0}, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {'this.m_sourceRes': b'ABPdefg\x00'}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 1, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

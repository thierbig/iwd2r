"""0x545BC0 CRuleTables::GetFeatDescription, in a made-up world (tools/emu/world.py).

5 sets; they reach 20 of the 20 basic blocks of the original.  The
plain draws never break out of the scan loop with a MATCH (drawn id
cells come from world.py's NUMBERS pool and never equal the drawn
id), so the in-bounds arm of the second parse (exe 0x545C51/0x545C55/
0x545C6A) stayed untested until draw-0 was steered: arg0 pinned to 12
and m_tFeats widened to 4 columns, with seed 0 drawing a row-0 cell
that parses to 12.
"""
import world

CASE = world.case(0x545BC0, 209, 'CRuleTables', 'CRuleTables::GetFeatDescription', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 12, 'this.m_tFeats.m_nSizeX': 4}, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 10, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-4': {'seed': 4, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

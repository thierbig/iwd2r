"""0x768730 CSpawnFile::Execute, in a made-up world (tools/emu/world.py).

4 sets.  CSpawnFile IS a CTypedPtrList: its base m_pNodeHead at +4 has no
declared leaf, so the world draws it as a raw &0x303 scalar whose value
walks off mapped memory.  Seeds 50 and 52 settle into a walkable node
chain (settle() plants 'this.0x4' as a found-by-use pointer), and the
sets that force the network branch true use them; seeds 0/1 keep the
branch false and return before the walk.
"""
import world

CASE = world.case(0x768730, 104, 'CSpawnFile', 'CSpawnFile::Execute')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    # CSpawnFile IS a CTypedPtrList: its base m_pNodeHead at +4 has no
    # declared leaf, so the world draws it as a raw &0x303 scalar whose
    # value walks off mapped memory.  Seeds 49/50/52 draw head == 0 (the
    # loop test at 0x768775 skips the walk), so the sets that force the
    # network branch true use them and stay inside mapped memory.
    'draw-2': {'seed': 52, 'set': {'chitin.cNetwork.m_nServiceProvider': 0, 'chitin.cNetwork.m_bIsHost': 0}},
    'draw-3': {'seed': 50, 'set': {'chitin.cNetwork.m_bIsHost': 1, 'chitin.cNetwork.m_nServiceProvider': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

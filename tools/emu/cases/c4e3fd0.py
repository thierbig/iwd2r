"""0x4E3FD0 CUIControlTextDisplay::GetItemBossPosition, in a made-up world (tools/emu/world.py).

3 seed sets from the search reach 5 of the 6 basic blocks of the
original; the match arm 0x4E3FE9 needs a string whose m_posBoss equals
its own node address, so the boss-match sets pin that cell to the node
itself (n0 sits at 0x20330100): arg0=1 walks on past the match (all 6
blocks), arg0=0 returns the POSITION.
"""
import world

CASE = world.case(0x4E3FD0, 40, 'CUIControlTextDisplay', 'CUIControlTextDisplay::GetItemBossPosition')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'boss-match-walk-on': {'seed': 0, 'set': {'arg0': 1, 'this.m_plstStrings.n0.data.0x8': 0x20330100}},
    'boss-match-return': {'seed': 0, 'set': {'arg0': 0, 'this.m_plstStrings.n0.data.0x8': 0x20330100}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

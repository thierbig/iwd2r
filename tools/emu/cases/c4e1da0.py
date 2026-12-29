"""0x4E1DA0 CUIControlTextDisplay::~CUIControlTextDisplay, in a made-up world (tools/emu/world.py).

4 sets reach all 22 basic blocks of the original: the 3 search sets walk
a 2-node list whose nodes all have non-null data, so the loop tail
0x4e1e15 (test ebp,ebp; jne loop) only ever runs as a FALLTHROUGH out of
the body 0x4e1e12 and the block counter never sees it. 'null-data'
(added by hand) pins this.m_plstStrings.n0.data to 0: the exe's je
0x4e1df1 (node data == 0, skip the delete pair) then JUMPS to 0x4e1e15
and it counts; both sides skip the delete of that node.
Left out: the text freed inside the destructor of an empty string.
"""
import world

CASE = world.case(0x4E1DA0, 292, 'CUIControlTextDisplay', 'CUIControlTextDisplay::~CUIControlTextDisplay')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 13},
    'null-data': {'seed': 1, 'set': {'this.m_plstStrings.n0.data': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

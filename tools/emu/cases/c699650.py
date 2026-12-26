"""0x699650 CScreenWorldMap::~CScreenWorldMap, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original. the area rectangles' array is dead afterwards: ours clears it, the original only frees it
"""
import world

CASE = world.case(0x699650, 262, 'CScreenWorldMap', 'CScreenWorldMap::~CScreenWorldMap', skip=('this+0x100e', 'this+0x100f', 'this+0x1010', 'this+0x1011', 'this+0x1012', 'this+0x1013', 'this+0x1014', 'this+0x1015', 'this+0x1016', 'this+0x1017', 'this+0x1018', 'this+0x1019', 'this+0x101a', 'this+0x101b', 'this+0x101c', 'this+0x101d', 'this+0x101e', 'this+0x101f', 'this+0x1020', 'this+0x1021'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_aAreaRect.0x4': '&rects:DWORD'}},
    'draw-1': {'seed': 1, 'set': {'this.m_aAreaRect.0x4': '&rects:DWORD'}},
    'draw-2': {'seed': 2, 'set': {'this.m_aAreaRect.0x4': '&rects:DWORD'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

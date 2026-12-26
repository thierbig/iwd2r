"""0x5957C0 CInfButtonArray::sub_5957C0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 30
basic blocks of the original.
No set reaches 0x5958C7 (CVidCell::SequenceSet), 0x5958D6, 0x5958E0, 0x5958E5,
0x5958E8, 0x5958F0, 0x5958F1 (CVidCell::FrameSet), 0x5958F9, 0x595932
(CVidCell::SequenceSet), 0x595941, 0x595951, 0x595952 (CVidCell::FrameSet),
0x59595A, 0x59597A.
"""
import world

CASE = world.case(0x5957C0, 469, 'CInfButtonArray', 'CInfButtonArray::sub_5957C0', real=('CAIObjectType::SetRadius', 'CAIObjectType::SetRadius'))

SETS = {
    'draw-0': {'seed': 586},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

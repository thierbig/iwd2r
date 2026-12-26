"""0x610540 CScreenCreateChar::StartCreateChar, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 37 of the 51
basic blocks of the original.
No set reaches the assertions at 0x6106FD, 0x6107C0, 0x6107E7. No set reaches
0x6105B1, 0x6105C5 (CResRef::operator!=), 0x6105D3, 0x6105D7, 0x6105DD
(CRes::CancelRequest), 0x6105F8 (CResRef::operator=), 0x61060F, 0x6106CA.
"""
import world

CASE = world.case(0x610540, 781, 'CScreenCreateChar', 'CScreenCreateChar::StartCreateChar', real=('CCreatureFile::CCreatureFile', 'CCreatureFile::SetResRef', 'CCreatureFile::GetData', 'CCreatureFile::GetDataSize', 'CCreatureFile::ReleaseData', 'CCreatureFile::~CCreatureFile', 'CGameAnimationType::GetEllipseRect', 'CCreatureFile::GetResRef'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 2, 'arg1': 1}},
    'draw-1': {'seed': 0, 'set': {'arg0': 2, 'arg1': 1, 'GetResObject#0.ret': 0}},
    'draw-2': {'seed': 3, 'set': {'arg0': 1, 'arg1': 4}},
    'draw-3': {'seed': 1, 'set': {'arg0': 2, 'arg1': 1}},
    'draw-4': {'seed': 2, 'set': {'arg0': 4, 'arg1': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

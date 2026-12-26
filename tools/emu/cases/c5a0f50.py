"""0x5A0F50 CInfGame::ImportCharacter, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 144 of the 181
basic blocks of the original.
"""
import world

CASE = world.case(0x5A0F50, 2862, 'CInfGame', 'CInfGame::ImportCharacter', real=('CCreatureFile::ReleaseData', 'CResBIO::Release', 'CResCHR::Release', 'CGameObject::GetPos'))

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 841888342,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 804,
    }},
    'draw-1': {'seed': 3, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 0,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 373,
        'GetResObject#0.ret': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 841888342,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 804,
    }},
    'draw-3': {'seed': 3, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 841888342,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 373,
    }},
    'draw-4': {'seed': 7, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 841888342,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 16923,
    }},
    'draw-5': {'seed': 2, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 841888342,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 804,
    }},
    'draw-6': {'seed': 3, 'set': {
        'Demand#0.ret': '&chr:DWORD',
        'chr.0x0': 542263363,
        'chr.0x4': 841888342,
        'chr.0x28': 548,
        'chr.0x2c': 256,
        'GetResObject#0.ret.m_nResSizeActual': 804,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

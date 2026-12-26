"""0x60CA10 CScreenCreateChar::ResetFeatsPanel, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 93 of the 100
basic blocks of the original.
No set reaches the assertions at 0x60CE07, 0x60CE43. No set reaches 0x60CBBF,
0x60CC2E (CGameSprite::SetFeatValue), 0x60CCCF.
"""
import world

CASE = world.case(0x60CA10, 1182, 'CScreenCreateChar', 'CScreenCreateChar::ResetFeatsPanel', real=('CGameSprite::GetFeatValue', 'CGameSprite::SetFeatValue', 'CRuleTables::GetFeatId'))

SETS = {
    'draw-0': {'seed': 21, 'set': {
        'arg1.m_startTypeAI.m_nClass': 3,
        'GetSpecialization#0.ret': 131072,
        'chitin.m_pObjectGame.m_ruleTables.m_tFeats.m_nSizeY': 1,
    }},
    'draw-1': {'seed': 16, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 1048576}},
    'draw-2': {'seed': 4, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 65536}},
    'draw-3': {'seed': 0, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 32768}},
    'draw-4': {'seed': 2, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 262144}},
    'draw-5': {'seed': 11, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 2097152}},
    'draw-6': {'seed': 3, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 4194304}},
    'draw-7': {'seed': 5, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 524288}},
    'draw-8': {'seed': 45, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 8388608}},
    'draw-9': {'seed': 6, 'set': {'arg1.m_startTypeAI.m_nClass': 1, 'GetSpecialization#0.ret': 65536}},
    'draw-10': {'seed': 19, 'set': {'arg1.m_startTypeAI.m_nClass': 3, 'GetSpecialization#0.ret': 1048576}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

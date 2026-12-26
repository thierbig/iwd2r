"""0x4BB110 CGameEffectPolymorph::ApplyEffect, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 79 of the 109
basic blocks of the original.
"""
import world

CASE = world.case(0x4BB110, 2051, 'CGameEffectPolymorph', 'CGameEffectPolymorph::ApplyEffect', real=('CGameAnimationType::GetEllipseRect', 'CMessage::CMessage', 'CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'this.m_res': b'DEFAULT\x00'}},
    'draw-1': {'seed': 11, 'set': {'this.m_res': b'DEFAULT\x00'}},
    'draw-2': {'seed': 4, 'set': {
        'this.m_res': b'DEFAULT\x00',
        'GetData#0.ret': 1,
        'GetDeny#0.out2.m_derivedStats.field_C': 18817,
        'GetDeny#0.out2.m_derivedStats.m_nResistAcid': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

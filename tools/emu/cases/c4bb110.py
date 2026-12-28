"""0x4BB110 CGameEffectPolymorph::ApplyEffect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 87 of the 109
basic blocks of the original. draw-6 keeps the mixed-case m_res regression
from commit c6767e5b3 (the exe uppercases the polymorph resref through
CResRef::operator=(const CString&) at 0x78acc0; ours passed it verbatim
until the fix). Unreached: 0x4bb1d9 0x4bb211 0x4bb21f 0x4bb223 0x4bb229
0x4bb242 0x4bb259 0x4bb2d5 0x4bb2ec 0x4bb314 0x4bb438 0x4bb462 0x4bb478
0x4bb51 and 8 further blocks the search could not open. draw-4 fixes the creature file's size: ours is done
at 0 (DEVIATION).
"""
import world

CASE = world.case(0x4BB110, 2051, 'CGameEffectPolymorph', 'CGameEffectPolymorph::ApplyEffect', real=('CGameAnimationType::GetEllipseRect', 'CMessage::CMessage', 'CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'arg0.m_animation.m_animation': 0, 'arg0.m_pArea': 0}},
    'draw-3': {'seed': 0, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-4': {'seed': 11, 'set': {'GetDataSize#0.ret': 0x400}},
    'draw-5': {'seed': 32},
    'draw-6': {'seed': 0, 'set': {'this.m_res': b'AbCdEfG\x00'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x4AB0A0 CGameEffectDamage::sub_4AB0A0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 28 of the 37
basic blocks of the original.
"""
import world

CASE = world.case(0x4AB0A0, 718, 'CGameEffectDamage', 'CGameEffectDamage::sub_4AB0A0', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'arg0.m_baseStats.m_colors[2]': 0}},
    'draw-1': {'seed': 0, 'set': {'arg0.m_baseStats.m_colors[2]': 8}},
    'draw-2': {'seed': 4, 'set': {'arg0.m_baseStats.m_colors[2]': 0, 'DisplayText#0.ret': 1}},
    'draw-3': {'seed': 4, 'set': {'arg0.m_baseStats.m_colors[2]': 0, 'CGameSprite->GetObjectType#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

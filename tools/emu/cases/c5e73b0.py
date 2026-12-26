"""0x5E73B0 CScreenCharacter::ResetScriptPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 44 of the 49
basic blocks of the original.
No set reaches the assertion at 0x5E73DD. No set reaches 0x5E74E9, 0x5E74F7.
"""
import world

CASE = world.case(0x5E73B0, 799, 'CScreenCharacter', 'CScreenCharacter::ResetScriptPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pScripts': 0}},
    'draw-1': {'seed': 593, 'set': {'this.m_pScripts': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_pScripts': 0, 'GetDeny#0.ret': 1}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 0, 'set': {
        'this.m_pScripts': 0,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetDeny#0.ret': 0,
    }},
    'draw-5': {'seed': 0, 'set': {'this.m_pScripts': 0, 'arg0.GetControl(0x4).m_plstStrings.0x4': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

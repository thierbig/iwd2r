"""0x5E73B0 CScreenCharacter::ResetScriptPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 46 of the 49
basic blocks of the original.
"""
import world

CASE = world.case(0x5E73B0, 799, 'CScreenCharacter', 'CScreenCharacter::ResetScriptPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pScripts': 0}, 'fix': {}},
    'draw-1': {'seed': 0, 'set': {'this.m_pScripts': 0, 'GetDeny#0.out2.m_special2Script': 0}, 'fix': {}},
    'draw-2': {'seed': 0, 'set': {'this.m_pScripts': 0, 'GetDeny#0.ret': 1}, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 593, 'set': {'this.m_pScripts': 0}, 'fix': {}},
    'draw-5': {'seed': 0, 'set': {'this.m_pScripts': 0}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 0, 'set': {
        'this.m_pScripts': 0,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetDeny#0.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

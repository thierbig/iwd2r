"""0x5D8570 CScreenCharacter::ResetExportPanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 18 of the 23
basic blocks of the original.
panel-null pins the manager's GetPanel(0xd) to 0 so the assert at
0x5D8586 (__LINE__: 2372) fires; pgame-null plants chitin.m_pObjectGame
= 0 for the assert at 0x5D85AD (2374); ctrl6-null keeps m_pCharacters
null (assert 2377 passes), lets GetImportCharacters return an object
(assert 2379 passes) and pins GetControl(6) to 0 so the assert at
0x5D8636 (2387) fires. The rest are dead `add esp` tails behind the
noreturn UtilAssert 0x780C00 calls.
"""
import world

CASE = world.case(0x5D8570, 271, 'CScreenCharacter', 'CScreenCharacter::ResetExportPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pCharacters': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'GetImportCharacters#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'UpdateCharacterList#0.ret': 3}},
    'draw-4': {'seed': 0, 'set': {'this.m_pCharacters': 0, 'UpdateCharacterList#0.ret': 1}},
    'panel-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0xd)': 0,
    }},
    'pgame-null': {'seed': 0, 'set': {
        'chitin.m_pObjectGame': 0,
    }},
    'ctrl6-null': {'seed': 0, 'set': {
        'this.m_pCharacters': 0,
        'this+0x30.GetPanel(0xd).GetControl(0x6)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x63C500 CScreenLoad::OnMainCancelButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 28 of the 29
basic blocks of the original.
"""
import world

CASE = world.case(0x63C500, 395, 'CScreenLoad', 'CScreenLoad::OnMainCancelButtonClick')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 21},
    'draw-4': {'seed': 6, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-5': {'seed': 2, 'set': {
        'chitin.cNetwork.m_nServiceProvider': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-6': {'seed': 6, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bArbitrationLockStatus': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

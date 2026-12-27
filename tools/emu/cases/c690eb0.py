"""0x690EB0 CScreenWorld::StopContainer, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 34 of the 36
basic blocks of the original. Steered sets reach 34 of 36 blocks: GetContainerType ret 2 enters the AMB_D05B PlayGUISound arm (690fc1/690fcf) and a pGame-NULL plant fires the line 5353 assert (690f4f). 690f64/690f8b are the add esp,0x10 tails behind the noreturn UtilAssert 0x780C00 calls (lines 5353/5355) - structurally dead.
"""
import world

CASE = world.case(0x690EB0, 432, 'CScreenWorld', 'CScreenWorld::StopContainer')

SETS = {
    'draw-0': {'seed': 19, 'fix': {}},
    'draw-1': {'seed': 10, 'fix': {}},
    'draw-2': {'seed': 6, 'fix': {}},
    'draw-3': {'seed': 13, 'fix': {}},
    'draw-4': {'seed': 20, 'fix': {}},
    'draw-5': {'seed': 6, 'set': {'this.m_cUIManager.m_bHidden': 1, 'GetContainerType#0.ret': 2}, 'fix': {}},
    'draw-6': {'seed': 4, 'fix': {}},
    'draw-7': {'seed': 22, 'set': {'chitin.m_pObjectGame': 0}, 'fix': {}},
    'draw-8': {'seed': 19, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-9': {'seed': 10, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x66C0F0 CScreenSpellbook::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

14 sets: the 10 search draws plus hand-steered ones for the error-state
switch arms (state 2 button >= 3, state 1 heal button, null game pointer).
They reach 45 of the 51 basic blocks of the original; the 6 misses are the
dead `add esp,0x10` tails after noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x66C0F0, 622, 'CScreenSpellbook', 'CScreenSpellbook::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 12, 'set': {'this.m_nErrorState': 2}},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 156, 'set': {'this.m_nErrorState': 1}},
    'draw-3': {'seed': 14},
    'draw-4': {'seed': 156, 'set': {'this.m_nErrorState': 2}},
    'draw-5': {'seed': 0},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 14, 'set': {'arg0': 0}},
    'draw-8': {'seed': 12, 'set': {'RestParty#0.ret': 2}},
    'draw-9': {'seed': 12, 'set': {'RestParty#0.ret': 1}},
    'state2-btn3': {'seed': 12,
                    'set': {'this.m_nErrorState': 2, 'this.m_nNumErrorButtons': 4, 'arg0': 3}},
    'null-game': {'seed': 12, 'set': {'chitin.m_pObjectGame': 0}},
    'heal-btn1': {'seed': 12,
                  'set': {'this.m_nErrorState': 1, 'this.m_nNumErrorButtons': 2, 'arg0': 1,
                          'RestParty#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

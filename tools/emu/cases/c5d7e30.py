"""0x5D7E30 CScreenCharacter::ResetCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

8 sets: 5 draws from the search plus 3 assert-firing sets; they reach
20 of the 25 basic blocks of the original.
Asserts fired: 0x5D7E46 (1961 pGame NULL via chitin.m_pObjectGame: 0),
0x5D7EE8 (1976 GetControl(1) NULL via arg0.GetControl(0x1): 0 — the
panel is arg0, the first declared parameter; the 1964 m_pPortraits ==
NULL and 1966 GetPortraits != NULL gates need this.m_pPortraits: 0 and
GetPortraits#0.ret: 1 first), 0x5D7F29 (1979 GetControl(0) NULL via
arg0.GetControl(0x0): 0 — GetControl(1) stays non-null, so the first
assert is passed and SetPortrait runs).
Still missed, all dead: the add-esp,0x10 tails 0x5D7E5B, 0x5D7E7E,
0x5D7EA7, 0x5D7EFD, 0x5D7F3E behind the noreturn assert 0x780C00.
"""
import world

CASE = world.case(0x5D7E30, 307, 'CScreenCharacter', 'CScreenCharacter::ResetCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pPortraits': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 1}},
    'draw-4': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'SetPortrait#0.ret': 0}},
    'pgame-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'portrait1-null': {'seed': 0,
                       'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 1, 'arg0.GetControl(0x1)': 0}},
    'portrait0-null': {'seed': 0,
                       'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 1, 'arg0.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

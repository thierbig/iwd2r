"""0x5E7FF0 CScreenCharacter::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

21 draw sets, found by the search in that module, plus 10 err* sets steered at
the missed branches; they reach 84 of the 93 basic blocks of the original.
The err* sets: the state-1 rest path with the heal-party flag (btn1 RestParty),
the per-state default assertions (arg0 3 against m_nNumErrorButtons 4), the
state-9 outer default, the state-7 HaveUnexportableItems split in both
directions (.ret 1 -> error-state 6 popup, .ret 0 -> the export path), the
state-6/state-7 export paths with m_nSelectedCharacter 0, m_nCharacters 2 and
a planted valid m_characters[0], and a NULL pGame for the 0x2826 assertion.
Still missed, after the steering:
- 0x5E82CC (state-7) and 0x5E8398 (state-6), the two m_pCharacters assertion
  call blocks: the preceding nCharacterId assertion at 0x5E8291/0x5E835x is
  reached (in err7-btn0-export/draw-1) but never passes; the exe reads the
  character id inline from [pGame+0x382e+4*i], which our planted
  m_characters (declared at 0x3816) does not move.
- 0x5E8035, 0x5E805C, 0x5E82A6, 0x5E82E1, 0x5E8372, 0x5E83AD, 0x5E83EA: the
  `add esp,0x10` continuations behind the assertion calls - unreachable,
  the assertions do not return. (0x5E8047 and 0x5E83D5, the assertion call
  blocks proper, are reached in nogame-10278/err9-btn0.)
"""
import world

CASE = world.case(0x5E7FF0, 1095, 'CScreenCharacter', 'CScreenCharacter::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 32, 'set': {'arg0': 0}},
    'draw-1': {'seed': 9, 'set': {'this.m_nErrorState': 6, 'chitin.m_pObjectGame.m_nCharacters': 11}},
    'draw-2': {'seed': 12, 'set': {'arg0': 2, 'this.m_nNumErrorButtons': 3}},
    'draw-3': {'seed': 27},
    'draw-4': {'seed': 10},
    'draw-5': {'seed': 12},
    'draw-6': {'seed': 9, 'set': {'this.m_nErrorState': 7}},
    'draw-7': {'seed': 9, 'set': {'this.m_nErrorState': 6}},
    'draw-8': {'seed': 26},
    'draw-9': {'seed': 32},
    'draw-10': {'seed': 10, 'set': {'arg0': 0}},
    'draw-11': {'seed': 26, 'set': {'this.m_nErrorState': 3}},
    'draw-12': {'seed': 26, 'set': {'this.m_nErrorState': 2}},
    'draw-13': {'seed': 12, 'set': {'this.m_nErrorState': 7}},
    'draw-14': {'seed': 0},
    'draw-15': {'seed': 9},
    'draw-16': {'seed': 9, 'set': {'this.m_nErrorState': 3}},
    'draw-17': {'seed': 26, 'set': {'this.m_nErrorState': 1}},
    'draw-18': {'seed': 26, 'set': {'chitin.m_pObjectGame.m_nCharacters': 2, 'this.m_nErrorState': 7}},
    'draw-19': {'seed': 31},
    'draw-20': {'seed': 10, 'set': {'this.m_nErrorState': 6}},
    'err1-btn1': {'seed': 26, 'set': {'arg0': 1, 'this.m_nErrorState': 1,
        'this.m_nNumErrorButtons': 3}},
    'err1-btn3': {'seed': 26, 'set': {'arg0': 3, 'this.m_nErrorState': 1,
        'this.m_nNumErrorButtons': 4}},
    'err3-btn3': {'seed': 26, 'set': {'arg0': 3, 'this.m_nErrorState': 3,
        'this.m_nNumErrorButtons': 4}},
    'err7-btn3': {'seed': 26, 'set': {'arg0': 3, 'this.m_nErrorState': 7,
        'this.m_nNumErrorButtons': 4}},
    'err9-btn0': {'seed': 26, 'set': {'this.m_nErrorState': 9}},
    'err7-btn0-unexport': {'seed': 26, 'set': {'arg0': 0, 'this.m_nErrorState': 7,
        'HaveUnexportableItems#0.ret': 1}},
    'err7-btn0-export': {'seed': 0, 'set': {'arg0': 0, 'this.m_nErrorState': 7,
        'HaveUnexportableItems#0.ret': 0, 'chitin.m_pObjectGame.m_nCharacters': 2}},
    'nogame-10278': {'seed': 0, 'set': {'arg0': 0, 'this.m_nNumErrorButtons': 3,
        'chitin.m_pObjectGame': 0}},
    'err7-export-valid': {'seed': 0, 'set': {'arg0': 0, 'this.m_nErrorState': 7,
        'HaveUnexportableItems#0.ret': 0, 'chitin.m_pObjectGame.m_nCharacters': 2,
        'this.m_nSelectedCharacter': 0, 'chitin.m_pObjectGame.m_characters[0]': 6}},
    'err6-export-valid': {'seed': 9, 'set': {'arg0': 0, 'this.m_nErrorState': 6,
        'chitin.m_pObjectGame.m_nCharacters': 2, 'this.m_nSelectedCharacter': 0,
        'chitin.m_pObjectGame.m_characters[0]': 6}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

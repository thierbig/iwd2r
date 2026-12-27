"""0x61E9C0 CUIControlButtonCharGenColorChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 72 of the 75
basic blocks of the original. The last three, 61eae4/61ec0e/61ecff, are the
add esp,0x10 after call 0x780c00 (assert, ends the run: the Demand line
14472 assert and the two engine-assert tails -- dead behind a noreturn
callee). 61ed54-61ed6e and 61ed79-61ed93 delete[] the C2DArray's
m_pNamesX/m_pNamesY: the world C2DArray::Load stub plants both when the set
says Load#0.names (real 2DAs carry a header line and row labels, so both
arms run on every loaded-table click; the real 0x402b70 fills +0x10 at
0x402eb1 and +0x14 at 0x40303b). draw-5 keeps the names NULL, which is what
puts the je-target heads 61ed71/61ed96 in the trace (fall-through enters
them mid-block, so the block hook only fires on the taken-je path). draw-3
takes the DELETED early return at 61ea65 before any Load; draw-13/draw-14
loop the GetDeny wait once: #0=5 DENIED, #1=0 SUCCESS.
"""
import world

CASE = world.case(0x61E9C0, 1130, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'Load#0.names': True,
        'GetDeny#0.ret': 5,
        'GetDeny#1.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
    }, 'fix': {}},
    'draw-1': {'seed': 10, 'set': {
        'Load#0.names': True,
        'Load#0.rows.count': 4,
        'Load#0.cols.count': 3,
        'this.m_nID': 35,
    }, 'fix': {}},
    'draw-2': {'seed': 3, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 6,
        'GetColorRange#0.ret': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 1, 'set': {'GetDeny#0.ret': 2, 'this.m_nID': 35}, 'fix': {}},
    'draw-4': {'seed': 7, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }, 'fix': {}},
    'draw-5': {'seed': 0, 'set': {'this.m_nID': 35}, 'fix': {}},
    'draw-6': {'seed': 5, 'set': {'this.m_nID': 35, 'Load#0.names': True, 'GetColorRange#0.ret': 0, 'Find#0.ret': 0}, 'fix': {}},
    'draw-7': {'seed': 20, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 6,
        'GetColorRange#0.ret': 0,
    }, 'fix': {}},
    'draw-8': {'seed': 1, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 0,
    }, 'fix': {}},
    'draw-9': {'seed': 460, 'set': {'this.m_nID': 35, 'Load#0.names': True, 'chitin.m_pEngineCreateChar.m_nRange': 2}, 'fix': {}},
    'draw-10': {'seed': 460, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'Find#0.ret': 1,
        'chitin.m_pEngineCreateChar.m_nRange': 2,
    }, 'fix': {}},
    'draw-11': {'seed': 10, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'GetDeny#0.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-12': {'seed': 1, 'set': {
        'Load#0.names': True,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'GetDeny#0.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 1, 'set': {
        'Load#0.names': True,
        'GetDeny#0.ret': 5,
        'GetDeny#1.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-14': {'seed': 1, 'set': {
        'Load#0.names': True,
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

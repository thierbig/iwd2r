"""0x61E9C0 CUIControlButtonCharGenColorChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 66 of the 75
basic blocks of the original. 61eae4, 61ec0e, 61ecff are the add esp,0x10
after call 0x780c00 (assert, ends the run); 61ed54-61ed6e and 61ed79-61ed93
are the cleanup arms for pointers at [esp+0x68]/[esp+0x6c] that no set makes
non-null (draw-13/draw-14 loop the GetDeny wait once: #0=5 DENIED, #1=0
SUCCESS; draw-3 takes the DELETED early return at 61ea65).
"""
import world

CASE = world.case(0x61E9C0, 1130, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'GetDeny#0.ret': 5,
        'GetDeny#1.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
    }, 'fix': {}},
    'draw-1': {'seed': 10, 'set': {'this.m_nID': 35}, 'fix': {}},
    'draw-2': {'seed': 3, 'set': {
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 6,
        'GetColorRange#0.ret': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 1, 'set': {'GetDeny#0.ret': 2, 'this.m_nID': 35}, 'fix': {}},
    'draw-4': {'seed': 7, 'set': {
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 1,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }, 'fix': {}},
    'draw-5': {'seed': 0, 'set': {'this.m_nID': 35}, 'fix': {}},
    'draw-6': {'seed': 5, 'set': {'this.m_nID': 35, 'GetColorRange#0.ret': 0, 'Find#0.ret': 0}, 'fix': {}},
    'draw-7': {'seed': 20, 'set': {
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 6,
        'GetColorRange#0.ret': 0,
    }, 'fix': {}},
    'draw-8': {'seed': 1, 'set': {
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 0,
    }, 'fix': {}},
    'draw-9': {'seed': 460, 'set': {'this.m_nID': 35, 'chitin.m_pEngineCreateChar.m_nRange': 2}, 'fix': {}},
    'draw-10': {'seed': 460, 'set': {
        'this.m_nID': 35,
        'Find#0.ret': 1,
        'chitin.m_pEngineCreateChar.m_nRange': 2,
    }, 'fix': {}},
    'draw-11': {'seed': 10, 'set': {
        'this.m_nID': 35,
        'GetDeny#0.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-12': {'seed': 1, 'set': {
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'GetDeny#0.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 1, 'set': {
        'GetDeny#0.ret': 5,
        'GetDeny#1.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-14': {'seed': 1, 'set': {
        'GetDeny#0.ret': 0,
        'this.m_nID': 35,
        'chitin.m_pEngineCreateChar.m_nRange': 3,
        'GetColorRange#0.ret': 0,
        'Find#0.ret': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

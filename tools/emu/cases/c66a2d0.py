"""0x66A2D0 CScreenSpellbook::UpdateFlash, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 23 of the 27
basic blocks of the original.
Unreached: 0x66A39A/0x66A3C3/0x66A3C8 need m_pFlashCurrentSpell ==
m_pFlashMemorizeSourceSpell with a real control pointer - pinning the
pointer members to non-zero raw values faults the top-of-function
InvalidateRect deref on both sides (3 NULL verdicts, tried); the virtual
call [vtbl+0x50] also needs a real vtable, which only the button-click
callers install. 0x66A3EE is the dead add esp,0x10 tail behind the
noreturn UtilAssert 0x780C00 for m_bFlashMemorize == 0 (assert 0x562,
head already reached).
"""
import world

CASE = world.case(0x66A2D0, 292, 'CScreenSpellbook', 'CScreenSpellbook::UpdateFlash')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'this.m_bFlash': 1,
        'this.m_pFlashMemorizeSourceSpell': 0,
        'this.m_pFlashCurrentSpell': 0,
    }},
    'draw-1': {'seed': 3, 'set': {'this.m_bFlash': 1}},
    'draw-2': {'seed': 0, 'set': {'this.m_bFlash': 1}},
    'draw-3': {'seed': 7, 'set': {'this.m_bFlash': 1}},
    'draw-4': {'seed': 10, 'set': {'this.m_bFlash': 1}},
    'draw-5': {'seed': 13, 'set': {'this.m_bFlash': 1}},
    'flash-memorize': {'seed': 0, 'set': {
        'this.m_bFlash': 1,
        'this.m_bFlashMemorize': 1,
        'this.m_pFlashCurrentSpell': 1,
        'this.m_pFlashMemorizeSourceSpell': 1,
        'this.m_pFlashMemorizeDestSpell': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

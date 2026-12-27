"""0x4D6770 CUIControlEdit::CUIControlEdit, in a made-up world (tools/emu/world.py).

Sets reach 47 of the 48 basic blocks of the original (was 44).  The gain:
- draw-0 NULLs the cursor's CDimm::GetResObject (#0) so the exe's inlined
  CVidCell::SetResRef tail stores pRes=NULL + "" (0x4D6A83/0x4D6A9A);
  ours takes the same NULL arm out-of-line (src/CRes.h:93) - EQUAL.
- draw-3 makes arg1 (controlInfo) NULL so the panel/controlInfo guard
  asserts on both sides after the same member-ctor prefix - EQUAL(assert).

0x4D685B (`add esp,0x10` right after `call 0x780C00` UtilAssert) is a
dead tail: the assert stub ends the set, so it can never execute.
"""
import world

CASE = world.case(0x4D6770, 1039, 'CUIControlEdit', 'CUIControlEdit::CUIControlEdit')

SETS = {
    'draw-0': {'seed': 3, 'set': {'GetResObject#0.ret': 0}, 'fix': {}},
    'draw-1': {'seed': 3, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 3, 'set': {'arg1': 0}, 'fix': {}},
    'draw-4': {'seed': 1, 'fix': {}},
    'draw-5': {'seed': 3, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_vcCursor.m_header.0x4': 'void*'}},
    'draw-6': {'seed': 5, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_vcCursor.m_header.0x4': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

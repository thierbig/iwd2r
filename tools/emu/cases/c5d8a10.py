"""0x5D8A10 CScreenCharacter::ResetClassDescriptionPanel, in a made-up world (tools/emu/world.py).

5 sets: the 3 found by the search in that module plus 2 hand-written.
panel-null answers the pure question `this+0x30.GetPanel(0x34)` (m_cUIManager
at this+0x30, panel 0x34 = 52) with 0 -> the pPanel assert 0x5D8A38 (UtilAssert
0x780c00, line 0xaa9 = 2729), EQUAL(assert); text-null chains the pure question
`.GetControl(0x0)` -> 0 -> the pText assert 0x5D8A5F (line 0xaac = 2732).
(A ret script on the stub name is a silent no-op here; the answer is drawn by
the question tag - c637170 precedent.)
Body read arm-for-arm and clean: GetPanel 0x4d4000, GetControl 0x4d2ca0,
RemoveAll 0x4e2b50, CString sDescription init from ds:0x8c1758, GetBestClass
0x447ad0 on pSprite+0x920, GetClassDescriptionStringRef(nBestClass, 0) 0x5422f0
via chitin+0x1c54, FetchString 0x427b60 + operator= 0x7fcd07, ~CString 0x7fcc1a,
DisplayString 0x4e20f0 with (CString(""), sDescription, [esi+0xa72] label,
[esi+0xa7a] text, -1 from ds:0x84c960, FALSE, TRUE).
Still unreached: 0x5D8A4D / 0x5D8A74, the `add esp,0x10` tails behind the two
noreturn UtilAsserts 0x780c00 - structurally dead.
"""
import world

CASE = world.case(0x5D8A10, 316, 'CScreenCharacter', 'CScreenCharacter::ResetClassDescriptionPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # GetPanel(52) NULL -> pPanel assert 0x5D8A38 (line 2729), EQUAL(assert).
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x34)': 0}},
    # Panel valid, GetControl(0) NULL -> pText assert 0x5D8A5F (line 2732).
    'text-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x34).GetControl(0x0)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x5F9430 CUIControlScrollbarCharacter5F9410::OnScrollUp, in a made-up world (tools/emu/world.py).

5 sets: the 3 found by the search in that module plus 2 hand-written.
The exe reads field_1852 as a full DWORD (0x5f945b, no zero-extend),
decrements and applies a SIGNED max(eax,0) (0x5f9466 test/setl/dec/and),
stores it (0x5f9472), calls UpdatePopupPanel(57, NULL) 0x5e0b20
(pushed 0x0 then 0x39 at 0x5f9469/0x5f946b), then the INLINED
UpdateScrollBar head re-reads m_pEngineCharacter (assert 0x5f948d,
line 0x4b16 = 19222) and calls AdjustScrollBar 0x4e4c80 with the
stored field_1852, field_184E and 0xb (0x5f94a5..0x5f94b7).
`top-negative` (field_1852 = -1) proves the max is signed on the full
dword: both sides clamp to 0; an unsigned max would keep 0xfffffffe.
`engine-null` plants `chitin.m_pEngineCharacter: 0` and drives the
pCharacter assert 0x5f9443 (UtilAssert 0x780c00, line 0x4b32 = 19250)
on both sides, EQUAL(assert).
Still unreached: the second pCharacter assert 0x5f948d and the dead
`add esp,0x10` tails 0x5f9458/0x5f94a2 - 0x5f948d sits in the exe's
INLINED UpdateScrollBar head (ours keeps UpdateScrollBar out of line,
"NOTE: Uninline"), and the only way to null m_pEngineCharacter between
the two asserts would be inside the UpdatePopupPanel 0x5e0b20 call,
which cannot do that here; with the plant set the FIRST assert
(noreturn) fires long before.  The tails sit behind the noreturn
UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x5F9430, 143, 'CUIControlScrollbarCharacter5F9410', 'CUIControlScrollbarCharacter5F9410::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 30,
        'chitin.m_pEngineCharacter.field_1852': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 2,
        'chitin.m_pEngineCharacter.field_1852': 5,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 2,
        'chitin.m_pEngineCharacter.field_1852': 1,
    }},
    # field_1852 = -1: the exe reads the FULL dword (0x5f945b mov eax,[esi+
    # 0x1852], no zero-extend), decrements and applies a SIGNED max(eax,0)
    # (0x5f9466 test/setl) -> 0; an unsigned max would keep 0xfffffffe.
    # The inlined UpdateScrollBar tail (0x5f94a5) then passes the stored 0
    # to AdjustScrollBar 0x4e4c80 with field_184E and 0xb.
    'top-negative': {'seed': 0, 'set': {
        'chitin.m_pEngineCharacter.field_184E': 2,
        'chitin.m_pEngineCharacter.field_1852': -1,
    }},
    # m_pEngineCharacter null -> assert 0x5f9443 (UtilAssert 0x780c00, line
    # 0x4b32 = 19250) on both sides, EQUAL(assert).
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineCharacter': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

"""0x63ACA0 CUIControlButtonKeymap::OnLButtonClick, in a made-up world (tools/emu/world.py).

14 sets; they reach 41 of the 43 basic blocks of the original.
'error-btn3' (m_pPanel.m_nID 1 with m_nID 3 and m_dwErrorTextId 33480) drove
the one src fix on this row: the exe guards the panel-1 button id with
`test edi,edi; jbe 0x63AEBE` + `cmp edi,0x2; ja 0x63AEBE` (0x63AD27..2F), so
id 3 does nothing, while ours used CSCREENKEYMAPS_ERROR_BUTTONS + 1 = 4 and
called OnErrorButtonClick(2) -> UTIL_ASSERT(FALSE) 1784 (DIFF, calls 1/2,
icount 57/73, fixed in src; the popup has exactly m_nNumErrorButtons = 2
buttons, exe 0x63A2C5, and the 3-bound belongs to the 1865 assert
0x63A3CA cmp esi,0x3).  Against the search draft: 'screen-null' (chitin.m_pEngineKeymaps NULL -> the
0x63ACCC assert, EQUAL(assert)), 'popup-13' (m_nSelectedKeymapIndex -1 -> the
CScreenKeymaps::SummonPopup call at 0x63ADF8 and 0x63AE1F), 'keymap-free'
(m_nID 3 with m_nPage 0 and m_nSelectedKeymapIndex 0 -> stubbed
CInfGame::sub_5A9830 answers 0 for the dword_8B3FE0[0][0] entry, whose low
word 0xFFFF the caller pushes (ours used to push the full INT 0xFFFFFFFF;
fixed in src to read the entry as a WORD per exe 0x63ADC1/0x63ADC3; the exe
callee re-reads its argument as a signed WORD at 0x5A9831, bounds 0/0x174,
so in a real process both sides assert line 7779 on a -1 entry), je
at 0x63ADE8 taken -> HandleKeyDown(0) at 0x63ADEE), 'options-null' (m_nID 5
with chitin.m_pEngineOptions 0 -> the 0x63AE86 assert on 0x1C78,
EQUAL(assert): exe id 0x4b0 line 1200, ours its own __LINE__; both stop at
UtilAssert before dereferencing).

Still missed, all structural:
- 0x63ACE1, 0x63AE9B: `add esp` dead tails after the noreturn UtilAssert
  0x780C00 calls at 0x63ACDC / 0x63AE96.

No case 2 in ours' switch is right: the exe jump table at 0x63AEE8 routes
m_nID 2 to the epilogue 0x63AEBE directly (entries: 2x 0x63AD59, 0x63AEBE,
0x63AD9C, 0x63AE24, 0x63AE70) -- a click with panel id 0 and button id 2 does
nothing on the original either.

Search draws that pin m_nPage >= 2 DIFF and are out of domain: the exe then
OOB-reads past its one-row key word table (0x8B3FE0..0x8B40D0, row 0 byte
identical to ours', dword_8B40D0 STRREFs start right after) while ours reads
past its own [CSCREENKEYMAPS_PAGE_TABLES][60] array. m_nPage can never exceed
0 in play on either side: the exe stores 0 unconditionally at 0x63AD80 behind
the `cmp eax,1` clamp at 0x63AD7B, ours clamps to CSCREENKEYMAPS_PAGES-1
(src/CScreenKeymaps.cpp:1027) and the ctor sets 0 (src:259), so no set of
this case pins a page above 0.
"""
import world

CASE = world.case(0x63ACA0, 584, 'CUIControlButtonKeymap', 'CUIControlButtonKeymap::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 13},
    'draw-3': {'seed': 3, 'set': {'this.m_pPanel.m_nID': 1}},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 476},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 10},
    'draw-8': {'seed': 14},
    'screen-null': {'seed': 7, 'set': {'chitin.m_pEngineKeymaps': 0}},
    'popup-13': {'seed': 13, 'set': {'chitin.m_pEngineKeymaps.m_nSelectedKeymapIndex': -1}},
    'keymap-free': {'seed': 3,
                    'set': {'this.m_pPanel.m_nID': 0, 'this.m_nID': 3,
                            'chitin.m_pEngineKeymaps.m_nPage': 0,
                            'chitin.m_pEngineKeymaps.m_nSelectedKeymapIndex': 0}},
    'options-null': {'seed': 3,
                     'set': {'this.m_pPanel.m_nID': 0, 'this.m_nID': 5,
                             'chitin.m_pEngineOptions': 0}},
    'error-btn3': {'seed': 3,
                   'set': {'this.m_pPanel.m_nID': 1, 'this.m_nID': 3,
                           'chitin.m_pEngineKeymaps.m_dwErrorTextId': 33480}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

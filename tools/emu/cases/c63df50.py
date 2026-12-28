"""0x63DF50 CScreenLoad::ResetErrorPanel, in a made-up world (tools/emu/world.py).

8 sets; they reach 27 of the 34 basic blocks of the original.
The path, as both sides run it (draw-0..2, two-buttons): m_nID==1 sets
m_nNumErrorButtons=2 (0x63DF95); Fetch(m_dwErrorTextId, strRes) 0x63DFDF;
SetChannel(0,0) 0x63DFEC, SetFireForget(TRUE) 0x63DFF7, Play(FALSE) 0x63E002;
GetControl(0) 0x63E00B, RemoveAll 0x63E030, UpdateText(this, pText, "%s",
strRes.szText) 0x63E041; then one loop round per button: GetControl(n+1)
0x63E073, FetchString(m_strErrorButtonText[n]) 0x63E0C4 returning its CString
into the stack slot of strRes.szText, SetText through vtable slot 0x74 0x63E0D9,
~CString 0x63E0E8, bound re-read from m_nNumErrorButtons 0x63E0F1, cursor += 4
0x63E0F9, back edge 0x63E102; ~CSound 0x63E118 and ~CString 0x63E12C at the end.
structs=True: the Fetch stub plants strRes (key Fetch#0.out1), so
two-buttons sees the fetched text go into UpdateText and the two rounds apart:
m_dwErrorTextId 15305, m_strErrorButtonText[0] 13957 -> "OK" on control 1,
[1] 13727 -> "CANCEL" on control 2, [2] 24111 is never read (2 rounds).
Asserts, EQUAL(assert): draw-3 m_nID!=1 (InfScreenLoad.cpp:2080, 0x63DF7A);
text-null-2093 GetControl(0) answers NULL (0x63E016); button1-null-2102 and
button2-null-2102 GetControl(1) / GetControl(2) answer NULL (0x63E07E, the
second one after the first round set its text). A lookup answers NULL when the
set pins it to 0 under its question tag with the id in hex (0x1, not 1).
NOT tested: the bounds assert 2246 (0x63E09F: needs m_nNumErrorButtons > 3,
but the function has just stored 2 and no callee writes it) and the loop-skip
entry 0x63E109 (needs m_nNumErrorButtons <= 0; the dtors there run every set).
Dead after the noreturn 0x780C00: 0x63DF90, 0x63E02B, 0x63E093, 0x63E0B5, and
0x63DF9F is only entered by the dead jmp (the live path reaches the code in
the block that starts at 0x63DF95).
"""
import world

CASE = world.case(0x63DF50, 501, 'CScreenLoad', 'CScreenLoad::ResetErrorPanel', structs=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 1}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 1}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 1}},
    # m_nID != 1 hits the default arm: assert __FILE__ InfScreenLoad.cpp:2080
    # (0x820) at 0x63DF7A on the original, UTIL_ASSERT(FALSE) ours
    # (src/CScreenLoad.cpp:1286) - EQUAL(assert).
    'draw-3': {'seed': 0, 'set': {'arg0.m_nID': 2}},
    # the text control is missing: assert 2093 at 0x63E016 (pText != NULL).
    'text-null-2093': {'seed': 0, 'set': {'arg0.m_nID': 1, 'arg0.GetControl(0x0)': 0}},
    # the first button is missing: assert 2102 at 0x63E07E in loop round 0.
    'button1-null-2102': {'seed': 0, 'set': {'arg0.m_nID': 1, 'arg0.GetControl(0x1)': 0}},
    # the second button is missing: round 0 sets control 1's text, round 1
    # asserts 2102 at 0x63E07E.
    'button2-null-2102': {'seed': 0, 'set': {'arg0.m_nID': 1, 'arg0.GetControl(0x2)': 0}},
    # the fetched text reaches UpdateText; the two rounds read the two
    # strrefs and set the two buttons, each with its own label.
    'two-buttons': {'seed': 0, 'set': {
        'arg0.m_nID': 1, 'this.m_dwErrorTextId': 15305,
        'this.m_strErrorButtonText[0]': 13957, 'this.m_strErrorButtonText[1]': 13727,
        'this.m_strErrorButtonText[2]': 24111,
        'Fetch#0.out1.szText': b'SAVE GAME FAILED', 'FetchString#0.ret': b'OK', 'FetchString#1.ret': b'CANCEL'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

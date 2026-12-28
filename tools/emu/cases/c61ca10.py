"""0x61CA10 CUIControlEditCharGen::OnKeyDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original. The do-while GetDeny loop head 0x61CA4D
is entered by fallthrough on the first pass, so the counter misses it
until the retry je is real: 'loop' pins GetDeny#0.ret to SHARED (4)
and GetDeny#1.ret to SUCCESS (0), so both sides retry through
0x61CA4D before the SUCCESS arm (m_nID 7 -> OnCharacterExportItemSelect,
UpdatePopupPanel, ReleaseDeny). 'null-engine' plants
chitin.m_pEngineCreateChar = 0, so the pCreateChar != NULL assertion
at 0x61CA2F fires on both sides - the exe's UtilAssert id 0x3337
(__LINE__ 13111), ours its own id; both normalize to EQUAL(assert).
No set reaches 0x61CA44, the dead add esp,0x10 behind the noreturn
UtilAssert 0x780C00 (dead in the exe too).
"""
import world

CASE = world.case(0x61CA10, 199, 'CUIControlEditCharGen', 'CUIControlEditCharGen::OnKeyDown')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 8, 'set': {'this.m_nID': 7, 'this.m_pPanel.m_nID': 8}},
    'draw-2': {'seed': 8, 'set': {'OnKeyDown#0.ret': 1}},
    'loop': {'seed': 8, 'set': {
        'GetDeny#0.ret': 4,
        'GetDeny#1.ret': 0,
    }},
    'null-engine': {'seed': 8, 'set': {
        'chitin.m_pEngineCreateChar': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

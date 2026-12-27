"""0x5FF690 CScreenConnection::UpdateProtocolPanel, in a made-up world (tools/emu/world.py).

14 sets: the 9 search sets plus 5 assert-firing sets that pin the PURE
lookup results to NULL (CUIManager::GetPanel / CUIPanel::GetControl are
pure in world.py, so their pin keys are the bare nested-path tags --
`this+0x30.GetPanel(0x1)`, `....GetControl(0xa)` -- no #k, no .ret):
0x5FF6AD id 0xfce (GetPanel NULL), 0x5FF6FC id 0xfdf (GetControl(0x0)
NULL in the disable loop), 0x5FF7A5 id 0x100e (GetControl(0xa) NULL in
the provider loop; seed 7's provider 2 is SERV_PROV_NULL -> nButtonID
0xa), 0x5FF7F5 id 0x1019 (GetControl(0xa) NULL pre-switch; seed 4 has
one known-type provider so the loop passes), 0x5FF91B id 0x1053
(GetControl(0x6) NULL, a fresh id) -- both sides EQUAL(assert); 48/67
blocks -> 53/67.
Two asserts are dead by pure-lookup identity: 0x5FF8A8 (id 0x1043,
checkmark loop) and 0x5FF8E4 (id 0x1048, post-loop GetControl(0xa))
ask the same panel the same question (same id) as an earlier call
site, and a pure lookup returns the same pointer -- if it is NULL the
EARLIER assert fires first, if not both pass.
Still unreached, all dead after the noreturn UtilAssert 0x780C00 (the
assert stub does not return, so the epilogue tail is never executed):
0x5FF6C2, 0x5FF711, 0x5FF794, 0x5FF7BA, 0x5FF80A, 0x5FF854, 0x5FF873,
0x5FF892, 0x5FF8BD, 0x5FF8F9, 0x5FF930; and 0x5FF7C2 is dead by
construction (`cmp esi,0x2` at 0x5FF7BD guards it, but nButtonID is
only ever 0/1/0xa in the provider loop, so the cNetwork+0xa6 recheck
can never fire -- ours' unconditional SetEnabled(TRUE) matches).
"""
import world

CASE = world.case(0x5FF690, 700, 'CScreenConnection', 'CScreenConnection::UpdateProtocolPanel')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 32},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 8},
    'draw-6': {'seed': 19},
    'draw-7': {'seed': 10},
    'draw-8': {'seed': 4, 'set': {
        'SetSelected#0.ret': 4,
        'chitin.cNetwork.m_nTotalServiceProviders': 1,
        'this.m_nProtocol': 1,
    }},
    'panel-null': {'seed': 3, 'set': {'this+0x30.GetPanel(0x1)': 0}},
    'ctl-null-disable': {'seed': 6, 'set': {'this+0x30.GetPanel(0x1).GetControl(0x0)': 0}},
    'ctl-null-provider': {'seed': 7, 'set': {'this+0x30.GetPanel(0x1).GetControl(0xa)': 0}},
    'ctl-null-done-pre': {'seed': 4, 'set': {
        'chitin.cNetwork.m_nTotalServiceProviders': 1,
        'this.m_nProtocol': 1,
        'this+0x30.GetPanel(0x1).GetControl(0xa)': 0}},
    'ctl-null-donebtn6': {'seed': 4, 'set': {
        'chitin.cNetwork.m_nTotalServiceProviders': 1,
        'this.m_nProtocol': 1,
        'this+0x30.GetPanel(0x1).GetControl(0x6)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)

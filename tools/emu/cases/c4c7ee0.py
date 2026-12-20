"""CGameObject::OnFormationButton (exe 0x4C7EE0) vs ours.

exe decode (0x4C7EE0, thiscall ret 4, one arg = const CPoint& pt):

- entry inlines gameState: [0x8CF6DC] g_pBaldurChitin -> +0x1C54
  m_pObjectGame -> movsx word +0x1B96 m_nState (0x4C7EE6).
- switch nState: 0 -> 0x4C7F3A; 1/2 fall into the shared reset arm at
  0x4C7EF4 (after the jle/jg range check 0x4C7EEF/0x4C7EF1);
  nState < 0 or > 2 -> 0x4C7F1E assert arm.
- reset arm (nState 1/2): mov word [eax+0x1B96],0 (0x4C7EFD, nState=0
  FIRST); lea ecx,[eax+0x1C78] (&m_cButtonArray); mov dword
  [eax+0x35F6],0x64 (0x4C7F0C, m_nSelectedButton=100 SECOND); call
  0x589100 CInfButtonArray::UpdateState; ret 4.
- assert arm 0x4C7F1E: push 0 / 0x8A636C / 0x8AB240 / 0x154; call
  0x780C00 UtilAssert (release build RETURNS); add esp,0x10; ret 4.
- nState==0 arm 0x4C7F3A: mov ecx,[ecx+0x12] (m_pArea); cmp dword
  [ecx+0x3F6] (m_groupMove),0; je 0x4C7F51 (end, NO call); else push
  [esp+4] (pt) and call 0x475600 CGameArea::OnActionButtonClickGround
  with ecx = m_pArea; ret 4.  NOTE: the exe has NO m_pArea NULL guard
  in this arm -- a NULL area would deref [0]+0x3F6.

ours decode (0x595F80, thiscall, same signature):

- mov ecx,[0xECC284] g_pBaldurChitin then CALL GetObjectGame (ILT
  0x40C8C9 -- trivial getter, runs REAL per the c4767e0 rule); the exe
  inlines the +0x1C54 field read instead.
- switch via sub/je chain; same word +0x1B96 (m_nState, layout).
- reset arm 0x595FA7: mov dword [eax+0x35F6],0x64 (0x595FA9, FIRST);
  mov word [eax+0x1B96],cx (0x595FB3, SECOND) -- VC6-order swap of the
  two stores (same writes, opposite sequence -> EQUAL(state) ceiling
  for the 1/2 sets); lea ecx,[eax+0x1C78] (identical receiver
  literal); call UpdateState (ILT 0x40C383, stubbed COMPARED).
- assert arm 0x595FE1: push 0 / 0xC49C60 / 0xC58764 / 0x155; call ILT
  0x4069EC -> noreturn, int3 0x595FF7 -- NOT driven (waiver 3).
- nState==0 arm 0x595FCA: mov ecx,[esi+0x12] (m_pArea, layout); test
  ecx,ecx; je 0x595FC5 -- ours' ADDED NULL guard (waiver 2, sanctioned:
  keep NULL guards; the NULL-area input is never driven because the exe
  would fault on it); then cmp dword [ecx+0x3F6] (m_groupMove,
  layout),0; je 0x595FC5; else pop esi/pop ebp and TAIL-JMP ILT
  0x405A42 -> OnActionButtonClickGround (ecx = m_pArea already loaded,
  pt at [ebp+8]) -- stubbed COMPARED on both sides.

Stub plan: OnActionButtonClickGround (exe 0x475600 / ours map) and
CInfButtonArray::UpdateState (exe 0x589100 / ours map) are stubbed
COMPARED on both sides.  The UpdateState receiver is game+0x1C78 on
both sides (body literal in BOTH listings -- no fixture planting), and
the click-ground receiver is m_pArea (planted equal) with the shared pt
block as arg.  m_nState (word), m_pArea and m_groupMove are exe
literals on orig and layout-resolved on ours; the +0x35F6
m_nSelectedButton store is a body literal on both sides.

Fixture: fake chitin (BLK_LO+0x2000) / game (BLK_LO+0x4000) / area
(BLK_LO+0x1000) blocks; the chitin pointer is planted into each side's
g_pBaldurChitin global (exe literal 0x8CF6DC / ours via map) and the
game pointer into chitin+0x1C54 (exe) / chitin+layout CBaldurChitin
m_pObjectGame (ours).
"""

from struct import pack

CASE = {
    'name': 'CGameObject::OnFormationButton',
    'short': 'ofb: gameState switch - nState 0 gate + 1/2 button reset',
    'exe': 0x4C7EE0,
    'ours': 'CGameObject::OnFormationButton',
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x68,      # covers m_pArea +0x12
    'members': (),
    'field_mapped': False,
    'extra': {
        'oabcg_orig': 0x475600,
        'oabcg_ours': ('map', '?OnActionButtonClickGround@CGameArea@@'
                       'QAEXABVCPoint@@@Z'),
        'us_orig': 0x589100,
        'us_ours': ('map', '?UpdateState@CInfButtonArray@@QAEXXZ'),
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'parea': 0x12,        # 0x4C7F3A mov ecx,[ecx+0x12]
    'pobjgame': 0x1C54,   # 0x4C7EE2 mov eax,[eax+0x1c54]
    'state': 0x1B96,      # 0x4C7EE6 movsx edx,word [eax+0x1b96]
    'groupmove': 0x3F6,   # 0x4C7F40 cmp dword [ecx+0x3f6],0
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'parea': layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0],
            'pobjgame': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pObjectGame'][0],
            'state': layout.our_offsets(pdb, 'CInfGame')['m_nState'][0],
            'groupmove': layout.our_offsets(
                pdb, 'CGameArea')['m_groupMove'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    npt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', npt, 8, 'ref')])
    m.uc.mem_write(npt, pack('<ii', inp['ptx'], inp['pty']))

    # Fixed arena addresses (this+npt stay below 0x1000).
    area = BLK_LO + 0x1000
    chitin = BLK_LO + 0x2000
    cg = BLK_LO + 0x4000
    m.uc.mem_write(addrs['gpbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['pobjgame'], pack('<I', cg))
    m.uc.mem_write(cg + off['state'], pack('<h', inp['nstate']))
    if inp['has_area']:
        m.uc.mem_write(this + off['parea'], pack('<I', area))
        m.uc.mem_write(area + off['groupmove'], pack('<I',
                                                     inp['groupmove']))

    m.add_stub({
        'name': 'CGameArea::OnActionButtonClickGround', 'kind': 'func',
        'addr': addrs['oabcg_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        # this = m_pArea (planted equal); arg = the shared pt block.
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CInfButtonArray::UpdateState', 'kind': 'func',
        'addr': addrs['us_' + side], 'conv': 'thiscall', 'nargs': 0,
        'pop': 0,
        # this = game+0x1C78 (&m_cButtonArray) on BOTH sides -- body
        # literal in both listings, so the receiver compares exact.
        'arg_masks': [None],
        'default': {'ret': 0},
    })
    return m


W = {
    'nstate': 0,
    'has_area': True,
    'groupmove': 1,
    'ptx': 600, 'pty': 400,
}

SETS = {
    # nState 0, groupMove set -> OnActionButtonClickGround(m_pArea, pt).
    'nstate0': dict(W),
    # nState 0, groupMove clear -> silent return, NO call on either side.
    'nstate0-nogroup': {**W, 'groupmove': 0},
    # nState 1/2 -> shared reset arm: nState=0 + m_nSelectedButton=100
    # (same writes, VC6-order swap -> EQUAL(state)) + UpdateState.
    'nstate1': {**W, 'nstate': 1},
    'nstate2': {**W, 'nstate': 2},
}

# NOT driven:
# - nState 3 / negative (default arm): ours' assert is a noreturn int3
#   (waiver 3); the exe's release UtilAssert returns -- the input is
#   UB for ours, so it stays undriven.
# - nState 0 with m_pArea == NULL: the exe derefs [0]+0x3F6 (no guard,
#   0x4C7F3A); ours' added NULL guard silently returns.  Never drive an
#   exe-faulting input (waiver 2).

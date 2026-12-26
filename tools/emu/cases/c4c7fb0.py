"""CGameObject::SetCursor (exe 0x4C7FB0) vs ours.

exe decode (0x4C7FB0, thiscall ret 4, one DEAD arg at [esp+4] -- no arm
reads it):

- entry inlines gameState: [0x8CF6DC] g_pBaldurChitin -> +0x1C54
  m_pObjectGame -> movsx edx,word +0x1B96 m_nState (0x4C7FBC); cmp 3;
  ja 0x4C80AC assert arm; jmp dword [edx*4+0x4C80C8].  Jump table:
  [0]=0x4C7FD3 [1]=0x4C806A [2]=0x4C7FFF [3]=0x4C809A.
- nState 0 (0x4C7FD3): mov dl,byte [eax+0x3896] (m_group 0x3884 + MFC
  CPtrList m_nCount +0x12, inlined); test dl,dl; push 0 (grey) first;
  count==0 -> 0x4C7FEF: mov ecx,[ecx+0x1C50] (m_pObjectCursor), push 0,
  call 0x5972E0 CInfCursor::SetCursor(0,0); count!=0 -> 0x4C7FDF: same
  receiver, push 4, call 0x5972E0 SetCursor(4,0).
- nState 1 (0x4C806A): mov al,byte [eax+0x1B98] (icon, inlined); cmp
  0xFF; push 0; jne 0x4C8086: movzx/and eax,0xFF, mov ecx,[ecx+0x1C50],
  push eax, call 0x5972E0 SetCursor(icon,0).  icon==0xFF fallback
  0x4C8076: push 0x14, call 0x5972E0 SetCursor(20,0) -- NOT driven (BART
  divergence, waiver 2).
- nState 2 (0x4C7FFF): same icon read; jne 0x4C8043: SetCursor(icon,0)
  then re-read chitin/game, mov ecx,[ecx+0x1C50], push 1, call 0x597610
  CInfCursor::SetGreyScale(TRUE).  icon==0xFF fallback 0x4C800B:
  SetCursor(0x66,0) + SetCustomCursor 0x597C50 -- NOT driven (waiver 2).
- nState 3 (0x4C809A): mov ecx,[ecx+0x1C50], push 0, push 0x10, call
  0x5972E0 SetCursor(16,0).
- assert arm 0x4C80AC: push 0 / 0x8A636C / 0x8AB240 / 0x1B2; call
  0x780C00 UtilAssert (release build RETURNS); add esp,0x10; ret 4.

ours decode (0x5960E0, thiscall ret 4, same dead arg):

- mov ecx,[0xECC284] g_pBaldurChitin then CALL GetObjectGame (ILT
  0x40C8C9 -- runs REAL per the c4767e0 rule); edi = game.  call
  GetState (ILT 0x402117) + cwde; cmp 3; ja 0x5961D6 assert; jmp dword
  [eax*4+0x5961EC].  Jump table: [0]=0x596107 [1]=0x59614D [2]=0x59617A
  [3]=0x5961BB -- same arm order as the exe.
- nState 0 (0x596107): call GetGroup (ILT 0x402BD0 -> 0x638560 lea
  eax,[ecx+0x3884]); call GetCount (ILT 0x40BFAF -> 0x46CC60 mov
  al,[ecx+0x12]); test al,al; je 0x596138 (count==0: GetObjectCursor
  ILT 0x40F1EB -> 0x48D410 mov eax,[ecx+0x1C50], xor ecx,ecx, push
  grey, push cursor, call CInfCursor::SetCursor ILT 0x41D9AD);
  count!=0: same with cursor=4.
- nState 1 (0x59614D): GetIconIndex ILT 0x404525 -> 0x638580 mov
  al,[ecx+0x1B98] (called twice); movzx ecx,al; push 0; push ecx; call
  SetCursor(icon,0).  NO 0xFF fallback arm (waiver 2: compiled away).
- nState 2 (0x59617A): SetCursor(icon,0) then chitin + GetObjectCursor,
  push 1, call SetGreyScale ILT 0x41D9CB.
- nState 3 (0x5961BB): chitin + GetObjectCursor, push 0, push 0x10,
  call SetCursor(16,0).
- assert arm 0x5961D6: push 0 / 0xC49C60 / 0xC58764 / ... -> ILT
  0x4069EC noreturn int3 -- NOT driven (waiver 3).

Stub plan: the two CInfCursor seams are stubbed COMPARED on both sides
(exe 0x5972E0 / 0x597610; ours map ?SetCursor@CInfCursor@@QAEXHE@Z /
?SetGreyScale@CInfCursor@@QAEXE@Z).  Their receiver is the cursor block
(exe reads chitin+0x1C50 inline 0x4C7FDF; ours via the REAL
GetObjectCursor body literal [ecx+0x1C50] at 0x48D410) -- planted
equal, so the receiver compares exact.  Every field read the exe
inlines is a REAL trivial getter call in ours, each a single
body-literal instruction at the exe's exact offset (GetState 0x63AF50
mov ax,[ecx+0x1B96]; GetIconIndex 0x638580 mov al,[ecx+0x1B98];
GetGroup 0x638560 lea eax,[ecx+0x3884]; GetCount 0x46CC60 mov
al,[ecx+0x12]; GetObjectCursor 0x48D410 mov eax,[ecx+0x1C50]) -- so the
fixture plants the SAME bytes for both sides and no getter needs a
stub; their effect is pinned end-to-end through the COMPARED seam args.

Fixture: fake chitin (BLK_LO+0x1000) / game (BLK_LO+0x4000) / cursor
(BLK_LO+0x6000) blocks; the chitin pointer is planted into each side's
g_pBaldurChitin global (exe literal 0x8CF6DC / ours via map), the game
pointer into chitin+0x1C54 (exe literal / ours PDB layout
CBaldurChitin::m_pObjectGame, row-13 pattern), the cursor pointer into
chitin+0x1C50 (both body literals), nState (word) at game+0x1B96, icon
(byte) at game+0x1B98, and the group count (byte) at game+0x3896 --
one write serves both the exe's inline read and ours'
GetGroup/GetCount pair.
"""

from struct import pack

CASE = {
    'name': 'CGameObject::SetCursor',
    'short': 'sc: gameState switch - cursor select + greyscale seams',
    'exe': 0x4C7FB0,
    'ours': 'CGameObject::SetCursor',
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'extra': {
        'sc_orig': 0x5972E0,
        'sc_ours': ('map', '?SetCursor@CInfCursor@@QAEXHE@Z'),
        'sgs_orig': 0x597610,
        'sgs_ours': ('map', '?SetGreyScale@CInfCursor@@QAEXE@Z'),
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'pobjgame': 0x1C54,  # 0x4C7FB6 mov eax,[eax+0x1c54]
    'pcursor': 0x1C50,   # 0x4C7FDF mov ecx,[ecx+0x1c50]
    'state': 0x1B96,     # 0x4C7FBC movsx edx,word [eax+0x1b96]
    'icon': 0x1B98,      # 0x4C806A mov al,byte [eax+0x1b98]
    'count': 0x3896,     # 0x4C7FD3 mov dl,byte [eax+0x3896]
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'pobjgame': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pObjectGame'][0],
            # pcursor/state/icon/count: ours' getters are body-literal
            # reads at the exe's exact offsets (waiver 1) -- same
            # addresses serve both sides.
            'pcursor': _EXE_OFFS['pcursor'],
            'state': _EXE_OFFS['state'],
            'icon': _EXE_OFFS['icon'],
            'count': _EXE_OFFS['count'],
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
    narg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pad', narg, 4, 'val')])
    m.uc.mem_write(narg, pack('<I', 0))  # dead arg on both sides

    # Fixed arena addresses (this+narg stay below 0x1000).
    chitin = BLK_LO + 0x1000
    cg = BLK_LO + 0x4000
    cursor = BLK_LO + 0x6000
    m.uc.mem_write(addrs['gpbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['pobjgame'], pack('<I', cg))
    m.uc.mem_write(chitin + off['pcursor'], pack('<I', cursor))
    m.uc.mem_write(cg + off['state'], pack('<h', inp['nstate']))
    m.uc.mem_write(cg + off['icon'], pack('<B', inp['icon']))
    m.uc.mem_write(cg + off['count'], pack('<B', inp['count']))

    m.add_stub({
        'name': 'CInfCursor::SetCursor', 'kind': 'func',
        'addr': addrs['sc_' + side], 'conv': 'thiscall', 'nargs': 2,
        'pop': 8,
        # this = cursor block (planted equal); arg0 = cursor value,
        # arg1 = grey flag -- both live-compared.
        'arg_masks': [None, None, None],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CInfCursor::SetGreyScale', 'kind': 'func',
        'addr': addrs['sgs_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4,
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })
    return m


W = {
    'nstate': 0,
    'icon': 3,
    'count': 5,
}

SETS = {
    # nState 0 with a live group -> SetCursor(4, FALSE).
    's0-count': dict(W),
    # nState 0 with an empty group -> SetCursor(0, FALSE).
    's0-nocount': {**W, 'count': 0},
    # nState 1 -> SetCursor(icon, FALSE) only.
    's1': {**W, 'nstate': 1},
    # nState 2 -> SetCursor(icon, FALSE) + SetGreyScale(TRUE).
    's2': {**W, 'nstate': 2},
    # nState 3 -> SetCursor(16, FALSE).
    's3': {**W, 'nstate': 3},
}

# NOT driven:
# - icon == 0xFF (exe fallbacks 0x4C8076 SetCursor(0x14,0) for nState 1
#   and 0x4C800B SetCursor(0x66,0) + SetCustomCursor 0x597C50 for
#   nState 2): ours has NO fallback arms -- GetIconIndex returns BYTE
#   (src/CInfGame.h:394) so the `!= -1` tests (src/CGameObject.cpp:392,
#   :399) folded constant-true and both else-branches were eliminated.
#   The return type lives in CInfGame.h, which is BART's lane -- the
#   divergence is recorded, not fixed (waiver 2).
# - nState > 3 / negative (default arm): ours' assert is a noreturn
#   int3 (waiver 3); the exe's release UtilAssert returns -- the input
#   is UB for ours, so it stays undriven.

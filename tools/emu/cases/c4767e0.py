"""CGameArea::OnFormationButtonUp (exe 0x4767E0) vs ours.

exe decode (0x4767E0, thiscall ret 4, one arg = const CPoint& pt):

- gameState chain inlined (0x4767fb..0x476811): [0x8CF6DC] g_pBaldurChitin
  -> +0x1C54 m_pObjectGame -> word +0x1B96 m_nState.
- gameState == 0 path, FOUR guards in order (else-arm 0x4768C1):
  0x476843 abs(m_moveDest.x(this+0x3EE) - wmx.x) > 8 ->
  0x47684E abs(m_moveDest.y(this+0x3F2) - wmx.y) > 8 ->
  0x476852 cmp edi,-1 / je  -- FINDING: worldMousePoint.x != -1 guard.
  Ours missed this third condition entirely (fixed in
  fix(CGameArea::OnFormationButtonUp 0x4767E0); 'finding-wmx-neg1' pins
  it: mdx = -9 keeps the dx arm at the <= 8 boundary, wmx.x = -1 must
  fall into the else arm).
  0x476857 m_iPicked(this+0x246) == [0x851878] INVALID_INDEX ->
- share arm: GetShare(m_iPicked, [0x851873]=THREAD_ASYNCH, &pObject,
  -1) 0x599A50 (ret 0x10; pObject lives in the reused incoming-arg slot
  S+4).  rc != [0x85186C] SUCCESS(0) -> skips BOTH the virtual call AND
  ReleaseShare.  rc == SUCCESS -> pObject->OnFormationButton(&wmx) via
  vtable slot +0x44 (0x47689a call [eax+0x44]) then
  ReleaseShare(m_iPicked, THREAD_ASYNCH, -1) 0x599E70.
- else-arm 0x4768C1: m_groupMove(this+0x3F6) != 0 ->
  OnActionButtonClickGround(&wmx) 0x475600.
- tail 0x4768D7 (gameState == 0 only): m_groupMove != 0 -> m_groupMove
  = 0, GroupCancelMove 0x408660 on [this+0x234]+0x3884, and the inline
  SetTempCursor(4): byte [eax+0x1BA1] = 4.
- gameState != 0 arm 0x476911: unless (gameState == 3 AND
  m_selectSquare.left(this+0x3DC) != -1), reset:
  word [pGame+0x1B96] = 0 (inline SetState), dword [pGame+0x35F6] = 100
  (m_cButtonArray.m_nSelectedButton), UpdateState 0x589100 on
  [pGame+0x1C78], byte [pGame+0x1BA1] = 4.

Stub plan: GetWorldCoordinates 0x5CDFC0 (sret CPoint BOTH sides -- ours
pushes an [ebp-8] buffer at 0x530beb exactly like the exe's 0x4767f6
sret), GetShare, ReleaseShare, OnActionButtonClickGround, GroupCancelMove
and CInfButtonArray::UpdateState stubbed both sides (exe at the listing
addresses above, ours via map).  The virtual OnFormationButton hooks a
shared STUB_PAGE slot reached through a fake vtable planted at [fobj]
(c5549d0 recipe); fobj itself is rets_writes'd through GetShare's
&pObject so both sides pass the same pointer.  SetState, SetTempCursor,
GetObjectGame, GetState and GetGroup run REAL on ours (trivial field
getters/setters -- CInfGame.cpp 12244/12284); the exe inlines the
equivalent stores, so the write sequences compare and no recorded call
exists on either side.  All CInfGame offsets are probe-equal (m_nState
0x1B96, m_tempCursor 0x1BA1, m_cObjectArray 0x372C, m_group 0x3884,
m_cButtonArray.m_nSelectedButton 0x35F6); CGameArea offsets likewise
(m_cInfinity 0x4CC, m_moveDest 0x3EE, m_iPicked 0x246, m_pGame 0x234,
m_groupMove 0x3F6, m_selectSquare 0x3DC).
"""

from struct import pack

CASE = {
    'name': 'CGameArea::OnFormationButtonUp',
    'short': 'c4767e0',
    'exe': 0x4767E0,
    'ours': 'CGameArea::OnFormationButtonUp',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x520,     # covers m_cInfinity 0x4CC+4
    'members': [],
    'field_mapped': False,
    'extra': {
        'gwc_orig': 0x5CDFC0,
        'gwc_ours': ('map', '?GetWorldCoordinates@CInfinity@@'
                     'QAE?AVCPoint@@ABV2@@Z'),
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@'
                       'QAEEHEPAPAVCGameObject@@I@Z'),
        'rel_orig': 0x599E70,
        'rel_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'oacg_orig': 0x475600,
        'oacg_ours': ('map', '?OnActionButtonClickGround@CGameArea@@'
                      'QAEXABVCPoint@@@Z'),
        'gcm_orig': 0x408660,
        'gcm_ours': ('map', '?GroupCancelMove@CAIGroup@@QAEXXZ'),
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
    'cinf': 0x4CC,        # 0x4767f6 lea ecx,[esi+0x4cc]
    'movedest': 0x3EE,    # 0x476843 m_moveDest.x / 0x47684E .y (+0x3F2)
    'picked': 0x246,      # 0x476857 mov eax,[esi+0x246]
    'pgame': 0x234,       # 0x476877 mov ecx,[esi+0x234]
    'groupmove': 0x3F6,   # 0x4768C1 / 0x4768D7 / 0x4768E7 store
    'selsq': 0x3DC,       # 0x476916 cmp [esi+0x3dc],-1
    'pobjgame': 0x1C54,   # 0x476811 mov eax,[edx+0x1c54]
    'state': 0x1B96,      # word; 0x476811 read, 0x476920 store 0
    'tempcur': 0x1BA1,    # byte; 0x4768FE / 0x476955 store 4
    'btnarr': 0x1C78,     # 0x47693B lea ecx,[eax+0x1c78] (UpdateState)
    'objarray': 0x372C,   # 0x47687C / 0x4768B0 (GetShare/ReleaseShare)
    'group': 0x3884,      # 0x4768EF lea ecx,[eax+0x3884]
    'selbtn': 0x35F6,     # 0x476928 mov dword [eax+0x35f6],0x64
}

_SETS_BASE = {
    'state': 0,
    'mdx': 100,
    'mdy': 100,
    'wmx': 104,
    'wmy': 102,
    'picked': 42,
    'groupmove': 1,
    'selleft': -1,
    'share': 0,           # CGameObjectArray::SUCCESS
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        ig = layout.our_offsets(pdb, 'CInfGame')
        ba = layout.our_offsets(pdb, 'CInfButtonArray')
        selbtn = layout.nested_offset(pdb, 'CInfGame',
                                      ('m_cButtonArray', 'm_nSelectedButton'))
        off = {
            'cinf': ga['m_cInfinity'][0],
            'movedest': ga['m_moveDest'][0],
            'picked': ga['m_iPicked'][0],
            'pgame': ga['m_pGame'][0],
            'groupmove': ga['m_groupMove'][0],
            'selsq': ga['m_selectSquare'][0],
            'pobjgame': layout.our_offsets(pdb, 'CBaldurChitin')
                        ['m_pObjectGame'][0],
            'state': ig['m_nState'][0],
            'tempcur': ig['m_tempCursor'][0],
            'objarray': ig['m_cObjectArray'][0],
            'group': ig['m_group'][0],
            'selbtn': selbtn,
            'btnarr': selbtn - ba['m_nSelectedButton'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    npt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', npt, 8, 'ref')])
    m.uc.mem_write(npt, pack('<ii', inp['wmx'], inp['wmy']))

    chitin = BLK_LO + 0x2000
    cg = BLK_LO + 0x4000
    m.uc.mem_write(addrs['gpbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['pobjgame'], pack('<I', cg))
    m.uc.mem_write(cg + off['state'], pack('<h', inp['state']))
    m.uc.mem_write(cg + off['tempcur'], pack('<B', 9))

    m.set_this(off['pgame'], pack('<I', cg))
    m.set_this(off['movedest'], pack('<ii', inp['mdx'], inp['mdy']))
    m.set_this(off['picked'], pack('<i', inp['picked']))
    m.set_this(off['groupmove'], pack('<I', inp['groupmove']))
    m.set_this(off['selsq'], pack('<i', inp['selleft']))

    # Fake CGameObject + vtable: slot +0x44 aims at one shared STUB_PAGE
    # hook (c5549d0 recipe).  fobj is handed out through GetShare's
    # &pObject write, so the virtual `this` compares equal unmasked.
    fobj = blk_alloc(0x10)
    fvt = blk_alloc(0x80)
    m.uc.mem_write(fobj, pack('<I', fvt))
    m.uc.mem_write(fvt + 0x44, pack('<I', STUB_PAGE + 0x100))

    m.add_stub({
        'name': 'CInfinity::GetWorldCoordinates', 'kind': 'func',
        'addr': addrs['gwc_' + side], 'conv': 'thiscall', 'nargs': 2,
        'pop': 8,
        # arg0 = this+0x4CC on both sides (exact); arg1 = each side's own
        # stack sret scratch (masked); arg2 = the shared pt block (exact).
        'arg_masks': [None, 0, None],
        'default': {'ret': 0},
        'rets_writes': [[(0, [(inp['wmx'], 4), (inp['wmy'], 4)])]],
    })
    m.add_stub({
        'name': 'CGameObjectArray::GetShare', 'kind': 'func',
        'addr': addrs['share_' + side], 'conv': 'thiscall', 'nargs': 4,
        'pop': 0x10,
        # arg2 = threadNum byte (exe movzx's the byte static, ours pushes
        # a BYTE-width promotion -> low-byte compare); arg3 = &pObject is
        # each side's own stack scratch -> masked; the fobj write through
        # it makes the pointer itself unobservable there.
        'arg_masks': [None, None, 0xFF, 0, None],
        'default': {'ret': inp['share']},
        'rets_writes': [[(2, [(fobj, 4)])]],
    })
    m.add_stub({
        'name': 'CGameObjectArray::ReleaseShare', 'kind': 'func',
        'addr': addrs['rel_' + side], 'conv': 'thiscall', 'nargs': 3,
        'pop': 0xC, 'arg_masks': [None, None, 0xFF, None],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameObject::OnFormationButton', 'kind': 'func',
        'addr': STUB_PAGE + 0x100, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None, 0], 'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameArea::OnActionButtonClickGround', 'kind': 'func',
        'addr': addrs['oacg_' + side], 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None, 0], 'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CAIGroup::GroupCancelMove', 'kind': 'func',
        'addr': addrs['gcm_' + side], 'conv': 'thiscall', 'nargs': 0,
        'pop': 0, 'arg_masks': [None], 'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CInfButtonArray::UpdateState', 'kind': 'func',
        'addr': addrs['us_' + side], 'conv': 'thiscall', 'nargs': 0,
        'pop': 0, 'arg_masks': [None], 'default': {'ret': 0},
    })
    return m


SETS = {
    # Hit arm: all four guards pass, GetShare SUCCESS -> virtual
    # OnFormationButton + ReleaseShare, then the groupMove tail
    # (m_groupMove=0, GroupCancelMove, cursor byte 4).
    'hit-full': dict(_SETS_BASE),
    # Hit arm with m_groupMove == 0: virtual + ReleaseShare only, no tail
    # stores (cursor byte stays 9).
    'hit-nogroup': {**_SETS_BASE, 'groupmove': 0},
    # dx = 9 boundary miss (dy would pass): else arm, groupMove == 0 ->
    # nothing called, nothing stored anywhere.
    'dx-nine': {**_SETS_BASE, 'wmx': 109, 'groupmove': 0},
    # dy miss with groupMove set: OnActionButtonClickGround(&wmx) + tail.
    'dy-miss-oacg': {**_SETS_BASE, 'wmy': 120},
    # FINDING PIN: wmx.x == -1 at the <= 8 boundary (mdx = -9).  Exe
    # 0x476852 cmp edi,-1 / je falls to the else arm -> OACG + tail.
    # Ours lacked the guard and went to GetShare (fixed).
    'finding-wmx-neg1': {**_SETS_BASE, 'mdx': -9, 'wmx': -1},
    # m_iPicked == INVALID_INDEX: guard 4 fails -> else arm.
    'picked-invalid': {**_SETS_BASE, 'picked': -1},
    # GetShare returns non-SUCCESS: NO virtual call, NO ReleaseShare, but
    # the groupMove tail still runs.
    'share-fail': {**_SETS_BASE, 'share': 1},
    # gameState 3 with an empty select square: reset arm (SetState 0 via
    # the word store, m_nSelectedButton 100, UpdateState, cursor 4).
    'state3-sel-empty': {**_SETS_BASE, 'state': 3, 'groupmove': 0},
    # gameState 3 with selectSquare.left != -1: NO writes at all.
    'state3-sel-set': {**_SETS_BASE, 'state': 3, 'selleft': 5,
                       'groupmove': 0},
    # gameState 1: the != 3 shortcut takes the same reset arm.
    'state1-reset': {**_SETS_BASE, 'state': 1, 'groupmove': 0},
}

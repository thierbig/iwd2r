"""CGameObject::OnActionButton(const CPoint&) -- exe 0x4C7CA0 (end 0x4C7EDD),
ours ?OnActionButton@CGameObject@@UAEXABVCPoint@@@Z.

exe walk (annotate.py 0x4C7CA0):

  prologue sub esp,0xc; esi = [[0x8CF6DC]+0x1C54] (CBaldurChitin::GetObjectGame
  inlined: g_pBaldurChitin -> m_pObjectGame); ebp = esi+0x3884 (GetGroup
  inlined: &m_group); switch movsx on word [esi+0x1B96] (GetState inlined):
  ==0 -> 0x4c7d9d, ==2 -> 0x4c7d75, ==3 -> 0x4c7cfd, else UtilAssert
  0x780C00(..., FALSE, __FILE__, __LINE__ 0x12A=298) noreturn.

  case 3 (0x4c7cfd): [esi+0x4AA6]/[esi+0x4AAA] = -1 (m_lastClick);
    [esi+0x4AAE] = [0x851878] (m_lastTarget = CGameObjectArray::INVALID_INDEX
    static, -1); GroupProtectPoint 0x407280(group, m_pArea->m_moveDest by
    value ([area+0x3EE],[area+0x3F2]), word [esi+0x423C] (GetGameSave ->
    m_curFormation inlined: m_gameSave at +0x422C, m_curFormation +0x10),
    CPoint(-1,-1), FALSE) -- 6 dword stack args; [area+0x3F6]=0
    (m_groupMove); word [esi+0x1B96]=0 (m_nState); dword [esi+0x35F6]=0x64
    (GetButtonArray inlined lea esi+0x1C78; m_cButtonArray.m_nSelectedButton
    INT at +0x197E); lea ecx,esi+0x1C78 + call 0x589100 UpdateState.

  case 2 (0x4c7d75): the three m_lastClick / m_lastTarget writes only.

  case 0 (0x4c7d9d): guard `cmp dword [ebp+2],0` -- CAIGroup::m_groupChanged
    (BOOL at +0x002, pack(2) so +2..+5 exactly, m_memberList vptr at +6) ||
    pt compare ([edi]/[edi+4] vs m_lastClick dwords).  Unchanged-and-equal ->
    plain exit 0x4c7ed3 (no writes, no calls).  Guard-fail 0x4c7dbf: dword
    [ebp+2] = 0 (m_groupChanged = FALSE); m_lastClick = pt; m_lastTarget =
    [0x851878]; count `mov al,[ebp+0x12]` (CAIGroup::GetCount BYTE =
    m_memberList.m_nCount low byte, +0x0C list-relative); zero -> exit.
    GetShiftKey: edx=[0x8CF6DC], ecx=[edx+0x1C88] (m_pEngineWorld inlined),
    call [eax+0x44] (virtual CScreenWorld::GetShiftKey -- vstub); !shift ->
    ClearActions 0x408720(group).  count==1 -> 0x4c7e12: GroupSetTarget
    0x4063E0(pt, shift, word [0x8479E8] (CAIGroup::FORMATION_NONE static,
    12), CPoint(-1,-1)).  else test [area+0x3F6] (m_groupMove): set ->
    cursor = (2*md.x-pt.x, 2*md.y-pt.y), GroupDrawMove 0x407FC0(md,
    word [esi+0x423C], cursor), GroupSetTarget(pt, shift, word [esi+0x423C],
    cursor); clear -> GroupSetTarget(pt, shift, word [esi+0x423C],
    CPoint(-1,-1)) at 0x4c7eb2.

ours (src/CGameObject.cpp CGameObject::OnActionButton): same skeleton; the
CInfGame/CBaldurChitin accessors run native out-of-line on ours while the exe
inlines them -- shape difference only, same offsets (asserted below).  CPoint
arguments to the CAIGroup calls go by value on both sides
(QAEXVCPoint@@HF0@Z), so stub nargs/pop match per side.

fixtures: cinf compared window 0x1B90..0x4B00 (state word, embedded
m_cButtonArray incl. m_nSelectedButton sentinel, embedded m_group: groupId 0
/ m_groupChanged / member-list count, m_curFormation, m_lastClick /
m_lastTarget sentinels); area compared window (m_moveDest, m_groupMove);
fake CBaldurChitin cells input-only (m_pObjectGame +0x1C54 -> cinf,
m_pEngineWorld +0x1C88 -> fake engine object whose vtable +0x44 -> VT_GSK
vstub both sides); pt by ref; receiver only read at +0x12 (m_pArea).
exe statics planted: [0x8CF6DC]=bch, [0x851878]=-1 (INVALID_INDEX),
word [0x8479E8]=12 (FORMATION_NONE); ours statics planted via map
(?INVALID_INDEX@CGameObjectArray@@2HB, ?FORMATION_NONE@CAIGroup@@2FB).

sets: single (count=1: ClearActions + GroupSetTarget FORMATION_NONE),
multi_plain / multi_shift (shift suppresses ClearActions), groupmove
(cursor arithmetic + DrawMove + SetTarget), same_click (guard false: no
writes, no calls), count0 (guard writes only), state2, state3 (full
ProtectPoint path incl. m_nSelectedButton=100 + UpdateState), bad_state
(UtilAssert noreturn, no writes).

deltas: none known going in.
"""

CASE = {
    'name': 'CGameObject::OnActionButton(const CPoint&)',
    'short': 'OnActionButton',
    'exe': 0x4C7CA0,
    'ours': ('map', '?OnActionButton@CGameObject@@UAEXABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'inv': 0x851878,
        'inv_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
        'fn': 0x8479E8,
        'fn_ours': ('map', '?FORMATION_NONE@CAIGroup@@2FB'),
        'gst': 0x4063E0,
        'gst_ours': ('map', '?GroupSetTarget@CAIGroup@@QAEXVCPoint@@HF0@Z'),
        'gdm': 0x407FC0,
        'gdm_ours': ('map', '?GroupDrawMove@CAIGroup@@QAEXVCPoint@@F0@Z'),
        'gpp': 0x407280,
        'gpp_ours': ('map', '?GroupProtectPoint@CAIGroup@@QAEXVCPoint@@F0H@Z'),
        'cla': 0x408720,
        'cla_ours': ('map', '?ClearActions@CAIGroup@@QAEXXZ'),
        'ust': 0x589100,
        'ust_ours': ('map', '?UpdateState@CInfButtonArray@@QAEXXZ'),
    },
    'returns': 'void',
}

VT_GSK = 0x800  # CScreenWorld::GetShiftKey vstub (engine vtable +0x44)

DEFAULT = dict(state=0, gchg=1, count=1, shift=0,
               ptx=30, pty=40, lcx=-1, lcy=-1,
               mdx=100, mdy=80, gmv=0, form=3)


def _s(**kw):
    inp = dict(DEFAULT)
    inp.update(kw)
    return inp


SETS = {
    'single':      _s(),
    'multi_plain': _s(count=3, gchg=0),
    'multi_shift': _s(count=3, gchg=0, shift=1),
    'groupmove':   _s(count=2, gchg=0, gmv=1),
    'same_click':  _s(gchg=0, lcx=30, lcy=40),
    'count0':      _s(count=0),
    'state2':      _s(state=2, gchg=0),
    'state3':      _s(state=3, gchg=0),
    'bad_state':   _s(state=5),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import layout
    from struct import pack
    from pathlib import Path

    S = side == 'orig'

    pdb = Path(ctx['pdb'])
    go = layout.our_offsets(pdb, 'CGameObject')
    assert go['m_pArea'][0] == 0x12
    bc = layout.our_offsets(pdb, 'CBaldurChitin')
    assert bc['m_pObjectGame'][0] == 0x1C54
    assert bc['m_pEngineWorld'][0] == 0x1C88
    ig = layout.our_offsets(pdb, 'CInfGame')
    assert ig['m_nState'][0] == 0x1B96
    assert ig['m_cButtonArray'][0] == 0x1C78
    assert ig['m_gameSave'][0] == 0x422C
    assert ig['m_group'][0] == 0x3884
    assert ig['m_lastClick'][0] == 0x4AA6
    assert ig['m_lastTarget'][0] == 0x4AAE
    ag = layout.our_offsets(pdb, 'CAIGroup')
    assert ag['m_groupId'][0] == 0x00
    assert ag['m_groupChanged'][0] == 0x02
    assert ag['m_memberList'][0] == 0x06
    ga = layout.our_offsets(pdb, 'CGameArea')
    assert ga['m_moveDest'][0] == 0x3EE
    assert ga['m_groupMove'][0] == 0x3F6
    gs = layout.our_offsets(pdb, 'CGameSave')
    assert gs['m_curFormation'][0] == 0x10
    ib = layout.our_offsets(pdb, 'CInfButtonArray')
    assert ib['m_nSelectedButton'][0] == 0x197E

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x20)    # receiver: only +0x12 m_pArea is read
    ptcell = blk_alloc(8)     # const CPoint& argument
    engvt = blk_alloc(0x80)   # fake CScreenWorld vtable
    engobj = blk_alloc(8)     # fake engine world object
    pgcell = blk_alloc(0x40)  # bch cells: +0x1C54 cinf / +0x1C88 engine

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('pt', ptcell, 4, 'ref')])

    # compared heap windows (writes land in final_state)
    cinf = m.preseed_heap(0x4B00, bytes(0x4B00), 0)
    area = m.preseed_heap(0x400, bytes(0x400), 0)

    grp = cinf + 0x3884  # CInfGame::m_group (CAIGroup embedded)

    # bch fake: only +0x1C54 (m_pObjectGame) and +0x1C88 (m_pEngineWorld)
    # are dereferenced; one cell window serves both fields.
    bch = pgcell - 0x1C54

    # ---- plants --------------------------------------------------------
    m.uc.mem_write(this + 0x12, pack('<I', area))
    m.uc.mem_write(ptcell, pack('<2i', inp['ptx'], inp['pty']))
    m.uc.mem_write(engobj + 0x00, pack('<I', engvt))
    m.uc.mem_write(engvt + 0x44, pack('<I', STUB_PAGE + VT_GSK))
    m.uc.mem_write(pgcell + 0x00, pack('<I', cinf))    # bch+0x1C54
    m.uc.mem_write(pgcell + 0x34, pack('<I', engobj))  # bch+0x1C88
    # g_pBaldurChitin (exe static / ours map static) -> bch
    m.uc.mem_write(addrs['gbc' if S else 'gbc_ours'], pack('<I', bch))
    # CGameObjectArray::INVALID_INDEX (-1)
    m.uc.mem_write(addrs['inv' if S else 'inv_ours'], pack('<i', -1))
    # CAIGroup::FORMATION_NONE (12)
    m.uc.mem_write(addrs['fn' if S else 'fn_ours'], pack('<h', 12))
    # CInfGame fields
    m.uc.mem_write(cinf + 0x1B96, pack('<h', inp['state']))
    m.uc.mem_write(cinf + 0x4AA6, pack('<2i', inp['lcx'], inp['lcy']))
    m.uc.mem_write(cinf + 0x4AAE, pack('<I', 0x11223344))
    m.uc.mem_write(cinf + 0x423C, pack('<h', inp['form']))
    # CInfGame::m_cButtonArray.m_nSelectedButton sentinel (0x197E btn-rel)
    m.uc.mem_write(cinf + 0x35F6, pack('<I', 0x77777777))
    # CAIGroup (embedded): m_groupId=0, m_groupChanged, list count
    m.uc.mem_write(grp + 0x00, pack('<h', 0))
    m.uc.mem_write(grp + 0x02, pack('<I', inp['gchg']))
    # m_memberList at +0x06: vptr +0x00 / head +0x04 / tail +0x08 /
    # m_nCount +0x0C (GetCount BYTE reads the low byte)
    m.uc.mem_write(grp + 0x12, pack('<I', inp['count']))
    # CGameArea fields
    m.uc.mem_write(area + 0x3EE, pack('<2i', inp['mdx'], inp['mdy']))
    m.uc.mem_write(area + 0x3F6, pack('<I', inp['gmv']))

    # ---- stubs ---------------------------------------------------------
    m.add_stub({'name': 'CAIGroup::GroupSetTarget', 'kind': 'code',
                'addr': addrs['gst' if S else 'gst_ours'],
                'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [0, None, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIGroup::GroupDrawMove', 'kind': 'code',
                'addr': addrs['gdm' if S else 'gdm_ours'],
                'conv': 'thiscall', 'nargs': 5, 'pop': 20,
                'arg_masks': [0, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIGroup::GroupProtectPoint', 'kind': 'code',
                'addr': addrs['gpp' if S else 'gpp_ours'],
                'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [0, None, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIGroup::ClearActions', 'kind': 'code',
                'addr': addrs['cla' if S else 'cla_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfButtonArray::UpdateState', 'kind': 'code',
                'addr': addrs['ust' if S else 'ust_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::GetShiftKey', 'kind': 'code',
                'addr': STUB_PAGE + VT_GSK, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['shift']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua' if S else 'ua_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True})

    return m

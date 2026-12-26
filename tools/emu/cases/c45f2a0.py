"""0x45F2A0 CGameAIBase::MoveView(CPoint dest, int speed) -> SHORT (u16).

Clamps dest to the visible area's viewport bounds, and in the
CAIACTION_MOVEVIEWPOINTUNTILDONE (0x108) case creates a
CMessageStartScroll (once, guarded by field_594) and reports whether the
view has arrived:

    if (m_curAction.m_actionID == 0x108) {
        if (!field_594) { new CMessageStartScroll(...); AddMessage(..., FALSE); field_594 = TRUE; }
        if (x != dest.x || y != dest.y) return ACTION_NORMAL;   // exe 0x45F451/0x45F45D
        field_594 = FALSE;
    } else {
        new CMessageStartScroll(...); AddMessage(..., FALSE);
    }
    return ACTION_DONE;

FIXED (fix(CGameAIBase::MoveView 0x45F2A0)): the arrival test is OR, not
AND.  The exe tests the two comparisons with two sequential JNE to the
same early-return label (0x45F451 `cmp ebx,ebp; jne 0x45F46B` for x vs
dest.x, 0x45F459/0x45F45D `cmp [esp+0x20],ecx; jne 0x45F46B` for y vs
dest.y): either mismatch returns the ACTION_NORMAL word at 0x8485C8 (=0)
while field_594 stays TRUE, and only BOTH equal fall through to the
`mov byte ptr [edi+0x594],0` at 0x45F45F and the ACTION_DONE word at
0x8485C4 (=0xFFFF).  Ours had `x != dest.x && y != dest.y`, which fell
through on a half-arrived view (x matched, y did not), cleared field_594
and returned ACTION_DONE - the guard message would never restart.  Set
'until-half' pins exactly that flip.

Fixture: GetVisibleArea is inlined (first copy at 0x45F2AE-0x45F2E8) and
reads g_pBaldurChitin (exe cell 0x8CF6DC, ours' ?g_pBaldurChitin@@3PAVCBaldurChitin@@A),
GetObjectGame inlined as [chitin+0x1C54] at 0x45F2BA (ours' member
m_pObjectGame, asserted against the literal), then m_visibleArea
(game+0x37E0 byte index) and m_gameAreas[index] (game+0x37E2 dword
array) - offsets ours pins with static_asserts (CInfGame.h 609-610).
A planted CGameArea blob carries an empty CResRef
(area+0x1F0, len byte 0) and the embedded CInfinity (area+0x4CC, ours
asserts m_cInfinity/m_resRef == exe) with nNewX/nNewY (the view position
GetViewPosition 0x5CECB0 reads cInf+0x40/+0x44 and ours reads its
nNewX/nNewY members), rViewPort and nAreaX/nAreaY at the exe offsets ours'
header pins (left/top/right/bottom = area+0x514/0x518/0x51C/0x520,
nAreaX/nAreaY = area+0x54C/0x550).  Both sides run the whole seam real:
GetVisibleArea, GetInfinity, GetViewPosition, the clamps, and both
message constructions - the exe inlines the CMessageStartScroll ctor
(operator new 0x22 bytes at 0x45F39A/0x45F478, vptr double store, CString
nil plant from [0x8C1758], resref CopyToString 0x78A9F0 vs the CString
op= empty at 0x7FCD57 on a NULL area), ours runs its out-of-line ctor
(CMessage.cpp 21596) with the identical branch shape.  Both operator news
are stubbed to return the SAME planted heap block so the ctor writes land
on identical addresses; AddMessage (exe 0x4F7500, receiver
chitin+0x4980) and ours' overload(s) are stubbed (never dereference the
receiver, and the message list stays out of the compare).  Empty resref
means both CopyToString paths assign the empty string; the side-specific
nil-singleton pointers and vptr stores inside the message block are
in-image constants and vptr_norm zaps them, so the state compare rides on
the real value fields (m_id pair, m_src, m_dest, m_speed at ours' pinned
CMessageStartScroll offsets 0x0C-0x20 = exe).

Live-layout claims (ours-side asserts): CGameArea::m_resRef == 0x1F0,
CGameArea::m_cInfinity == 0x4CC, CInfinity::nNewX/nNewY == 0x40/0x44,
CGameAIBase::m_curAction == 0x476 (m_actionID at CAIAction+0, exe
`cmp word ptr [edi+0x476],0x108` at 0x45F36F) and
CGameAIBase::field_594 == 0x594 (exe byte read/write at 0x45F38A/0x45F44A).

Sets: 'until-new' (0x108, field_594=0: create + add + keep field_594,
NORMAL), 'until-half' (0x108, field_594=1, x arrived y not: exe keeps
field_594 and returns NORMAL, ours(&&) cleared field_594 and returned
DONE - the distinguishing set), 'until-arrived' (0x108, field_594=1,
both coords arrived: field_594 -> 0, DONE, no message), 'plain'
(actionID 0x2A3: else-branch construction + add, DONE).
"""
import struct

from pathlib import Path

CASE = {
    'name': 'CGameAIBase::MoveView',
    'short': 'CGameAIBaseMoveView',
    'exe': 0x45F2A0,
    'ours': ('map', '?MoveView@CGameAIBase@@QAEFVCPoint@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'vptr_norm': True,
    'extra': {
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addm_orig': 0x4F7500,
        'addm_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        # ours' FALSE is int 0 so the H overload should bind; the F overload
        # is stubbed too (orig-only twin, inline_ok) in case the bind differs
        'addm2_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@HF@Z'),
        'c2s_orig': 0x78A9F0,
        'c2s_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
    },
}

MEMB = (('m_curAction', 0x476), ('field_594', 0x594))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    d1 = blk_alloc(4)
    d2 = blk_alloc(4)
    d3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('dest.x', d1, 4, 'val'), ('dest.y', d2, 4, 'val'),
                 ('speed', d3, 4, 'val')])
    m.uc.mem_write(d1, struct.pack('<i', inp['dx']))
    m.uc.mem_write(d2, struct.pack('<i', inp['dy']))
    m.uc.mem_write(d3, struct.pack('<i', inp['spd']))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameAIBase')
        for nm, lit in MEMB:
            assert oo[nm][0] == lit, f'{nm} {oo[nm][0]:#x} != {lit:#x}'
        ga = layout.our_offsets(pdb, 'CGameArea')
        assert ga['m_resRef'][0] == 0x1F0, \
            f"m_resRef {ga['m_resRef'][0]:#x} != 0x1f0"
        assert ga['m_cInfinity'][0] == 0x4CC, \
            f"m_cInfinity {ga['m_cInfinity'][0]:#x} != 0x4cc"
        ci = layout.our_offsets(pdb, 'CInfinity')
        assert ci['nNewX'][0] == 0x40, f"nNewX {ci['nNewX'][0]:#x} != 0x40"
        assert ci['nNewY'][0] == 0x44, f"nNewY {ci['nNewY'][0]:#x} != 0x44"
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        assert cb['m_pObjectGame'][0] == 0x1C54, \
            f"m_pObjectGame {cb['m_pObjectGame'][0]:#x} != 0x1c54"

    # g_pBaldurChitin -> planted CBaldurChitin blob; GetObjectGame is
    # inlined as [chitin+0x1C54] (exe 0x45F2BA) / ours' m_pObjectGame ->
    # planted CInfGame blob; GetVisibleArea is inlined and reads
    # m_visibleArea/m_gameAreas at the static_assert-pinned offsets
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)
    area = blk_alloc(0x800)
    msg = blk_alloc(0x40)
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
    m.uc.mem_write(game + 0x37E0, struct.pack('<B', 0))
    m.uc.mem_write(game + 0x37E2, struct.pack('<I', area))

    # CGameArea: empty resref (len byte 0 -> both CopyToString paths assign
    # the empty string) and the embedded CInfinity view state
    m.uc.mem_write(area + 0x1F0, bytes(12))
    c = area + 0x4CC
    m.uc.mem_write(c + 0x40, struct.pack('<i', inp['vx']))      # nNewX
    m.uc.mem_write(c + 0x44, struct.pack('<i', inp['vy']))      # nNewY
    m.uc.mem_write(c + 0x514, struct.pack('<i', 0))             # rViewPort.left
    m.uc.mem_write(c + 0x518, struct.pack('<i', 0))             # rViewPort.top
    m.uc.mem_write(c + 0x51C, struct.pack('<i', 640))           # rViewPort.right
    m.uc.mem_write(c + 0x520, struct.pack('<i', 480))           # rViewPort.bottom
    m.uc.mem_write(c + 0x54C, struct.pack('<i', 1280))          # nAreaX
    m.uc.mem_write(c + 0x550, struct.pack('<i', 960))           # nAreaY

    # script-state preseeds on this (exe reads 0x45F36F / 0x45F38A)
    m.uc.mem_write(this + 0x476, struct.pack('<h', inp['actid']))
    m.uc.mem_write(this + 0x594, struct.pack('<B', inp['f594']))

    # both operator news return the same planted block, so both sides' real
    # CMessageStartScroll ctors write identical addresses (exe allocates at
    # 0x45F39A/0x45F478, ours via ??2@YAPAXI@Z)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': msg}})
    # CResRef::CopyToString must be stubbed: the exe's real body reaches
    # CString::operator=(char*) at 0x7FCD57 which tails into an indirect
    # jump through a static-CRT/MFC function-pointer slot that lands in
    # unrelated code (0x4A373C) and faults on a vcall through garbage
    # (row-0x44D160 mechanism: iwd2.exe has no CRT imports).  Empty resref
    # on both sides means the copy is the empty-string assign either way;
    # inline_ok keeps the compared sequence stable if ours inlines the
    # call into its out-of-line CMessageStartScroll ctor.
    m.add_stub({'name': 'CopyToString', 'kind': 'code',
                'addr': addrs['c2s_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    # AddMessage consumes the message pointer; receivers (chitin+0x4980 /
    # ours' m_cMessageHandler) are never dereferenced and the message list
    # stays out of the compare
    m.add_stub({'name': 'AddMessage int', 'kind': 'code',
                'addr': addrs['addm_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'AddMessage short', 'kind': 'code',
                    'addr': addrs['addm2_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'until-new': dict(vx=100, vy=200, dx=300, dy=400, spd=3,
                      actid=0x108, f594=0),
    'until-half': dict(vx=300, vy=200, dx=300, dy=400, spd=3,
                       actid=0x108, f594=1),
    'until-arrived': dict(vx=300, vy=400, dx=300, dy=400, spd=3,
                          actid=0x108, f594=1),
    'plain': dict(vx=100, vy=200, dx=300, dy=400, spd=3,
                  actid=0x2A3, f594=0),
}

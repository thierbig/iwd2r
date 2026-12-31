"""0x45C030 CGameAIBase::GetTargetShareAIType(CAIObjectType*, char) --
fetch the share target for an AI type, drop it when it is immune,
wrong-typed, or blind-and-too-far-away.

exe listing /tmp/t97d/45c030.asm (end 0x45c289, ret 8); ours compiled
at 0x4d6940 (listing /tmp/t97d/ours-45c030.asm).  Shape, from the
listings: pobj = CAIObjectType::sub_40CCA0(this=arg1, this_obj, 0)
(exe 0x45c03f, ours via thunk 0x41a56e); NULL -> join.  pobj not
TYPE_SPRITE -> join.  CImmunitiesAIType::OnList(pobj-list, &this-type)
nonzero (immune) -> ReleaseShare(pobj id) + STO(0), ret 0; zero ->
join.  Join: SetTargetObject vcall [this vt+0x70](pobj); pobj NULL ->
STO(0) again, ret 0.  Type filter on arg2 byte vs refetched obj type:
equal / 0 -> blind gates; 1 -> blind gates only if obj type bit0 set,
else release; anything else -> ReleaseShare + STO(0), ret 0.  Blind
gates (each fail -> keep): this is TYPE_SPRITE;
GetCharacterPortraitNum(this id) == 0xffff; this generalState &
0x40000; refetched obj type is TYPE_SPRITE.  Grid: obj GetPos
(pobj vt+0x1c) x/16 y/12 vs this inline coords x/16 y/12, native
CountSquares (exe 0x4215b0, ours CAIUtil::CountSquares via thunk
0x40a60a; pure, unwatched) -> nSquares; keep if
nSquares <= ((u8 anim GetPersonalSpace & 0xff) >> 1) + 4 (exe
animptr = [this+0x50f0] vcall [animvt+0x5c], ours LEA of the embedded
+0x47d8 field direct call), else ReleaseShare + STO(0), ret 0.

Geometry: this = a CGameSprite-shaped CGameAIBase, 0x5100 window.
exe reads x [this+6] / y [this+0xa], ours x [this+8] / y [this+0xc]
-- overlapping lattices: bytes 6..15 planted as [0x34,0x00]*5 so
EVERY dword read at an even offset there is 0x00340034 on both sides
(this grid = 212995 x / 283993 y, constant across sets).  id:
exe [this+0x5c] vs ours [this+<live CGameObject::m_id> from the PDB]
-- same value planted at both offsets (the header /* 005C */ comment
is the exe offset; ours' compiled read is +0x64).  generalState:
exe [this+0x920] vs ours [this+<live CGameSprite::m_derivedStats>]
-- m_generalState is the first dword of the stats template on both
sides, so the 0x40000 bit is planted at each side's base.  anim:
exe-only plant of the animvt pointer at [this+0x50f0] (identical
bytes both sides so the windows match; ours LEAs its embedded field
without ever reading a plant).

Stubs: sub_40CCA0 / OnList / ReleaseShare / GetCharacterPortraitNum
as code hooks at the real addresses (ours reached through the
incremental-link thunks into map-resolved symbols); GetObjectType
(this and obj), SetTargetObject, GetPos, GetPersonalSpace as
STUB_PAGE vstubs planted into the preseeded vtables, plus ours'
GetPersonalSpace hooked at its real address (ours calls it directly
on the embedded animation, not virtually).  arg_masks: OnList [0,0]
(exe leas pobj+0xae0 / this+0x20, ours pobj+0xb38 / this+0x24 --
both slots differ by construction); GetPersonalSpace [0] on BOTH
registrations (exe this = the animblob pointer, ours this =
&this[0x47d8]).  No masks on sub_40CCA0 (both sides read the same
pushed arg1 slot value and push this + literal 0), ReleaseShare
(TA byte pushed clean both sides: exe xor/movzl at
0x45c07b/0x45c0cc/0x45c117/0x45c244, ours movzx) or the portrait
call (same g2 game, dual id plants).  g2 seam (c580b30 rule) gives
ReleaseShare's and GetCharacterPortraitNum's `this` -- exe inline
[[chitin]+0x1c54], ours the ds accessor pair -- the SAME game
address on both sides.

exe-only arm NOT driven: the animptr-NULL assert 0x45c209 (call
0x780c00 with 0x82d / 0x8a64f0 / 0x8a650c / 0) -- ours has no assert
(embedded animation cannot be NULL); every set plants anim non-NULL.

Grid arithmetic for the sets: this grid is the lattice constant, so
only the obj CPoint (the GetPos stub's ret blob) moves: tx = +16 ->
dx 1 (nSquares 1, keep); tx = +0x40 -> dx 4 == threshold 4 at ps=0
(jle keeps -- exact boundary); tx = +1600 -> dx 100 (release at
threshold 4, keep at ps=255 -> threshold 131); negative coords ->
idiv truncates toward zero -> huge distance, release.  obj
GetObjectType is called 1..4 times depending on the path taken, so
each set carries its own obj_rets sequence (first call must be
TYPE_SPRITE to pass the gate at 0x45c051; the blind refetch at
0x45c18c is exercised by returning a non-sprite on the third call).

Precedents: c405f60 (GetDeny-family stubs, vstub pattern, live
our_offsets plants), c5170f0 (g2 seam block, symmetric this_init
re-snapshot after planting).

Expected verdict: EQUAL per set -- neither side stores to the this
window (SetTargetObject is stubbed; all other traffic is reads), so
the measured surface is the stub raw-arg streams and the return
value (pobj / 0, identical on both sides).

Task 260 re-read (0x45C030-0x45C289 vs src/CGameAIBase.cpp:6271), no
code difference.  Ticked off: sub_40CCA0(this, FALSE) (0x45C038-0x45C03F,
ecx = arg1 loaded before the two pushes); sprite gate on AL (0x45C051);
OnList(pobj+0xae0, &this[0x20]) (0x45C059-0x45C063); the immune release
(0x45C06C-0x45C092, id from [pobj+0x5c], THREAD_ASYNCH byte, -1);
SetTargetObject(pObject) (0x45C094); the type filter on the BYTE arg
[esp+0x2c]: equal / 0 -> blind gates, 1 -> gates only when the refetched
type has bit 0 (0x45C0FC-0x45C10A), else release (0x45C0C2); the blind
gates in order this sprite (0x45C14A), portrait AX == 0xffff (0x45C16E),
[this+0x920] & 0x40000 (0x45C178), pobj sprite (0x45C18C); x / 16 and
y / 12 by signed idiv on both points, CountSquares(ptGrid, ptTargetGrid)
(0x45C1E6-0x45C1F4); GetPersonalSpace & 0xff >> 1 + 4, signed jle keeps
(0x45C22D-0x45C239); pObject reloaded from [esp+0x28] after ebx was
clobbered (0x45C275); ret 8.  Lanes that had never run: garbage above
the BYTE / SHORT returns (the widths of the two compares), the y axis
alone (every set had dy 0 or both coordinates negative), two diagonals
(CountSquares is the larger of the axis distances, src/CAIUtil.cpp:118).
7 sets: personal space 0x100, portrait 0x1ffff, x 60 px, y 60 px,
3 columns with 3 rows, 3 columns with 8 rows, type argument above a byte.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::GetTargetShareAIType',
    'short': 'CGameAIBase::GetTargetShareAIType',
    'exe': 0x45C030,
    'ours': 'CGameAIBase::GetTargetShareAIType',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x5100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'scca0_orig': 0x40CCA0,
        'scca0_ours': ('map',
                       '?sub_40CCA0@CAIObjectType@@QBEPAVCGameObject@@'
                       'PAVCGameAIBase@@H@Z'),
        'onl_orig': 0x4E6FB0,
        'onl_ours': ('map', '?OnList@CImmunitiesAIType@@QAEHABVCAIObjectType@@@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gcpn_orig': 0x5AF4E0,
        'gcpn_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'ps_ours': ('map', '?GetPersonalSpace@CGameAnimation@@QAEEXZ'),
        # Ours compares its constants from named static const BYTE
        # globals; resolve live (never a build literal).  exe side uses
        # the frozen in-image addresses 0x84c507 / 0x851873 /
        # 0x84d6a0 / 0x84d6a1 (TYPE_AIBASE/TYPE_NONE are immediates
        # there).
        'spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'aib_ours': ('map', '?TYPE_AIBASE@CGameObject@@2EB'),
        'non_ours': ('map', '?TYPE_NONE@CGameObject@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'gx_ours': ('map', '?GRID_SQUARE_SIZEX@CPathSearch@@2EB'),
        'gy_ours': ('map', '?GRID_SQUARE_SIZEY@CPathSearch@@2EB'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    import g2

    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO

    import layout
    # The final-state compare is CROSS-SIDE on the whole this window,
    # so BOTH sides must plant the union of exe-offset and ours-offset
    # slots -- ours' m_id/m_derivedStats live at different offsets than
    # the exe's (header /* NNNN */ comments annotate EXE offsets only).
    # run.py passes ctx['pdb'] for exactly this (no this_class here, so
    # the automatic class_layout path is off).
    pdb = Path(ctx['pdb'])
    ours_off_id = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
    ours_off_state = (layout.our_offsets(pdb, 'CGameSprite')
                      ['m_derivedStats'][0])

    this_addr = blk_alloc(0x5100)
    typeblk = blk_alloc(4)
    typeval = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x5100,
                [('ptype', typeblk, 4, 'val'), ('type', typeval, 4, 'val')])

    # G2 seam: ReleaseShare / GetCharacterPortraitNum `this` = the
    # game's CGameObjectArray-owning CInfGame, SAME address both sides.
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)

    # The constants both sides compare against -- TRUE values (exe
    # in-image bytes 0x84c507/0x851873/0x84d6a0/0x84d6a1; ours planted
    # because ours' file image is not what the emu mapping shows).
    if side == 'orig':
        spr, ta = 0x84C507, 0x851873
        gx, gy = 0x84D6A0, 0x84D6A1
    else:
        spr, ta = addrs['spr_ours'], addrs['ta_ours']
        gx, gy = addrs['gx_ours'], addrs['gy_ours']
    m.uc.mem_write(spr, bytes([0x31]))
    m.uc.mem_write(ta, bytes([0]))
    m.uc.mem_write(gx, bytes([16]))
    m.uc.mem_write(gy, bytes([12]))
    if side == 'ours':
        m.uc.mem_write(addrs['aib_ours'], bytes([1]))
        m.uc.mem_write(addrs['non_ours'], bytes([0]))

    m.set_arg('ptype', 0, struct.pack('<I', this_addr + 0x20))
    m.set_arg('type', 0, struct.pack('<i', inp['type']))

    ot_this = STUB_PAGE + 0x00           # GetObjectType on this
    ot_obj = STUB_PAGE + 0x20            # GetObjectType on pobj
    stov = STUB_PAGE + 0x40              # SetTargetObject
    posv = STUB_PAGE + 0x60              # GetPos
    psv = STUB_PAGE + 0x80               # GetPersonalSpace (exe vcall)

    # Preseeded heap, IDENTICAL order both sides: this vtable (+4
    # GetObjectType, +0x70 SetTargetObject), pobj vtable (+4
    # GetObjectType, +0x1c GetPos), anim vtable (+0x5c
    # GetPersonalSpace), animblob ([0] = anim vtable ptr), the sprite
    # object (+0 vtable, id at +0x5c for exe and +0x64 for ours), and
    # the obj CPoint the GetPos stub hands back.
    vt = bytearray(0x74)
    vt[4:8] = struct.pack('<I', ot_this)
    vt[0x70:0x74] = struct.pack('<I', stov)
    thisvt = m.preseed_heap(0x80, bytes(vt), 0)
    ovt = bytearray(0x20)
    ovt[4:8] = struct.pack('<I', ot_obj)
    ovt[0x1C:0x20] = struct.pack('<I', posv)
    objvt = m.preseed_heap(0x20, bytes(ovt), 0)
    avt = bytearray(0x60)
    avt[0x5C:0x60] = struct.pack('<I', psv)
    animvt = m.preseed_heap(0x60, bytes(avt), 0)
    animblob = m.preseed_heap(8, struct.pack('<I', animvt), 0)
    # Sprite object: id planted at the exe slot (+0x5c) AND ours' live
    # slot (+m_id from the PDB) -- read-only symmetry, nothing compares
    # this blob, but both sides' reads must land on the same value.
    sb = bytearray(max(0x70, ours_off_id + 4))
    sb[0:4] = struct.pack('<I', objvt)
    sb[0x5C:0x60] = struct.pack('<i', inp['id'])
    sb[ours_off_id:ours_off_id + 4] = struct.pack('<i', inp['id'])
    spr = m.preseed_heap(len(sb), bytes(sb), 0)
    cpt = m.preseed_heap(8, struct.pack('<ii', inp['tx'], inp['ty']), 0)

    # this-window plants (identical bytes both sides; per-side reads
    # land on the same values -- see module docstring).
    w = m.uc.mem_write
    w(this_addr, struct.pack('<I', thisvt))
    w(this_addr + 6, bytes([0x34, 0x00]) * 5)      # grid-x/y lattice
    w(this_addr + 0x5C, struct.pack('<i', inp['id']))
    w(this_addr + ours_off_id, struct.pack('<i', inp['id']))
    st = 0x40000 if inp['blind'] else 0
    w(this_addr + 0x920, struct.pack('<I', st))
    w(this_addr + ours_off_state, struct.pack('<I', st))
    w(this_addr + 0x50F0, struct.pack('<I', animblob))
    # Symmetric re-snapshot: Machine._build snaps the compare buffers
    # at construction, so both sides re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    scca0 = {'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
             'addr': addrs['scca0_' + side], 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'default': {'ret': spr}}
    if inp['share'] == 'null':
        scca0['rets'] = [0]
    m.add_stub(scca0)
    m.add_stub({'name': 'CImmunitiesAIType::OnList', 'kind': 'code',
                'addr': addrs['onl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': inp['onlist']}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['gcpn_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # `this` is the g2 CInfGame: ours' pointer carries the
                # seam's game_pad delta (plant_g2 aligns the ARRAY, the
                # object itself sits 0x50 lower on ours) -- mask it; the
                # portrait-index argument (m_id) still compares fully.
                'arg_masks': [0],
                'default': {'ret': inp['portrait']}})
    m.add_stub({'name': 'CGameObject::GetObjectType(this)', 'kind': 'code',
                'addr': ot_this, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['this_ot']}})
    m.add_stub({'name': 'CGameObject::GetObjectType(obj)', 'kind': 'code',
                'addr': ot_obj, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['obj_ot']},
                'rets': list(inp['obj_rets'])})
    m.add_stub({'name': 'CGameAIBase::SetTargetObject', 'kind': 'code',
                'addr': stov, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetPos', 'kind': 'code',
                'addr': posv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    m.add_stub({'name': 'CGameAnimation::GetPersonalSpace', 'kind': 'code',
                'addr': psv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['ps']}})
    if side == 'ours':
        # Ours calls GetPersonalSpace DIRECTLY (the exe vcalls it through
        # [anim+vt+0x5c]) -- same callee, so the stub NAME must match for
        # the call streams to compare; the masked `this` is fixture-only
        # either way.
        m.add_stub({'name': 'CGameAnimation::GetPersonalSpace',
                    'kind': 'code', 'addr': addrs['ps_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': inp['ps']}})
    return m


W = dict(share='spr', onlist=0, type=0x31, this_ot=0x31,
         obj_ot=0x31, obj_rets=[0x31, 0x31, 0x31],
         portrait=0xFFFF, blind=True, ps=0,
         tx=0x340044, ty=0x340034, id=0xBEEF)

SETS = {
    # sub_40CCA0 returns NULL -> straight to join, STO(0) twice, ret 0.
    'share-null': dict(W, share='null', obj_rets=[]),
    # The full happy path: sprite share, no immunity, blind, near.
    'happy-keep': dict(W),
    # OnList nonzero (immune) -> ReleaseShare + STO(0), ret 0.
    'immune-release': dict(W, onlist=1, obj_rets=[0x31]),
    # type arg 0 -> falls to the blind gates (obj still sprite), keep.
    'type-none-blind-keep': dict(W, type=0),
    # type 7 matches neither obj type / 1 / 0 -> release arm.
    'type-mismatch-release': dict(W, type=7, obj_rets=[0x31, 0x31]),
    # type 1, obj type 3 has bit0 -> blind gates pass, keep.
    'type-aibase-ok': dict(W, type=1, obj_rets=[0x31, 0x31, 3, 0x31]),
    # type 1, obj type 2 has bit0 clear -> release arm.
    'type-aibase-fail': dict(W, type=1, obj_rets=[0x31, 0x31, 2]),
    # Blind gate: this not TYPE_SPRITE -> keep, no distance check.
    'this-nonsprite-keep': dict(W, this_ot=5, obj_rets=[0x31, 0x31]),
    # Blind gate: portrait != 0xffff -> keep.
    'portrait-mismatch-keep': dict(W, portrait=3, obj_rets=[0x31, 0x31]),
    # Blind gate: generalState bit clear -> keep.
    'blind-bit-clear-keep': dict(W, blind=False, obj_rets=[0x31, 0x31]),
    # Blind gate: refetched obj type not sprite on the THIRD call ->
    # keep without the distance check.
    'blind-obj-nonsprite-keep': dict(W, obj_rets=[0x31, 0x31, 5]),
    # nSquares exactly == threshold 4 (jle keeps) -- boundary.
    'threshold-equal-keep': dict(W, tx=0x340074),
    # nSquares 100 > threshold 4 -> blind release.
    'blind-release': dict(W, tx=0x340034 + 1600),
    # ps 255 -> threshold 131; nSquares 100 keeps after all.
    'ps-255-keep': dict(W, ps=255, tx=0x340034 + 1600),
    # Negative obj coords: idiv toward zero, huge distance -> release;
    # id -1 rides every stub arg.
    'neg-coords-release': dict(W, tx=-100, ty=-50, id=-1),
    # Task 260: lanes that had never run.
    # GetPersonalSpace hands back a BYTE: the exe keeps AL only (and
    # eax,0xff at 0x45c22d).  0x100 is personal space 0 with garbage
    # above the byte; nSquares 100 must still release (threshold 4).
    'ps-high-garbage': dict(W, ps=0x100, tx=0x340034 + 1600),
    # GetCharacterPortraitNum hands back a SHORT: the exe compares AX
    # only (cmp ax,0xffff at 0x45c16e).  0x1ffff is -1 with garbage
    # above; the blind gates must run and release.
    'portrait-high-garbage': dict(W, portrait=0x1FFFF, tx=0x340034 + 1600),
    # x uses GRID_SQUARE_SIZEX 16: 60 px = 3 squares, kept.
    'grid-x-60-keep': dict(W, tx=0x340034 + 60),
    # y uses GRID_SQUARE_SIZEY 12: 60 px = 5 rows, released (rows of 16
    # would give 3).
    'grid-y-60-release': dict(W, ty=0x340034 + 60),
    # CountSquares (src/CAIUtil.cpp:118) is the larger of the two axis
    # distances, not their sum: 3 columns and 3 rows = 3 squares, kept;
    # 3 columns and 8 rows = 8 squares, released.
    'diag-3-3-keep': dict(W, tx=0x340034 + 48, ty=0x340034 + 36),
    'diag-3-8-release': dict(W, tx=0x340034 + 48, ty=0x340034 + 96),
    # The type argument is a byte (mov cl,BYTE [esp+0x2c] at 0x45c0b1).
    'type-byte-131': dict(W, type=0x131),
}

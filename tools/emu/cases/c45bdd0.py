"""0x45BDD0 CGameAIBase::GetTargetShareType(BYTE) -- fetch the share
target from the CURRENT ACTION's actee, drop it when it is immune,
wrong-typed, or blind-and-too-far-away.

exe listing 0x45BDD0..0x45C02E (ret 4); ours
`?GetTargetShareType@CGameAIBase@@QAEPAVCGameObject@@E@Z` (0x50BD60 in the
iwd2r.map of 2026-12-30; the addresses move with every build).  Read start
to end against ours:  `lea ecx,[edi+0x4b4]` (0x45BDDB) is
&this->m_curAction.m_acteeID (0x476 + 0x3E), the receiver of sub_40CCA0;
pObject->GetObjectType() == [0x84C507], OnList(pObject+0xAE0, this+0x20)
and ReleaseShare(pObject->m_id, [0x851873], -1) in that order; SetTargetObject
(pObject) BEFORE the NULL test (0x45BE3B); the type gate compares bytes
(al against the argument at [esp+0x2C]: equal keeps, 1 goes to the bit-0
test with a third GetObjectType, 0 keeps, anything else releases);
GetCharacterPortraitNum(this->m_id) == -1 as a WORD (cmp ax,0xFFFF),
[this+0x920] & 0x40000, pObject a sprite again; GetPos, two signed idivs
by the bytes at 0x84D6A0 / 0x84D6A1 for the target and two for this->m_pos
([edi+6], [edi+0xA]); CountSquares (0x4215B0) real on both sides; the
animation pointer at [this+0x50F0] (assert when NULL, 0x45BFBC) vcalled
at +0x5C, BYTE >> 1 + 4, signed jle keeps (0x45BFDB); the keep tail
restores pObject from the local and calls SetTargetObject again.
Ours is the same, arm for arm, constant for constant.

What the earlier 16 sets did not see (task 260, 2026-12-30):

- ours' TYPE_SPRITE / TYPE_AIBASE / TYPE_NONE / THREAD_ASYNCH /
  GRID_SQUARE_SIZEX / GRID_SQUARE_SIZEY were OVERWRITTEN with the exe's
  values before every run, so ours' own constants were never compared.
  Nothing is planted now: both sides read their image (.rdata).
- the receivers of sub_40CCA0, OnList and GetPersonalSpace were masked to
  0 (the note said they differ by construction; they do not: 0x45BDDB's
  +0x4B4 is m_curAction 0x476 + m_acteeID 0x3E, which is where ours' lea
  points too, and both sides hold the sprite and the animation at the same
  fixture address).  They are compared now.  Ours' CGameAnimation::
  GetPersonalSpace runs real (assert and vcall), so both sides reach the
  same virtual stub with the animation pointer.
- m_pos was one fixed pattern and the distance was 1, 4 or 100 squares
  on the x axis.  m_pos and the state are inputs now: the boundary on both
  sides (4 keeps, 5 releases), the y axis alone, diagonals (CountSquares
  is the LARGER of the two axis distances, so (4,4) keeps and (5,4)
  releases), odd and tiny personal spaces (255 -> 131 keeps, 132
  releases; 1 -> 5 releases), negative coordinates where truncating
  division differs from flooring and from unsigned (-79 from -1 is 4
  squares, -80 is 5).
- the type gate with a non-sprite type that equals the object's type,
  TYPE_NONE with a non-sprite, TYPE_AIBASE with the bit set on a
  non-sprite, garbage above the byte of every BYTE compared.

Still masked: the receiver of GetCharacterPortraitNum only (the g2 seam's
game pointer sits game_pad lower on ours because CGameObjectArray is
embedded at a different offset in CInfGame; the m_id argument compares).

Measured: the stub call streams (receiver and arguments), the return
value, and nothing is stored to `this` on either side (SetTargetObject is
a stand-in), so the this window compares trivially.

Blocks: 41 of 43 before and after.  The two missed are the assert on a
NULL animation (0x45BFAB, call 0x780C00) and what follows that noreturn
call (0x45BFC1).

Expected verdict: EQUAL per set.  Ours unmodified: 48 sets, 0 DIFF.
Scratch flips, one side, ours' bytes (r9/flip45bdd0.py); sets not EQUAL:
sub_40CCA0's receiver -0x3C 48, its FALSE made TRUE 48, OnList's receiver
44 and its argument 44, the id pushed to ReleaseShare 3, INFINITE 3, the
first SetTargetObject removed 45, the last removed 28, jle -> jl 8,
+4 -> +5 9, each of the four idivs -> div 4 to 5 (a divide fault on the
negative sets: edx still holds the sign extension), the state mask
0x40000 -> 0x80000 36.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::GetTargetShareType',
    'short': 'CGameAIBase::GetTargetShareType',
    'exe': 0x45BDD0,
    'ours': 'CGameAIBase::GetTargetShareType',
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
    ours_off_state = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]

    this_addr = blk_alloc(0x5100)
    typeval = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x5100,
                [('type', typeval, 4, 'val')])

    # G2 seam: ReleaseShare / GetCharacterPortraitNum `this` = the
    # game's CGameObjectArray-owning CInfGame, SAME address both sides.
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)

    # No constant is planted: TYPE_SPRITE (exe 0x84C507), THREAD_ASYNCH
    # (0x851873) and GRID_SQUARE_SIZEX / SIZEY (0x84D6A0 / 0x84D6A1) are
    # read from each side's own image.

    m.set_arg('type', 0, struct.pack('<i', inp['type']))

    ot_this = STUB_PAGE + 0x00           # GetObjectType on this
    ot_obj = STUB_PAGE + 0x20            # GetObjectType on pobj
    stov = STUB_PAGE + 0x40              # SetTargetObject
    posv = STUB_PAGE + 0x60              # GetPos
    psv = STUB_PAGE + 0x80               # GetPersonalSpace (vcall +0x5C)

    # Preseeded heap, IDENTICAL order both sides: this vtable (+4
    # GetObjectType, +0x70 SetTargetObject), pobj vtable (+4
    # GetObjectType, +0x1c GetPos), anim vtable (+0x5c
    # GetPersonalSpace), animblob ([0] = anim vtable ptr), the sprite
    # object (+0 vtable, id at +0x5c for exe and +m_id for ours), and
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
    # land on the same values: m_pos is +6 on both, m_id +0x5C on both,
    # m_derivedStats +0x920 on both).
    w = m.uc.mem_write
    w(this_addr, struct.pack('<I', thisvt))
    w(this_addr + 6, struct.pack('<ii', inp['mx'], inp['my']) + bytes([0x34, 0x00]))
    w(this_addr + 0x5C, struct.pack('<i', inp['id']))
    w(this_addr + ours_off_id, struct.pack('<i', inp['id']))
    w(this_addr + 0x920, struct.pack('<I', inp['state'] & 0xFFFFFFFF))
    w(this_addr + ours_off_state, struct.pack('<I', inp['state'] & 0xFFFFFFFF))
    w(this_addr + 0x50F0, struct.pack('<I', animblob))
    # Symmetric re-snapshot: Machine._build snaps the compare buffers
    # at construction, so both sides re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # Receiver &m_curAction.m_acteeID = this+0x4B4 on both sides
    # (0x45BDDB `lea ecx,[edi+0x4b4]`; ours 0x50BD70 the same lea).
    scca0 = {'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
             'addr': addrs['scca0_' + side], 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'default': {'ret': spr}}
    if inp['share'] == 'null':
        scca0['rets'] = [0]
    m.add_stub(scca0)
    # Receiver = the sprite blob + 0xAE0 (m_derivedStats.m_cImmunitiesAIType
    # 0x920+0x1C0), argument = this+0x20 (m_typeAI): both compared.
    m.add_stub({'name': 'CImmunitiesAIType::OnList', 'kind': 'code',
                'addr': addrs['onl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['onlist']}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['gcpn_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # `this` is the g2 CInfGame: ours' pointer carries the
                # seam's game_pad delta (plant_g2 aligns the ARRAY, the
                # object itself sits lower on ours) -- mask it; the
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
    # The animation type's virtual GetPersonalSpace: reached by the exe's
    # inline vcall [vt+0x5C] and by ours' real CGameAnimation::
    # GetPersonalSpace (assert, then the same vcall); the receiver is the
    # animation pointer on both sides.
    m.add_stub({'name': 'CGameAnimation::GetPersonalSpace', 'kind': 'code',
                'addr': psv, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['ps']}})
    return m


# m_pos (mx, my) = (0x340034, 0x340034) -> grid (0x34003, 283993); the
# target one square right (tx 0x340044 -> 0x34004).  state = STATE_BLIND.
W = dict(share='spr', onlist=0, type=0x31, this_ot=0x31,
         obj_ot=0x31, obj_rets=[0x31, 0x31, 0x31],
         portrait=0xFFFF, ps=0,
         mx=0x340034, my=0x340034, state=0x40000,
         tx=0x340044, ty=0x340034, id=0xBEEF)

SETS = {
    # sub_40CCA0 returns NULL -> straight to join, STO(0) twice, ret 0.
    'share-null': dict(W, share='null', obj_rets=[]),
    # The full happy path: sprite share, no immunity, blind, near.
    'happy-keep': dict(W),
    # OnList nonzero (immune) -> ReleaseShare + STO(0), ret 0.
    'immune-release': dict(W, onlist=1, obj_rets=[0x31]),
    'immune-negative': dict(W, onlist=-1, obj_rets=[0x31]),
    'immune-high-bits': dict(W, onlist=0x10001, obj_rets=[0x31]),
    # A non-sprite share is never tested for immunity.
    'nonsprite-mismatch-release': dict(W, onlist=1, obj_ot=5, obj_rets=[5, 5]),
    # type arg 0 (TYPE_NONE) -> falls to the blind gates, keep.
    'type-none-blind-keep': dict(W, type=0),
    'type-none-nonsprite-keep': dict(W, type=0, obj_ot=9, obj_rets=[9, 9, 9]),
    # type 7 matches neither obj type / 1 / 0 -> release arm.
    'type-mismatch-release': dict(W, type=7, obj_rets=[0x31, 0x31]),
    'type-ff-mismatch-release': dict(W, type=0xFF, obj_rets=[0x31, 0x31]),
    # type == obj type, both not sprites -> blind gates, keep.
    'type-equal-nonsprite-keep': dict(W, type=7, obj_ot=7, obj_rets=[7, 7, 7]),
    # Only the byte of the argument and of every type is compared.
    'type-high-garbage-keep': dict(W, type=0x131),
    'obj-type-high-garbage-keep': dict(W, obj_ot=0x131, obj_rets=[0x131] * 3),
    'this-type-high-garbage-keep': dict(W, this_ot=0x131),
    # type 1 (TYPE_AIBASE), obj type 3 has bit0 -> blind gates pass, keep.
    'type-aibase-ok': dict(W, type=1, obj_rets=[0x31, 0x31, 3, 0x31]),
    # type 1, obj type 2 has bit0 clear -> release arm.
    'type-aibase-fail': dict(W, type=1, obj_rets=[0x31, 0x31, 2]),
    # type 1, bit0 set on a non-sprite -> third type test fails, keep.
    'type-aibase-nonsprite-keep': dict(W, type=1, obj_rets=[0x31, 0x31, 3, 5]),
    # Blind gate: this not TYPE_SPRITE -> keep, no distance check.
    'this-nonsprite-keep': dict(W, this_ot=5, obj_rets=[0x31, 0x31]),
    # Blind gate: portrait != 0xffff -> keep.
    'portrait-mismatch-keep': dict(W, portrait=3, obj_rets=[0x31, 0x31]),
    'portrait-minus-one-keep': dict(W, portrait=-1),
    # The portrait is compared as a WORD: garbage above ax is ignored.
    'portrait-high-garbage-keep': dict(W, portrait=0x1234FFFF),
    # Blind gate: generalState bit clear -> keep.
    'blind-bit-clear-keep': dict(W, state=0, obj_rets=[0x31, 0x31]),
    'state-other-bit-keep': dict(W, state=0x80000, tx=0x340034 + 1600,
                                 obj_rets=[0x31, 0x31]),
    'state-all-bits-release': dict(W, state=0xFFFFFFFF, tx=0x340034 + 1600),
    # Blind gate: refetched obj type not sprite on the THIRD call ->
    # keep without the distance check.
    'blind-obj-nonsprite-keep': dict(W, obj_rets=[0x31, 0x31, 5]),
    # Distances: nSquares 4 == threshold 4 (jle keeps), 5 releases.
    'threshold-equal-keep': dict(W, tx=0x340074),
    'threshold-plus-one-release': dict(W, tx=0x340084),
    # Same square, next square: 0 and 1 keep.
    'same-square-keep': dict(W, tx=0x34003F),
    'adjacent-square-keep': dict(W, tx=0x340040),
    # nSquares 100 > threshold 4 -> blind release.
    'blind-release': dict(W, tx=0x340034 + 1600),
    # The y axis alone (squares of 12): 4 keeps, 5 releases.
    'y-four-keep': dict(W, tx=0x340034, ty=0x340034 + 4 * 12),
    'y-five-release': dict(W, tx=0x340034, ty=0x340034 + 5 * 12),
    # CountSquares is the LARGER of the two axis distances, not their sum
    # (a diagonal step is one square).  this stands right and below the
    # target: (4,4) keeps, (5,5) releases (the else arm, dy - dx); the x
    # arm (dx > dy): (4,2) keeps, (5,2) releases; the y arm: (2,4) keeps,
    # (2,5) releases.
    'diag-equal-keep': dict(W, mx=0x340034 + 4 * 16, my=0x340034 + 4 * 12,
                            tx=0x340034, ty=0x340034),
    'diag-equal-plus-one-release': dict(W, mx=0x340034 + 5 * 16,
                                        my=0x340034 + 5 * 12,
                                        tx=0x340034, ty=0x340034),
    'diag-x-longer-keep': dict(W, mx=0x340034 + 4 * 16,
                                my=0x340034 + 2 * 12,
                                tx=0x340034, ty=0x340034),
    'diag-x-longer-release': dict(W, mx=0x340034 + 5 * 16,
                                  my=0x340034 + 2 * 12,
                                  tx=0x340034, ty=0x340034),
    'diag-y-longer-keep': dict(W, mx=0x340034 + 2 * 16,
                               my=0x340034 + 4 * 12,
                               tx=0x340034, ty=0x340034),
    'diag-y-longer-release': dict(W, mx=0x340034 + 2 * 16,
                                  my=0x340034 + 5 * 12,
                                  tx=0x340034, ty=0x340034),
    # ps 255 -> threshold 131: 131 keeps, 132 releases; ps 254 the same
    # threshold; ps 1 -> threshold 4.
    'ps-255-keep': dict(W, ps=255, tx=0x340034 + 131 * 16),
    'ps-255-plus-one-release': dict(W, ps=255, tx=0x340034 + 132 * 16),
    'ps-254-keep': dict(W, ps=254, tx=0x340034 + 131 * 16),
    'ps-254-plus-one-release': dict(W, ps=254, tx=0x340034 + 132 * 16),
    'ps-one-five-release': dict(W, ps=1, tx=0x340084),
    # Negative coordinates: idiv truncates toward zero.  -79 / 16 from
    # -1 / 16 is 4 squares (a flooring or unsigned division gives 5 or
    # more); -80 is 5.
    'neg-trunc-keep': dict(W, mx=-1, my=-1, tx=-79, ty=-1),
    'neg-trunc-plus-one-release': dict(W, mx=-1, my=-1, tx=-80, ty=-1),
    'neg-both-keep': dict(W, mx=-100, my=-100, tx=-64, ty=-96),
    'neg-both-release': dict(W, mx=-100, my=-100, tx=-4, ty=-8),
    # Negative obj coords far away -> release; id -1 rides every stub arg.
    'neg-coords-release': dict(W, tx=-100, ty=-50, id=-1),
}

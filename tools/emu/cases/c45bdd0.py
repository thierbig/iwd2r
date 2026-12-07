"""0x45BDD0 CGameAIBase::GetTargetShareType(BYTE) -- fetch the share
target from the CURRENT ACTION's actee, drop it when it is immune,
wrong-typed, or blind-and-too-far-away.

exe listing /tmp/t97d/45bdd0.asm (end 0x45c02f, ret 4); ours compiled
at 0x4d6bd0.  Byte-twin of 0x45C030 (GetTargetShareAIType, case
c45c030) downstream of the actee resolution -- same immune block,
same type filter, same blind gates, same grid walk -- with three
deltas the fixture carries:

1. Single BYTE argument (ret 4, one stack slot) instead of
   (const CAIObjectType&, BYTE) (ret 8): the ptype arg_block is gone,
   only 'type' remains.
2. sub_40CCA0's `this` is &this->m_curAction (exe lea [edi+0x4b4] at
   0x45bddb, ours the live m_curAction offset from the PDB) instead
   of the arg1 object -- the ECX slot differs by construction, so the
   scca0 stub masks raw-arg 0; the two stack pushes (this, 0) compare
   fully.  Neither side reads m_curAction's CONTENT (the stub returns
   the planted sprite directly), so no acteeID plant is needed.
3. Set names/addresses.  Everything else -- OnList (exe this
   pobj+0xae0, arg &this+0x20; ours +0xb38 / +0x24, masked [0,0]),
   ReleaseShare / GetCharacterPortraitNum on the g2 seam, GetObjectType
   this/obj, SetTargetObject [this vt+0x70], GetPos [obj vt+0x1c],
   GetPersonalSpace (exe vcall [animvt+0x5c], ours direct at its real
   address), the 16/12 grid divide, CountSquares (native, unwatched),
   the (ps>>1)+4 threshold with jle-keeps -- transfers verbatim from
   c45c030.

Geometry / plants / stub layout: see c45c030's docstring (same
0x5100 window, same id/generalState dual-offset plants, same
[0x34,0x00]*5 lattice at +6, same animblob plant at +0x50f0 exe-only,
same symmetric this_init re-snapshot).  exe-only arm NOT driven: the
animptr-NULL assert 0x45bfb7 (call 0x780c00 with 0x82d / 0x8a64f0 /
0x8a650c / 0) -- every set plants anim non-NULL.

The obj GetObjectType call-count per path is identical to c45c030's:
share-null 0, immune-release 1, type-mismatch 2, happy/blind-keep 3,
type-1-with-bit0 4 -- each set carries its obj_rets sequence.

Expected verdict: EQUAL per set -- neither side stores to the this
window (SetTargetObject is stubbed), so the measured surface is the
stub raw-arg streams and the return value (pobj / 0).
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
    # land on the same values -- see c45c030's docstring).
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
             'nargs': 2, 'pop': 8,
             # `this` is &this->m_curAction: exe +0x4b4 (0x45bddb), ours
             # the live m_curAction offset -- masked; the stack args
             # (this, 0) compare fully, and neither side reads the
             # CAIObjectType's content.
             'arg_masks': [0], 'default': {'ret': spr}}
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
    # type arg 0 (TYPE_NONE) -> falls to the blind gates, keep.
    'type-none-blind-keep': dict(W, type=0),
    # type 7 matches neither obj type / 1 / 0 -> release arm.
    'type-mismatch-release': dict(W, type=7, obj_rets=[0x31, 0x31]),
    # type 1 (TYPE_AIBASE), obj type 3 has bit0 -> blind gates pass, keep.
    'type-aibase-ok': dict(W, type=1, obj_rets=[0x31, 0x31, 3, 0x31]),
    # type 1, obj type 2 has bit0 clear -> release arm.
    'type-aibase-fail': dict(W, type=1, obj_rets=[0x31, 0x31, 2]),
    # type == obj type (0x31 == 0x31) -> blind gates, keep.
    'type-equal-blind-keep': dict(W),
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
}

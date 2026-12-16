"""0x45C290 CGameAIBase::sub_45C290() -- resolve the current action's
actee share and drop it when the actee is immune to this AI type.

exe listing end 0x45c2e0 (ret 0); ours compiled at 0x4dc820 (map
?sub_45C290@CGameAIBase@@QAEPAVCGameObject@@XZ).  Shape, from both
listings: pobj = CAIObjectType::sub_40CCA0(ecx = this+0x4B4 acteeID,
this, FALSE) -- exe call 0x45c29c via ILT, ours thunk 0x41a5b9; the
offsets are IDENTICAL on both sides here (ours `lea ecx,[edi+0x4b4]`),
so no masks.  NULL -> join.  [pobj vt+4] GetObjectType != TYPE_SPRITE
-> join (exe cmp ds:0x84c507; ours cmp ds:<live ?TYPE_SPRITE@CGameObject@@2EB>
-- planted 0x31 both sides).  CImmunitiesAIType::OnList(ecx =
pobj+0xAE0, arg = this+0x20 m_typeAI) -- exe 0x45c2d4, ours thunk
0x41d944; offsets identical (`lea ecx,[esi+0xae0]` /
`lea eax,[edi+0x20]` on BOTH sides), no masks.  Zero -> join.  Nonzero
(immune): ReleaseShare(this = [[g_pBaldurChitin]+0x1c54] array, id =
[pobj+0x5C] (identical +0x5c both sides), THREAD_ASYNCH (planted 0),
-1 INFINITE) then pobj = NULL.  Join: SetTargetObject vcall
[vt+0x70](pobj); return pobj.  NOTE the deliberate divergence from
GetTargetShareAIType (c45c030): here the non-sprite and non-immune
paths still SetTargetObject(pobj) and RETURN the share; only the NULL
share and the immune paths return 0 -- ours (src/CGameAIBase.cpp
sub_45C290) matches that shape exactly.

Ours-only traffic: the exe resolves ReleaseShare's `this` inline
([[chitin]+0x1c54] at 0x45c2bc..0x45c2c6), ours makes two REAL calls
(GetObjectGame thunk 0x40ca40 -> 0x48d840, GetObjectArray thunk
0x40934f -> 0x63a470).  Both accessors are registered as ours-only
inline_ok stubs with scripted rets (game+game_pad, then the g2
array), so ours' extra calls drop from the compare streams and
ReleaseShare's ecx is the SAME g2 array address on both sides
(c580b30 seam rule, plant_g2 returns arrobj).

Stubs: sub_40CCA0 / OnList / ReleaseShare as code hooks at the real
addresses (ours reached through the incremental-link thunks into
map-resolved symbols); GetObjectType(pobj) and SetTargetObject as
STUB_PAGE vstubs planted into the preseeded vtables.  No arg masks
anywhere -- every callee this/arg slot is identical by construction.

Precedents: c45c030 (same callee family, g2 seam, vstub pattern),
c405f60 (unwatched accessor pairs), c42aba0 (ours-only inline_ok).

Expected verdict: EQUAL per set -- nothing stores to the this window
(SetTargetObject is stubbed; the immune path releases the share
through the stub), so the measured surface is the stub raw-arg
streams and the return value (pobj / 0, identical on both sides).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::sub_45C290',
    'short': 'CGameAIBase::sub_45C290',
    'exe': 0x45C290,
    'ours': ('map', '?sub_45C290@CGameAIBase@@QAEPAVCGameObject@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x4C0,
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
        # Ours' accessor pair (exe inlines both) -- ours-only stubs.
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        # Ours compares its constants from named static const BYTE
        # globals; resolve live (never a build literal).  exe side uses
        # the frozen in-image bytes 0x84c507 (TYPE_SPRITE) / 0x851873
        # (THREAD_ASYNCH).
        'spr_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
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

    this_addr = blk_alloc(0x4C0)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x4C0, [])

    # G2 seam: ReleaseShare's `this` -- exe reads it inline as
    # [[chitin]+0x1c54], ours through the accessor pair -- the SAME
    # array address both sides (plant_g2 aligns ours' array offset).
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    pdb = Path(ctx['pdb'])
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    game_pad, arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                   {'tstop': 0, 'tcast': 0}, offs=offs)

    # The constants both sides compare against -- TRUE values (exe
    # in-image bytes 0x84c507 / 0x851873; ours planted because ours'
    # file image is not what the emu mapping shows).
    if side == 'orig':
        spr, ta = 0x84C507, 0x851873
    else:
        spr, ta = addrs['spr_ours'], addrs['ta_ours']
    m.uc.mem_write(spr, bytes([0x31]))
    m.uc.mem_write(ta, bytes([0]))

    stov = STUB_PAGE + 0x00            # SetTargetObject
    ot_obj = STUB_PAGE + 0x20          # GetObjectType on pobj

    # Preseeded heap, IDENTICAL order both sides: this vtable (+0x70
    # SetTargetObject only -- no other virtuals are reached), pobj
    # vtable (+4 GetObjectType), and the sprite share object (+0
    # vtable, id at +0x5c -- identical offset on both sides here).
    vt = bytearray(0x74)
    vt[0x70:0x74] = struct.pack('<I', stov)
    thisvt = m.preseed_heap(0x80, bytes(vt), 0)
    ovt = bytearray(8)
    ovt[4:8] = struct.pack('<I', ot_obj)
    objvt = m.preseed_heap(8, bytes(ovt), 0)
    sb = bytearray(0x60)
    sb[0:4] = struct.pack('<I', objvt)
    sb[0x5C:0x60] = struct.pack('<i', inp['id'])
    spr = m.preseed_heap(0x60, bytes(sb), 0)

    # this-window plant: only the vtable pointer (both sides read
    # [this], this+0x20 / this+0x4B4 only as pointer arithmetic for
    # stub args, never dereferenced).  Symmetric re-snapshot:
    # Machine._build snaps the compare buffers at construction, so
    # both sides re-snapshot AFTER planting.
    m.uc.mem_write(this_addr, struct.pack('<I', thisvt))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    scca0 = {'name': 'CAIObjectType::sub_40CCA0', 'kind': 'code',
             'addr': addrs['scca0_' + side], 'conv': 'thiscall',
             'nargs': 2, 'pop': 8, 'default': {'ret': spr}}
    if inp['share'] == 'null':
        scca0['rets'] = [0]
    m.add_stub(scca0)
    m.add_stub({'name': 'CImmunitiesAIType::OnList', 'kind': 'code',
                'addr': addrs['onl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['onlist']}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType(obj)', 'kind': 'code',
                'addr': ot_obj, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['obj_ot']}})
    m.add_stub({'name': 'CGameAIBase::SetTargetObject', 'kind': 'code',
                'addr': stov, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # Ours-only accessor pair (the exe inlines both reads).
        # inline_ok drops them from ours' compare stream; the scripted
        # rets chain so ReleaseShare's ecx is the g2 array on both
        # sides.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + game_pad}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': arrobj}})
    return m


W = dict(share='spr', onlist=0, obj_ot=0x31, id=0xBEEF)

SETS = {
    # sub_40CCA0 returns NULL -> straight to join, STO(0), ret 0.
    'share-null': dict(W, share='null'),
    # Sprite share, not immune -> join keeps it: STO(pobj), ret pobj.
    'happy-keep': dict(W),
    # Actee immune to this AI type -> ReleaseShare(id, TA, INFINITE)
    # + STO(0), ret 0 (ours adds the accessor pair, inline_ok).
    'immune-release': dict(W, onlist=1),
    # Share resolves but is not a sprite -> OnList never runs; join
    # keeps it: STO(pobj), ret pobj.
    'nonsprite-keep': dict(W, obj_ot=5),
    # Immune path with a negative id riding the raw arg stream.
    'immune-id-neg': dict(W, onlist=1, id=-1),
}

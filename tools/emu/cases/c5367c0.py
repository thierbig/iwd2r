"""0x5367C0 CProjectile84D838::Fire (type-45 smoke jet: register, place,
then (re)arm the looping fire sound).

exe 0x5367C0-0x536998 ret 0x1c (/tmp/t97e/5367c0.asm; Ghidra's
"CProjectileShaft::AddToArea" label is wrong -- ret 0x1C is the Fire
signature); ours 0x6D0460 (/tmp/t97e/ours-6d0460.asm) with the sound
block OUT OF LINE: ours' CProjectile::PlaySound 0x6CC740
(/tmp/t97e/playours6cc740.asm) -> CProjectileSoundBase-style
CResRef::SetResRef 0x4DA9E0 (/tmp/t97e/setresref-4da9e0.asm).  Shape:

    m_sourceId = source (exe +0x72 / ours +0x7C)
    m_targetId = target (exe +0x76 / ours +0x80)
    m_pArea    = pArea   (exe +0xEA / ours +0x108)
    DeliverEffects()          -- fake vtable slot +0x78, NO stack args
        (exe vtable 0x84D838 slot 0x78 = 0x52A1A0 = the base
        CProjectile::DeliverEffects; no override in this memberless
        subclass).  Stubbed: it walks m_effectList internals neither
        side needs here.
    CGameObjectArray::Add(&m_id, this, -1)  (exe 0x59A0F0 direct; ours
        GetObjectGame/GetObjectArray native over the g2 seam then ILT
        0x4170bc -> 0x59C360).  Stubbed; ret is the SUCCESS byte read
        back by `cmp al,[SUCCESS]` (exe 0x536804 vs in-image
        0x85186C = 0; ours 0x6d04a6 vs 0xC52838, first byte 0).
    AddToArea(pArea, &targetPos, nHeight, LIST_FRONT)  (exe 0x4C7BE0;
        ours ILT 0x4171f2 -> 0x596500).  listType = movzx/mov of the
        in-image LIST_FRONT byte (exe 0x84C50C / ours 0xC523EC, both
        byte-verified 0).  Stubbed.
    SOUND BLOCK -- the meat.  exe inlines it; ours runs PlaySound:
        Stop(&m_sound)                (exe 0x7AA910 / ours ILT
            0x41a8e3 -> 0x7D1E20) -- stubbed, receiver masked (blob
            base drifts 0xEE -> 0x10C).
        temp = m_fireSoundRef         (exe dword pair [esi+0x152/56] ->
            stack C-0x10/C-0xC; ours the byval CResRef pushes at
            PlaySound [ebp+8..0xF] -- a caller-built stack copy).
        op!=(&temp, EMPTY)            (exe 0x78AB40 vs in-image
            0x8C5CF8, byte-verified all-zero; ours ILT 0x40a542 ->
            op!=(char*) 0x6EBF20 vs its "" literal 0xC434CB).  EMPTY
            -> epilogue on both sides.  CResRef::op!= is
            nonzero-iff-DIFFERENT; runs NATIVE both sides (pure).
        [temp == m_sound.cResRef]?   exe two inline dword compares
            (0x536880-0x53689b, VC6 per-site inlining); ours
            SetResRef's first op!=(const CResRef&) 0x414371 -> 0x6EBEC0
            early-exit.  Same arm, no recorded traffic.
        pRes != 0 AND cResRef != EMPTY AND bLoading != 0 ->
            CancelRequest(pRes)      (exe 0x77E370 / ours ILT 0x41dde0
            -> 0x6E4E50).  Stubbed; receiver = the pRes sentinel on
            both sides.
        op==(&temp, EMPTY)?          (exe 0x78ABB0, nonzero-iff-EQUAL;
            ours op!=("", &refcopy)).  Equal -> CLEAR arm: pRes = 0,
            op=(char*) (exe 0x78AD40 with dest2 = 0x8C5CF8; ours ILT
            0x40740a -> 0x6EBD70 with dest2 = its "" literal).
            Different -> GetResObject(&temp, 4, 1) on the CDimm at
            g_pChitin+0x542 (exe 0x786DF0 direct; ours ILT 0x409737 ->
            0x4B90D0) -- stubbed; ret drives found/not-found.
        found: pRes = ret, bLoading = 1, Request(pRes)
            (exe 0x77E610 / ours ILT 0x4069fb -> 0x6E51E0), then
            CResRef::op= -- TWO-arg op= on BOTH sides: dest1 = this
            (the cResRef inside m_sound), src = arg2 (a never-written
            stack scratch: exe &C-0x8, ours &[ebp-0xc] of SetResRef),
            and the copy is REPLICATED to arg1 (a dead dest2 store:
            exe &temp on the stack, ours &refcopy on the stack).  So
            both sides end with cResRef = the 8 zero bytes of the
            scratch, and every divergence-minded address (dest2,
            scratch) is stack, exempt from the state compare.
        not-found: pRes = 0, same clear op=.
        m_loopFireSound != 0 -> SetLoopingFlag(1)  (exe 0x7AA690 /
            ours ILT 0x411d10 -> 0x7D1C40) -- NOT stubbed: verified
            twin semantics (loop gate, [this+0x5C] sound-ptr gate,
            write [this+0x48], ret 4), both operating on &m_sound so
            the write lands at blob+0x48 on BOTH sides inside the
            field-mapped m_sound blob.  SetFireForget is never reached
            (Fire passes fireAndForget = 0).
        SetChannel(0xF, m_pArea)     (exe 0x7AA4B0 / ours ILT
            0x417d82 -> 0x7D1A50) -- stubbed, receiver masked.
        Play(m_pos.x, m_pos.y, 0, 0) (exe 0x7A9DB0 / ours ILT
            0x41f5eb -> 0x7D13E0) -- stubbed, receiver masked; the
            m_pos plant feeds the x/y args identically.
    Add failure arm: dtor(1) through fake vtable slot 0 (the per-class
        scalar deleting dtor: exe 0x529990 = 84D838's real deleting
        dtor; ours ??_ECProjectile84D838@@UAEPAXI@Z), guarded by
        `test esi,esi` on the exe (dead, esi was dereferenced already).

LAYOUT DRIFT: the c529950 family (+0x0A CGameObject base growing to
+0x1E across the sound/effect members); bridged by field_map on the
named members.  m_sound is a whole-CSound blob (0x64 bytes BOTH sides
-- exe 0x152-0xEE, ours 0x170-0x10C) and every sound-state field the
code touches sits at the SAME blob-relative offset on both sides
(bLoading +4, pRes +8, cResRef +0xC, looping write +0x48, gate +0x5C).

SEAMS: g2 seam for Add's receiver -- plant_g2 on both sides plus the
SECOND chitin global planted by this case (exe g_pChitin 0x8CF6D8 /
ours ?g_pChitin@@3PAVCChitin@@A 0xEC5150; GetResObject's receiver is
[chitin]+0x542 on both).  ours' GetObjectGame/GetObjectArray run
NATIVE over the seam and land on the same absolute array object.
ours' /GS cookie (read ds:0xEAC600, __security_check_cookie on both
SetResRef exits) runs native, unrecorded, value-identical.

DEAD dest2 idiom note (both op= flavors): exe's op= 0x78AD40 and
ours' op=(char*) 0x6EBD70 each write the result to a SECOND pointer
arg.  In the clear arm that dest2 is a constant image address: exe
0x8C5CF8 (the all-zero EMPTY CResRef -- zero-over-zero, byte-verified
no change) vs ours 0xC434CB (the "" literal: bytes 00 54 9f e3 00 ab
03 42 -- the 8-zero store dirties the 7 non-zero padding bytes after
the NUL).  That ours-only image dirt is a symmetric dead-store
compiler idiom (the store target is never read by either binary);
waived here per the run prompt if the tracer surfaces it.

SETS cover: empty ref (epilogue right after Stop); fresh ref found
(full arm: Cancel-skip, GetRes found, Request, op=, SetChannel, Play);
same ref (both sides early-exit the compare, straight to
SetChannel/Play); replace-with-cancel (cResRef OLDSOUND + live pRes +
bLoading -> CancelRequest then found arm); not-found (getres ret 0 ->
clear arm); loop (m_loopFireSound = 1 -> native SetLoopingFlag both);
add failure (dtor(1), no sound block).
"""

import struct
from pathlib import Path

THIS_SIZE = 0x1B0             # exe writes through +0x15A, ours +0x178
VTBL_SIZE = 0x100             # live slots: 0 (dtor) and 0x78 (Deliver)
PRES = 0xABCD8000             # live CRes* sentinel (stub ret + plant)
POS = (100, 80)               # m_pos plant feeding Play's x/y args

CASE = {
    'name': 'CProjectile84D838::Fire',
    'short': '84D838::Fire',
    'exe': 0x5367C0,
    'ours': 'CProjectile84D838::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectile84D838',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_pos', 'm_sourceId', 'm_targetId', 'm_pArea',
                'm_sound', 'm_fireSoundRef', 'm_loopFireSound'),
    'field_mapped': True,
    'extra': {
        'deliv_orig': 0x52A1A0,
        'deliv_ours': ('map', '?DeliverEffects@CProjectile@@UAEXXZ'),
        'dtor_orig': 0x529990,
        'dtor_ours': ('map', '??_ECProjectile84D838@@UAEPAXI@Z'),
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'setch_orig': 0x7AA4B0,
        'setch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

ARG_NAMES = ('pArea', 'source', 'target', 'tx', 'ty', 'nHeight', 'nType')

A = dict(pArea=0x00112233, source=0x1234, target=0x5678,
         tx=POS[0], ty=POS[1], nHeight=30, nType=1)
# ref = m_fireSoundRef plant, cur = m_sound.cResRef plant,
# bload/pres = m_sound bLoading/pRes plants, getres/addret = stub rets,
# loop = m_loopFireSound plant.
BASE = dict(A, ref=b'FIREWAVE', cur=b'', bload=0, pres=0,
            getres=PRES, addret=0, loop=0)

SETS = {
    # empty ref: op!= vs EMPTY is EQUAL -> epilogue right after Stop.
    'empty': dict(BASE, ref=b'', getres=0),
    # fresh ref, res found: full arm.
    'fresh_found': dict(BASE),
    # cResRef already == ref: exe inline-compare skip / ours SetResRef
    # first-compare early-exit; straight to SetChannel/Play.
    'same_resref': dict(BASE, cur=b'FIREWAVE', bload=1, pres=PRES),
    # cResRef OLDSOUND + live pRes + bLoading: CancelRequest then the
    # found arm.
    'replace_cancel': dict(BASE, cur=b'OLDSOUND', bload=1, pres=PRES),
    # GetResObject -> NULL: pRes = 0 + the clear op= (exe dest2 lands
    # zero-over-zero on 0x8C5CF8; ours dirties its ""-literal padding,
    # see the docstring note).
    'not_found': dict(BASE, getres=0),
    # m_loopFireSound = 1: native SetLoopingFlag(1) on both sides.
    'loop': dict(BASE, loop=1),
    # Add returns failure: dtor(1) via fake vtable slot 0, no sound.
    'add_fail': dict(BASE, addret=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO

    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vtbl = blk_alloc(VTBL_SIZE)
    blocks = [blk_alloc(4) for _ in range(len(ARG_NAMES))]
    args = [(n, b, 4, 'val') for n, b in zip(ARG_NAMES, blocks)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen listing offsets (5367c0.asm 0x5367d6/5367db/5367de/
        # 536855/536884-c/536845)
        assert off['m_sourceId'] == 0x72
        assert off['m_targetId'] == 0x76
        assert off['m_pArea'] == 0xEA
        assert off['m_sound'] == 0xEE
        assert off['m_fireSoundRef'] == 0x152
        assert off['m_loopFireSound'] == 0x15A
        assert off['m_pos'] == 6
        assert off['m_id'] == 0x5C
    else:
        # live pdb offsets (field_map bridges the real drift)
        assert off['m_sourceId'] == 0x7C
        assert off['m_targetId'] == 0x80
        assert off['m_pArea'] == 0x108
        assert off['m_sound'] == 0x10C
        assert off['m_fireSoundRef'] == 0x170
        assert off['m_loopFireSound'] == 0x178
        assert off['m_pos'] == 8
        assert off['m_id'] == 0x64

    # fake vtable: slot 0 deleting dtor, slot +0x78 DeliverEffects,
    # rest a loud sentinel.  ours' anchors are its real mapped callees.
    slots = {0: addrs['dtor_' + side], 0x78: addrs['deliv_' + side]}
    for s in range(0, VTBL_SIZE, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.set_this(0, struct.pack('<I', vtbl))
    m.uc.mem_write(this, struct.pack('<I', vtbl))

    for n in ARG_NAMES:
        m.set_arg(n, 0, struct.pack('<I', inp[n]))

    # g2 seam: Add's receiver is game+0x372C on both sides (exe inline
    # lea over [g_pBaldurChitin]+0x1C54; ours native GetObjectGame/
    # GetObjectArray over the padded plant).  This case ALSO plants the
    # second chitin global -- GetResObject's receiver is [g_pChitin]
    # +0x542 on both sides.
    pdb = None
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
    offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=offs)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # sound-state plants, identical values at SAME blob-relative
    # offsets (bLoading +4, pRes +8, cResRef +0xC inside m_sound).
    w = m.uc.mem_write
    ms = off['m_sound']
    w(this + off['m_pos'], struct.pack('<ii', *POS))
    w(this + off['m_fireSoundRef'],
      inp['ref'][:8].ljust(8, b'\x00'))
    w(this + ms + 4, struct.pack('<I', inp['bload']))
    w(this + ms + 8, struct.pack('<I', inp['pres']))
    w(this + ms + 0xC, inp['cur'][:8].ljust(8, b'\x00'))
    w(this + off['m_loopFireSound'], struct.pack('<I', inp['loop']))

    # CProjectile::DeliverEffects -- fake vtable slot +0x78, no args
    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': addrs['deliv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # scalar deleting dtor (delete flag): fake vtable slot 0
    m.add_stub({'name': '~CProjectile84D838', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # CGameObjectArray::Add(&m_id, this, -1): ret drives the SUCCESS
    # byte compare.  arg1 = &m_id drifts per side -> masked; the stub
    # never writes it (nothing reads m_id afterwards on either side).
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, None, None],
                'default': {'ret': inp['addret']}})
    # CGameObject::AddToArea(pArea, &targetPos, nHeight, LIST_FRONT):
    # &targetPos is esp_entry+0x10 on BOTH sides (exe lea [esp+0x2c]
    # at C-0x1C; ours lea [ebp+0x14]) -> no mask.
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    # CSound trio on &m_sound (blob base drifts -> receiver masked)
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})
    # CDimm::GetResObject(&ref, 4, 1) on [g_pChitin]+0x542 (same
    # absolute chitin both sides).  arg1 is a per-side stack temp
    # (&temp vs PlaySound's &refcopy) -> masked.
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0, None, None],
                'default': {'ret': inp['getres']}})
    # CRes::Request / CRes::CancelRequest -- receiver = the pRes
    # sentinel, identical both sides.
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m

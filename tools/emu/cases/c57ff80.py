"""0x57FF80 CProjectileWhirlwind::Fire(CGameArea*, int, int, CPoint, int,
short) -- the tornado launch (evidence docs/evidence/57FF80.md).

Vanilla: inlined CResHelper::SetResRef(CResRef("ARE_P23"), TRUE, TRUE)
on m_loopSound (+0x2F0: bLoading +0x2F4, pRes +0x2F8, cResRef +0x2FC) --
the temp CResRef from ds:0x8AF600 via the PBD ctor 0x78A990, compares
0x78AB40/0x78ABB0 and assign helpers 0x78AD40/0x78AC30 run NATIVE both
sides (c57e030: the assign path is allocation-free here); only the three
resource callees are stubbed symmetrically: CRes::CancelRequest 0x77E370,
CDimm::GetResObject 0x786DF0 on g_pChitin (ds:0x8CF6D8) + 0x542, and on
success CRes::Request 0x77E610.  Then SetFireForget 0x7A8F60(1),
SetChannel 0x7AA4B0(15, m_pArea at +0xEA -- the MEMBER, not the arg),
Play 0x7A9DB0(m_pos.x +0x6, m_pos.y +0xA, 0, FALSE), and the marshalled
base call CProjectileSingleTarget::Fire 0x5791D0(pArea, source,
INVALID_INDEX from ds:0x851878, targetPos, nHeight, nType) -- the target
argument is discarded (a tornado never homes); INVALID_INDEX is 0xFFFFFFFF
in the exe image and ours reads the same -1 (src/CGameObjectArray.cpp:43),
so the base-Fire stub's arg2 record proves the substitution with NO stub
and NO planting (c509b80 statics rule).

Fixture shape = c57f8d0 (Whirlwind::AIUpdate, same class, same m_loopSound,
same inlined SetResRef family; 39/39 EQUAL): exe CResHelper state at the
frozen loop constants, ours' nested offsets read live from the build PDB;
every CSound method masks ONLY its receiver (field_mapped cannot bridge a
stub receiver, c57d230) while its real arguments compare; the GetResObject
type arg keeps its low 16 bits unmasked (the exe's WAVE constant must
match ours' template parameter -- only constant-pool padding above is
masked, c57f8d0).

The seven Fire stack slots are the c580b30 pattern: pArea 'ref', the rest
'val', CPoint targetPos as two dwords in C++ order, base Fire nargs 7 /
pop 28 with every argument unmasked -- targetPos and the INVALID_INDEX
payload are the differential meat of the row.

SETS cover: the full SetResRef body (old ref differs, pRes dangling,
bLoading) -> CancelRequest + GetResObject + Request; the same-ref skip arm
(cResRef already "ARE_P23": no resource call at all); the missing-resource
arm and the three guards; the member m_pArea told from the pArea argument
(fire-member-area); an old ref equal in its first dword only; a SHORT nType
with garbage in its high word.

Second read (Task 259): the listing (0x57FF80..0x5800D5) against the source,
same -- the inlined SetResRef (two-dword compare, CancelRequest behind
pRes && old != "" && bLoading, empty-new arm, GetResObject(ref, 4, TRUE), NULL
arm pRes=NULL + cResRef="", success pRes / bLoading=1 / Request / cResRef in
that order), SetFireForget(1), SetChannel(15, [esi+0xEA]), Play([esi+6],
[esi+0xA], 0, 0), the seven pushes nType, nHeight, targetPos.y, targetPos.x,
INVALID_INDEX (ds:0x851878), source, pArea, ret 0x1C.  The ten older sets
planted the same block in the pArea argument and the m_pArea member, so
"member, not argument" was not seen.

The older text from here on: the full SetResRef body (old ref differs, pRes dangling,
arm (GetResObject -> NULL: pRes=NULL, cResRef="", NO Request); the
old-ref-empty guard (no CancelRequest); the bLoading-false guard (no
CancelRequest); the pRes-null guard (no CancelRequest); target discarded
(0 and -1 both marshal INVALID_INDEX); pass-through edges (nHeight 0,
nType -1, source 0); m_pos edges (negative Play coordinates).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 57FF80.md / c57f8d0)
EXE_GCHITIN0 = 0x8CF6D8
EXE_DIMM = 0x542
EXE_LOOP = 0x2F0

CASE = {
    'name': 'CProjectileWhirlwind::Fire',
    'short': 'Whirlwind::Fire',
    'exe': 0x57FF80,
    'ours': 'CProjectileWhirlwind::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileWhirlwind',
    'this_size': 0x400,
    'members': ('m_pos', 'm_pArea', 'm_loopSound'),
    'field_mapped': True,
    'extra': {
        'ff_orig': 0x7A8F60,
        'ff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map',
                        '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'basefire_orig': 0x5791D0,
        'basefire_ours': ('map',
                          '?Fire@CProjectileSingleTarget@@'
                          'UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
        'gchitin0_orig': EXE_GCHITIN0,
        'gchitin0_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Fire's seven stack slots, C++ order: pArea, source, target,
    # targetPos.x, targetPos.y, nHeight, nType (c580b30 pattern)
    area = blk_alloc(0x40)
    srcb = blk_alloc(4)
    m.uc.mem_write(srcb, p('<i', inp['source']))
    tgtb = blk_alloc(4)
    m.uc.mem_write(tgtb, p('<i', inp['target']))
    txb = blk_alloc(4)
    m.uc.mem_write(txb, p('<i', inp['tx']))
    tyb = blk_alloc(4)
    m.uc.mem_write(tyb, p('<i', inp['ty']))
    hgtb = blk_alloc(4)
    m.uc.mem_write(hgtb, p('<i', inp['nHeight']))
    typb = blk_alloc(4)
    m.uc.mem_write(typb, p('<i', inp['nType']))
    m.arg_blocks = [('pArea', area, 0x40, 'ref'),
                    ('source', srcb, 4, 'val'),
                    ('target', tgtb, 4, 'val'),
                    ('tpos_x', txb, 4, 'val'),
                    ('tpos_y', tyb, 4, 'val'),
                    ('nHeight', hgtb, 4, 'val'),
                    ('nType', typb, 4, 'val')]

    # g2 seam: the chitin0 blob hosts the cDimm receiver the masked
    # GetResObject `this` lands on; area hosts m_pArea (SetChannel arg)
    import g2
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    g2.AUX_PTR[0] = g2.AUX_LO
    chitin0 = g2.aux_alloc(0x2000)

    if side == 'orig':
        gchitin0, dimm = EXE_GCHITIN0, EXE_DIMM
        loop = EXE_LOOP
        hl, hp, hr = loop + 4, loop + 8, loop + 0xC
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gchitin0 = addrs['gchitin0_ours']
        dimm = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        hl = layout.nested_offset(pdb, 'CProjectileWhirlwind',
                                  ('m_loopSound', 'bLoading'))
        hp = layout.nested_offset(pdb, 'CProjectileWhirlwind',
                                  ('m_loopSound', 'pRes'))
        hr = layout.nested_offset(pdb, 'CProjectileWhirlwind',
                                  ('m_loopSound', 'cResRef'))
    assert dimm < 0x2000
    m.uc.mem_write(gchitin0, p('<I', chitin0))

    o = ctx['off'][side]
    # SetChannel's argument is the MEMBER m_pArea (0x580082 mov edx,[esi+0xea]);
    # `member_area` plants a second block there so the member can be told
    # from the pArea argument (which only the base Fire receives)
    m.set_this(o['m_pArea'], p('<I', blk_alloc(0x40) if inp.get('member_area') else area))
    m.set_this(o['m_pos'], p('<ii', inp['px'], inp['py']))
    # CResHelper state: default = a live, loading, DIFFERENT ref so the
    # whole SetResRef body runs (cancel + getres + request)
    m.set_this(hl, p('<I', inp.get('hl', 1)))
    m.set_this(hp, p('<I', inp.get('hp', 0x12345678)))
    m.set_this(hr, inp.get('hr', b'OLD_P23\0'))

    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['ff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['chan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 1}})
    res = blk_alloc(0x60)
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, 0xFFFF, None],
                'arg_cstr': [False, True, False, False],
                'default': {'ret': res if inp.get('resok', True) else 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # base CProjectileSingleTarget::Fire: ALL args compare -- arg2 is the
    # INVALID_INDEX substitution (the discarded target), targetPos the
    # pass-through payload
    m.add_stub({'name': 'CProjectileSingleTarget::Fire', 'kind': 'code',
                'addr': addrs['basefire_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {}})
    return m


W = dict(px=100, py=75, tx=900, ty=700, source=0x1234, target=0x5678,
         nHeight=0x20, nType=3)

SETS = {
    # full SetResRef body: old ref differs + pRes dangling + bLoading
    # -> CancelRequest, GetResObject(res), Request; then the three sound
    # calls and base Fire with INVALID_INDEX in arg2
    'fire-default': dict(W),
    # cResRef already "ARE_P23": the whole SetResRef body is skipped --
    # the stub log must show NO cancel/getres/req on either side
    'fire-same-ref': dict(W, hr=b'ARE_P23\0'),
    # GetResObject misses: pRes=NULL + cResRef="" assigned, NO Request
    'fire-res-missing': dict(W, resok=False),
    # old ref empty: the CancelRequest guard fires (pRes dangling but no
    # cancel), GetResObject + Request still run
    'fire-old-empty-ref': dict(W, hr=b'\0' * 8),
    # bLoading false: no CancelRequest, GetResObject + Request run
    'fire-not-loading': dict(W, hl=0),
    # pRes null: no CancelRequest, GetResObject + Request run
    'fire-hp-null': dict(W, hp=0),
    # target discarded: -1 is INVALID_INDEX already, 0 must still marshal
    # 0xFFFFFFFF into base Fire arg2
    'fire-target-neg1': dict(W, target=-1),
    'fire-target-zero': dict(W, target=0),
    # pass-through edges: height 0, type -1, source 0
    'fire-edge-args': dict(W, nHeight=0, nType=-1, source=0),
    # m_pos edges: Play receives the negative coordinates unmasked
    'fire-pos-neg': dict(W, px=-5, py=-9, tx=0, ty=0),
    # SetChannel gets the member m_pArea, not the pArea argument: a second
    # block sits in the member; base Fire must still get the argument
    'fire-member-area': dict(W, member_area=True),
    # first dword of the old ref equal ("ARE_"), second differs: the jne
    # at 0x57FFA7 stays, the je at 0x57FFB0 is not taken -> whole body
    'fire-ref-tail-differs': dict(W, hr=b'ARE_P23X'),
    # SHORT nType rides in a dword: the high word passes through untouched
    # (no truncation or sign extension on either side)
    'fire-ntype-high-word': dict(W, nType=0x7BCD0002),
}

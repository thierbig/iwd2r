"""0x77ECF0 CResBitmap::GetImageData(BOOL bDoubleSize), differential emu.

219 bytes, thiscall, 1 stack arg, ret 4 (BYTE*).  Exe flow:
!m_bParsed ([esi+0x58]) -> NULL (0x77ecf8-0x77ed07); !arg or
pBitmapInfoHeader->biBitCount == 4 (word [eax+0xe]) -> pBitmapData
[esi+0x5C] (0x77ed0a-1e, 0x77ef5e); else the cVideo double-size
cache in g_pChitin (0x8CF6D8, cVideo at +0x7EA): m_pDimmKeyTableEntry
[esi+0x10] non-NULL compares entry->resRef (dwords +0/+4) against
cVideo.field_114 (g_pChitin+0x8FE) and entry->nResType (word +0x12)
against field_11C (+0x906) -- all three equal -> return
m_doubleSizeData (+0x90C) with NO other writes (0x77ed2b-66); a
mismatch stores entry->resRef into field_114 (CResRef::op= 0x78AC30,
real both sides) and entry->nResType into field_11C (0x77ed69-88);
a NULL entry instead builds CResRef("") (ctor 0x78A990 from the
8-zero static 0x8C5CF8, real both sides) into field_114 and stores
0xFFFF into field_11C (0x77ed8a-b8).  Both paths then clear
field_11E (+0x908) to 0 (0x77edc1-ca), call
CVideo::SetDoubleSizeData(2*biHeight*((2*biWidth*biBitCount/8+3)&~3))
on &cVideo (0x77edcc-0x77ee02, ecx = g_pChitin+0x7EA), and run the
8bpp / 24bpp doubling loops into the m_doubleSizeData buffer
(0x77ee0e-0x77ef48) -- each source byte becomes a 2x2 block
(pDest[0]/[1]/[nOffset]/[nOffset+1], esi = ecx + nOffset), row jumps
nSrcJump/nDestJump handle the BITMAPINFOHEADER row padding.  biBitCount
not 8/24 hits CUtil::UtilAssert(0x61c, ChDataTypes.cpp, "FALSE", 0)
and still returns m_doubleSizeData (0x77ee6b-96).  Ours
(src/CResBitmap.cpp GetImageData) is the same function with the same
member offsets (CChitin::cVideo 0x7EA static_assert; CVideo
field_114/field_11C/field_11E/m_doubleSizeData 0x114/0x11C/0x11E/0x122
== exe 0x8FE/0x906/0x908/0x90C - 0x7EA).

Fixture: this = CResBitmap block with bParsed / pBitmapData /
pBitmapInfoHeader / m_pDimmKeyTableEntry planted; a BITMAPINFOHEADER
block (biWidth +4, biHeight +8, biBitCount word +0xE); a source-pixel
block with distinct bytes; the entry block (resRef +0, nResType +0x12)
where driven; the chitin block at g_pChitin with field_114 preseeded to
a non-matching CResRef and field_11C to a non-matching type (the hit
set instead preseeds the ENTRY to match) and field_11E preseeded to
0x77777777 so the clear-to-0 store is observable; a 0xAA-filled
m_doubleSizeData block at the SAME address both sides (BLK_PTR reset)
-- SetDoubleSizeData is stubbed (operator new/delete below it) so the
planted buffer is what the loops write.

Not compared / not driven:
- SetDoubleSizeData is stubbed BOTH sides with the computed size arg --
  the size compare itself proves the row-stride formula; the
  operator-new body is below the row (exe allocates, ours allocates,
  both freed only via ResetDoubleSizeData -- not this row).
- The biBitCount-not-8/24 UtilAssert arm is NOT driven: the exe returns
  past its assert, ours' UTIL_ASSERT is __declspec(noreturn)
  (src/CUtil.h) -- deliberate deviation, noted not compared.
- CResRef ctor/op= run REAL both sides (c40a280 precedent: ours' are
  the same 8-byte moves as the exe's).
Sets: unparsed, !bDoubleSize, 4bpp, cache hit, cache miss 8bpp,
cache miss 24bpp, NULL entry (empty-ref arm).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResBitmap::GetImageData',
    'short': 'ResBitmap::GetImageData',
    'exe': 0x77ECF0,
    'ours': ('map', '?GetImageData@CResBitmap@@QAEPAEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6C,
    'members': ('m_pDimmKeyTableEntry', 'bParsed', 'pBitmapData',
                'pBitmapInfoHeader'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'sds_orig': 0x7950F0,           # frozen: CVideo::SetDoubleSizeData
        'sds_ours': ('map', '?SetDoubleSizeData@CVideo@@QAEXI@Z'),
    },
    'returns': 'ptr',
}

# exe cVideo fields relative to g_pChitin (listing 0x77ed33/0x77ed51/
# 0x77edca/0x77ed5a); ours resolves the same fields through layout.
EXE_F114, EXE_F11C, EXE_F11E, EXE_DSD = 0x8FE, 0x906, 0x908, 0x90C
EXE_RESREF, EXE_NRESTYPE = 0x0, 0x12


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        f114 = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_114'))
        f11c = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_11C'))
        f11e = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_11E'))
        dsd = layout.nested_offset(pdb, 'CChitin',
                                   ('cVideo', 'm_doubleSizeData'))
        ent = layout.our_offsets(pdb, 'CDimmKeyTableEntry')
        e_resref, e_nrtype = ent['resRef'][0], ent['nResType'][0]
    else:
        f114, f11c, f11e, dsd = EXE_F114, EXE_F11C, EXE_F11E, EXE_DSD
        e_resref, e_nrtype = EXE_RESREF, EXE_NRESTYPE

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1000)
    bih = blk_alloc(0x28)
    src = blk_alloc(0x20)
    dest = blk_alloc(0x60)
    entry = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bDoubleSize', blk_alloc(4), 4, 'val')])
    m.set_arg('bDoubleSize', 0, struct.pack('<I', inp['dbl']))

    # BITMAPINFOHEADER: biSize, biWidth +4, biHeight +8, biPlanes +0xC,
    # biBitCount word +0xE
    m.uc.mem_write(bih, struct.pack('<IiiHHIIiiII', 40, inp['w'], inp['h'],
                                    1, inp['bpp'], 0, 0, 0, 0, 0, 0))
    # distinct source bytes
    m.uc.mem_write(src, bytes((i * 7 + 1) & 0xFF for i in range(0x20)))
    m.uc.mem_write(dest, b'\xAA' * 0x60)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + f114, struct.pack('<Q', 0x2222222211111111))
    m.uc.mem_write(chitin + f11c, struct.pack('<H', 0x400))
    m.uc.mem_write(chitin + f11e, struct.pack('<I', 0x77777777))
    m.uc.mem_write(chitin + dsd, struct.pack('<I', dest))
    m.uc.mem_write(this + off['bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['pBitmapData'], struct.pack('<I', src))
    m.uc.mem_write(this + off['pBitmapInfoHeader'], struct.pack('<I', bih))
    if inp['has_entry']:
        d0, d1 = (0x11111111, 0x22222222) if inp['hit'] \
            else (0x30315241, 0x00003030)          # "AR1000"
        m.uc.mem_write(entry + e_resref, struct.pack('<II', d0, d1))
        # hit=True: match the preseeded cVideo.field_11C (0x400) so BOTH
        # halves of the cache compare agree; miss keeps a differing type
        m.uc.mem_write(entry + e_nrtype,
                       struct.pack('<H', 0x400 if inp['hit'] else 0x3F0))
        m.uc.mem_write(this + off['m_pDimmKeyTableEntry'],
                       struct.pack('<I', entry))

    m.add_stub({'name': 'CVideo::SetDoubleSizeData',
                'kind': 'code', 'addr': addrs['sds_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m


def S(bpp, w, h):
    return dict(parsed=1, dbl=1, bpp=bpp, w=w, h=h,
                has_entry=True, hit=False)


SETS = {
    # !bParsed -> NULL, nothing else touched
    'gid-unparsed': dict(S(8, 4, 3), parsed=0),
    # !bDoubleSize -> pBitmapData, no cVideo writes
    'gid-nodouble': dict(S(8, 4, 3), dbl=0),
    # biBitCount == 4 -> pBitmapData, no cVideo writes
    'gid-4bpp': dict(S(4, 4, 3)),
    # entry matches the preseeded cVideo ref/type -> m_doubleSizeData,
    # field_11E keeps its 0x77777777 preseed (no stores at all)
    'gid-hit': dict(S(8, 4, 3), hit=True),
    # miss + 8bpp 4x3: store entry ref/type, field_11E=0, sds(size
    # 2*3*((2*4*8/8+3)&~3)=48), run the doubling loop into dest
    'gid-miss8': dict(S(8, 4, 3)),
    # miss + 24bpp 3x2: nOffset 16, size 2*2*16=64, 24bpp loop
    'gid-miss24': dict(S(24, 3, 2)),
    # NULL entry: field_114 = "" zeros, field_11C = 0xFFFF, field_11E=0,
    # 8bpp loop
    'gid-null-entry': dict(S(8, 4, 3), has_entry=False),
}

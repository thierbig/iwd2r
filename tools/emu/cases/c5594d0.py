"""0x5594D0 CWorldMap::GetMapSize(DWORD nMap) -> CSize (sret) -- map
dimensions with the HD doubling factor (evidence
docs/evidence/5594D0.md; scratch listings /tmp/t129/, addresses
listing-verified).

Shape (exe, this in ecx, stack args: sret CSize* [entry +4], nMap
[entry +8]; ret 8):
  1. Guard INLINED here: `cmp esi,[this+8]` (m_cHeader.m_nMapCount)
     0x5594d8, jb ok; else UTIL_ASSERT 0x780c00(0x1c5, 0x8ae980,
     0x8ae9ec, 0) at 0x5594ee -- a real assert never returns; the
     stubbed-assert fallthrough reaches the same path (NOT driven: the
     exe asserts in GetMapSize while OURS asserts inside the real
     GetMap callee this case stubs, so the lanes cannot match on that
     arm; ours' guard is GetMap's own row).
  2. GetMap INLINED: m_pData [this+0x10] + nMap*0xB8 (lea x2/shl/sub =
     *23 then *8, 0x5594f9-501).
  3. factor = ([g_pBaldurChitin 0x8cf6dc] -> [chitin+0x4a28] != 0) + 1
     (test/setne/inc 0x559504-51d) -> 1 or 2.
  4. CSize{ m_nWidth [data+8] * factor -> [sret], m_nHeight [data+0xc]
     * factor -> [sret+4] } 0x55950f-52e; eax = sret ptr.

Ours (0x8523d0, ebp frame): calls the REAL GetMap via ILT 0x41b0a9
(ours 0x852390 -- single-side inline_ok stub below), then
[g_pBaldurChitin ours] -> [chitin+PDB field_4A28 offset] (ours' baked
literal differs from the exe's 0x4a28 -- planted symbolically), same
dims literals [data+8]/[data+0xc], same setne/inc factor, same sret
stores.  ours' source names the marker field_4A28 (recon name = the
exe offset; ours' compiled layout puts it at the PDB offset asserted
below).

Fixture: chitin blk planted at the per-side global; HD marker dword
planted at exe chitin+0x4a28 / ours chitin+PDB offset.  Two 0xB8
CWorldMapData blobs behind m_pData (GetMapSize only reads +8/+0xc).
The sret cell is the compared payload: both sides store the CSize
there (kept blk writes) and return its address in eax.  Everything is
inp-independent in size, so both sides land at identical addresses.

SETS cover: HD off (factor 1, dims pass through), HD on (marker
non-NULL, factor 2 on both dims), map 1 (second blob, HD off), map 1
HD on, and larger dims (no truncation, HD on).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (scratch listing /tmp/t129/)
EXE_MAP_STRIDE = 0xB8         # lea x2/shl/sub + lea *8 0x5594f9-501
EXE_CHITIN = 0x8CF6DC         # mov eax,[0x8cf6dc] 0x5594d0... 0x559504
EXE_HD_MARKER = 0x4A28        # mov edi,[eax+0x4a28] 0x559509
EXE_WIDTH = 0x8               # mov edx,[edx+8] 0x559512
EXE_HEIGHT = 0xC              # mov ecx,[edx+0xc] 0x55950f
EXE_COUNT = 0x8               # cmp esi,[edi+8] 0x5594d8

CASE = {
    'name': 'CWorldMap::GetMapSize',
    'short': 'CWorldMap::GetMapSize',
    'exe': 0x5594D0,
    'ours': ('map', '?GetMapSize@CWorldMap@@QAE?AVCSize@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CWorldMap',
    'this_size': 0x1C,
    'members': ('m_pData',),
    'field_mapped': False,
    'extra': {
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gm_ours': ('map', '?GetMap@CWorldMap@@QAEPAVCWorldMapData@@I@Z'),
    },
    'returns': 'ptr',
}


def w32(uc, a, *dw):
    uc.mem_write(a, struct.pack('<' + 'I' * len(dw), *dw))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sret_b = blk_alloc(8)
    nmap_b = blk_alloc(4)
    chitin = blk_alloc(0x5000)
    data0 = blk_alloc(EXE_MAP_STRIDE)
    data1 = blk_alloc(EXE_MAP_STRIDE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret_b, 8, 'ref'), ('nMap', nmap_b, 4, 'val')])
    uc = m.uc
    w32(uc, nmap_b, inp['nMap'] & 0xFFFFFFFF)

    # this: count (m_cHeader.m_nMapCount) + m_pData at live offsets
    # (exe listing literals 0x8/0x10; ours' m_cHeader PDB offset
    # asserted == the exe literal below -- ours' read is inert anyway,
    # GetMap is stubbed)
    off = ctx['off'][side]
    assert off['m_pData'] == 0x10, off
    m.set_this(EXE_COUNT, struct.pack('<I', inp['count']))
    m.set_this(off['m_pData'], struct.pack('<I', data0))

    # per-side chitin seam + HD marker (exe frozen 0x4a28; ours live
    # CBaldurChitin.field_4A28 PDB offset)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        hdm = EXE_HD_MARKER
        woff, hoff = EXE_WIDTH, EXE_HEIGHT
    else:
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        hdm = ch['field_4A28'][0]
        d = layout.our_offsets(pdb, 'CWorldMapData')
        woff, hoff = d['m_nWidth'][0], d['m_nHeight'][0]
        assert (woff, hoff) == (EXE_WIDTH, EXE_HEIGHT), (woff, hoff)
    w32(uc, chitin + hdm, inp['hd'])

    for j, data in ((0, data0), (1, data1)):
        w32(uc, data + woff, inp['dims'][j][0])
        w32(uc, data + hoff, inp['dims'][j][1])

    if side == 'ours':
        # ours calls the real GetMap out-of-line (ILT 0x41b0a9 -> ours
        # 0x852390); the exe INLINES it -- single-side stub, inline_ok
        # so the lane compare sees zero calls on both sides
        m.add_stub({'name': 'getmap', 'kind': 'code',
                    'addr': addrs['gm_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': data0 + inp['nMap'] * EXE_MAP_STRIDE}})
    return m


SETS = {
    # HD off: factor 1, dims pass through
    'hd-off': dict(nMap=0, count=2, hd=0, dims=((0x140, 0xF0), (0x200, 0x180))),
    # HD on: marker non-NULL, factor 2 on both dims
    'hd-on': dict(nMap=0, count=2, hd=0x1234, dims=((0x140, 0xF0), (0x200, 0x180))),
    # map 1 (second blob), HD off
    'map1': dict(nMap=1, count=2, hd=0, dims=((0x140, 0xF0), (0x180, 0x190))),
    # map 1, HD on
    'map1-hd': dict(nMap=1, count=2, hd=0x1234, dims=((0x140, 0xF0), (0x180, 0x190))),
    # larger dims, HD on: no truncation
    'dims-big': dict(nMap=0, count=2, hd=0x1234, dims=((0x12345, 0x6789), (0, 0))),
}

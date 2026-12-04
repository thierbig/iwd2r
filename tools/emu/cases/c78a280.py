"""0x78A280 CResFile::GetFileSize(this, resID).

Pure reader: no writes, no calls -- every set verdict rides on the return
value alone.  Branch arms (exe 0x78a280 listing):

- m_bOpen == 0 -> 0 (the field_20 fallback is INSIDE the open gate).
- m_pHeader == 0 -> field_20 fallback: NULL -> 0, else *(field_20 + 2)
  (unaligned dword two bytes into the record).
- (resID & 0xFC000) != 0 -> fixed path: idx = (resID >> 14) & 0x3F,
  inclusive bound (ja: idx > nFixedRes falls back), read
  m_pFixedEntries + idx*0x14 - 8.
- else var path: idx = resID & 0x3FFF, exclusive bound (jae: idx >=
  nVarRes falls back), read m_pVarEntries + idx*0x10 + 8.

The exe's fixed read `[pFE + idx*5*4 - 8]` and ours
`m_pFixedEntries[idx-1].nSize` (BIFF_FIXEDTABLEENTRY: stride 0x14,
nSize at +0xC) address the same byte for every idx given the same
m_pFixedEntries value; the fixture plants m_pFixedEntries =
&entries[1] (table base + 0x14) so both read entries[idx].nSize.

Fixture blobs planted with m.uc.mem_write (c405f60 idiom): header
(nVarRes @+8, nFixedRes @+0xC), a 4-entry var table (nSize @+8 of
each 0x10 entry), a 6-entry fixed table (nSize @+0xC of each 0x14
entry, distinct marker per index), and the field_20 record (dword at
+2).  Sets cover both bounds edges (var exclusive vs fixed inclusive),
idx 0 both paths, out-of-range with and without the field_20 fallback,
resID = 0xFFFFFFFF (fixed idx 63), mixed var-low + fixed-bits (fixed
wins: 0xFC000 is tested first), and high garbage bits above 0xFC000
(masked off, var path taken).
"""

import struct

CASE = {
    'name': 'CResFile::GetFileSize',
    'short': 'ResFile::GetFileSize',
    'exe': 0x78A280,
    'ours': 'CResFile::GetFileSize',
    'convention': 'thiscall',
    'this_class': 'CResFile',
    'this_size': 0x3C,
    'members': ('m_bOpen', 'm_pHeader', 'm_pVarEntries', 'm_pFixedEntries',
                'field_20'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x3C)
    resid = blk_alloc(4)
    hdr = blk_alloc(0x10)
    var = blk_alloc(4 * 0x10)
    fixed = blk_alloc(6 * 0x14)
    f20 = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3C,
                [('resID', resid, 4, 'val')])
    m.set_arg('resID', 0, struct.pack('<I', inp['resID'] & 0xFFFFFFFF))

    # BIFF_HEADER: dwFileType, dwVersion, nVarRes @+8, nFixedRes @+0xC.
    m.uc.mem_write(hdr, struct.pack('<IIII', 0x31494246, 0x31205631,
                                    inp['nvar'], inp['nfixed']))
    # Var table: nID, nOffset, nSize @+8, nType per 0x10 entry.
    for i in range(4):
        m.uc.mem_write(var + i * 0x10,
                       struct.pack('<IIII', 0x1000 + i, 0x20000 + 0x800 * i,
                                   0x51000000 + i, 3))
    # Fixed table: nID, nOffset, nNumber, nSize @+0xC, nType per 0x14 entry.
    for i in range(6):
        m.uc.mem_write(fixed + i * 0x14,
                       struct.pack('<IIIII', 0x4000 + i, 0x60000, i,
                                   0x52000000 + i, 4))
    # field_20 record: the exe reads the DWORD two bytes in.
    m.uc.mem_write(f20, struct.pack('<HI', 0, inp['f20val']))

    m.set_this(off['m_bOpen'], struct.pack('<I', inp['bOpen']))
    m.set_this(off['m_pHeader'],
               struct.pack('<I', hdr if inp['use_hdr'] else 0))
    m.set_this(off['m_pVarEntries'], struct.pack('<I', var))
    m.set_this(off['m_pFixedEntries'], struct.pack('<I', fixed + 0x14))
    m.set_this(off['field_20'],
               struct.pack('<I', f20 if inp['use_f20'] else 0))
    return m


SETS = {
    # m_bOpen == 0: 0 even with a fully populated header + tables.
    'closed-zero': dict(resID=0x123, bOpen=0, use_hdr=True,
                        nvar=4, nfixed=4, use_f20=False, f20val=0),
    # m_bOpen == 0 with field_20 set: the fallback is inside the open
    # gate, so still 0 (not *(field_20+2)).
    'closed-f20': dict(resID=0, bOpen=0, use_hdr=False,
                       nvar=0, nfixed=0, use_f20=True, f20val=0xDEADBEEF),
    # open, no header, no field_20 -> 0.
    'open-nohdr-nof20': dict(resID=0x123, bOpen=1, use_hdr=False,
                             nvar=0, nfixed=0, use_f20=False, f20val=0),
    # open, no header, field_20 set -> *(field_20 + 2).
    'open-nohdr-f20': dict(resID=0x123, bOpen=1, use_hdr=False,
                           nvar=0, nfixed=0, use_f20=True,
                           f20val=0xDEADBEEF),
    # var path, idx 0 (resID 0: no fixed bits at all).
    'var-hit-idx0': dict(resID=0x0, bOpen=1, use_hdr=True,
                         nvar=4, nfixed=4, use_f20=False, f20val=0),
    # var path, highest valid idx (exclusive bound: nvar-1).
    'var-hit-last': dict(resID=0x3, bOpen=1, use_hdr=True,
                         nvar=4, nfixed=4, use_f20=False, f20val=0),
    # var idx == nVarRes: jae -> fallback (field_20 NULL -> 0).
    'var-oor': dict(resID=0x4, bOpen=1, use_hdr=True,
                    nvar=4, nfixed=4, use_f20=False, f20val=0),
    # var idx == nVarRes with field_20 set -> *(field_20 + 2).
    'var-oor-f20': dict(resID=0x4, bOpen=1, use_hdr=True,
                        nvar=4, nfixed=4, use_f20=True, f20val=0x12345678),
    # fixed path, idx 0 (resID 0x4000): inclusive bound admits it.
    'fixed-hit-idx0': dict(resID=0x4000, bOpen=1, use_hdr=True,
                           nvar=4, nfixed=4, use_f20=False, f20val=0),
    # fixed path, lowest nonzero idx.
    'fixed-hit-idx1': dict(resID=0x4001, bOpen=1, use_hdr=True,
                           nvar=4, nfixed=4, use_f20=False, f20val=0),
    # fixed idx == nFixedRes: ja is inclusive, still a hit.
    'fixed-hit-max': dict(resID=0x10000, bOpen=1, use_hdr=True,
                          nvar=4, nfixed=4, use_f20=False, f20val=0),
    # fixed idx == nFixedRes + 1 -> fallback (field_20 NULL -> 0).
    'fixed-oor': dict(resID=0x14000, bOpen=1, use_hdr=True,
                      nvar=4, nfixed=4, use_f20=False, f20val=0),
    # fixed idx out of range with field_20 set -> *(field_20 + 2).
    'fixed-oor-f20': dict(resID=0x14000, bOpen=1, use_hdr=True,
                          nvar=4, nfixed=4, use_f20=True,
                          f20val=0xCAFEBABE),
    # resID = 0xFFFFFFFF: fixed idx 63 > 4 -> fallback -> 0.
    'resid-max': dict(resID=0xFFFFFFFF, bOpen=1, use_hdr=True,
                      nvar=4, nfixed=4, use_f20=False, f20val=0),
    # mixed: var low bits AND fixed bits set -- 0xFC000 wins, fixed path.
    'mixed-bits-fixed-wins': dict(resID=0x40123, bOpen=1, use_hdr=True,
                                  nvar=4, nfixed=4, use_f20=False,
                                  f20val=0),
    # high garbage bits above 0xFC000 masked off -- var path taken.
    'var-high-bits': dict(resID=0x10002, bOpen=1, use_hdr=True,
                          nvar=4, nfixed=4, use_f20=False, f20val=0),
}

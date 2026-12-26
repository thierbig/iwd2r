"""0x7AD490 CVidCell::Demand(BOOLEAN& bDemanded) -- one-shot demand latch.

exe (0x7AD490): if *bDemanded is already nonzero -> return TRUE without
touching anything.  Otherwise the res is picked by m_header.cResRef
(this+0xBC): any nonzero byte -> m_header.pRes (CResCellHeader*,
this+0xB8); all zero -> this->pRes (CResCell*, this+0xA8, NULL checked
-> FALSE).  With p selected: p->m_pBamHeaderCopy (p+0x58) nonnull sets
*bDemanded = 1 and returns TRUE; null calls p->Demand() and returns its
truth.  Returns BOOL: every return site defines only AL (TRUE `mov
al,1` 0x7AD513, FALSE `xor al,al` 0x7AD4D6/0x7AD4E7/0x7AD50C) leaving
the upper EAX stale -- the compared contract is 'u8'.

Stubs: both Demand callees run as compared stubs on BOTH sides (exe
0x77F4E0 CResCell::Demand / 0x77FD60 CResCellHeader::Demand; ours the
map symbols -- the real bodies walk g_pChitin->cDimm and the BIF
lookup).  The exe calls CResRef::operator!= (0x78AB40) while ours
inlines the cResRef != "" guard -- that stub is exe-only inline_ok with
its ret DERIVED from the same seeded resref bytes ours' inline reads,
so both sides branch on one input and it is never a per-side knob.

Sets cover: already-demanded early-out; header path with copy present
(no Demand) / Demand TRUE / Demand 0; empty-resref cell path with copy
present / Demand TRUE / Demand 0 / this->pRes NULL; the header pointer
being ignored when the resref is empty even with a header copy present;
this->pRes being ignored when the resref is nonempty; and a short
resref that still counts as nonempty.
"""
import struct

CASE = {
    'name': 'CVidCell::Demand',
    'short': 'VidCell::Demand',
    'exe': 0x7AD490,
    'ours': ('map', '?Demand@CVidCell@@QAEHAAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'celldem_orig': 0x77F4E0,
        'celldem_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'hdrdem_orig': 0x77FD60,
        'hdrdem_ours': ('map', '?Demand@CResCellHeader@@QAEPAXXZ'),
        'rneq_orig': 0x78AB40,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x90)
    phdr = blk_alloc(0x90)
    bam = blk_alloc(0x10)
    adm = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bDemanded', adm, 4, 'ref')])
    m.uc.mem_write(adm, p('<I', inp['dem']))
    m.set_this(0xA8, p('<I', 0 if inp['pres'] is None else pres))
    m.set_this(0xB8, p('<I', phdr))
    m.set_this(0xBC, p('<8s', inp['resname']))
    if inp['pres'] is not None:
        m.uc.mem_write(pres + 0x58, p('<I', bam if inp['cell_copy'] else 0))
    m.uc.mem_write(phdr + 0x58, p('<I', bam if inp['hdr_copy'] else 0))

    # exe-only: the empty-check the exe makes as a real call and ours
    # inlines.  ret = "resref is nonempty", read off the seeded bytes.
    if side == 'orig':
        m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                    'addr': addrs['rneq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': 1 if any(inp['resname']) else 0}})
    m.add_stub({'name': 'CResCell::Demand', 'kind': 'code',
                'addr': addrs['celldem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': bam if inp['cell_dem'] else 0}})
    m.add_stub({'name': 'CResCellHeader::Demand', 'kind': 'code',
                'addr': addrs['hdrdem_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': bam if inp['hdr_dem'] else 0}})
    return m


def _s(**kw):
    base = dict(dem=0, resname=b'MYRESREF', pres=1, phdr=1,
                hdr_copy=1, cell_copy=0, cell_dem=1, hdr_dem=1)
    base.update(kw)
    return base


SETS = {
    'demanded': _s(dem=1),
    'hdr_copy': _s(),
    'hdr_demand': _s(hdr_copy=0),
    'hdr_demand0': _s(hdr_copy=0, hdr_dem=0),
    'empty_copy': _s(resname=bytes(8), cell_copy=1),
    'empty_demand': _s(resname=bytes(8)),
    'empty_demand0': _s(resname=bytes(8), cell_dem=0),
    'empty_pres_null': _s(resname=bytes(8), pres=None),
    'empty_hdr_ignored': _s(resname=bytes(8), hdr_copy=1, hdr_dem=1,
                            cell_dem=1),
    'nonempty_pres_null': _s(pres=None),
    'short_resref': _s(resname=b'AB' + bytes(6)),
}

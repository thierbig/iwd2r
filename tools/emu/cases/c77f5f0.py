"""0x77F5F0 CResCell::GetFrameData(FRAMEENTRY*, BOOL) -- frame data pointer
or the doubled-size scratch frame.

exe (listing /tmp/t209/77f5f0.txt): !m_bParsed (this+0x50) -> NULL;
NULL pFrame -> NULL; !bDoubleSize -> m_pBamHeader (this+0x54) +
(nOffset & 0x7fffffff).  bDoubleSize: cache check of m_pDimmKeyTableEntry
(this+0x10) {resRef 8B, nResType word +0x12} against g_pChitin (0x8CF6D8)
-> cVideo (+0x7EA) {field_114 8B @0x114, field_11C word @0x11C} plus
pFrame->nOffset vs field_11E @0x11E; hit returns m_doubleSizeData
(cVideo+0x122) untouched.  Miss: CResRef::operator= into field_114,
store field_11C/field_11E, CVideo::SetDoubleSizeData(nWidth*nHeight)
(0x7950F0, STUBBED both sides -- the case pre-plants m_doubleSizeData
so the stub's missing allocation is shared), then two loops over
pFrameData = m_pBamHeader + nOffset with nTransparentColor from
m_pBamHeaderCopy (this+0x58) +0xB: bit31 set doubles raw bytes 2x2;
bit31 clear memsets nWidth*nHeight with the transparent color then
RLE-walks (run == / > / < remaining arms).  Returns m_doubleSizeData.

ours (src/CResCell.cpp GetFrameData) is arm-for-arm the same.  Ours'
CResRef::operator== is a real call while the exe inlines the 8-byte
compare -> ours-side inline_ok stub, default ret = the fixture's
compare result (the cache-hit vs miss sets flip it, and the miss sets
additionally prove the write path through field_114/11C/11E).  Layout
asserted ours-side against the exe literals (m_bParsed 0x50, bam
header 0x54/0x58, key entry 0x10, cVideo 0x7EA, CVideo fields
0x114/0x11C/0x11E/0x122, CDimmKeyTableEntry resRef 0 / nResType 0x12).

Not compared: SetDoubleSizeData's body (allocation) and ours'
operator== internals (CResRef's own cases, 2026-12 Task 206).
Sets: fd-notparsed, fd-null, fd-single, fd-cache-hit, fd-miss-rtype,
fd-miss-fill, fd-rle-mix, fd-zero-dims.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCell::GetFrameData',
    'short': 'ResCell::GetFrameData',
    'exe': 0x77F5F0,
    'ours': ('map', '?GetFrameData@CResCell@@QAEPAEPAUframeTableEntry_st@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x82,
    'members': ('m_bParsed', 'm_pBamHeader', 'm_pBamHeaderCopy'),
    'field_mapped': False,
    'extra': {
        'sds_orig': 0x7950F0,
        'sds_ours': ('map', '?SetDoubleSizeData@CVideo@@QAEXI@Z'),
        'gchitin_ours': ('map', 'g_pChitin'),
        'rneq_ours': ('map', '??8CResRef@@QBEHABV0@@Z'),
        'msetiat_ours': ('import', 'memset'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CResCell')
        for nm, x in (('m_bParsed', 0x50), ('m_pBamHeader', 0x54),
                      ('m_pBamHeaderCopy', 0x58),
                      ('m_pDimmKeyTableEntry', 0x10)):
            assert co[nm][0] == x, (nm, hex(co[nm][0]))
        kr = layout.nested_offset(pdb, 'CDimmKeyTableEntry', ('resRef',))
        kt = layout.our_offsets(pdb, 'CDimmKeyTableEntry')['nResType'][0]
        assert (kr, kt) == (0, 0x12), (hex(kr), hex(kt))
        cv = layout.nested_offset(pdb, 'CChitin', ('cVideo',))
        assert cv == 0x7EA, hex(cv)
        vo = layout.our_offsets(pdb, 'CVideo')
        for nm, x in (('field_114', 0x114), ('field_11C', 0x11C),
                      ('field_11E', 0x11E), ('m_doubleSizeData', 0x122)):
            assert vo[nm][0] == x, (nm, hex(vo[nm][0]))

    this = blk_alloc(CASE['this_size'])
    keytab = blk_alloc(0x20)
    chitin = blk_alloc(0xA00)
    cvid = chitin + 0x7EA
    buf = blk_alloc(0x100)
    hdr = blk_alloc(0x40)
    frame = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pFrame', blk_alloc(4), 4, 'val'),
                 ('bDoubleSize', blk_alloc(4), 4, 'val')])
    m.set_arg('pFrame', 0, p('<I', frame if inp['pf'] else 0))
    m.set_arg('bDoubleSize', 0, p('<I', inp['dbl']))

    m.set_this(0x50, p('<I', inp['parsed']))
    m.set_this(0x54, p('<I', hdr))
    m.set_this(0x58, p('<I', hdr))
    m.set_this(0x10, p('<I', keytab))
    m.uc.mem_write(keytab, p('<8s8xH2x', inp['resref'], inp['rtype']))
    m.uc.mem_write(frame, p('<HHhhI', inp['w'], inp['h'], 0, 0, inp['noff']))
    m.uc.mem_write(hdr + 0xB, p('<B', inp['tc']))
    m.uc.mem_write(hdr + 0x10, bytes(inp['data']))
    m.uc.mem_write(cvid + 0x114, p('<8s', inp['cresref']))
    m.uc.mem_write(cvid + 0x11C, p('<h', inp['crtype']))
    m.uc.mem_write(cvid + 0x11E, p('<I', inp['cnoff']))
    m.uc.mem_write(cvid + 0x122, p('<I', buf))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, p('<I', chitin))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))

    m.add_stub({'name': 'CVideo::SetDoubleSizeData', 'kind': 'code',
                'addr': addrs['sds_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None],
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CResRef::operator==', 'kind': 'code',
                    'addr': addrs['rneq_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'inline_ok': True, 'default': {'ret': inp['rmatch']}})
        # ours calls CRT memset via an import thunk; the exe inlined it
        # (rep stosb at 0x77f75d).  'fill' replays the same bytes so final
        # state compares equal; inline_ok hides the ours-only call.
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': addrs['msetiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


def _s(**kw):
    base = dict(parsed=1, pf=True, dbl=0, w=8, h=2, noff=0x10, tc=0,
                resref=b'RESCELL1', rtype=0x2A, cresref=b'RESCELL1',
                crtype=0x2A, cnoff=0x10, rmatch=0,
                data=[0] * 16)
    base.update(kw)
    return base


SET_FILL_DATA = [0x11, 0x22, 0x33, 0x44] + [0] * 12
# row1: run-gt(2), opaque 0x07, run-gt(4), run-eq(1); row2: run-gt(6), run-lt(8)
SET_RLE_DATA = [0x00, 0x01, 0x07, 0x00, 0x03, 0x00, 0x00,
                0x00, 0x05, 0x00, 0x07] + [0] * 5

SETS = {
    'fd-notparsed': _s(parsed=0),
    'fd-null': _s(pf=False),
    'fd-single': _s(noff=0x80000010),
    'fd-cache-hit': _s(dbl=1, noff=0x80000010, cnoff=0x80000010, rmatch=1),
    'fd-miss-rtype': _s(dbl=1, rtype=0x2B, noff=0x80000010, cnoff=0x80000010,
                        tc=0x77, data=SET_FILL_DATA),
    'fd-miss-fill': _s(dbl=1, cresref=b'XXXXXXXX', noff=0x80000010,
                       cnoff=0x80000040, tc=0x77, data=SET_FILL_DATA),
    'fd-rle-mix': _s(dbl=1, cresref=b'XXXXXXXX', cnoff=0x80000040,
                     noff=0x80000010, data=SET_RLE_DATA),
    'fd-block-fill': _s(dbl=1, cresref=b'ZZZZZZZZ', cnoff=0x80000040,
                        tc=0x11, data=SET_FILL_DATA),
    'fd-zero-dims': _s(dbl=1, cresref=b'XXXXXXXX', cnoff=0x80000040,
                       w=0, h=0),
}

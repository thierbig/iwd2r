"""0x401170 CResWED::GetScreenPolyData -- two guards, then pointer add.

Vanilla (iwd2.exe):
  0x401170  eax = [ecx+0x68] (m_bParsed); je -> xor eax,eax / ret
  0x40117A  eax = [ecx+0x58] (m_pPolyHeader); NULL -> bare ret (eax 0)
  0x401182  eax = [eax+0x10] (WED_POLYHEADER::nOffsetToScreenPolyList,
            BalDataTypes.h:167)
  0x401185  add eax,[ecx+0x50] (m_pHeader) -- the header POINTER is
            only added, never dereferenced; return m_pHeader + offset

Ours (src/CResWED.cpp:54-59 ?GetScreenPolyData@CResWED@@QAEPAGXZ):
the same two guards (m_bParsed, m_pPolyHeader) and the same pointer
add; the built binary reads the same offsets (+0x68/+0x58/+0x50 --
NO CRes packing drift for this class, unlike CResArea/CResCHR,
precedents c4022e0/c402530) and our WED_POLYHEADER lays
nOffsetToScreenPolyList at +0x10 like the exe.

Stub-free case: the body is pure member reads with no callees (free
tripwire -- if ours ever grows a call, both call lanes diverge and
the case fails loudly).  The return value is a per-side heap block
(hdr) plus the per-set list offset, so the ret lane proves the exact
pointer arithmetic; 'not-parsed' and 'poly-null' prove each guard
returns 0 with blocks planted.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResWED::GetScreenPolyData',
    'short': 'm_bParsed guard, m_pPolyHeader guard, m_pHeader + '
             'polyHeader->nOffsetToScreenPolyList',
    'exe': 0x401170,
    'ours': ('map', '?GetScreenPolyData@CResWED@@QAEPAGXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6c,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

# fixture keys: parsed (m_bParsed preseed), poly (m_pPolyHeader
# preseed: 1 = planted block, 0 = NULL), woff (nOffsetToScreenPolyList
# planted at poly+0x10)
SETS = {
    'not-parsed': dict(parsed=0, poly=1, woff=0x30),
    'poly-null':  dict(parsed=1, poly=0, woff=0x30),
    'ok':         dict(parsed=1, poly=1, woff=0x30),
    'ok-zero':    dict(parsed=1, poly=1, woff=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CResWED')
        f_parsed = off['m_bParsed'][0]
        f_hdr = off['m_pHeader'][0]
        f_poly = off['m_pPolyHeader'][0]
    else:
        f_parsed, f_hdr, f_poly = 0x68, 0x50, 0x58

    this = blk_alloc(CASE['this_size'])
    hdr = blk_alloc(0x40)
    poly = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    m.uc.mem_write(this + f_parsed, struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + f_hdr, struct.pack('<I', hdr))
    m.uc.mem_write(this + f_poly,
                   struct.pack('<I', poly if inp['poly'] else 0))
    m.uc.mem_write(poly + 0x10, struct.pack('<I', inp['woff']))
    return m

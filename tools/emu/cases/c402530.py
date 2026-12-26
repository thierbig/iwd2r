"""Emulate CResArea::Demand (exe 0x402530) against ours.

exe shape (iwd2.exe):
  0x402534  call 0x77E390 CRes::Demand -> edi = pData
  0x40253B-E0  if m_bParsed [this+0x50] != 0 -> 0x402542 call 0x77E550
            CRes::GetDemands; 0x402549-C2 cmp eax,1 / jg 0x402576
            (demands > 1: return pData, no parse)
  parse block 0x40254E-0x402563: NULL pData skips (je 0x40256A);
            dword compares [edi] == 0x41455241 ('AREA') and
            [edi+4] == 0x312E3956 ('V9.1'); on both hits
            [this+0x50] = 1 (0x402563)
  0x40256A-D6  eax = m_bParsed; != 0 -> return edi (pData);
            else xor eax,eax (return NULL, 0x402571-5)

ours (src/CResArea.cpp ?Demand@CResArea@@QAEPAXXZ) is the same shape:
CRes::Demand(); if (!m_bParsed || GetDemands() <= 1) { Parse(pData);
if (!m_bParsed) return NULL; } return pData.  Parse
(?Parse@CResArea@@QAEHPAX@Z, inlined in the exe) is NOT stubbed -- it
executes for real on the ours side (its m_bParsed store and the
4-byte magic compares ride the real memory), so only the two callees
are stubbed, on BOTH sides with matching names so the call lanes
compare: 'CRes::Demand' per-set ret (pd or 0) and 'CRes::GetDemands'
per-set ret gd.

KNOWN LAYOUT DRIFT, precedent c4022e0: m_bParsed lives at this+0x50
(exe) vs this+0x64 (ours -- our CRes compiles 0x14 larger).  Both
offsets are preseeded with the same initial flag on both sides and
this_size = 0x50 keeps the flag outside the state snapshot on both
sides (valid-magic sets rewrite it via the real Parse body / the
inline dword path), so those sets land EQUAL(state) (write sequences
differ only in the remapped offset) and every return still reads the
per-side flag from live memory.  Resizing CRes is coordinator scope.

No other stubs: the body is pure besides the two callees (ours'
memcmp of a constant 4 bytes compiles to an inline dword compare in
the RelWithDebInfo build; if a CRT call ever shows up it gets a
one-sided inline_ok stub, precedent c4022e0).  'returns' 'ptr'.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CResArea::Demand',
    'short': 'CRes::Demand; !parsed || GetDemands()<=1 gate; AREA/V9.1 '
             'magic sets m_bParsed; return pData or NULL',
    'exe': 0x402530,
    'ours': 'CResArea::Demand',
    'convention': 'thiscall',
    'this_class': 'CResArea',
    'this_size': 0x50,           # exe flag +0x50 stays outside the snapshot
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
    },
    'returns': 'ptr',
}

# fixture keys: pd (1 = CRes::Demand returns a data block, 0 = NULL),
# good (1 = block starts 'AREAV9.1', 0 = garbage), parsed (initial
# m_bParsed), gd (GetDemands stub return)
SETS = {
    's1_null':            dict(pd=0, good=0, parsed=0, gd=1),
    's2_null_parsed1':    dict(pd=0, good=0, parsed=1, gd=2),
    's3_badmagic':        dict(pd=1, good=0, parsed=0, gd=1),
    's4_goodmagic':       dict(pd=1, good=1, parsed=0, gd=1),
    's5_good_earlyout':   dict(pd=1, good=1, parsed=1, gd=2),
    's6_good_reparse':    dict(pd=1, good=1, parsed=1, gd=1),
    's7_badmagic_parsed1': dict(pd=1, good=0, parsed=1, gd=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        flag = layout.our_offsets(pdb, 'CResArea')['m_bParsed'][0]
    else:
        flag = 0x50

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    pd = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    # same initial flag at BOTH offsets on both sides (packing drift;
    # precedent c4022e0)
    m.uc.mem_write(vm + 0x50, pack('<I', inp['parsed']))
    m.uc.mem_write(vm + 0x64, pack('<I', inp['parsed']))

    # data block: 'AREAV9.1' or garbage
    data = (AREA if inp['pd'] and inp.get('good', 0) else
            pack('<II', 0x12345678, 0x9ABCDEF0)) if inp['pd'] else b''
    if inp['pd']:
        m.uc.mem_write(pd, data)

    stub_common = {'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                   'arg_masks': [0]}
    m.add_stub(dict({'name': 'CRes::Demand', 'kind': 'code',
                     'addr': addrs['demand_orig'],
                     'default': {'ret': pd if inp['pd'] else 0}},
                    **stub_common))
    m.add_stub(dict({'name': 'CRes::GetDemands', 'kind': 'code',
                     'addr': addrs['gd_orig'],
                     'default': {'ret': inp['gd']}}, **stub_common))
    m.add_stub(dict({'name': 'CRes::Demand', 'kind': 'code',
                     'addr': addrs['demand_ours'],
                     'default': {'ret': pd if inp['pd'] else 0}},
                    **stub_common))
    m.add_stub(dict({'name': 'CRes::GetDemands', 'kind': 'code',
                     'addr': addrs['gd_ours'],
                     'default': {'ret': inp['gd']}}, **stub_common))
    return m


AREA = b'AREAV9.1'

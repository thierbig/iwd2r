"""0x401110 CResWED::Demand -- CRes::Demand; !parsed || GetDemands()<=1
gate; Parse; return pData or NULL.

Vanilla (iwd2.exe):
  0x401114  call 0x77E390 CRes::Demand -> edi = pData
  0x40111B  eax = [esi+0x68] (m_bParsed); je 0x40112E (unparsed ->
            Parse, GetDemands NEVER called -- short circuit)
  0x401124  call 0x77E550 CRes::GetDemands; cmp eax,1; jg 0x401142
            (demands > 1: return pData untouched)
  0x40112E  push edi; call 0x401340 CResWED::Parse(pData)
  0x401136  re-read [esi+0x68]; still 0 -> xor eax,eax (return NULL)
            else return edi

Ours (src/CResWED.cpp ?Demand@CResWED@@QAEPAXXZ, built binary
0x6f45a0): identical taxonomy and call shape -- three real calls via
ILT thunks (CRes::Demand 0x40b9e7, CRes::GetDemands 0x411e73,
CResWED::Parse 0x41ccbf), the same [edi+0x68] offsets (NO CRes
packing drift for this class, unlike CResArea/CResCHR -- precedents
c4022e0/c402530), the same short-circuit (unparsed skips
GetDemands), and a cmove for the final NULL/pData select.

Sibling of c402530 (CResArea::Demand) with one change: CResWED::Parse
is a real out-of-line function on BOTH sides but is STUBBED here with
a store_this action that writes the per-set flag to [this+0x68] --
running ours' real Parse would drag in the WED header/list machinery
and its compat allocations, which this row does not test.  The stub
receiver is masked; the flag store lands at the SAME offset on both
sides (0x68), so flag-writing sets compare fully.

m_bParsed (+0x68) sits inside the this_size 0x6c snapshot, so its
preseed and every Parse-driven store are state-compared, not just
sequence-compared.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResWED::Demand',
    'short': 'CRes::Demand; !parsed (skip GetDemands) || GetDemands()<=1 '
             '-> Parse; recheck flag; return pData or NULL',
    'exe': 0x401110,
    'ours': ('map', '?Demand@CResWED@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6c,
    'members': (),
    'field_mapped': False,
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'gd_orig': 0x77E550,
        'gd_ours': ('map', '?GetDemands@CRes@@QAEHXZ'),
        'parse_orig': 0x401340,
        'parse_ours': ('map', '?Parse@CResWED@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}

# fixture keys: pd (CRes::Demand ret: 1 = data block, 0 = NULL),
# parsed (initial m_bParsed), gd (GetDemands stub ret),
# pstore (what the Parse stub writes to m_bParsed)
SETS = {
    'parsed1-gd2-earlyout': dict(pd=1, parsed=1, gd=2, pstore=1),
    'parsed1-gd1-reparse':  dict(pd=1, parsed=1, gd=1, pstore=1),
    'parsed0-null-parse':   dict(pd=0, parsed=0, gd=1, pstore=1),
    'parsed1-gd1-parsefail': dict(pd=1, parsed=1, gd=1, pstore=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        flag = layout.our_offsets(pdb, 'CResWED')['m_bParsed'][0]
    else:
        flag = 0x68

    this = blk_alloc(CASE['this_size'])
    pd = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    m.uc.mem_write(this + flag, struct.pack('<I', inp['parsed']))
    if inp['pd']:
        m.uc.mem_write(pd, struct.pack('<II', 0x11111111, 0x22222222))

    stub_common = {'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                   'arg_masks': [0]}
    m.add_stub(dict({'name': 'CRes::Demand', 'addr': addrs['demand_orig'],
                     'default': {'ret': pd if inp['pd'] else 0}},
                    **stub_common))
    m.add_stub(dict({'name': 'CRes::GetDemands', 'addr': addrs['gd_orig'],
                     'default': {'ret': inp['gd']}}, **stub_common))
    m.add_stub(dict({'name': 'CRes::Demand', 'addr': addrs['demand_ours'],
                     'default': {'ret': pd if inp['pd'] else 0}},
                    **stub_common))
    m.add_stub(dict({'name': 'CRes::GetDemands', 'addr': addrs['gd_ours'],
                     'default': {'ret': inp['gd']}}, **stub_common))

    # Parse stub: writes the per-set flag through the receiver (ecx).
    m.add_stub({'name': 'CResWED::Parse', 'addr': addrs['parse_orig'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0},
                'action': 'store_this',
                'stores': [(flag, 4, inp['pstore'])]})
    m.add_stub({'name': 'CResWED::Parse', 'addr': addrs['parse_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0},
                'action': 'store_this',
                'stores': [(flag, 4, inp['pstore'])]})
    return m

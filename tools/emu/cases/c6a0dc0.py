"""0x6A0DC0 CMemINISection::~CMemINISection(this) -- the INI section dtor
(evidence docs/evidence/6A0DC0.md).

Exe 0x6A0DC0 (thiscall, ret): stamps vtable 0x85AA00 at +0; walks the
CObList nodes from this+4 (node next +0, data +8), calling each non-null
data's deleting dtor through its vtable slot 0 with stack arg 1; then
CObList_RemoveAll (0x7FB278, inline_ok no-op with m_pBlocks null),
CString_Destruct (0x7FCC1A) on mSectionName (+0x1C), CObList_Destruct
(0x7FB298) on the base list.

Ours (src/CMemINI.cpp:47) calls its out-of-line ClearSection (the same
walk + per-value virtual deleting dtor + CList node deletes + zeroing
head/tail/count), then CString::~CString on mSectionName and tail-jumps
the compat CTypedPtrList base dtor. The CMemINIValue deleting-dtor calls
are stubbed at one shared STUB_PAGE address on the value objects' fake
vtable slot 0 (both sides compare this=value and arg 1); ours' sized node
delete (??3@YAXPAXI@Z) is an inline_ok free; exe-only RemoveAll/
CObList_Destruct, ours-only base-list dtor and both CString dtors are
inline_ok no-ops (no writes: the initial snapshot is zero and final
state stays zero). vptr_norm zaps the vtable stamp. The compared payload
is the per-node deleting-dtor call stream; final state is the zeroed
object. returns 'void'.
"""

import struct

CASE = {
    'name': 'CMemINISection::~CMemINISection',
    'short': 'CMemINISection::dtor',
    'exe': 0x6A0DC0,
    'ours': ('map', '??1CMemINISection@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rmall_orig': 0x7FB278,
        'odl_orig': 0x7FB298,
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
        'base_ours': ('map',
                      '??1?$CTypedPtrList@VCPtrList@@PAVCMemINIValue@@@@UAE@XZ'),
        'dels_ours': ('map', '??3@YAXPAXI@Z'),
        'dels2_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    n = inp['n']
    nodes, vals = [], []
    vtbl = blk_alloc(4)
    m.uc.mem_write(vtbl, struct.pack('<I', STUB_PAGE + 0x100))
    for i in range(n):
        node = blk_alloc(0x10)
        val = blk_alloc(0x10)
        nodes.append(node)
        vals.append(val)
        m.uc.mem_write(val, struct.pack('<I', vtbl))
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        data = vals[i] if inp.get('null_data', False) and i == 0 else vals[i]
        if inp.get('null_data', False) and i == 0:
            data = 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, data))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.set_this(4, struct.pack('<I', head))
    m.set_this(8, struct.pack('<I', tail))
    m.set_this(0xC, struct.pack('<I', n))
    m.set_this(0x1C, struct.pack('<I', 0))

    m.add_stub({'name': 'CMemINIValue::~deleting', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'CObList::RemoveAll', 'kind': 'code',
                    'addr': addrs['rmall_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CTypedPtrList::~CTypedPtrList', 'kind': 'code',
                    'addr': addrs['base_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels2_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


SETS = {
    'A-empty': dict(n=0),
    'B-one-value': dict(n=1),
    'C-two-values': dict(n=2),
    'D-null-data': dict(n=2, null_data=True),
}

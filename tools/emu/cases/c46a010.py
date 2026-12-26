"""0x46A010 CMemINI::~CMemINI(this) -- the INI-file dtor (evidence
docs/evidence/46A010.md).

Exe 0x46A010 (thiscall, ret): SEH frame; stamps vtable 0x848D40 at +0;
calls CMemINI::ClearINI 0x6A0C80 for real -- its walk (nodes from this+4,
data at node+8) calls each non-null section's deleting dtor through its
vtable slot 4 (call [eax+4]) with stack arg 1, then calls
CObList_RemoveAll 0x7FB278 (inline_ok no-op, same as the 6A0DC0 donor
whose rerun is 4x EQUAL(state)), then stores [this+0x20] = 0
(mpLastSection = NULL); then CString_Destruct 0x7FCC1A on mFileName
(+0x1C) and CObList_Destruct 0x7FB298 on the base list.

Ours (src/CMemINI.cpp:98) = ClearINI() (the same walk with `delete
section`, ours' vcall reads vtable slot 0 -- so the fixture's fake
vtable carries the shared stub address at BOTH slot 0 and slot 4),
compat RemoveAll (real: frees nodes via the stubbed sized/unsized
operator deletes and zeroes head/tail/count), mpLastSection = NULL,
then CString::~CString on mFileName and the compat
CTypedPtrList<CPtrList, void*> base dtor. The section deleting-dtor
calls are stubbed at one shared STUB_PAGE address and are the compared
payload (both sides compare this=section and arg 1); exe-only
RemoveAll/CObList_Destruct, ours-only base-list dtor and both CString
dtors are inline_ok no-ops. vptr_norm zaps the vtable stamp. Sets cover
empty/one/two sections, cache alias (mpLastSection points at a section
also in the list), cache dangling (stale cache entry NOT in the list --
neither side may delete it) and a NULL node payload.
returns 'void'.
"""

import struct

CASE = {
    'name': 'CMemINI::~CMemINI',
    'short': 'CMemINI::dtor',
    'exe': 0x46A010,
    'ours': ('map', '??1CMemINI@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rmall_orig': 0x7FB278,
        'odl_orig': 0x7FB298,
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
        'base_ours': ('map',
                      '??1?$CTypedPtrList@VCPtrList@@PAX@@UAE@XZ'),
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
    secs = []
    # exe ClearINI 0x6a0c80 vcalls slot 4 (call [eax+4]); ours' `delete
    # section` vcalls slot 0 -- the fake vtable answers both.
    vtbl = blk_alloc(8)
    m.uc.mem_write(vtbl, struct.pack('<II', STUB_PAGE + 0x100,
                                     STUB_PAGE + 0x100))
    dangling = None
    if inp.get('dangling', False):
        dangling = blk_alloc(0x20)
        m.uc.mem_write(dangling, struct.pack('<I', vtbl))
    for _ in range(n):
        sec = blk_alloc(0x20)
        secs.append(sec)
        m.uc.mem_write(sec, struct.pack('<I', vtbl))
    nodes = []
    for i, sec in enumerate(secs):
        node = blk_alloc(0x10)
        nodes.append(node)
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        data = 0 if inp.get('null_data', False) and i == 0 else secs[i]
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, data))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.set_this(4, struct.pack('<I', head))
    m.set_this(8, struct.pack('<I', tail))
    m.set_this(0xC, struct.pack('<I', n))
    m.set_this(0x10, struct.pack('<I', 0))
    m.set_this(0x14, struct.pack('<I', 0))
    m.set_this(0x18, struct.pack('<I', 0))
    m.set_this(0x1C, struct.pack('<I', 0))
    if inp.get('dangling', False):
        cache = dangling
    elif inp.get('cache') is not None:
        cache = secs[inp['cache']]
    else:
        cache = 0
    m.set_this(0x20, struct.pack('<I', cache))

    m.add_stub({'name': 'CMemINISection::~deleting', 'kind': 'code',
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
    'B-one': dict(n=1),
    'C-two': dict(n=2),
    'D-cache-alias': dict(n=1, cache=0),
    'E-cache-dangling': dict(n=1, dangling=True),
    'F-null-data': dict(n=2, null_data=True),
}

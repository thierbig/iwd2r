"""0x4632B0 CMessageInsertResponse::~CMessageInsertResponse.

Vanilla 0x4632B0 (annotate): SEH frame (push -1 / scope 0x80bf28 /
fs:[0] -- tib+stack writes, dropped), then `lea ecx, [esi+0xc]; call
0x40dae0 (CAIResponse::~CAIResponse)`, then the vtable store
`mov dword ptr [esi], 0x847b40` and a bare ret -- the complete
destructor (this in ecx, no stack args).  Ours is
`CMessageInsertResponse::~CMessageInsertResponse` (src/CMessage.h:
m_response CAIResponse at native 000C, body empty at the 0x4632B0
marker in src/CMessage.cpp).

The CAIResponse member dtor is a real compared call on both sides:
exe 0x40DAE0, ours the map-named ??1CAIResponse@@QAE@XZ.  Its arg is
this+0xC on both sides (m_response is the first member) -- normalized
'blk+0xc' vs 'blk+0xc'.  vptr_norm so the vtable store compares as "a
vptr was stored at offset 0".  Complete dtors take no flags argument
(the deleting entry is a different address), returns 'void' (bare ret,
EAX not part of the contract).

Sets: all-zero this and garbage-preseeded this -- the destructor must
not branch on member content (the member dtor is stubbed on both
sides, so the only observable contract is the call at the mapped
offset + the vtable store).
"""

import struct

CASE = {
    'name': 'CMessageInsertResponse::~CMessageInsertResponse',
    'short': 'CMessageInsertResponse::dtor',
    'exe': 0x4632B0,
    'ours': 'CMessageInsertResponse::~CMessageInsertResponse',
    'convention': 'thiscall',
    'this_class': 'CMessageInsertResponse',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'resp_orig': 0x40DAE0,
              'resp_ours': ('map', '??1CAIResponse@@QAE@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp.get('seed') is not None:
        m.set_this(0, struct.pack('<10I', *inp['seed']))
    m.add_stub({'name': 'CAIResponse::~CAIResponse', 'kind': 'code',
                'addr': addrs['resp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0})
    return m


SETS = {
    'set1-zeroed': dict(seed=None),
    'set2-garbage': dict(seed=[0xDEADBEEF, 0x11111111, 0x22222222, 0x33333333,
                               0x44444444, 0x55555555, 0x66666666, 0x77777777,
                               0x88888888, 0x99999999]),
}

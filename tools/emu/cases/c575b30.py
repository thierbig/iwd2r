"""0x575B30 CProjectileArea8504BC::ApplyToTargets(this, std::list<LONG>&)
-- effect-area 8504BC override: erase the first target equal to
m_sourceId, then the base walk.

Vanilla (annotate): walks the list at [esp+4] (head pointer at list+4,
node value at node+8) comparing `node[2] != *(ecx+0x72)`; on a hit it
unlinks the node, `operator delete` (0x7FC984, cdecl per the c44bc20
measurement), decrements list+8, breaks; then calls 0x5701B0 (the base
walk) on the same list.  Ours (src/CProjectileArea.cpp, vtable 0x8504BC):
`targets.erase(it); break;` then
`CProjectileArea::ApplyToTargets(targets)` -- std::list layout VC6
{pad, head@+4, size@+8} vs MSVC2022 {head@+0, size@+4} is reconciled
exactly as in c5701b0: the ours-side list object is passed at block+4 so
exe's [ebx+4] and ours' [ebx] are one shared dword holding the sentinel
node's address, the size counter coincides at block+8 on both sides, and
the sentinel node lives OFF that slot (at lst+0x20) so unlink writes
land at identical heap offsets on both sides.

m_sourceId (exe offset +0x72) is preseeded at the reading side's own
offset (+0x78 for ours: objdump of our build shows `mov 0x78(%ebx),%esi`
-- our
compiled CProjectile puts the field +0xA above the exe's (known packing
drift behind the CAIObjectType member); the value is what the compare
sees, and the case can still reach EQUAL.

Stubbed both sides, NOT inline_ok: CreateSecondary via the fake vtable
(this+0x600, slot +0x98; the nested base walk runs REAL and vcalls
through it) and operator delete (exe 0x7FC984 cdecl pop 0; ours the
sized/unsized scalar ??3 pair, same name so the freed node argument is
compared).  Returns 'void'.
"""

import struct

CASE = {
    'name': 'CProjectileArea8504BC::ApplyToTargets',
    'short': 'ProjectileArea8504BC::ApplyToTargets',
    'exe': 0x575B30,
    'ours': ('map', '?ApplyToTargets@CProjectileArea8504BC@@UAEXAAV?$list@'
                    'HV?$allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {'sec_orig': 0x5701E0,
              'sec_ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z'),
              'del_orig': 0x7FC984,
              'del_ours': ['??3@YAXPAXI@Z', '??3@YAXPAX@Z']},
    'returns': 'void',
}

SRC_ID = 0x1234


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x700)
    lst = blk_alloc(0x40)
    lref = lst if side == 'orig' else lst + 4   # VC6 head at +4, ours at +0
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x700,
                [('targets', lref, 0, 'ref')])
    # m_sourceId: exe reads +0x72, ours +0x78 (#246 packing); one plant
    # per side -- the two dwords are close enough to overlap neighbours
    src_off = 0x72 if side == 'orig' else 0x78
    m.uc.mem_write(this + src_off, struct.pack('<I', inp['source']))
    # Fake vtable: [this+0] -> table at this+0x600; slot +0x98 -> stub
    m.set_this(0, struct.pack('<I', this + 0x600))
    m.set_this(0x600 + 0x98, struct.pack('<I', addrs['sec_' + side]))

    anchor = lst + 0x20                 # sentinel node, OFF the head slot
    m.uc.mem_write(lst + 4, struct.pack('<I', anchor))          # shared head
    m.uc.mem_write(lst + 8, struct.pack('<I', len(inp['targets'])))
    nodes = []
    for value in inp['targets']:
        node = blk_alloc(0x10)
        m.uc.mem_write(node + 8, struct.pack('<I', value))
        nodes.append(node)
    chain = [anchor] + nodes + [anchor]
    for i, n in enumerate(chain[1:-1], start=1):
        m.uc.mem_write(n + 0, struct.pack('<I', chain[i + 1]))  # next
        m.uc.mem_write(n + 4, struct.pack('<I', chain[i - 1]))  # prev
    m.uc.mem_write(anchor + 0, struct.pack('<I', chain[1]))
    m.uc.mem_write(anchor + 4, struct.pack('<I', chain[-2]))

    m.add_stub({'name': 'CProjectileArea::CreateSecondary', 'kind': 'code',
                'addr': addrs['sec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    dels = addrs['del_' + side]
    if not isinstance(dels, list):
        dels = [dels]
    for a in dels:                       # ours hooks sized+unsized ??3
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': a, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


SETS = {
    'set1-empty': dict(source=SRC_ID, targets=()),
    'set2-hit-single': dict(source=SRC_ID, targets=(SRC_ID,)),
    'set3-miss': dict(source=SRC_ID, targets=(0x5678,)),
    'set4-hit-first': dict(source=SRC_ID, targets=(SRC_ID, 0x5678)),
    'set5-hit-last': dict(source=SRC_ID, targets=(0x5678, SRC_ID)),
    'set6-source-zero': dict(source=0, targets=(0,)),
    'set7-two-same': dict(source=SRC_ID, targets=(SRC_ID, SRC_ID)),
}

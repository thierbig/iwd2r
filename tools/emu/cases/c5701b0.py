"""0x5701B0 CProjectileArea::ApplyToTargets(this, std::list<LONG>&) -- the
area-projectile target walk.

Vanilla: walks the list whose object is at [esp+4]: anchor pointer at
list+4 (VC6 std::list<LONG> = {allocator pad, anchor, size}); for each
real node it calls slot +0x98 of *this (CreateSecondary) with the node
value at node+8 (`call dword ptr [eax+0x98]`, eax = [this+0]).
Ours (src/CProjectileArea.cpp:357): the same walk, `CreateSecondary(*it)`
-- a vtable call on both sides, so the fixture builds a fake vtable at
this+0x600 whose slot +0x98 (exe's CreateSecondary slot, same offset in
our vtable) holds the side's CreateSecondary stub; the per-node argument
(the LONG value) is compared on every call.

std::list layout differs by runtime: VC6 keeps the head pointer at
list+4, ours at list+0 (c55ab20 precedent), but BOTH slots are read from
the same dword: the ours-side list object is passed at block+4, so exe's
[ebx+4] and ours' [ebx] are one shared dword holding the sentinel node's
address; the size counter likewise coincides (exe list+8, ours lref+4).
The sentinel node itself must NOT sit at that slot (its next field would
clobber the head pointer -- the first committed fixture made both sides
degenerate to a single spurious call), so it lives separately at
lst+0x20 with next@0 / prev@4, real nodes carrying the LONG value at
node+8.  All addresses are identical heap offsets on both sides; this
walk writes nothing.

CreateSecondary is stubbed thiscall (pop 4) on both sides (exe 0x5701E0;
ours ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z')), NOT
inline_ok so the target-id argument is compared on every call.
Returns 'void'.
"""

import struct

CASE = {
    'name': 'CProjectileArea::ApplyToTargets',
    'short': 'ProjectileArea::ApplyToTargets',
    'exe': 0x5701B0,
    'ours': ('map', '?ApplyToTargets@CProjectileArea@@UAEXAAV?$list@HV?$allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {'sec_orig': 0x5701E0,
              'sec_ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x700)
    lst = blk_alloc(0x40)
    lref = lst if side == 'orig' else lst + 4   # VC6 head at +4, ours at +0
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x700,
                [('targets', lref, 0, 'ref')])
    # Fake vtable: [this+0] -> table at this+0x600; slot +0x98 (exe's
    # CreateSecondary slot, same offset in our vtable) -> the side's stub.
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
    return m


SETS = {
    'set1-empty': dict(targets=()),
    'set2-single': dict(targets=(0x1234,)),
    'set3-two': dict(targets=(0x1234, 0x5678)),
    'set4-edges': dict(targets=(0, 0xFFFFFFFF, 0x80000000)),
}

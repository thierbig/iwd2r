"""Emulation case for exe CAIGroup::GetGroupList() 0x4060E0.

Copies the m_memberList chain (CPtrList embedded at this+6; head at this+0xA,
count at this+0x12) into a fresh LONG array and returns it in eax.  Listing
(tmp/t197/4060e0.txt), 13 instructions:

- 0x4060E3/0x4060E6: size = [this+0x12] << 2 (m_nCount * 4);
  0x4060EA: `call 0x7fc95b` = statically-linked MSVCRT operator new (cdecl,
  caller pops: `add esp,4` 0x4060F2);
- walk 0x4060FB..0x406109: node = [this+0xA] head, then per node
  `[edx] = [node+8]` (data), `edx += 4`, next = `[node+0]`, loop until
  next == 0 -- the walk is count-independent: it copies EVERY node, so a
  count smaller than the chain still writes the whole chain (both sides
  identical semantics);
- 0x40610C: ret, eax = array base.

Ours (src/CAIGroup.cpp:981): `new LONG[m_memberList.GetCount()]` ->
operator new ??2@YAPAXI@Z (map), then the compat inline walk
(compat/mfc_list.h GetHeadPosition/GetNext, node {next,prev,data} -- the
c406110 Add precedent): same array, same walk, eax returned.

Stubs.  operator new stubbed BOTH sides pinned to one blk_alloc'd array
block (c406170 newobj precedent): exe 0x7fc95b, ours ??2@YAPAXI@Z, cdecl
nargs 1 pop 0, inline_ok default False so the size arg (count*4) is itself
COMPARED across sides.  Everything else is pure inline state.  Node chain
planted by the fixture (two nodes, data 0x1111 / 0x2222); m_nCount planted
per set; live-layout claims assert ours ('m_memberList','m_pNodeHead')==0xA
and ('m_memberList','m_nCount')==0x12 on the ours side.

Sets: two (count=2, full copy), one (count=1 with a two-node chain -- arg
4 vs 8, walk still copies both nodes, both sides), empty (count=0, head
NULL, no writes, eax still the pinned array).
"""
import struct

CASE = {
    'name': 'CAIGroup::GetGroupList',
    'short': 'GetGroupList copies the member chain into a new LONG array',
    'exe': 0x4060E0,
    'ours': ('map', '?GetGroupList@CAIGroup@@QAEPAHXZ'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'newobj_orig': 0x7FC95B,
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
    },
}

EXE_HEAD = 0xA    # m_memberList.m_pNodeHead
EXE_COUNT = 0x12  # m_memberList.m_nCount

DATA0 = 0x1111
DATA1 = 0x2222

SETS = {
    'two':   {'count': 2},
    'one':   {'count': 1},
    'empty': {'count': 0, 'empty': 1},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    arr = blk_alloc(8)   # LONG[2] worst case; both sides write <= 8 bytes
    n0 = blk_alloc(0xC)  # node {next, prev, data}
    n1 = blk_alloc(0xC)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # list state: head -> n0 -> n1 -> NULL
    count = inp.get('count', 0)
    if not inp.get('empty', 0):
        m.uc.mem_write(n0, pack('<III', n1, 0x9999000, DATA0))
        m.uc.mem_write(n1, pack('<III', 0, 0x9999001, DATA1))
        head = n0
    else:
        head = 0
    m.uc.mem_write(this + EXE_HEAD, pack('<I', head))
    m.uc.mem_write(this + EXE_COUNT, pack('<i', count))

    # live-layout claims, ours side only
    if side != 'orig':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.nested_offset(pdb, 'CAIGroup',
                                    ('m_memberList', 'm_pNodeHead')) == EXE_HEAD
        assert layout.nested_offset(pdb, 'CAIGroup',
                                    ('m_memberList', 'm_nCount')) == EXE_COUNT

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['newobj_orig'] if side == 'orig'
                else addrs['newobj_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'default': {'ret': arr}})
    return m

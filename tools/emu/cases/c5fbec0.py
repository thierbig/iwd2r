"""0x5FBEC0 CChitin::GetStartUpGameSpyLocation (evidence docs/evidence/5FBEC0.md).

Both sides: sret-thiscall CString getter -- copy-constructs the CString
member at +0x132 into the caller's sret slot and returns it.  Exe
0x5FBEC0..0x5FBEDE (ret 4): mov esi,[esp+0xc] (sret), add ecx,0x132
(exe frozen member offset, src/CChitin.h /* 0132 */ + static_assert),
push, mov ecx,esi, call CString::CString(const CString&) 0x7FC98F,
mov eax,esi, ret 4.  Ours (src/CChitin.cpp GetStartUpGameSpyLocation)
compiles to the same shape.

Fixture notes:
- The copy ctor is a paired-name stub on both sides (real bodies are
  per-image refcount engine code): action assign_ecx lands the member's
  m_pchData buffer pointer in the sret cell, so the compared
  'arg:sret' region plus the 'ptr' return (eax == sret address both
  sides) prove the right member was read and the sret convention held.
  A side reading the wrong member offset still stores the SAME buffer
  pointer only if it union-planted identically -- the union plant is
  what makes both sides see one pointer, so the discriminating
  evidence is the pointer landing in the sret cell at all plus the
  per-set pointer split.
- The member's data pointer is planted at BOTH the exe frozen 0x132
  and ours' live nested_offset(pdb, 'CChitin',
  ('m_sStartUpGameSpyLocation',)) -- union plant (c792fb0 pattern).
  The ctor arg (the member address) is a per-image lane, masked 0.
- The VC6 refcount header at data-8 is written for shape only; the
  stub never reads it.

Sets: populated member (buffer pointer lands in the sret cell), a
second populated buffer (per-set pointer split), and a NULL/empty
member (the pointer copies through unchanged).  Expected EQUAL on
every set.
"""

import struct

CASE = {
    'name': 'CChitin::GetStartUpGameSpyLocation',
    'short': 'CChitin::GetStartUpGameSpyLocation',
    'exe': 0x5FBEC0,
    'ours': 'CChitin::GetStartUpGameSpyLocation',
    'convention': 'thiscall',
    'returns': 'ptr',
    'this_class': 'CChitin',
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ctor_orig': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
}

MEMBER_OFF_EXE = 0x132     # frozen: src/CChitin.h /* 0132 */, decompile +0x132


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    our_off = layout.nested_offset(ctx['pdb'], 'CChitin',
                                   ('m_sStartUpGameSpyLocation',))
    size = max(CASE['this_size'], our_off + 16)
    this = blk_alloc(size)
    strblk = blk_alloc(0x40)
    data = strblk + 16                     # chars; header lane below stays mapped
    cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', cell, 4, 'ref')])

    content = inp['name'].encode()
    m.uc.mem_write(data - 8, struct.pack('<II', len(content), 0x40))
    if content:
        m.uc.mem_write(data, content + b'\x00')
    ptr = data if content else 0
    m.uc.mem_write(this + MEMBER_OFF_EXE, struct.pack('<I', ptr))
    m.uc.mem_write(this + our_off, struct.pack('<I', ptr))   # union plant

    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0], 'inline_ok': True,
                'action': 'assign_ecx', 'deref': True, 'ret': 'ecx'})
    return m


SETS = {
    # populated member: the buffer pointer must land in the sret cell
    'gs-populated': dict(name='gamespy.example.com'),
    # second populated buffer: per-set pointer split
    'gs-populated-2': dict(name='gs2'),
    # empty member: NULL data pointer copies through unchanged
    'gs-empty-null': dict(name=''),
}

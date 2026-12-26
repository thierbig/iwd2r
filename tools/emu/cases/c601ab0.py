"""0x601AB0 CChitin::GetStartUpAddress (evidence docs/evidence/601AB0.md).

Clone of the c5fbec0 getter shape (see that docstring for the fixture
notes): sret-thiscall CString getter -- copy-constructs the CString
member at +0x118 into the caller's sret slot and returns it.  Exe
0x601AB0..0x601ACE (ret 4): mov esi,[esp+0xc] (sret), add ecx,0x118
(exe frozen member offset, src/CChitin.h /* 0118 */), push,
mov ecx,esi, call CString::CString(const CString&) 0x7FC98F,
mov eax,esi, ret 4.  Ours (src/CChitin.cpp GetStartUpAddress) compiles
to the same shape.

Same paired-name copy-ctor stub (assign_ecx lands the member's
m_pchData buffer pointer in the sret cell; compared 'arg:sret' region
+ 'ptr' return prove the member read and the sret convention), same
union plant at the exe frozen 0x118 and ours' live nested_offset
(pdb, 'CChitin', ('m_sStartUpAddress',)), ctor arg masked 0.

Sets: populated member, second populated buffer (per-set pointer
split), NULL/empty member.  Expected EQUAL on every set.
"""

import struct

CASE = {
    'name': 'CChitin::GetStartUpAddress',
    'short': 'CChitin::GetStartUpAddress',
    'exe': 0x601AB0,
    'ours': 'CChitin::GetStartUpAddress',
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

MEMBER_OFF_EXE = 0x118     # frozen: src/CChitin.h /* 0118 */, decompile +0x118


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    our_off = layout.nested_offset(ctx['pdb'], 'CChitin',
                                   ('m_sStartUpAddress',))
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
    'addr-populated': dict(name='192.168.1.42'),
    'addr-populated-2': dict(name='a2'),
    'addr-empty-null': dict(name=''),
}

"""0x4C6200 CGameJournal::CGameJournal -- vptr + 7 empty chapter lists.

exe decode (0x4C6200-0x4C62B7, /tmp/t116/4C6200.txt): SEH frame (tib
writes dropped), base ctor 0x7FB7DE with ecx=this -- CObArray shape
zero-init: [this]=0x85FC88 vptr (0x7FB7E2), m_pData +4 / m_nSize +8 /
m_nMaxSize +0xC / m_nGrowBy +0x10 all 0 (0x7FB7E8-EF) -- derived vptr
0x84C4F4 override (0x4C6226), then CPtrArray::SetSize(7,-1) real
0x7FBC5F: first-alloc path news the 28-byte block via operator new
0x7FC95B (0x7FBC9F), memsets it 0 via 0x7EB260, m_nMaxSize/m_nSize = 7
(0x7FBCB3/B6), then 7x { operator new(0x1C) 0x7FC95B, CPtrList_Construct(10)
real 0x7FB239, vptr 0x84C4E8 override, slot store [m_pData+edi],
NULL-check -> UtilAssert(0xDB,...) 0x780C00 noreturn }; returns eax=this.

Ours (src/CGameJournal.cpp 81-93): compat member ctor default-inits the
same 5 dwords (m_aChapters@0 -- both sides keep the array-as-base
offsets, nested_offset=0/our_offsets m_pData=+4, no field_map), inline
compat SetSize(7) AllocN news 28 via operator new ??2@YAPAXI@Z then
placement-news 7 zero slots, then 7x new CTypedPtrList (0x1C, block
size 10) + slot store + UTIL_ASSERT.  Same allocation order 28,0x1Cx7
on both sides -> bump_new gives identical heap-relative pointers.

Stubs: operator new is bump_new on both sides but INLINE_OK -- the
count matches (8v8) yet the stream would only restate what the write
log already proves; UtilAssert is the noreturn tripwire (unreachable:
bump_new never returns NULL, so the 0xDB arm is undrivable here -- the
identical expr cstr "m_aChapters[i] != NULL" is content-pinned by
c4c6b40's set2).  vptr_norm: three own-image vptrs per side (this +0
twice on exe, once on ours; 7 list blocks +0) zap to "vptr stored at
offset".  set2 poisons `this` 0xAA pre-call to prove full overwrite
(base ctor + member-init write every dword exe writes).
"""

import struct

CASE = {
    'name': 'CGameJournal::CGameJournal',
    'short': 'CGameJournal-ctor',
    'exe': 0x4C6200,
    'ours': ('map', '??0CGameJournal@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x14,          # array-as-base both sides (exe 0x4C62B6
                                # touches through +0x10 only)
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',           # eax = this
    'vptr_norm': True,
    'extra': {
        'nw': 0x7FC95B,         # operator new (scalar)
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'ua': 0x780C00,         # CUtil::UtilAssert -- noreturn tripwire
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

SETS = {
    'set1-fresh':  dict(poison=False),
    'set2-poison': dict(poison=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    this = blk_alloc(0x14)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    if inp['poison']:
        m.uc.mem_write(this, b'\xaa' * 0x14)
    # UtilAssert 0xDB arm: unreachable (bump_new never NULL); registered
    # noreturn so an unexpected allocation failure fails loudly
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True,
                'default': {'ret': 0}})
    # operator new: 8 calls per side (28-byte array block + 7x 0x1C
    # lists); inline_ok -- the write log carries the allocation proof
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new',
                'inline_ok': True})
    return m

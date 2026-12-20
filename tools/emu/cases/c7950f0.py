"""0x7950F0 CVideo::SetDoubleSizeData(UINT nSize) -> void.

exe (iwd2.exe 0x7950F0, 93 bytes) and ours (src/CVideo.cpp
SetDoubleSizeData, CVideo.cpp:129) are arm-for-arm identical:

  - grow gate: if (m_doubleSizeData != NULL && nSize >
    m_doubleSizeDataSize) free the old buffer and allocate a new one;
    otherwise keep the existing buffer and return (exe `cmp`/`jbe` keep
    arm, ours `cmp edi,[ebx+0x126]`/`jbe` keep arm).  Member offsets
    0x122 (m_doubleSizeData) / 0x126 (m_doubleSizeDataSize) agree on
    both sides (exe literals == ours PDB).
  - the old buffer is released through the plain 1-arg cdecl operator
    delete (exe 0x7FC984, caller `add esp,4`; ours ILT 0x4062F8 ->
    ??3@YAXPAX@Z 0xB9CD15, caller `add esp,4` at 0x8265A3) -- NOT the
    sized 2-arg form c42e1b0 saw for CVideoMode code.
  - m_doubleSizeDataSize = nSize is stored BEFORE operator new is
    called on both sides (ours 0x8265A6, exe same order).
  - the new pointer comes from operator new(nSize) (exe ILT 0x7FC95B /
    ours ILT 0x408652 -> ??2@YAPAXI@Z 0xB9BE65); a NULL result falls
    into UtilAssert.

Allocation identity: operator new is stubbed with action bump_new --
the emu advances its heap cursor by the size argument and zeroes the
block, so equal size arguments yield equal block addresses and the
stored pointer compares EQUAL.  Unlike GetVidMode (row 0x7951B0,
BLOCKED-LAYOUT: exe pushes sizeof(CVidInf)=0x73E vs ours 0x740), no
image-dependent literal is pushed here -- the allocation size is the
SET argument, identical on both sides by construction.

Assert policy (c795820 MATCHED TERMINATION): exe UtilAssert 0x780C00
is cdecl and RETURNS (bare ret 0x780CA2, caller `add esp,0x10`), ours'
UTIL_ASSERT expands to CUtil::UtilAssert which is NORETURN (verified
0x815A20, abort import at 0x815AB9, int3 fill; Task 117r macro
convention).  The failure arms are driven with each side's own
UtilAssert stubbed 'noreturn': True, all four args masked to 0
(per-image line numbers -- exe 0xE6=230 vs ours' source line 137 -- and
__FILE__/cond string VAs can never compare across images).  The
post-assert recovery (exe pops and rets; ours' int3 fill) is verified
statically, same policy as c795630/c795820.

The free stub records the released pointer, the new stub records the
requested size, and final memory carries the stored size/pointer -- so
keep arms prove no free/new fires, grow proves both fire in order,
and the NULL-buffer arms prove the delete is skipped.

Sets: keep-under (requested < current), keep-equal (== boundary of the
jbe), grow (free+alloc), from-null (alloc only), stale-size-null (NULL
buffer with a stale non-zero size still skips the free), and the two
allocation-failure sets (UtilAssert termination): from-NULL and after a
grow free.  Assert stubs added only to the sets that drive them.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVideo::SetDoubleSizeData',
    'short': 'setdoublesizedata',
    'exe': 0x7950F0,
    'ours': 'CVideo::SetDoubleSizeData',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_doubleSizeData', 'm_doubleSizeDataSize'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {'nw': 0x7FC95B,
              'nw_ours': ('map', '??2@YAPAXI@Z'),
              'ndel': 0x7FC984,
              'ndel_ours': ('map', '??3@YAXPAX@Z'),
              'util_assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
}

SETS = {
    # keep: buffer exists and requested size <= current -> no free, no new
    'keep-under': dict(data=True, dsize=0x200, size=0x100, failnew=False),
    'keep-equal': dict(data=True, dsize=0x100, size=0x100, failnew=False),
    # grow: free old + allocate new
    'grow': dict(data=True, dsize=0x100, size=0x200, failnew=False),
    # no buffer yet: allocation only
    'from-null': dict(data=False, dsize=0, size=0x100, failnew=False),
    # NULL buffer with a stale non-zero size still skips the free
    'stale-size-null': dict(data=False, dsize=0x100, size=0x40, failnew=False),
    # allocation failure -> UtilAssert termination (noreturn stubs)
    'assert-null': dict(data=False, dsize=0, size=0x100, failnew=True),
    'assert-grow': dict(data=True, dsize=0x100, size=0x200, failnew=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    cell = blk_alloc(8)

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_data = layout.nested_offset(pdb, 'CVideo', ('m_doubleSizeData',))
        o_dsize = layout.nested_offset(pdb, 'CVideo', ('m_doubleSizeDataSize',))
        nw = addrs['nw_ours']
        ndel = addrs['ndel_ours']
        ua = addrs['util_assert_ours']
    else:
        o_data, o_dsize = 0x122, 0x126
        nw = addrs['nw']
        ndel = addrs['ndel']
        ua = 0x780C00

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('size', cell, 4, 'val')])
    # 'val' arg: start() reads the cell contents, so seed it (c795630 lesson)
    m.uc.mem_write(cell, pack('<I', inp['size']))

    # scratch inside the oversized this block, past CVideo's 0x168 bytes;
    # the same base both sides, so the recorded free argument, the stored
    # pointer and the pointer compare all see identical values
    oldbuf = this + 0x300
    if inp['data']:
        m.uc.mem_write(this + o_data, pack('<I', oldbuf))
    m.uc.mem_write(this + o_dsize, pack('<I', inp['dsize']))

    if inp['failnew']:
        # operator new returning NULL (no bump): both sides fall into
        # their UtilAssert call -> matched termination
        m.add_stub({'name': 'operator new', 'addr': nw, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'rets': [0]})
    else:
        # bump_new: advances the emu heap cursor by the size arg and
        # zeroes the block; equal size args -> equal block addresses
        m.add_stub({'name': 'operator new', 'addr': nw, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'action': 'bump_new'})

    # plain 1-arg cdecl delete on both images (caller cleans: exe
    # `add esp,4` / ours 0x8265A3 `add esp,4`); the stub records the
    # released pointer and releases nothing
    m.add_stub({'name': 'operator delete', 'addr': ndel, 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': []})

    if inp['failnew']:
        # Each side's own UtilAssert, noreturn, all four args masked to 0
        # (line numbers / string VAs are per-image literals).  Matched
        # termination proves the CONDITION; the post-assert recovery is
        # verified statically (see docstring).
        m.add_stub({'name': 'UtilAssert', 'addr': ua, 'conv': 'cdecl',
                    'nargs': 4, 'pop': 16, 'noreturn': True,
                    'arg_masks': [0, 0, 0, 0]})

    return m

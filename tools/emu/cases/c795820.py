"""0x795820 CVideo::SetNextBpp(WORD nNewBpp) -> BOOL (al).

exe (iwd2.exe 0x795820, 140 bytes):
  - first switch (0x795826..0x795839): bpp must be 16/24/32, else
    UtilAssert(0x2b5=693, 0x8ba324, 0x8ba37c, 0) call 0x780c00 at
    0x79583a..0x795850 (exe UtilAssert is cdecl and RETURNS, bare ret
    at 0x780CA2; caller `add esp,0x10` at 0x795850) and execution
    CONTINUES into the second switch, which then hits the 700 assert.
  - `cmp si,[edi]` at 0x795853: nNewBpp == m_nBpp -> return TRUE (1),
    NO store (je 0x795879).
  - else per-bpp support byte: 16 -> [this+4] (0x795885), 24 ->
    [this+5] (0x795880), 32 -> [this+6] (0x79586E).  Supported: store
    m_nNextBpp (word [this+2], 0x795875) and return TRUE.  Unsupported:
    fall into 0x79588c -> UtilAssert(0x2bc=700, ...) at 0x79589d, then
    `mov al,2; ret 4` (0x7958A5) -> return 2, NO store.

ours (src/CVideo.cpp SetNextBpp): same shape after b832e18fe.  ours'
UTIL_ASSERT expands to CUtil::UtilAssert which is NORETURN (verified
0x815A20: last real insn `call dword ptr [0x1036d48]` abort import at
0x815AB9, int3 fill after; Task 117r / 795630 macro convention), while
exe's returns.  The failure arms are therefore driven as MATCHED
TERMINATION: the assert-driving sets stub each side's own UtilAssert
with 'noreturn': True and all four args masked to 0 (per-image line
numbers 693/700 vs ours' source lines, and per-image __FILE__/cond
string VAs can never compare EQUAL across images).  The post-assert
`return 2` recovery the fix adds is verified statically (src citation
+ exe 0x7958A5), not at runtime -- same policy as c795630.

CVideo layout (exe == ours PDB, sizeof 360 pack(2)):
  +0 m_nBpp (word), +2 m_nNextBpp (word), +4/5/6 support bytes 16/24/32.

Sets: same-bpp early-out; three supported store+TRUE arms; three
unsupported support-byte-0 arms (assert termination); invalid bpp 8
(first-switch assert termination).  Assert stubs added only to the
sets that drive them; success sets run real code with no stub events.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVideo::SetNextBpp',
    'short': 'setnextbpp',
    'exe': 0x795820,
    'ours': 'CVideo::SetNextBpp',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_nBpp', 'm_nNextBpp',
                'm_bSupports16bpp', 'm_bSupports24bpp', 'm_bSupports32bpp'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'u8',
    'extra': {'util_assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
}

SETS = {
    # same: nNewBpp == m_nBpp -> early-out TRUE, no store
    'same': dict(bpp=16, mbpp=16, s16=1, s24=1, s32=1, assert_=False),
    # supported: store m_nNextBpp, return TRUE
    'ok16': dict(bpp=16, mbpp=32, s16=1, s24=0, s32=0, assert_=False),
    'ok24': dict(bpp=24, mbpp=16, s16=0, s24=1, s32=0, assert_=False),
    'ok32': dict(bpp=32, mbpp=24, s16=0, s24=0, s32=1, assert_=False),
    # unsupported: support byte 0 -> UtilAssert(700) on both sides
    # (noreturn stubs -> matched termination; static: exe then returns 2)
    'unsup16': dict(bpp=16, mbpp=8, s16=0, s24=0, s32=0, assert_=True),
    'unsup24': dict(bpp=24, mbpp=8, s16=0, s24=0, s32=0, assert_=True),
    'unsup32': dict(bpp=32, mbpp=8, s16=0, s24=0, s32=0, assert_=True),
    # invalid bpp: first-switch UtilAssert(693) on both sides (termination)
    'bpp8': dict(bpp=8, mbpp=16, s16=1, s24=1, s32=1, assert_=True),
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
        o_bpp = layout.nested_offset(pdb, 'CVideo', ('m_nBpp',))
        o_next = layout.nested_offset(pdb, 'CVideo', ('m_nNextBpp',))
        o_s16 = layout.nested_offset(pdb, 'CVideo', ('m_bSupports16bpp',))
        o_s24 = layout.nested_offset(pdb, 'CVideo', ('m_bSupports24bpp',))
        o_s32 = layout.nested_offset(pdb, 'CVideo', ('m_bSupports32bpp',))
        ua = addrs['util_assert_ours']
    else:
        o_bpp, o_next = 0, 2
        o_s16, o_s24, o_s32 = 4, 5, 6
        ua = 0x780C00

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nNewBpp', cell, 4, 'val')])

    # 'val' arg: start() reads the cell contents, so seed it (c795630 lesson)
    m.uc.mem_write(cell, pack('<I', inp['bpp']))
    m.uc.mem_write(this + o_bpp, pack('<H', inp['mbpp']))
    m.uc.mem_write(this + o_s16, pack('<B', inp['s16']))
    m.uc.mem_write(this + o_s24, pack('<B', inp['s24']))
    m.uc.mem_write(this + o_s32, pack('<B', inp['s32']))

    if inp['assert_']:
        # Each side's own UtilAssert, noreturn, all four args masked to 0
        # (line numbers / string VAs are per-image literals).  Matched
        # termination proves the CONDITION; the post-assert return-2
        # recovery is verified statically (see docstring).
        m.add_stub({'name': 'UtilAssert', 'addr': ua, 'conv': 'cdecl',
                    'nargs': 4, 'pop': 16, 'noreturn': True,
                    'arg_masks': [0, 0, 0, 0]})

    return m

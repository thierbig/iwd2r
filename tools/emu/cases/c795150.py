"""0x795150 CVideo::ResetDoubleSizeData() -> void.

exe (iwd2.exe 0x795150, 90 bytes) and ours (src/CVideo.cpp
ResetDoubleSizeData, CVideo.cpp:142) are arm-for-arm identical:

  - if m_doubleSizeData (this+0x122) is non-NULL, release it through
    the plain 1-arg cdecl operator delete (exe 0x795160-0x795166 call
    0x7FC984; ours 0x8264AD-0x8264B3 call ILT 0x4062F8 ->
    ??3@YAXPAX@Z 0xB9CD15) -- same stub shape as c7950f0.
  - field_114 (this+0x114, a CResRef) is reassigned from the empty
    string through CResRef::operator=(char const*): exe
    0x795169-0x795179 `push 0x8C5CF8; push &temp; lea ecx,[esi+0x114];
    call 0x78AD40`, ours 0x8264B6-0x8264C5 `push 0xC494EB ("" literal);
    lea eax,[ebp-0xC]; push eax; lea ecx,[esi+0x114]; call ILT
    0x407347 -> ??4CResRef@@QAE?AV0@PBD@Z 0x6F0BD0`.  The call shape is
    identical (thiscall, this+0x114, two stack args, callee cleans);
    the literal VA and the &temp frame slot are per-image, so the stub
    masks both stack args and compares only `this` (this+0x114, the
    same value on both sides).
  - the resets agree: word this+0x11C = 0xFFFF (exe immediate 0x79517E;
    ours `or eax,0xffffffff` + word store 0x8264D0 -- same resulting
    bytes), dword this+0x11E = 0, dword this+0x122 (m_doubleSizeData)
    = 0, dword this+0x126 (m_doubleSizeDataSize) = 0.

Image-structural deltas that do not reach the compared state: ours
carries a /GS cookie + SEH frame (entry cookie xor at 0x826496,
__security_check_cookie call at 0x8264F8) and keeps its temp CResRef
at [ebp-0xC] vs the exe's [esp+4] -- both invisible to the member
stores and the recorded stub args.

Sets: with-data (delete fires, recorded released pointer, then the
resets) and no-data (delete skipped, resets only).  Final memory
carries the word/dword resets on both sides; the operator delete stub
records the released pointer in the with-data set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVideo::ResetDoubleSizeData',
    'short': 'resetdoublesizedata',
    'exe': 0x795150,
    'ours': 'CVideo::ResetDoubleSizeData',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_doubleSizeData', 'm_doubleSizeDataSize'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {'ndel': 0x7FC984,
              'ndel_ours': ('map', '??3@YAXPAX@Z'),
              'asg': 0x78AD40,
              'asg_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z')},
}

SETS = {
    # buffer present: operator delete fires (recorded pointer), then resets
    'with-data': dict(data=True, dsize=0x200),
    # no buffer: delete skipped, resets only
    'no-data': dict(data=False, dsize=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_data = layout.nested_offset(pdb, 'CVideo', ('m_doubleSizeData',))
        o_dsize = layout.nested_offset(pdb, 'CVideo', ('m_doubleSizeDataSize',))
        ndel = addrs['ndel_ours']
        asg = addrs['asg_ours']
    else:
        o_data, o_dsize = 0x122, 0x126
        ndel = addrs['ndel']
        asg = addrs['asg']

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # scratch inside the oversized this block, past CVideo's 0x168 bytes;
    # the same base both sides, so the recorded delete argument matches
    oldbuf = this + 0x300
    if inp['data']:
        m.uc.mem_write(this + o_data, pack('<I', oldbuf))
    m.uc.mem_write(this + o_dsize, pack('<I', inp['dsize']))

    # plain 1-arg cdecl delete, caller cleans (exe `add esp,4` at
    # 0x795166 / ours 0x8264B3); records the released pointer
    m.add_stub({'name': 'operator delete', 'addr': ndel, 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': []})

    # CResRef::operator=(char const*) -- thiscall, 2 stack args, callee
    # cleans.  Stack arg 0 is the per-image "" literal VA and arg 1 the
    # per-image &temp frame slot: masked.  `this` (this+0x114) compares.
    m.add_stub({'name': 'CResRef::operator=(char const*)', 'addr': asg,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, 0], 'rets': []})

    return m

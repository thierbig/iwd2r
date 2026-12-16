"""emu case 0x40F940 CResRef::operator==(const CResRef&).

Pure-args u32-return trivial bulk lane (survey-101a): the exe compares the
two 4-byte resref dwords in place (`mov edx,[ecx] / cmp edx,[eax] /
... / mov [ecx+4] / cmp [eax+4]`, 0x40F940..0x40F95F) and returns 1/0 in
EAX, callee-clean ret 4.  ours (?like CResRef@@QBEHABV0@@Z, CResRef.obj)
derefs both records through the inline accessor GetResRef
(?GetResRef@CResRef@@QBEPBEXZ = `mov eax,ecx; ret`, reached via ILT
0x417288) before the same two dword compares -- the exe has no such call,
so ours' one call record is inline_ok mechanical glue (the accessor is an
identity thiscall; the hook returns ECX via ret:'ecx' so the derefs land
on the same 'this'/'arg:other' tokens as the exe's direct reads).

Both buffers are 8-byte case blobs; the SETS pin all-equal, first-dword
difference, second-dword difference, both-zero, and single-byte
differences in each half.
"""

CASE = {
    'name': 'CResRef::operator==',
    'short': 'resref-eq',
    'exe': 0x40F940,
    'ours': ('map', '??8CResRef@@QBEHABV0@@Z'),
    'convention': 'thiscall',
    'this_class': 'CResRef',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'getresref': ('map', '?GetResRef@CResRef@@QBEPBEXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    other = blk_alloc(8)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, 8,
                [('other', other, 8, 'ref')])
    m.uc.mem_write(this, inp['this'])
    m.uc.mem_write(other, inp['other'])
    if side != 'orig':
        # ours-only inline accessor (identity thiscall, docstring); the
        # exe compares the dwords directly and records no call.
        m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                    'addr': addrs['getresref'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'ret': 'ecx', 'inline_ok': True})
    return m


SETS = {
    # identical non-zero resrefs
    'equal': dict(this=b'MAGE01\x00\x00', other=b'MAGE01\x00\x00'),
    # differ in the first dword
    'differ-first': dict(this=b'MAGE01\x00\x00', other=b'CLER01\x00\x00'),
    # differ only in the second dword
    'differ-second': dict(this=b'MAGE01\x00\x00', other=b'MAGE02\x00\x00'),
    # both all-zero (the empty-resref shape callers compare at load time)
    'both-zero': dict(this=bytes(8), other=bytes(8)),
    # single-byte differences, one per dword half
    'first-byte': dict(this=b'AR1000\x00\x00', other=b'AR2000\x00\x00'),
    'second-byte': dict(this=b'MAGE01\x00\x00', other=b'MAGE01\x01\x00'),
}

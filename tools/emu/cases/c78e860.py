"""0x78E860 CChitin::GetPanicCDStrings(CString&, CString&, CString&) -> void.

Exe: three calls of 0x7fcd57 (CString::operator=(LPCSTR)) with 0x8c5cf8 (""),
on the first, second and third argument in that order; ret 0xc.

The assignment is stubbed on both sides and records the target and the text.
"""

CASE = {
    'name': 'CChitin::GetPanicCDStrings',
    'short': 'GetPanicCDStrings',
    'exe': 0x78E860,
    'ours': ('map', '?GetPanicCDStrings@CChitin@@UAEXAAVCString@@00@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assign_orig': 0x7FCD57,
        'assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    strs = [blk_alloc(4) for _ in range(3)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [(f's{i}', a, 4, 'ref') for i, a in enumerate(strs)])

    def assign(mach, raw):
        # record which string is assigned and the text it gets
        src = raw[1]
        return raw[0], [mach._norm(raw[0]), mach._cstr_at(src)]
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': assign})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'one': dict(),
}

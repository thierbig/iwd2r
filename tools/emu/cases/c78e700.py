"""0x78E700 CChitin::GetScreenShotFilePrefix(CString&) -> void.

Exe: push 0x8fb93c (DEFAULT_PRINTSCREEN_FILE_NAME); call 0x7fcd07
(CString::operator=(const CString&)) on the argument; ret 4.  The static's
initialiser at 0x78E160 builds it from 0x8B9E90, "Scrn", as ours.

Initialisers do not run here, so each side's static is planted with a pointer
to a per-set text.  The assignment is stubbed on both sides and records the
target and the text of its source.
"""

import struct

CASE = {
    'name': 'CChitin::GetScreenShotFilePrefix',
    'short': 'GetScreenShotFilePrefix',
    'exe': 0x78E700,
    'ours': ('map', '?GetScreenShotFilePrefix@CChitin@@UAEXAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'prefix_orig': 0x8FB93C,
        'prefix_ours': ('map', '?DEFAULT_PRINTSCREEN_FILE_NAME@CChitin@@2VCString@@B'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    strs = [blk_alloc(4) for _ in range(1)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [(f's{i}', a, 4, 'ref') for i, a in enumerate(strs)])
    text = blk_alloc(0x20)
    m.uc.mem_write(text, inp['text'] + b'\0')
    m.uc.mem_write(addrs['prefix_' + side], struct.pack('<I', text))

    def assign(mach, raw):
        # record which string is assigned and the text it gets
        src = struct.unpack('<I', mach.uc.mem_read(raw[1], 4))[0]
        return raw[0], [mach._norm(raw[0]), mach._cstr_at(src)]
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': assign})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'default': {'text': b'Scrn'},
    'other': {'text': b'Baldr'},
}

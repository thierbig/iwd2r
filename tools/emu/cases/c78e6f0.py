"""0x78E6F0 CChitin::GetIconRes() -> const CString&.

Exe: mov eax,0x8fb934; ret -- the address of the static ICON_RES_ID (the exe's
initialiser at 0x78E1A0 builds it from the empty literal 0x8C5CF8, as ours).

Initialisers do not run here, so each side's ICON_RES_ID is planted with a
pointer to a per-set text; the returned reference must lead to that text.
"""

import struct

CASE = {
    'name': 'CChitin::GetIconRes',
    'short': 'GetIconRes',
    'exe': 0x78E6F0,
    'ours': ('map', '?GetIconRes@CChitin@@UAEABVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'icon_orig': 0x8FB934,
        'icon_ours': ('map', '?ICON_RES_ID@CChitin@@2VCString@@B'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    text = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.uc.mem_write(text, inp['text'] + b'\0')
    m.uc.mem_write(addrs['icon_' + side], struct.pack('<I', text))

    def returned():
        p = struct.unpack('<I', m.uc.mem_read(m.ret, 4))[0]
        return ['returned CString', [m._norm(p), m._cstr_at(p)]]
    m.at_end.append(returned)
    return m


SETS = {
    'empty': {'text': b''},
    'text': {'text': b'ICON'},
}

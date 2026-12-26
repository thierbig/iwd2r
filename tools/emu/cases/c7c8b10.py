"""0x7C8B10 CChitin::Shutdown3D() -> void.

Exe: when [0xa0e178] (the current wglCreateContext) differs from [0x9074d0]
and [ecx+0x2f0] (m_hOpenGL) is set, FreeLibrary(m_hOpenGL) through the import
at 0x8472c0.

Ours has no built-in driver to compare with, so it only checks the handle (the
NOTE at its definition says so).  The sets keep a loaded driver current in the
exe; the arm where the two pointers match exists on the exe side only and is
not compared.
"""

import struct

CASE = {
    'name': 'CChitin::Shutdown3D',
    'short': 'Shutdown3D',
    'exe': 0x7C8B10,
    'ours': ('map', '?Shutdown3D@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1B00,
    'members': ('m_hOpenGL',),
    'field_mapped': False,
    'extra': {
        'free_orig': 0x8472C0,
        'free_ours': ('map', '?FreeLibrary@@YAHPAUHINSTANCE__@@@Z'),
        'wgl_current': 0xA0E178,
        'wgl_builtin': 0x9074D0,
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    from unicorn.x86_const import UC_X86_REG_ESP
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.set_this(off['m_hOpenGL'], struct.pack('<I', inp['handle']))
    orig = side == 'orig'
    if orig:
        m.uc.mem_write(addrs['wgl_current'], struct.pack('<I', 0x5000))
        m.uc.mem_write(addrs['wgl_builtin'], struct.pack('<I', 0x6000))
    m.add_stub({'name': 'FreeLibrary', 'kind': 'iat' if orig else 'code',
                'addr': addrs['free_' + side],
                'conv': 'stdcall' if orig else 'cdecl',
                'nargs': 1, 'pop': 4 if orig else 0, 'default': {'ret': 1}})
    m.at_end.append(lambda: ['stack after return',
                             ESP0 - m.uc.reg_read(UC_X86_REG_ESP)])
    return m


SETS = {
    'loaded': {'handle': 305397760},
    'not-loaded': {'handle': 0},
}

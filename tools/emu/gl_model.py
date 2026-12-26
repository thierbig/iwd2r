"""OpenGL entry points and the video mode, for the cases of the 3D paths.

Both sides call OpenGL through function pointers (exe: a table at 0x9075xx;
ours: CVideo3d's statics), so every call is stubbed there and compared with its
arguments, floats by their bits.  The exe inlines CChitin::GetCurrentVideoMode;
ours calls it.
"""
import struct

# name: (exe pointer, arguments, signature in our symbol)
GL = {
    'glBegin': (0x907524, 1, 'XI@Z'), 'glBindTexture': (0x907528, 2, 'XII@Z'),
    'glBlendFunc': (0x907530, 2, 'XII@Z'), 'glColor4f': (0x9075A8, 4, 'XMMMM@Z'),
    'glDisable': (0x907610, 1, 'XI@Z'), 'glEnable': (0x907634, 1, 'XI@Z'),
    'glEnd': (0x90763C, 0, 'XXZ'), 'glPixelStorei': (0x907820, 2, 'XIH@Z'),
    'glTexCoord2f': (0x907940, 2, 'XMM@Z'), 'glTexEnvf': (0x90799C, 3, 'XIIM@Z'),
    'glTexImage2D': (0x9079C8, 9, 'XIHHHHHIIPBX@Z'),
    'glTexParameterf': (0x9079CC, 3, 'XIIM@Z'),
    'glTexSubImage2D': (0x9079E0, 9, 'XIHHHHHIIPBX@Z'),
    'glVertex3f': (0x907A14, 3, 'XMMM@Z'),
}
IMAGE = 0x907B20                             # exe CVideo3d::texImageData


def extra():
    out = {'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
           'check_orig': 0x7BEA80, 'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
           'mode_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
           'image_orig': IMAGE, 'image_ours': ('map', '?texImageData@CVideo3d@@2PAIA')}
    for name, (slot, _n, sig) in GL.items():
        out[name + '_orig'] = slot
        out[name + '_ours'] = ('map', f'?{name}@CVideo3d@@2P6G{sig}A')
    return out


def plant(m, side, addrs, chitin):
    """Stub the pointers and the check; returns the video mode's address."""
    from machine import blk_alloc
    holder, mode = blk_alloc(0x10), blk_alloc(0xD0)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', holder))
    m.uc.mem_write(holder + 4, struct.pack('<I', mode))
    image = addrs['image_' + side]

    def gl(_m, a):
        return 0, ['image' if v == image else hex(v) for v in a]
    for name, (_slot, n, _sig) in GL.items():
        m.add_stub({'name': name, 'kind': 'iat', 'addr': addrs[f'{name}_{side}'],
                    'conv': 'stdcall', 'nargs': n, 'pop': 4 * n, 'action': gl})
    m.add_stub({'name': 'CheckResults3d', 'kind': 'code', 'addr': addrs['check_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': lambda _m, a: (1, ['mode' if a[0] == mode else hex(a[0]), a[1]])})
    if side == 'ours':
        m.add_stub({'name': 'GetCurrentVideoMode', 'kind': 'code', 'addr': addrs['mode_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': lambda _m, a: (mode, None)})
    return mode

"""Shared fixture for the small video functions (palette, cell, tile, blitter,
projector) whose whole contract is a few stores, a return value or one COM call.

object_case() makes a build() for a method: `this` is filled with a pattern,
the arguments come from the set, and nothing is stubbed unless `stubs` says so.
com_stub() plants one method of a COM-like object on both sides: stdcall with
the object on the stack in the original, thiscall in ours (platform/
ddraw_shim.h), recorded as the same argument list.
"""

import struct


def p32(value):
    return struct.pack('<I', value & 0xFFFFFFFF)


def com_stub(m, side, obj, vtable, slots, name, nargs, ret=0, action=None, masks=None):
    """obj->vtable[slots[side]](nargs arguments); slots: (original, ours)."""
    hook = vtable + 0x200 + 4 * slots[0]
    m.uc.mem_write(obj, p32(vtable))
    m.uc.mem_write(vtable + 4 * slots[0 if side == 'orig' else 1], p32(hook))
    spec = {'name': name, 'kind': 'code', 'addr': hook, 'ret': ret,
            'arg_masks': masks or [None] * (nargs + 1)}
    if action:
        spec['action'] = action
    if side == 'orig':
        spec.update(conv='stdcall', nargs=nargs + 1, pop=4 * (nargs + 1))
    else:
        spec.update(conv='thiscall', nargs=nargs, pop=4 * nargs)
    m.add_stub(spec)


def object_case(size, args=(), fixture=None):
    """args: names of the by-value dword arguments, each a key of the set.

    A set may hold 'mem': {offset: bytes} for `this`.  fixture(m, side, inp,
    addrs, this, alloc) plants the rest."""
    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        this = blk_alloc(size)
        blocks = [(name, blk_alloc(4), 4, 'val') for name in args]
        m = Machine(side, pe, addrs[side], 'thiscall', this, size, blocks)
        m.uc.mem_write(this, bytes((i * 7 + 0x35) & 0xFF for i in range(size)))
        for off, data in inp.get('mem', {}).items():
            m.uc.mem_write(this + off, data)
        for name in args:
            if name in inp and isinstance(inp[name], int):
                # a tuple/bytes/str value is a pointer arg the fixture plants
                m.set_arg(name, 0, p32(inp[name]))
        if fixture:
            fixture(m, side, inp, addrs, this, blk_alloc)
        return m
    return build


def side_addr(addrs, side, name):
    return addrs[name if side == 'orig' else name + '_ours']


def small(name, exe, ours, this_class, size, returns, extra=None):
    """The CASE table of an object_case()."""
    return {
        'name': name, 'short': name.split('::')[-1], 'exe': exe,
        'ours': ('map', ours), 'convention': 'thiscall',
        'this_class': this_class, 'this_size': size, 'members': (),
        'field_mapped': False, 'vptr_norm': False, 'returns': returns,
        'extra': extra or {},
    }


# OpenGL entry points: (exe pointer cell, our mangled type, stack arguments).
GL = {
    'glBegin': (0x907524, 'XI', 1),
    'glBindTexture': (0x907528, 'XII', 2),
    'glBlendFunc': (0x907530, 'XII', 2),
    'glColor4f': (0x9075A8, 'XMMMM', 4),
    'glDisable': (0x907610, 'XI', 1),
    'glEnable': (0x907634, 'XI', 1),
    'glEnd': (0x90763C, 'XX', 0),
    'glPixelStorei': (0x907820, 'XIH', 2),
    'glTexCoord2f': (0x907940, 'XMM', 2),
    'glTexEnvf': (0x90799C, 'XIIM', 3),
    'glTexImage2D': (0x9079C8, 'XIHHHHHIIPBX', 9),
    'glTexParameterf': (0x9079CC, 'XIIM', 3),
    'glTexSubImage2D': (0x9079E0, 'XIHHHHHIIPBX', 9),
    'glVertex3f': (0x907A14, 'XMMM', 3),
}


def gl_extra(names):
    out = {'chitin': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
           'check3d': 0x7BEA80, 'check3d_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z')}
    for name in names:
        cell, sig, _nargs = GL[name]
        out[name] = cell
        out[name + '_ours'] = ('map', '?%s@CVideo3d@@2P6G%s' % (name, sig)
                               + ('ZA' if sig == 'XX' else '@ZA'))
    return out


def gl_stubs(m, side, addrs, names):
    """Record every GL call with its raw arguments (floats as their bits)."""
    for name in names:
        nargs = GL[name][2]
        m.add_stub({'name': name, 'kind': 'iat', 'addr': side_addr(addrs, side, name),
                    'conv': 'stdcall', 'nargs': nargs, 'pop': 4 * nargs,
                    'arg_masks': [None] * nargs})
    m.add_stub({'name': 'CVidMode::CheckResults3d', 'kind': 'code',
                'addr': side_addr(addrs, side, 'check3d'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None], 'ret': 1})


def video_offsets(side, pe):
    """Offsets of the chitin -> active engine -> video mode chain and the
    video fields the 3D code reads; the exe's from its listing."""
    if side == 'orig':
        return {'eng': 0x3C4, 'mode': 4, '3d': 0x91C, 'whole': 0x924, 'texture': 0x928}
    from pathlib import Path

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    ch, vid = layout.our_offsets(pdb, 'CChitin'), layout.our_offsets(pdb, 'CVideo')
    video = ch['cVideo'][0]
    return {'eng': ch['pActiveEngine'][0],
            'mode': layout.our_offsets(pdb, 'CWarp')['pVidMode'][0],
            '3d': video + vid['m_bIs3dAccelerated'][0],
            'whole': video + vid['field_13A'][0], 'texture': video + vid['field_13E'][0]}


def plant_mode(m, side, addrs, alloc):
    """g_pChitin -> pActiveEngine -> pVidMode; returns (chitin, mode, offsets)."""
    off = video_offsets(side, m.pe)
    chitin, eng, mode = alloc(0x2000), alloc(0x40), alloc(0x200)
    m.uc.mem_write(side_addr(addrs, side, 'chitin'), p32(chitin))
    m.uc.mem_write(chitin + off['eng'], p32(eng))
    m.uc.mem_write(eng + off['mode'], p32(mode))
    return chitin, mode, off

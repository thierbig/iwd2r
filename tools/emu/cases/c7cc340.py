"""0x7CC340 CParticle::Render3d(rClipRect, rLockedRect, nFlag, nBlobSize)

The particle through OpenGL: a line (CONNECT, 0x7CC7F9), points (DOTS,
0x7CC620) or bigger points (BLOB, 0x7CC3D5).  The GL entry points, the error
check and CVidMode::DrawLine3d are replaced on both sides and recorded with
their arguments, floats by value.

Decode notes: the number of steps is min(tail, time stamp) + 1 in 16 bits and
nothing is drawn when it is not positive, the line included (0x7CC7F9); y is
(3 * y) >> 2 (`sar`, so towards minus infinity) - z; BOTH ends of the line are
moved by the clip origin inside the locked rectangle (0x7CC81D, 0x7CC82A); only
BLOB sets the point size (3 and 4: 2, 5: 3, anything else: 1).

Kept difference: the exe adds SUB_PIXEL_SHIFT 0.2 (0x848398) to a point, ours
0.5 (NOTE in src/CParticle.cpp).  Each side's shift is taken off before the
vertices are compared.
"""
import struct

CASE = {
    'name': 'CParticle::Render3d',
    'short': 'CParticle::Render3d',
    'exe': 0x7CC340,
    'ours': ('map', '?Render3d@CParticle@@QAEXABVCRect@@0GG@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'extra': {
        'disable_orig': 0x907610,
        'disable_ours': ('map', '?glDisable@CVideo3d@@2P6GXI@ZA'),
        'color_orig': 0x9075A8,
        'color_ours': ('map', '?glColor4f@CVideo3d@@2P6GXMMMM@ZA'),
        'size_orig': 0x907830,
        'size_ours': ('map', '?glPointSize@CVideo3d@@2P6GXM@ZA'),
        'begin_orig': 0x907524,
        'begin_ours': ('map', '?glBegin@CVideo3d@@2P6GXI@ZA'),
        'vertex_orig': 0x907A14,
        'vertex_ours': ('map', '?glVertex3f@CVideo3d@@2P6GXMMM@ZA'),
        'end_orig': 0x90763C,
        'end_ours': ('map', '?glEnd@CVideo3d@@2P6GXXZA'),
        'check_orig': 0x7BEA80,
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'line_orig': 0x7BC250,
        'line_ours': ('map', '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z'),
        'inrect_orig': 0x8474F8,
        'inrect_ours': ('import', 'user32.dll!PtInRect'),
        'chitin_orig': 0x8CF6D8,
        'mode_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
    },
    'returns': 'void',
}

EXE = {'m_nTimeStamp': 0, 'm_nTailLength': 2, 'm_rgbColor': 6, 'm_pos': 0x12, 'm_vel': 0x1E}


def build(side, inp, pe, addrs, ctx):
    import layout
    from member_case import decoded_stub, make, poke, word_arg
    clip, locked = inp['clip'], inp['locked']
    off = (EXE if side == 'orig' else
           {n: o for n, (o, _s) in layout.our_offsets(ctx['pdb'], 'CParticle').items()})
    m, addr = make(CASE, side, pe, addrs, ctx, {
        off['m_nTimeStamp']: struct.pack('<h', inp['stamp']),
        off['m_nTailLength']: struct.pack('<h', inp['tail']),
        off['m_rgbColor']: struct.pack('<I', 0xFF8040C0),
        off['m_pos']: struct.pack('<3i', *inp['pos']),
        off['m_vel']: struct.pack('<3i', *inp['vel']),
    }, args=[('rClipRect', struct.pack('<4i', *clip)),
             ('rLockedRect', struct.pack('<4i', *locked)),
             ('nFlag', word_arg(inp['flag'])), ('nBlobSize', word_arg(inp['blob']))],
        blocks=[('chitin', 0x400), ('current', 0x10), ('mode', 0x10)])
    if side == 'orig':
        poke(m, addrs['chitin_orig'], addr['chitin'])
        poke(m, addr['chitin'] + 0x3C4, addr['current'])
        poke(m, addr['current'] + 4, addr['mode'])
    else:
        m.add_stub({'name': 'GetCurrentVideoMode', 'kind': 'code', 'addr': addrs['mode_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': addr['mode']}})

    def inrect(mm, raw):
        r = struct.unpack('<4i', mm.uc.mem_read(raw[0], 16))
        x, y = struct.unpack('<2i', struct.pack('<2I', raw[1], raw[2]))
        return int(r[0] <= x < r[2] and r[1] <= y < r[3]), None
    m.add_stub({'name': 'PtInRect', 'kind': 'iat', 'addr': addrs['inrect_' + side],
                'conv': 'stdcall', 'nargs': 3, 'pop': 12, 'action': inrect})

    def gl(key, name, nargs, shift=0.0):
        def action(mm, raw):
            vals = struct.unpack('<%df' % nargs, struct.pack('<%dI' % nargs, *raw))
            return 0, [round(v - (shift if i < 2 else 0), 4) for i, v in enumerate(vals)]
        m.add_stub({'name': name, 'kind': 'iat', 'addr': addrs[key + '_' + side],
                    'conv': 'stdcall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    decoded_stub(m, 'glDisable', addrs['disable_' + side], 'stdcall', 'i', kind='iat')
    decoded_stub(m, 'glBegin', addrs['begin_' + side], 'stdcall', 'i', kind='iat')
    decoded_stub(m, 'glEnd', addrs['end_' + side], 'stdcall', '', kind='iat')
    gl('color', 'glColor4f', 4)
    gl('size', 'glPointSize', 1)
    gl('vertex', 'glVertex3f', 3, 0.2 if side == 'orig' else 0.5)
    decoded_stub(m, 'CVidMode::CheckResults3d', addrs['check_' + side], 'thiscall', 'pi')
    decoded_stub(m, 'CVidMode::DrawLine3d', addrs['line_' + side], 'thiscall',
                 ('p', 'i', 'i', 'i', 'i', 'rc', 'i'))
    return m


W = dict(pos=(200 << 10, 160 << 10, 30 << 10), vel=(3000, -2000, 1500), stamp=9, tail=4,
         clip=(110, 70, 500, 400), locked=(100, 50, 600, 450), blob=5)

SETS = {}
for _f, _n in enumerate(('line', 'dots', 'blob')):
    SETS.update({
        _n: dict(W, flag=_f),
        _n + '-young': dict(W, flag=_f, stamp=0),
        _n + '-same-origin': dict(W, flag=_f, locked=W['clip']),
        _n + '-negative': dict(W, flag=_f, pos=(-4099, -4099, -1), vel=(-7, -5, -3),
                               clip=(-50, -50, 50, 50), locked=(-60, -70, 60, 70)),
        _n + '-tail--1': dict(W, flag=_f, tail=-1),
        _n + '-stamp-wrapped': dict(W, flag=_f, stamp=-32768),
        _n + '-leaves-clip': dict(W, flag=_f, tail=9, vel=(40 << 10, 20 << 10, 0)),
    })
for _b in (0, 1, 2, 3, 4, 6):
    SETS['blob-size-%d' % _b] = dict(W, flag=2, blob=_b)
SETS['unknown-flag'] = dict(W, flag=3)

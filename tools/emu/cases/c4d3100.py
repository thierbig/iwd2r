"""0x4D3100 CUIPanel::Render() -> void.

Exe: nothing unless active (+0xf4) or drawn while inactive (+0x10a).  The area
to draw starts from the manager's cursor area (+0x9a) in panel coordinates
clipped to the panel, normalized by the warp, joined with m_rDirty when
m_nRenderCount is not 0 (0x4D31C5).  Every control that needs drawing
(vtable +0x64) adds its normalized rectangle (0x4D32A5).  With something to
draw (0x4D3369): the count goes down by one under the manager's lock, the
mosaic is drawn, every control that touches the area gets its part of it and
Render(TRUE) (0x4D3445), and a disabled panel is dithered (0x4D34E6).  An
enabled panel then draws the input method's frame (0x4D3500).

Fixture: controls in a real list with recording vtables.  The rectangle
imports of the exe do their Win32 work here; ours has them inline.  Every
rectangle that reaches a callee is compared by content, as are the panel and
each control's m_rDirty.  Ours' border-panel hook (iwd2r::RenderBorderMosaic)
is answered with "not mine", as it does for every panel but the stone borders.
"""
import struct

CASE = {
    'name': 'CUIPanel::Render',
    'short': 'CUIPanel::Render',
    'exe': 0x4D3100,
    'ours': ('map', '?Render@CUIPanel@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': ('m_pManager', 'm_lControls', 'm_nID', 'm_ptOrigin', 'm_size', 'm_mosBackground',
                'm_nRenderCount', 'm_bActive', 'm_rDirty', 'm_bInactiveRender', 'm_bEnabled',
                'm_rImeSuggestionsFrame', 'm_pImeSuggestionsFont'),
    'field_mapped': False,
    'extra': {
        'IsRectEmpty_orig': 0x8474C0, 'SetRectEmpty_orig': 0x8474C4,
        'OffsetRect_orig': 0x8474C8, 'IntersectRect_orig': 0x8474D0,
        'UnionRect_orig': 0x847508,
        'mosaic_orig': 0x7B0C80,
        'mosaic_ours': ('map', '?Render@CVidMosaic@@QAEHHHHABVCRect@@0IH@Z'),
        'border_ours': ('map', '?RenderBorderMosaic@iwd2r@@YA_NAAVCVidMosaic@@HHABVCRect@@IH@Z'),
        # the HD pack's chapter picture, off without a pack
        'chapter_art_ours': ('map', '?Draw@chapter_art@render@@YAXPAVCUIPanel@@ABURECT@@@Z'),
        # and its portraits, likewise
        'portrait_ours': ('map', '?Covered@portrait_art@render@@YAXABURECT@@@Z'),
        # the portrait of who speaks, nobody here
        'speaker_ours': ('map', '?Draw@speaker_portrait@render@@YAXPAVCUIPanel@@ABURECT@@@Z'),
        'dither_orig': 0x4D3610,
        'dither_ours': ('map', '?RenderDither@CUIPanel@@QAEXABVCRect@@@Z'),
        'imm_orig': 0x7C3140,
        'imm_ours': ('map', '?sub_7C3140@CImm@@QAEXABVCRect@@V2@PAVCVidFont@@H@Z'),
        'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}
EMPTY = (0, 0, 0, 0)


def _empty(r):
    return r[0] >= r[2] or r[1] >= r[3]


def _intersect(a, b):
    r = (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
    return EMPTY if _empty(r) else r


def _union(a, b):
    if _empty(a) or _empty(b):
        return b if not _empty(b) else a if not _empty(a) else EMPTY
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    orig = side == 'orig'
    off = ctx['off'][side]
    area, warp_off, crit, imm = 0x9A, 0x10, 0x56, 0x1A8
    c = {'m_ptOrigin': 0xE, 'm_size': 0x16, 'm_rDirty': 0x22}
    if not orig:
        import layout
        o, pdb = layout.our_offsets, ctx['pdb']
        area, warp_off, crit = (o(pdb, 'CUIManager')[k][0]
                                for k in ('field_9A', 'm_pWarp', 'field_56'))
        imm = o(pdb, 'CChitin')['cImm'][0]
        c = {k: o(pdb, 'CUIControlBase')[k][0] for k in c}
    this, mgr, warp = blk_alloc(0x12A), blk_alloc(0xD0), blk_alloc(0x10)
    vt, critvt, chitin = blk_alloc(0x40), blk_alloc(0x20), blk_alloc(0x400)
    controls = [(blk_alloc(0x60), blk_alloc(0xC), blk_alloc(0x80)) for _ in inp['controls']]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x12A, [])
    uc = m.uc

    def rect(at):
        return struct.unpack('<4i', uc.mem_read(at, 16))

    def put(name, fmt, *v):
        m.set_this(off[name], struct.pack('<' + fmt, *v))

    base = STUB_PAGE + 0x400
    normalize, lock, unlock, need, draw, trip = (base + 0x20 * i for i in range(6))
    uc.mem_write(vt, struct.pack('<I', trip) * 0x10)
    uc.mem_write(vt + 0x10, struct.pack('<I', normalize))
    uc.mem_write(warp, struct.pack('<I', vt))
    uc.mem_write(mgr + warp_off, struct.pack('<I', warp))
    uc.mem_write(mgr + area, struct.pack('<4i', *inp['area']))
    # MFC has Lock/Unlock at +0xC/+0x14, compat at +4/+8
    uc.mem_write(mgr + crit, struct.pack('<I', critvt))
    uc.mem_write(critvt + (0xC if orig else 4), struct.pack('<I', lock))
    uc.mem_write(critvt + (0x14 if orig else 8), struct.pack('<I', unlock))
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    put('m_pManager', 'I', mgr)
    put('m_nID', 'I', 7)
    put('m_ptOrigin', '2i', *inp['origin'])
    put('m_size', '2i', *inp['size'])
    put('m_nRenderCount', 'H', inp['count'])
    put('m_bActive', 'I', inp['active'])
    put('m_rDirty', '4i', *inp['dirty'])
    put('m_bInactiveRender', 'I', inp['inactive'])
    put('m_bEnabled', 'I', inp['enabled'])
    put('m_rImeSuggestionsFrame', '4i', *inp['ime'])
    put('m_pImeSuggestionsFont', 'I', 0x5555)
    m.this_init = bytes(uc.mem_read(this, 0x12A))
    for i, ((ctl, node, cvt), (r, _need)) in enumerate(zip(controls, inp['controls'])):
        uc.mem_write(cvt, struct.pack('<I', trip) * 0x20)
        uc.mem_write(cvt + 0x64, struct.pack('<I', need))
        uc.mem_write(cvt + 0x58, struct.pack('<I', draw))
        uc.mem_write(ctl, struct.pack('<I', cvt))
        uc.mem_write(ctl + c['m_ptOrigin'], struct.pack('<2i', *r[:2]))
        uc.mem_write(ctl + c['m_size'], struct.pack('<2i', *r[2:]))
        uc.mem_write(ctl + c['m_rDirty'], struct.pack('<4i', 9, 9, 9, 9))
        uc.mem_write(node, struct.pack('<3I', controls[i + 1][1] if i + 1 < len(controls) else 0,
                                       controls[i - 1][1] if i else 0, ctl))
    if controls:
        uc.mem_write(this + off['m_lControls'] + 4,
                     struct.pack('<3I', controls[0][1], controls[-1][1], len(controls)))
    index = {ctl: i for i, (ctl, _n, _v) in enumerate(controls)}

    def norm(mach, a):
        # a full-screen layout moves the rectangle; the shift shows which use it
        r, (dx, dy) = rect(a[2]), inp['shift']
        uc.mem_write(a[2], struct.pack('<4i', r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy))
        return 0, [a[1], r]

    def code(name, addr, nargs, action, conv='thiscall'):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': conv, 'nargs': nargs,
                    'pop': 4 * nargs if conv == 'thiscall' else 0, 'action': action})

    code('CWarp::NormalizePanelRect', normalize, 2, norm)
    code('Lock', lock, 1, lambda mach, a: (1, [a[1]]))
    code('Unlock', unlock, 0, lambda mach, a: (1, []))
    code('NeedRender', need, 0, lambda mach, a: (inp['controls'][index[a[0]]][1], [index[a[0]]]))
    code('Control::Render', draw, 1,
         lambda mach, a: (1, [index[a[0]], a[1], rect(a[0] + c['m_rDirty'])]))
    code('CVidMosaic::Render', addrs['mosaic_' + side], 7, lambda mach, a: (
        1, [a[0] - this - off['m_mosBackground'], *a[1:4], rect(a[4]), rect(a[5]), a[6], a[7]]))
    code('CUIPanel::RenderDither', addrs['dither_' + side], 1,
         lambda mach, a: (0, [mach._norm(a[0]), rect(a[1])]))
    # the second rectangle goes by value
    code('CImm::sub_7C3140', addrs['imm_' + side], 7, lambda mach, a: (
        0, [a[0] - chitin - imm, rect(a[1]),
            struct.unpack('<4i', struct.pack('<4I', *a[2:6])), a[6], a[7]]))
    m.add_stub({'name': 'another vtable slot', 'kind': 'code', 'addr': trip, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'noreturn': True})
    if not orig:
        code('RenderBorderMosaic', addrs['border_ours'], 6, lambda mach, a: (0, None), 'cdecl')
        code('ChapterArtDraw', addrs['chapter_art_ours'], 2, lambda mach, a: (0, None), 'cdecl')
        code('PortraitCovered', addrs['portrait_ours'], 1, lambda mach, a: (0, None), 'cdecl')
        code('SpeakerPortraitDraw', addrs['speaker_ours'], 2, lambda mach, a: (0, None), 'cdecl')
        return m

    def user32(name, nargs, action):
        def run(mach, a):
            out = action(a)
            if isinstance(out, tuple):
                uc.mem_write(a[0], struct.pack('<4i', *out))
                return int(not _empty(out)), None
            return int(out), None
        m.add_stub({'name': name, 'kind': 'iat', 'addr': addrs[name + '_orig'], 'conv': 'cdecl',
                    'nargs': nargs, 'pop': 4 * nargs, 'action': run})

    def offset(a):
        r, (dx, dy) = rect(a[0]), struct.unpack('<2i', struct.pack('<2I', *a[1:3]))
        return r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy

    user32('IsRectEmpty', 1, lambda a: _empty(rect(a[0])))
    user32('SetRectEmpty', 1, lambda a: EMPTY)
    user32('OffsetRect', 3, offset)
    user32('IntersectRect', 3, lambda a: _intersect(rect(a[1]), rect(a[2])))
    user32('UnionRect', 3, lambda a: _union(rect(a[1]), rect(a[2])))
    return m


# controls: ((x, y, w, h) in the panel, NeedRender)
_CTL = (((10, 10, 50, 20), 0), ((100, 100, 40, 40), 1), ((250, 150, 100, 100), 0))
SETS = {k: dict(dict(active=1, inactive=0, enabled=1, origin=(20, 30), size=(300, 200), count=0,
                     dirty=EMPTY, area=EMPTY, ime=EMPTY, shift=(0, 0), controls=()), **v)
        for k, v in {
    'inactive': dict(active=0, count=3, dirty=(0, 0, 300, 200)),
    'inactive-drawn': dict(active=0, inactive=1, count=3, dirty=(0, 0, 300, 200)),
    'clean': dict(controls=(((10, 10, 50, 20), 0),)),
    'dirty': dict(count=2, dirty=(0, 0, 300, 200), controls=_CTL),
    'dirty-part': dict(count=1, dirty=(5, 5, 60, 40), controls=_CTL),
    'dirty-count-0': dict(count=0, dirty=(5, 5, 60, 40), controls=(((10, 10, 50, 20), 0),)),
    'count-only': dict(count=1),
    'cursor': dict(area=(25, 35, 70, 60), controls=(((10, 10, 50, 20), 0),)),
    'cursor-outside': dict(area=(500, 500, 540, 540)),
    'cursor-and-dirty': dict(area=(200, 150, 240, 190), count=2, dirty=(5, 5, 60, 40),
                             controls=_CTL),
    'cursor-clipped': dict(area=(0, 0, 40, 45)),
    'control-asks': dict(controls=_CTL),
    'controls-ask': dict(controls=tuple((r, 1) for r, _n in _CTL)),
    'control-empty': dict(controls=(((10, 10, 0, 20), 1),)),
    'shifted': dict(shift=(3, -4), area=(25, 35, 70, 60), controls=_CTL),
    'disabled': dict(enabled=0, count=1, dirty=(0, 0, 300, 200)),
    'disabled-clean': dict(enabled=0, ime=(30, 40, 90, 60)),
    'ime': dict(ime=(30, 40, 90, 60)),
    'ime-wide': dict(ime=(0, 0, 900, 45), count=1, dirty=(0, 0, 10, 10)),
    'ime-outside': dict(ime=(900, 900, 950, 950)),
}.items()}

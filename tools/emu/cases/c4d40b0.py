"""0x4D40B0 CUIManager::OnMouseMove(CPoint pt) -> void.

Exe: ClearTooltip's work inline (0x4D40BA..0x4D40F5).  Then the focused
control gets the point in its panel's coordinates unless the capture is the
keyboard's (2, 0x4D4103) and nothing else happens; otherwise, unless hidden,
every panel from the head that asks for moves (+0x109) and holds the global
pointer in its normalized rectangle gets the point (0x4D41AE).

Fixture: a real panel list; NormalizePanelRect shifts the rectangle and
records it; the control and CUIPanel::OnMouseMove record the point they get.
"""
import struct

CASE = {
    'name': 'CUIManager::OnMouseMove',
    'short': 'CUIManager::OnMouseMove',
    'exe': 0x4D40B0,
    'ours': ('map', '?OnMouseMove@CUIManager@@QAEXVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bHidden', 'm_pFocusedControl', 'field_1C', 'm_nCaptureType', 'field_76',
                'm_lPanels'),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ptin_orig': 0x8474F8,
        'move_orig': 0x4D2F40,
        'move_ours': ('map', '?OnMouseMove@CUIPanel@@QAEXABVCPoint@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    orig = side == 'orig'
    off = ctx['off'][side]
    game_off, cursor_off, temp, tip = 0x1C54, 0x1C50, 0x1BA1, 0xA02
    if not orig:
        import layout
        o, pdb = layout.our_offsets, ctx['pdb']
        game_off, cursor_off = (o(pdb, 'CBaldurChitin')[k][0]
                                for k in ('m_pObjectGame', 'm_pObjectCursor'))
        temp = o(pdb, 'CInfGame')['m_tempCursor'][0]
        tip = o(pdb, 'CInfCursor')['field_A02'][0]
        p = {k: o(pdb, 'CUIPanel')[k][0]
             for k in ('m_pManager', 'm_nID', 'm_ptOrigin', 'm_size', 'm_bNeedMouseMove')}
        point = o(pdb, 'CChitin')['m_ptPointer'][0]
        warp_off = o(pdb, 'CUIManager')['m_pWarp'][0]
        owner_off = o(pdb, 'CUIControlBase')['m_pPanel'][0]
    else:
        p = {'m_pManager': 0, 'm_nID': 0x20, 'm_ptOrigin': 0x24, 'm_size': 0x34,
             'm_bNeedMouseMove': 0x109}
        point, warp_off, owner_off = 0x1906, 0x10, 6
    this, chitin = blk_alloc(0xCA), blk_alloc(0x2000)
    game, cursor = blk_alloc(temp + 4), blk_alloc(tip + 4)
    shown, vt, pt = blk_alloc(0x60), blk_alloc(0x80), blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xCA,
                [('pt.x', pt, 4, 'val'), ('pt.y', pt + 4, 4, 'val')])
    uc = m.uc
    uc.mem_write(pt, struct.pack('<2i', *inp['pt']))
    reset, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    uc.mem_write(vt, struct.pack('<I', trip) * 0x20)
    uc.mem_write(vt + 0x40, struct.pack('<I', reset))
    uc.mem_write(shown, struct.pack('<I', vt))
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    uc.mem_write(chitin + game_off, struct.pack('<I', game))
    uc.mem_write(chitin + cursor_off, struct.pack('<I', cursor))
    uc.mem_write(cursor + tip, struct.pack('<I', shown if inp['tip'] else 0))
    uc.mem_write(game + temp, bytes([inp['cursor']]))
    m.set_this(off['field_1C'], struct.pack('<i', 33))
    m.set_this(off['field_76'], struct.pack('<i', 1))
    m.add_stub({'name': 'ResetToolTip', 'kind': 'code', 'addr': reset, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': lambda mach, a: (0, [a[0] - shown])})
    m.add_stub({'name': 'another vtable slot', 'kind': 'code', 'addr': trip,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'noreturn': True})
    m.at_end.append(lambda: ['tip', struct.unpack('<I', uc.mem_read(cursor + tip, 4))[0] != 0])
    m.at_end.append(lambda: ['m_tempCursor', uc.mem_read(game + temp, 1)[0]])
    warp, owner, ctl = blk_alloc(0x10), blk_alloc(0x20), blk_alloc(0x60)
    wvt, cvt = blk_alloc(0x40), blk_alloc(0x80)
    panels = [(blk_alloc(0x12A), blk_alloc(0xC)) for _ in inp['panels']]
    normalize, ctl_move = STUB_PAGE + 0x480, STUB_PAGE + 0x4C0
    uc.mem_write(wvt, struct.pack('<I', trip) * 0x10)
    uc.mem_write(wvt + 0x10, struct.pack('<I', normalize))
    uc.mem_write(cvt, struct.pack('<I', trip) * 0x20)
    uc.mem_write(cvt + 0x14, struct.pack('<I', ctl_move))
    uc.mem_write(warp, struct.pack('<I', wvt))
    uc.mem_write(owner + warp_off, struct.pack('<I', warp))
    uc.mem_write(ctl, struct.pack('<I', cvt))
    uc.mem_write(chitin + point, struct.pack('<2i', *inp['pointer']))
    for i, ((panel, node), (wants, rect)) in enumerate(zip(panels, inp['panels'])):
        uc.mem_write(panel + p['m_pManager'], struct.pack('<I', owner))
        uc.mem_write(panel + p['m_nID'], struct.pack('<I', 40 + i))
        uc.mem_write(panel + p['m_ptOrigin'], struct.pack('<2i', *rect[:2]))
        uc.mem_write(panel + p['m_size'], struct.pack('<2i', *rect[2:]))
        uc.mem_write(panel + p['m_bNeedMouseMove'], bytes([wants]))
        uc.mem_write(node, struct.pack('<3I', panels[i + 1][1] if i + 1 < len(panels) else 0,
                                       panels[i - 1][1] if i else 0, panel))
    if panels:
        uc.mem_write(this + off['m_lPanels'] + 4,
                     struct.pack('<3I', panels[0][1], panels[-1][1], len(panels)))
        uc.mem_write(ctl + owner_off, struct.pack('<I', panels[0][0]))
    m.set_this(off['m_bHidden'], struct.pack('<I', inp['hidden']))
    if inp['capture'] is not None:
        m.set_this(off['m_pFocusedControl'], struct.pack('<I', ctl))
    m.set_this(off['m_nCaptureType'], bytes([inp['capture'] or 0]))
    known = [panel for panel, _node in panels]

    def pair(at):
        return struct.unpack('<2i', uc.mem_read(at, 8))

    def norm(mach, a):
        r = struct.unpack('<4i', uc.mem_read(a[2], 16))
        dx = inp['shift']
        uc.mem_write(a[2], struct.pack('<4i', r[0] + dx, r[1], r[2] + dx, r[3]))
        return 0, [a[1], r]

    def in_rect(mach, a):
        # ours has this inline
        r = struct.unpack('<4i', uc.mem_read(a[0], 16))
        x, y = struct.unpack('<2i', struct.pack('<2I', *a[1:3]))
        return int(r[0] <= x < r[2] and r[1] <= y < r[3]), None

    m.add_stub({'name': 'CWarp::NormalizePanelRect', 'kind': 'code', 'addr': normalize,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': norm})
    m.add_stub({'name': 'Control::OnMouseMove', 'kind': 'code', 'addr': ctl_move,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': lambda mach, a: (0, [a[0] - ctl, a[1], a[2]])})
    m.add_stub({'name': 'CUIPanel::OnMouseMove', 'kind': 'code', 'addr': addrs['move_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': lambda mach, a: (0, [known.index(a[0]), pair(a[1])])})
    if orig:
        m.add_stub({'name': 'PtInRect', 'kind': 'iat', 'addr': addrs['ptin_orig'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 12, 'action': in_rect})
    return m


_A, _B, _DEAF = (1, (10, 20, 100, 80)), (1, (60, 20, 100, 80)), (0, (0, 0, 500, 500))
SETS = {k: dict(dict(tip=0, cursor=4, hidden=0, capture=None, shift=0, pointer=(70, 40),
                     pt=(71, 42), panels=(_A, _B, _DEAF)), **v)
        for k, v in {
    'both': dict(),
    'tooltip': dict(tip=1, cursor=101),
    'first-only': dict(pointer=(20, 40)),
    'outside': dict(pointer=(400, 400)),
    'edges': dict(pointer=(110, 99)),
    'shifted': dict(shift=-60),
    'hidden': dict(hidden=1),
    'no-panels': dict(panels=()),
    'capture-left': dict(capture=0),
    'capture-right': dict(capture=1),
    'capture-left-hidden': dict(capture=0, hidden=1, tip=1, cursor=101),
    'capture-keyboard': dict(capture=2),
    'capture-keyboard-hidden': dict(capture=2, hidden=1),
    'capture-negative': dict(capture=0, pt=(-5, 3)),
}.items()}

"""0x4D3F00 CUIManager::TimerAsynchronousUpdate() -> void.

Exe: nothing unless initialized (+4), enabled (+0x18) and not hidden
(0x4D3F28, [this] == 0; ours lacked this gate until this case, so a hidden
interface kept updating its panels and counting toward a tooltip).  Then every
panel from the head: one that asks for it (+0x108) is updated; any other only
when tooltips are on (the option is not INT_MAX, or field_76 is set) and the
pointer is in its normalized rectangle.  The last update's result against
field_32 decides whether the tooltip count (field_1C) starts (0x4D3FDA).

Fixture: panels in a real list, the warp's NormalizePanelRect moves the
rectangle as scripted and records it, and CUIPanel::TimerAsynchronousUpdate
(0x4D2B90, its own case) is stubbed with a per-panel result.  The manager's
fields are compared after the run.
"""
import struct

CASE = {
    'name': 'CUIManager::TimerAsynchronousUpdate',
    'short': 'CUIManager::TimerAsynchronousUpdate',
    'exe': 0x4D3F00,
    'ours': ('map', '?TimerAsynchronousUpdate@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bHidden', 'm_bInitialized', 'field_18', 'field_1C', 'field_2D', 'field_32',
                'field_76', 'm_lPanels'),
    'field_mapped': False,
    'extra': {
        'ptin_orig': 0x8474F8,
        # ours statically links user32: the inlined CRect::PtInRect wrapper
        # calls through __imp__PtInRect@12 (iwd2r.map 0x1115770), so the stub
        # must exist on both sides (cf. c692290-style import-pointer rows).
        'ptin_ours': ('map', '__imp__PtInRect@12'),
        'update_orig': 0x4D2B90,
        'update_ours': ('map', '?TimerAsynchronousUpdate@CUIPanel@@QAEIXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    orig = side == 'orig'
    game_off, tip, point = 0x1C54, 0x442A, 0x1906
    p = {'m_pManager': 0, 'm_nID': 0x20, 'm_ptOrigin': 0x24, 'm_size': 0x34,
         'm_bNeedAsyncUpdate': 0x108}
    warp_off = 0x10
    if not orig:
        import layout
        o, pdb = layout.our_offsets, ctx['pdb']
        game_off = o(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        tip = o(pdb, 'CInfGame')['m_cOptions'][0] + o(pdb, 'CGameOptions')['m_nTooltips'][0]
        point = o(pdb, 'CChitin')['m_ptPointer'][0]
        p = {k: o(pdb, 'CUIPanel')[k][0] for k in p}
        warp_off = o(pdb, 'CUIManager')['m_pWarp'][0]
    this, warp, vt = blk_alloc(0xCA), blk_alloc(0x10), blk_alloc(0x40)
    # the panels point at a second manager, whose warp is the one to ask
    owner = blk_alloc(0x20)
    chitin, game = blk_alloc(game_off + 4), blk_alloc(tip + 4)
    panels = [(blk_alloc(0x12A), blk_alloc(0xC)) for _ in inp['panels']]
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xCA, [])
    uc = m.uc
    normalize, trip = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    uc.mem_write(vt, struct.pack('<I', trip) * 0x10)
    uc.mem_write(vt + 0x10, struct.pack('<I', normalize))
    uc.mem_write(warp, struct.pack('<I', vt))
    uc.mem_write(owner + warp_off, struct.pack('<I', warp))
    uc.mem_write(chitin + game_off, struct.pack('<I', game))
    uc.mem_write(chitin + point, struct.pack('<2i', *inp['pointer']))
    uc.mem_write(game + tip, struct.pack('<I', inp['tooltips']))
    uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    for name, key in (('m_bHidden', 'hidden'), ('m_bInitialized', 'init'), ('field_18', 'on'),
                      ('field_1C', 'count'), ('field_32', 'last'), ('field_76', 'force')):
        m.set_this(off[name], struct.pack('<i', inp[key]))
    m.set_this(off['field_2D'], bytes([inp['counting']]))
    for i, ((panel, node), (always, rect, _ret)) in enumerate(zip(panels, inp['panels'])):
        uc.mem_write(panel + p['m_pManager'], struct.pack('<I', owner))
        uc.mem_write(panel + p['m_nID'], struct.pack('<I', 40 + i))
        uc.mem_write(panel + p['m_ptOrigin'], struct.pack('<2i', *rect[:2]))
        uc.mem_write(panel + p['m_size'], struct.pack('<2i', *rect[2:]))
        uc.mem_write(panel + p['m_bNeedAsyncUpdate'], bytes([always]))
        uc.mem_write(node, struct.pack('<3I', panels[i + 1][1] if i + 1 < len(panels) else 0,
                                       panels[i - 1][1] if i else 0, panel))
    if panels:
        uc.mem_write(this + off['m_lPanels'] + 4,
                     struct.pack('<3I', panels[0][1], panels[-1][1], len(panels)))
    addrs_of = [panel for panel, _node in panels]

    def norm(mach, a):
        r = struct.unpack('<4i', uc.mem_read(a[2], 16))
        dx, dy = inp['shift']
        uc.mem_write(a[2], struct.pack('<4i', r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy))
        return 0, [a[1], r]

    def update(mach, a):
        i = addrs_of.index(a[0])
        return inp['panels'][i][2], [i]

    def in_rect(mach, a):
        # ours has this inline
        r = struct.unpack('<4i', uc.mem_read(a[0], 16))
        x, y = struct.unpack('<2i', struct.pack('<2I', *a[1:3]))
        return int(r[0] <= x < r[2] and r[1] <= y < r[3]), None

    m.add_stub({'name': 'CWarp::NormalizePanelRect', 'kind': 'code', 'addr': normalize,
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': norm})
    m.add_stub({'name': 'another warp slot', 'kind': 'code', 'addr': trip, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'noreturn': True})
    m.add_stub({'name': 'CUIPanel::TimerAsynchronousUpdate', 'kind': 'code',
                'addr': addrs['update_' + side], 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'action': update})
    if orig:
        m.add_stub({'name': 'PtInRect', 'kind': 'iat', 'addr': addrs['ptin_orig'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 12, 'action': in_rect})
    else:
        m.add_stub({'name': 'PtInRect', 'kind': 'iat', 'addr': addrs['ptin_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 12, 'action': in_rect})
    return m


_OFF = 0x7FFFFFFF
# (m_bNeedAsyncUpdate, (x, y, w, h), result)
_IN, _OUT, _ALWAYS = (0, (0, 0, 100, 80), 5), (0, (200, 0, 50, 50), 6), (1, (300, 0, 5, 5), 7)
SETS = {k: dict(dict(hidden=0, init=1, on=1, count=10, last=-1, force=0, counting=0, tooltips=60,
                     pointer=(50, 40), shift=(0, 0), panels=(_IN, _OUT, _ALWAYS)), **v)
        for k, v in {
    'plain': dict(),
    'hidden': dict(hidden=1),
    'hidden-counting': dict(hidden=1, counting=1),
    'not-initialized': dict(init=0),
    'off': dict(on=0),
    'no-panels': dict(panels=()),
    'no-panels-counting': dict(panels=(), counting=1),
    'tooltips-off': dict(tooltips=_OFF),
    'tooltips-off-forced': dict(tooltips=_OFF, force=1),
    'tooltips-off-one': dict(tooltips=_OFF, panels=(_IN,)),
    'same-result': dict(last=7),
    'same-result-counting': dict(last=7, counting=1),
    'pointer-out': dict(pointer=(150, 40), panels=(_IN, _OUT)),
    'right-edge': dict(pointer=(100, 40), panels=(_IN,)),
    'left-edge': dict(pointer=(0, 0), panels=(_IN,)),
    'normalized-away': dict(shift=(60, 0), panels=(_IN,)),
    'normalized-into': dict(shift=(-190, 0), panels=(_OUT,)),
    'last-wins': dict(panels=(_ALWAYS, _IN), last=5),
}.items()}

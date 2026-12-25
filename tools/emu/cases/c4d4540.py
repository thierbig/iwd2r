"""0x4D4540 CUIManager::Render() -> void.

Exe: takes the critical section at +0x36 through a CSingleLock, renders every
panel from the head (CUIPanel::Render, 0x4D3100) when initialized, enabled and
not hidden, and unlocks once.  Lock and unlock are recorded in order with the
panels, so a panel drawn outside the lock or a second unlock differs.
"""
import struct

CASE = {
    'name': 'CUIManager::Render',
    'short': 'CUIManager::Render',
    'exe': 0x4D4540,
    'ours': ('map', '?Render@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bHidden', 'm_bInitialized', 'field_18', 'm_lPanels'),
    'field_mapped': False,
    'extra': {
        'render_orig': 0x4D3100,
        'render_ours': ('map', '?Render@CUIPanel@@QAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    orig = side == 'orig'
    off = ctx['off'][side]
    crit = 0x36
    if not orig:
        import layout
        crit = layout.our_offsets(ctx['pdb'], 'CUIManager')['field_36'][0]
    this, vt = blk_alloc(0xCA), blk_alloc(0x20)
    panels = [(blk_alloc(0x12A), blk_alloc(0xC)) for _ in range(inp['panels'])]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xCA, [])
    uc = m.uc
    lock, unlock = STUB_PAGE + 0x400, STUB_PAGE + 0x440
    # MFC has Lock/Unlock at +0xC/+0x14, compat at +4/+8
    uc.mem_write(vt + (0xC if orig else 4), struct.pack('<I', lock))
    uc.mem_write(vt + (0x14 if orig else 8), struct.pack('<I', unlock))
    m.set_this(crit, struct.pack('<I', vt))
    for i, (panel, node) in enumerate(panels):
        uc.mem_write(node, struct.pack('<3I', panels[i + 1][1] if i + 1 < len(panels) else 0,
                                       panels[i - 1][1] if i else 0, panel))
    if panels:
        uc.mem_write(this + off['m_lPanels'] + 4,
                     struct.pack('<3I', panels[0][1], panels[-1][1], len(panels)))
    for name, key in (('m_bHidden', 'hidden'), ('m_bInitialized', 'init'), ('field_18', 'on')):
        m.set_this(off[name], struct.pack('<I', inp[key]))
    known = [panel for panel, _node in panels]
    for name, addr, nargs, action in (
            ('Lock', lock, 1, lambda mach, a: (1, [a[1]])),
            ('Unlock', unlock, 0, lambda mach, a: (1, [])),
            ('CUIPanel::Render', addrs['render_' + side], 0,
             lambda mach, a: (0, [known.index(a[0])]))):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addr, 'conv': 'thiscall',
                    'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    return m


SETS = {k: dict(dict(hidden=0, init=1, on=1, panels=3), **v) for k, v in {
    'three': dict(),
    'one': dict(panels=1),
    'none': dict(panels=0),
    'hidden': dict(hidden=1),
    'not-initialized': dict(init=0),
    'off': dict(on=0),
}.items()}

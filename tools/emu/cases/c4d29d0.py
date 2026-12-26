"""0x4D29D0 CUIPanel::SetEnabled(BOOL bEnabled) -- re-enable/disable the
panel, fan both flags out to every control, and refresh the manager's
focus-claim flag.

Exe listing (0x4D29D0, 53 instrs, end 0x4D2A54): gate `cmp
[edi+0x10e],ebp / je 0x4d2a3c` (m_bEnabled vs arg); body stores
[edi+0x10e]=ebp AND [edi+0xf4]=ebp -- CUIPanel::SetActive is INLINED
gate-less (store + control walk); loop1 vcalls [vptr+4] (slot 0004
CUIControlBase::SetActive) with ebp; `sete bl` from the re-read
[edi+0x10e] stores bl to [edi+0x10a] -- CUIPanel::SetInactiveRender
inlined; loop2 vcalls [vptr+0x60] (slot 0060 SetInactiveRender) with bl;
`push 0 / call 0x4d3810` CUIPanel::InvalidateRect(NULL). Tail (BOTH
paths, outside the changed-gate): `test ebp,ebp / je 0x4d2a4f` then
`mov ecx,[edi]` (m_pManager at panel+0), `mov al,[edi+0x3c]` (m_wFlags
low byte), `not al / and eax,1 / mov [ecx+0x2e],eax` -- manager
field_2E = (m_wFlags & 1) == 0. ret 4.

Ours (src/CUIPanel.cpp SetEnabled) has NOTE: Uninline on SetActive and
SetInactiveRender -- ours calls them OUT-OF-LINE (real sub-calls execute
unrecorded; their stores/vcalls still land in the lanes) while the exe
inlined them: same stores, same walk, same vcall slots, so the compared
lanes agree. Both sides' CUIPanel::InvalidateRect are STUBBED (internals
out of scope for this row). Control fake vtable slots +4 and +0x60 both
point at SHARED vstubs (c405e00 pattern) so [ctrl] -> vcall resolves to
identical planted addresses. Panel offsets resolve live from the build
PDB ours-side (m_pManager, m_lControls, m_bActive, m_bEnabled,
m_bInactiveRender); CUIManager field_2E likewise; exe side uses the
frozen listing literals. Sets cover enable-from-disabled, disable-from-
enabled (tail skipped), both no-op gates (tail still runs when b!=0),
wFlags bit0 set on enable (field_2E=0), and a two-control disable.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::SetEnabled',
    'short': 'CUIPanel::SetEnabled',
    'exe': 0x4D29D0,
    'ours': '?SetEnabled@CUIPanel@@QAEXH@Z',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'extra': {
        'inv_orig': 0x4D3810,
        'inv_ours': ('map', '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    b = inp['b']
    ena = inp['ena']
    wf = inp['wf']
    ids = inp['ids']
    mgr = blk_alloc(0x100)
    this = blk_alloc(0x118)
    vt = blk_alloc(0x100)
    nodes = [blk_alloc(12) for _ in ids]
    ctrls = [blk_alloc(0x40) for _ in ids]
    barg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118,
                [('b', barg, 4, 'val')])
    m.uc.mem_write(barg, struct.pack('<I', b))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pnl = layout.our_offsets(pdb, 'CUIPanel')
        mgr_off = pnl['m_pManager'][0]
        head_off = pnl['m_lControls'][0] + 4
        act_off = pnl['m_bActive'][0]
        ena_off = pnl['m_bEnabled'][0]
        iact_off = pnl['m_bInactiveRender'][0]
        wf_off = pnl['m_wFlags'][0]
        f2e_off = layout.our_offsets(pdb, 'CUIManager')['field_2E'][0]
    else:
        mgr_off, head_off = 0, 8
        act_off, ena_off, iact_off, wf_off = 0xF4, 0x10E, 0x10A, 0x3C
        f2e_off = 0x2E

    # fake control vtable: slot +4 = SetActive, slot +0x60 =
    # SetInactiveRender; both slots are SHARED vstubs so both sides
    # dispatch to identical planted addresses.
    m.uc.mem_write(vt + 0x04, struct.pack('<I', STUB_PAGE + 0x04))
    m.uc.mem_write(vt + 0x60, struct.pack('<I', STUB_PAGE + 0x60))
    chain = nodes + [0]
    for i, (node, ctrl) in enumerate(zip(nodes, ctrls)):
        m.uc.mem_write(ctrl, struct.pack('<I', vt))
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0, ctrl))
    m.uc.mem_write(this + mgr_off, struct.pack('<I', mgr))
    m.uc.mem_write(this + head_off,
                   struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + act_off, struct.pack('<I', 0))
    m.uc.mem_write(this + ena_off, struct.pack('<I', ena))
    m.uc.mem_write(this + iact_off, struct.pack('<I', 0))
    m.uc.mem_write(this + wf_off, struct.pack('<H', wf))
    m.uc.mem_write(mgr + f2e_off, struct.pack('<I', 0))

    m.add_stub({'name': 'CUIControlBase::SetActive',
                'kind': 'code', 'addr': STUB_PAGE + 0x04,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CUIControlBase::SetInactiveRender',
                'kind': 'code', 'addr': STUB_PAGE + 0x60,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    inv = addrs['inv_orig'] if side != 'ours' else addrs['inv_ours']
    m.add_stub({'name': 'CUIPanel::InvalidateRect',
                'kind': 'code', 'addr': inv,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    return m


SETS = {
    # enable from disabled: body runs, tail writes field_2E=1
    'enable-from-disabled': dict(b=1, ena=0, wf=0, ids=[7]),
    # disable from enabled: body runs, tail SKIPPED (b==0)
    'disable-from-enabled': dict(b=0, ena=1, wf=1, ids=[7]),
    # already enabled: gate equal, body skipped, tail still writes
    'already-enabled-noop': dict(b=1, ena=1, wf=0, ids=[7]),
    # already disabled: gate equal AND tail skipped -- nothing happens
    'already-disabled-noop': dict(b=0, ena=0, wf=1, ids=[7]),
    # enable with m_wFlags bit0 set: field_2E must be 0
    'enable-wflags-bit0': dict(b=1, ena=0, wf=1, ids=[7]),
    # two controls, disable path: walk order and both args per control
    'two-ctrls-disable': dict(b=0, ena=1, wf=0, ids=[1, 2]),
}

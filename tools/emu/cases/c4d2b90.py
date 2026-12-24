"""0x4D2B90 CUIPanel::TimerAsynchronousUpdate() -- walk the control
list; for each control either run the tooltip-ish active update
(vcall TRUE + capture m_nID) or the async-update path (vcall
IsOver(pt) when m_bNeedAsyncUpdate); return the last hit control ID
or -1.

Exe listing (annotate 0x4D2B90, 95 instrs, end 0x4d2c9c): entry gate
[panel+0xf4] m_bActive or [panel+0x10a] m_bInactiveRender, else
return -1.  pt = [chitin+0x1906/0x190a] m_ptPointer - [panel+0x24/
0x28] m_ptOrigin.  Per node (esi = [node+8] control):

  0x4d2bf0  mov eax,[ebp+0xf4]   ; PANEL m_bActive re-tested IN the loop
  0x4d2bfc  je 0x4d2c4c          ; -> async path
  tooltips gate: [chitin+0x1c54] m_pObjectGame, cmp [objgame+0x442a]
  (m_nTooltips) vs 0x7fffffff, else [mgr+0x76] field_76
  IsOver inlined vs [ctrl+0xe/0x12/0x16/0x1a]; hit -> push 1, vcall
  [vt+0x30], nID = [ctrl+0xa]
  async path: [ctrl+0x1f] m_bNeedAsyncUpdate, inline IsOver ->
  vcall [vt+0x30] with bInside (0/1).  No other calls in the function.

Ours (0x8176b0 disasm) is structurally identical everywhere EXCEPT
the in-loop gate at 0x817707: `cmp BYTE PTR [esi+0x1e],0` reads the
CONTROL's m_bActive byte where the exe re-reads the PANEL's m_bActive
dword at [ebp+0xf4] -- the active/async branch choice must not depend
on the control (a control's own m_bActive is unrelated to whether the
PANEL is active; an inactive-render panel must not run active
updates).  The tooltip chain also differs in shape only (exe inlines
the m_pObjectGame/m_nTooltips reads; ours calls real GetObjectGame +
GetOptions then reads [opts+0x40]) -- stubbed inline_ok both, real
calls are unrecorded either way.

FINDING (fixed in this row): src/CUIPanel.cpp tested
`pControl->m_bActive` where the exe tests the panel's own m_bActive.
Sets expose both directions (panel-inactive/ctrl-active and
panel-active/ctrl-inactive DIFF pre-fix on ret and/or the vcall arg),
plus agreement sets for the tooltip gate arms, IsOver in/out, the
m_bNeedAsyncUpdate skip, multi-control order and the entry gate.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::TimerAsynchronousUpdate',
    'short': 'CUIPanel::TimerAsynchronousUpdate',
    'exe': 0x4D2B90,
    'ours': '?TimerAsynchronousUpdate@CUIPanel@@QAEIXZ',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'objgame_orig': 0x1C54,  # exe chitin+0x1C54 -> m_pObjectGame
        'tt_orig': 0x442A,       # exe objgame+0x442A -> m_nTooltips
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getopts_ours': ('map', '?GetOptions@CInfGame@@QAEPAVCGameOptions@@XZ'),
    },
    'returns': 'u32',
}

ORIGIN = (100, 80)          # panel m_ptOrigin, fixed across sets
IN_PT = (310, 240)          # inside rect (200,150,50,40)
OUT_PT = (1099, 1079)       # outside every planted rect


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    gbc = blk_alloc(0x2000)      # CChitin/CBaldurChitin (fields < 0x1c58)
    objgame = blk_alloc(0x4500)  # CInfGame (exe embeds options at +0x442a)
    opts = blk_alloc(0x100)     # ours' separate CGameOptions
    mgr = blk_alloc(0x100)
    this = blk_alloc(0x118)
    vt = blk_alloc(0x100)
    ctrls = [blk_alloc(0x40) for _ in inp['ctrls']]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pnl = layout.our_offsets(pdb, 'CUIPanel')
        mgr_off = pnl['m_pManager'][0]
        lst_off = pnl['m_lControls'][0]
        org_off = pnl['m_ptOrigin'][0]
        act_off = pnl['m_bActive'][0]
        iact_off = pnl['m_bInactiveRender'][0]
        ctl = layout.our_offsets(pdb, 'CUIControlBase')
        id_off = ctl['m_nID'][0]
        corg_off = ctl['m_ptOrigin'][0]
        csize_off = ctl['m_size'][0]
        cact_off = ctl['m_bActive'][0]
        need_off = ctl['m_bNeedAsyncUpdate'][0]
        ptr_off = layout.our_offsets(pdb, 'CChitin')['m_ptPointer'][0]
        og_off = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        mcoff = layout.our_offsets(pdb, 'CInfGame')['m_cOptions'][0]
        ttoff = layout.our_offsets(pdb, 'CGameOptions')['m_nTooltips'][0]
        f76_off = layout.our_offsets(pdb, 'CUIManager')['field_76'][0]
        head_off, tail_off, count_off = lst_off + 4, lst_off + 8, lst_off + 0xC
        tt_cell, tt_base = ttoff, opts       # opts+0x40 via GetOptions()
    else:
        mgr_off, lst_off = 0x0, 0x4
        head_off, tail_off, count_off = 0x8, 0xC, 0x10
        org_off, act_off, iact_off = 0x24, 0xF4, 0x10A
        id_off, corg_off, csize_off = 0xA, 0xE, 0x16
        cact_off, need_off = 0x1E, 0x1F
        ptr_off, og_off = 0x1906, 0x1C54
        mcoff = 0                            # options embedded: no ptr store
        ttoff = 0x442A                       # exe m_nTooltips objgame+0x442a
        f76_off = 0x76
        tt_cell, tt_base = ttoff, objgame    # inline read objgame+0x442a

    # shared plumbing: global chitin pointer, m_ptPointer, panel fields,
    # manager field_76, tooltips value (exe: objgame+0x442a; ours:
    # opts+tooltips_off reached through the real GetOptions)
    gbc_slot = addrs['gbc_ours'] if side == 'ours' else addrs['gbc_orig']
    m.uc.mem_write(gbc_slot, struct.pack('<I', gbc))
    m.uc.mem_write(gbc + ptr_off, struct.pack('<ii', inp['px'], inp['py']))
    m.uc.mem_write(gbc + og_off, struct.pack('<I', objgame))
    if side == 'ours':
        # ours' real GetOptions reads &m_cOptions out of the CInfGame
        m.uc.mem_write(objgame + mcoff, struct.pack('<I', opts))
    m.uc.mem_write(tt_base + tt_cell, struct.pack('<i', inp['tt']))
    m.uc.mem_write(mgr + f76_off, struct.pack('<I', inp['f76']))
    m.uc.mem_write(this + mgr_off, struct.pack('<I', mgr))
    m.uc.mem_write(this + org_off, struct.pack('<ii', *ORIGIN))
    m.uc.mem_write(this + act_off, struct.pack('<I', inp['pa']))
    m.uc.mem_write(this + iact_off, struct.pack('<I', inp['pir']))
    m.uc.mem_write(this + head_off,
                   struct.pack('<I', 0))     # list unused by this function
    m.uc.mem_write(this + tail_off, struct.pack('<I', 0))
    m.uc.mem_write(this + count_off, struct.pack('<I', 0))

    # controls: vtable + id + rect + the two flag bytes; the list wiring
    # itself is not walked by this function (GetNext is inlined over the
    # static list head in both images -- we plant the list anyway so the
    # loop shape matches)
    nodes = [blk_alloc(12) for _ in ctrls]
    chain = nodes + [0]
    for i, (ctrl, spec) in enumerate(zip(ctrls, inp['ctrls'])):
        cid, x, y, w, h, cact, need = spec
        m.uc.mem_write(ctrl, struct.pack('<I', vt))
        m.uc.mem_write(ctrl + id_off, struct.pack('<I', cid))
        m.uc.mem_write(ctrl + corg_off, struct.pack('<ii', x, y))
        m.uc.mem_write(ctrl + csize_off, struct.pack('<ii', w, h))
        m.uc.mem_write(ctrl + cact_off, struct.pack('<B', cact))
        m.uc.mem_write(ctrl + need_off, struct.pack('<B', need))
        m.uc.mem_write(nodes[i],
                       struct.pack('<III', chain[i + 1],
                                   chain[i - 1] if i else 0, ctrl))
    m.uc.mem_write(this + head_off, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + tail_off,
                   struct.pack('<I', nodes[-1] if nodes else 0))
    m.uc.mem_write(this + count_off, struct.pack('<I', len(nodes)))

    # fake control vtable: slot +0x30 TimerAsynchronousUpdate(BOOL) --
    # the ONLY virtual call either image makes; arg_masks compare the
    # pushed bInside/TRUE argument
    m.uc.mem_write(vt + 0x30, struct.pack('<I', STUB_PAGE + 0x40))
    m.add_stub({'name': 'CUIControlBase::TimerAsynchronousUpdate',
                'kind': 'code', 'addr': STUB_PAGE + 0x40,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})

    if side == 'ours':
        # ours reaches m_nTooltips through REAL GetObjectGame/GetOptions
        # calls; the exe inlines both reads.  inline_ok keeps the stubbed
        # calls off the compared call list (Task 208 shape); the rets
        # hand back the planted blocks so the follow-on read matches.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                    'kind': 'code', 'addr': addrs['getobj_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': objgame}})
        m.add_stub({'name': 'CInfGame::GetOptions',
                    'kind': 'code', 'addr': addrs['getopts_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': opts}})
    return m


def _ctrl(cid=1, x=200, y=150, w=50, h=40, cact=0, need=0):
    return (cid, x, y, w, h, cact, need)


SETS = {
    # THE FINDING, direction 1: panel is INACTIVE (render-only) but the
    # control's own m_bActive is set -- exe skips the active branch (no
    # vcall, ret -1); ours pre-fix runs it (vcall TRUE, ret 1)
    'panel-inactive-ctrl-active': dict(
        pa=0, pir=1, tt=500, f76=0, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, cact=1, need=0)]),
    # THE FINDING, direction 2: panel active, control m_bActive clear --
    # exe runs the active branch (vcall TRUE, ret 1); ours pre-fix falls
    # to the async path (vcall 1 via bInside, ret -1)
    'panel-active-ctrl-inactive': dict(
        pa=1, pir=0, tt=500, f76=0, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, cact=0, need=1)]),
    # agreement: panel + control paths agree on the active branch
    'active-hit': dict(
        pa=1, pir=0, tt=500, f76=0, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, cact=1, need=0)]),
    # inactive-render panel, async update due, pointer outside:
    # vcall(0), ret -1
    'inactive-async-outside': dict(
        pa=0, pir=1, tt=500, f76=0, px=OUT_PT[0], py=OUT_PT[1],
        ctrls=[_ctrl(1, cact=0, need=1)]),
    # m_bNeedAsyncUpdate clear -> no call at all
    'inactive-noneed': dict(
        pa=0, pir=1, tt=500, f76=0, px=OUT_PT[0], py=OUT_PT[1],
        ctrls=[_ctrl(1, cact=0, need=0)]),
    # tooltips == INT_MAX and manager field_76 clear -> active branch
    # suppressed on BOTH sides despite panel+control active
    'tooltips-max-off': dict(
        pa=1, pir=0, tt=0x7FFFFFFF, f76=0, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, cact=1, need=1)]),
    # tooltips == INT_MAX but field_76 set -> active branch runs
    'tooltips-max-on': dict(
        pa=1, pir=0, tt=0x7FFFFFFF, f76=5, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, cact=1, need=0)]),
    # two controls: first misses entirely, second takes the active hit
    # (nID must come from the SECOND control)
    'two-ctrls-second-hit': dict(
        pa=1, pir=0, tt=500, f76=0, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, x=0, y=0, w=10, h=10, cact=1, need=0),
               _ctrl(2, cact=1, need=0)]),
    # entry gate off: no loop, no calls, ret -1
    'gate-off': dict(
        pa=0, pir=0, tt=500, f76=0, px=IN_PT[0], py=IN_PT[1],
        ctrls=[_ctrl(1, cact=1, need=1)]),
}

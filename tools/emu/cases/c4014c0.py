"""0x4014C0 CResUI::GetControl(UINT nPanel, UINT nControl), differential emu.

94 bytes, thiscall, ret 8.  Exe (0x4014C0 listing): !m_bParsed
([ecx+0x5C]) -> NULL (0x4014C0-CD); nPanel ([esp+0xC]) >= m_pHeader->
nPanels ([edx+8], 0x4014D7) -> NULL; pPanel = m_pPanels + nPanel*0x1C
(0x4014E3-EF: lea esi,[eax*8]; sub esi,eax; lea eax,[eax+esi*4] over
m_pHeader+nOffsetToPanelTable [edx+0x10]); nControl ([esp+0x10]) >=
pPanel->nControls (word [eax+0xE], 0x4014FA-0x401500) -> NULL; else
return m_pHeader + m_pControlTable[pPanel->nFirstControl (word
[eax+0x18], 0x40150E) + nControl].nControlOffset (0x401509-0x40151A:
ecx = [ecx+0x58], eax = [ecx + edi*8], add edx).  UI_PANELHEADER
nControls 0xE / nFirstControl 0x18 and UI_CONTROLTABLEENTRY stride 8
match ours' BalDataTypes.h pack(2) layout, so one shared-shaped
block set serves both sides.

Fixture: this = zeroed 0x60 block, pointers planted per side through
the resolved member offsets; header block (nPanels / both table
offsets), panel array (0x1C stride), control table (8-byte entries,
nControlOffset at +0).  No calls; pure reads; the return value is
the only observable.  Sets: hit on panel 0, unparsed, panel OOB,
control OOB, second panel indexing through nFirstControl, zero
nControls, control offset 0.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResUI::GetControl',
    'short': 'ResUI::GetControl',
    'exe': 0x4014C0,
    'ours': 'CResUI::GetControl',
    'convention': 'thiscall',
    'this_class': 'CResUI',
    'this_size': 0x60,
    'members': ('m_pHeader', 'm_pPanels', 'm_pControlTable', 'm_bParsed'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

NPANELS = 3          # header nPanels planted
NENTRIES = 6         # control-table entries


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    header = blk_alloc(0x18)
    panels = blk_alloc(NPANELS * 0x1C)
    ctl = blk_alloc(NENTRIES * 8)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nPanel', blk_alloc(4), 4, 'val'),
                 ('nControl', blk_alloc(4), 4, 'val')])
    m.set_arg('nPanel', 0, struct.pack('<I', inp['npanel']))
    m.set_arg('nControl', 0, struct.pack('<I', inp['ncontrol']))

    m.uc.mem_write(header + 8, struct.pack('<I', inp['npanels']))
    m.uc.mem_write(header + 0xC, struct.pack('<I', inp['ctl_off']))
    m.uc.mem_write(header + 0x10, struct.pack('<I', inp['panel_off']))
    for i, (nctl, first) in enumerate(inp['panels']):
        m.uc.mem_write(panels + i * 0x1C + 0xE, struct.pack('<H', nctl))
        m.uc.mem_write(panels + i * 0x1C + 0x18, struct.pack('<H', first))
    for i, co in enumerate(inp['ctl']):
        m.uc.mem_write(ctl + i * 8, struct.pack('<I', co))

    m.uc.mem_write(this + off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.uc.mem_write(this + off['m_pHeader'], struct.pack('<I', header))
    m.uc.mem_write(this + off['m_pPanels'], struct.pack('<I', header + inp['panel_off']))
    m.uc.mem_write(this + off['m_pControlTable'], struct.pack('<I', header + inp['ctl_off']))
    return m


P3 = [(3, 0), (2, 3), (0, 0)]          # panel0: 3 ctl from 0; panel1: 2 from 3
CTL6 = [0x40, 0x80, 0xC0, 0x100, 0x140, 0x180]


def S(pdata=0x18, poff=0x18, coff=0x18 + NPANELS * 0x1C):
    return dict(parsed=1, npanels=NPANELS, panel_off=poff, ctl_off=coff,
                panels=P3, ctl=CTL6)


SETS = {
    # hit on panel 0 control 1 -> header + 0x80
    'gc-hit-p0c1': dict(S(), npanel=0, ncontrol=1),
    # second panel through nFirstControl: ctl[3+1] = 0x140
    'gc-hit-p1c1': dict(S(), npanel=1, ncontrol=1),
    # unparsed: NULL before any deref
    'gc-unparsed': dict(S(), parsed=0, npanel=0, ncontrol=0),
    # panel OOB: nPanel == nPanels
    'gc-panel-oob': dict(S(), npanel=3, ncontrol=0),
    # control OOB: nControl == nControls of panel 0
    'gc-control-oob': dict(S(), npanel=0, ncontrol=3),
    # zero nControls: any index is OOB
    'gc-zero-controls': dict(S(), npanel=2, ncontrol=0),
    # control offset 0: returns the header base itself
    'gc-offset-zero': dict(S(), npanel=0, ncontrol=0),
    # last table entry (nFirstControl 3 + nControl 1 = 4 -> 0x140)
    'gc-last-entry': dict(S(), npanel=1, ncontrol=2),
}

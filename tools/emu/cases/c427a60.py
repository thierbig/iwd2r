"""0x427A60 CBaldurEngine::OnPortraitLClick(DWORD nPortrait) -- portrait
click: store the new selected character, then invalidate the PREVIOUS
portrait's control (docs/survey row: evidence kind new).

Exe listing (0x427A60..0x427A8C): eax = [ecx+0x28] (m_nSelectedCharacter,
CBaldurEngine.h:203), store nPortrait into it, `cmp eax,-1 / je ret` --
the -1 prev skips the whole panel walk; otherwise GetPanel(1)
(0x4D4000, ecx=&m_cUIManager embedded at +0x30) -> GetControl(prev)
(0x4D2CA0) -> NULL guard -> `mov edx,[eax]; call [edx+0x50]`
(CUIControlBase::InvalidateRect, vtable slot +0x50 -- ours' vtable
carries the same slot, CUIControlBase.h:45 pins /* 0050 */).
Ours (src/CBaldurEngine.cpp:543) is the same shape.

Fixture -- synthetic vtable page V allocated FIRST (identical address
both sides): the control object plants vptr=V, V+0x50 holds the
per-side InvalidateRect hook (exe: the never-executed nop 0x427A8F --
the epilogue `je` lands on the ret at 0x427A8C and the next function
starts 0x427A90; ours: the map-resolved real override body, hooking
entry only, c4282c0 precedent).  GetPanel/GetControl run as stubs on
BOTH sides at their real addresses (kind code): their records compare
(ECX = the embedded manager / the panel block -- identical addresses;
the panel-id and prev args compared), their default rets are the
deterministic panel/control block addresses so NULL-guard sets flip
GetControl's ret to 0.  m_nSelectedCharacter is compared per-side
(field_mapped, header exe-offset comments) and planted live
(layout.our_offsets) -- exe literal 0x28.

Sets drive the store, the prev==-1 early-out, the control-NULL guard,
the 0-is-valid prev, and a wide-DWORD portrait id.
"""

import struct
from pathlib import Path

import layout

# exe-side listing literals (frozen; evidence 427A60.md)
EXE_SEL_OFF = 0x28        # CBaldurEngine::m_nSelectedCharacter
EXE_IR_TRIGGER = 0x427A8F  # epilogue nop, never executed (see docstring)

CASE = {
    'name': 'CBaldurEngine::OnPortraitLClick',
    'short': 'BaldurEngine::OnPortraitLClick',
    'exe': 0x427A60,
    'ours': ('map', '?OnPortraitLClick@CBaldurEngine@@UAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x40,
    'members': ('m_nSelectedCharacter',),
    'field_mapped': True,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'gp_orig': 0x4D4000,
        'gp_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
        'gc_orig': 0x4D2CA0,
        'gc_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'ir_orig': EXE_IR_TRIGGER,
        'ir_ours': ('map', '?InvalidateRect@CUIControlLabel@@UAEXXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    # identical size/sequence both sides -> identical addresses
    vpage = blk_alloc(0x100)
    this = blk_alloc(0x40)
    panel = blk_alloc(0x40)
    ctrl = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('nPortrait', blk_alloc(4), 4, 'val')])
    m.set_arg('nPortrait', 0, struct.pack('<I', inp['portrait'] & 0xFFFFFFFF))

    if side == 'orig':
        sel = EXE_SEL_OFF
    else:
        sel = layout.our_offsets(pdb, 'CBaldurEngine')['m_nSelectedCharacter'][0]
    m.uc.mem_write(this + sel, struct.pack('<i', inp['prev']))

    # synthetic vtable: control dispatches InvalidateRect through V+0x50
    m.uc.mem_write(ctrl, struct.pack('<I', vpage))
    m.uc.mem_write(vpage + 0x50, struct.pack('<I', addrs['ir_' + side]))

    m.add_stub({'name': 'CUIManager::GetPanel', 'kind': 'code',
                'addr': addrs['gp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': panel}})
    m.add_stub({'name': 'CUIPanel::GetControl', 'kind': 'code',
                'addr': addrs['gc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0 if inp.get('ctrl_null') else ctrl}})
    m.add_stub({'name': 'CUIControlBase::InvalidateRect', 'kind': 'code',
                'addr': addrs['ir_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    return m


SETS = {
    # store 7, full walk: GetPanel(1) -> GetControl(3) -> InvalidateRect
    's01-basic': dict(prev=3, portrait=7),
    # prev == -1: store 5, zero calls (early out)
    's02-prev-minus-one': dict(prev=-1, portrait=5),
    # GetControl returns NULL: InvalidateRect skipped
    's03-control-null': dict(prev=2, portrait=9, ctrl_null=True),
    # prev 0 is VALID (only -1 skips): store 0, walk fires
    's04-prev-zero': dict(prev=0, portrait=0),
    # wide DWORD portrait id
    's05-wide-portrait': dict(prev=0x12345678, portrait=0x7654321),
}

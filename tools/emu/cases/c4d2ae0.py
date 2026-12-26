"""0x4D2AE0 CUIPanel::AddControl(UI_Control_st *) -- create the live
control object from the template and append it to m_lControls.

Exe listing (annotate 0x4D2AE0, 24 instrs): NULL controlInfo ->
CUtil::UtilAssert("controlInfo != NULL", ChUI.cpp:0x1bf) and fall
through; cdecl CUIControlBase::CreateControl(this, controlInfo)
(0x76d370, caller cleans 8); non-NULL result -> thiscall
CPtrList::AddTail(&m_lControls base, result) (0x7fbe4e, callee pops 4);
ret 4.  Ours (0x816640 disasm) is the same shape -- the assert arm
keeps its UTIL_ASSERT macro form (exe line 0x1bf vs ours 0x6c, by
design, so the NULL-info arm is NOT driven), CreateControl is reached
through the ILT (same callee), AddTail lands in the compat
CPtrList::AddTail.  Both callees are stubbed at their real per-side
addresses under one shared name each; the CreateControl ret is the
driving knob (real control block -> AddTail fires, NULL -> it does
not).  Sets cover two distinct template blocks and the NULL-result
arm; 'void' return.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::AddControl',
    'short': 'CUIPanel::AddControl',
    'exe': 0x4D2AE0,
    'ours': '?AddControl@CUIPanel@@QAEXPAUUI_Control_st@@@Z',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'extra': {
        'cc_orig': 0x76D370,
        'cc_ours': ('map',
                    '?CreateControl@CUIControlBase@@SAPAV1@PAVCUIPanel@@'
                    'PAUUI_Control_st@@@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x118)
    info = blk_alloc(0x20)
    newctrl = blk_alloc(0x40)
    infocell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118,
                [('controlInfo', infocell, 4, 'val')])
    m.uc.mem_write(infocell, struct.pack('<I', info))
    m.uc.mem_write(info, struct.pack('<4I', inp['type'], 0, 0, 0))

    m.add_stub({'name': 'CUIControlBase::CreateControl',
                'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [None, None],
                'default': {'ret': newctrl if inp['created'] else 0}})
    m.add_stub({'name': 'CPtrList::AddTail',
                'kind': 'code', 'addr': addrs['at_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0x7766}})
    return m


SETS = {
    # template block A: CreateControl returns a control -> AddTail runs
    'normal': dict(created=1, type=0x2A),
    # template block B: same shape, different template bytes (args compared)
    'other-info': dict(created=1, type=0x51),
    # CreateControl returns NULL: AddTail must NOT run
    'null-result': dict(created=0, type=0x2A),
}

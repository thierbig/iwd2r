"""0x427AC0 CBaldurEngine::EnablePortrait(DWORD dwPanelId,
DWORD dwControlId, BOOL bEnable) -- exe recovered name
CBaldurEngine_SetPanelControlActiveAndInactiveRender; ours
src/CBaldurEngine.cpp:563 (thiscall, ret 0xC).

Differential contract, per the exe listing 0x427AC0-0x427B16: the
compared call lanes are CUIManager::GetPanel 0x4D4000 (@0x427AC8,
receiver this+0x30 -- the embedded CUIManager, so ours' live
m_cUIManager offset is read from the build PDB and the receiver is
masked), CUIPanel::GetControl 0x4D2CA0 (@0x427ADA, receiver the
panel), the CUtil::UtilAssert 0x780C00 noreturn tripwire (@0x427AF5,
line 0xF55, pExpr "pControl != NULL" 0x8A768C -- the VC6 __FILE__
string 0x8A6DF0 still says CBaldurChitin.cpp, and ours' macro carries
its own file/line, all masked away), and then BOTH virtual dispatches
through the control's vtable: SetActive [edx+4] @0x427B06 and
SetInactiveRender [eax+0x60] @0x427B0E, each with bEnable as the one
stack arg (exe reads its vtable twice, 0x427B01/0x427B09).  A NULL
panel silently skips everything (je 0x427B13 -> ret 0xC, no assert);
a NULL control fires the tripwire.  No SEH frame.

Fixture (c427990 vtable-plant shape): three value arg cells (pid,
cid, en); a fake control blk whose planted vtable carries the
per-side SetActive/SetInactiveRender stub addresses at the exe's slot
offsets (exe CUIControlBase::SetActive 0x4D24E0, recovered-name
CUIControlBase_SetInactiveRender 0x4D25A0 -- adjacent in the exe's
CUIControlBase band 0x4D23B0-0x4D26C0, matching slots +4/+0x60);
the panel is the shared fake constant (only null-tested); the manager
pointer is planted into the this block at the side's live offset.
SETS drive the two branch arms (panel-null, ctrl-null) and the
compared bEnable value (on/off).  All four sets must come out EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurEngine::EnablePortrait',
    'short': 'EnablePortrait',
    'exe': 0x427AC0,
    'ours': ('map', '?EnablePortrait@CBaldurEngine@@UAEXIIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurEngine',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gp': 0x4D4000,     # exe CUIManager::GetPanel
        'gp_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
        'gc': 0x4D2CA0,     # exe CUIPanel::GetControl
        'gc_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
        'ua': 0x780C00,     # exe CUtil::UtilAssert (noreturn tripwire)
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'sa': 0x4D24E0,     # exe CUIControlBase::SetActive (vtable slot +4)
        'sa_ours': ('map', '?SetActive@CUIControlBase@@UAEXE@Z'),
        'sir': 0x4D25A0,    # exe CUIControlBase_SetInactiveRender (+0x60)
        'sir_ours': ('map',
                     '?SetInactiveRender@CUIControlBase@@UAEXH@Z'),
    },
}

EXE_MGR_REL = 0x30    # exe `add ecx, 0x30` at 0x427AC5
EXE_SA_SLOT = 0x4     # exe `call [edx + 4]` at 0x427B06
EXE_SIR_SLOT = 0x60   # exe `call [eax + 0x60]` at 0x427B0E


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pid = blk_alloc(4)
    cid = blk_alloc(4)
    en = blk_alloc(4)
    ctrl = blk_alloc(0x40)
    vt = blk_alloc(0x100)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('pid', pid, 4, 'val'), ('cid', cid, 4, 'val'),
                 ('en', en, 4, 'val')])
    w = m.uc.mem_write
    w(pid, struct.pack('<I', inp['pid']))
    w(cid, struct.pack('<I', inp['cid']))
    w(en, struct.pack('<I', inp['en']))

    # fake control with a planted CUIControlBase vtable (slot offsets
    # from the exe listing; the stub addresses are per-side so the
    # dispatch lands in the right image's stub); the panel is the
    # shared fake constant -- only null-tested, never dereferenced
    w(ctrl, struct.pack('<I', vt))
    w(vt + EXE_SA_SLOT, struct.pack('<I', a('sa')))
    w(vt + EXE_SIR_SLOT, struct.pack('<I', a('sir')))
    panel = 0 if inp.get('panel_null') else 0x62000000
    ctrl_ret = 0 if inp.get('ctrl_null') else ctrl

    # the embedded CUIManager receiver: exe plants at this+0x30, ours
    # at its live m_cUIManager offset (never pinned)
    mgr_rel = EXE_MGR_REL
    if side == 'ours':
        import layout
        mgr_rel = layout.our_offsets(pdb, 'CBaldurEngine')['m_cUIManager'][0]
    w(this + mgr_rel, struct.pack('<I', 0x62000000))

    # UtilAssert noreturn tripwire (c4c70e0 / c427fe0 / c428130):
    # nLine/file/pText masked, pExpr compared by content; noreturn
    # halts both machines at the call, before the epilogue
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    # CUIManager::GetPanel -- receiver differs across sides (embedded
    # member at different offsets), so it is masked; dwPanelId compared
    m.add_stub({'name': 'CUIManager::GetPanel', 'kind': 'code',
                'addr': a('gp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': panel}})
    # CUIPanel::GetControl -- same control blk address both sides
    m.add_stub({'name': 'CUIPanel::GetControl', 'kind': 'code',
                'addr': a('gc'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': ctrl_ret}})
    # the two virtual callees -- bEnable compared raw (0/1 both sides)
    m.add_stub({'name': 'CUIControlBase::SetActive', 'kind': 'code',
                'addr': a('sa'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None]})
    m.add_stub({'name': 'CUIControlBase_SetInactiveRender',
                'kind': 'code', 'addr': a('sir'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None]})
    return m


SETS = {
    'on': dict(pid=2, cid=3, en=1),
    'off': dict(pid=2, cid=3, en=0),
    'panel-null': dict(pid=0, cid=3, en=1, panel_null=True),
    'ctrl-null': dict(pid=2, cid=0, en=1, ctrl_null=True),
}

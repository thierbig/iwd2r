"""0x4D2A60 CUIPanel::~CUIPanel() -- delete every control through the
virtual deleting destructor (vtable slot 0), then tear down the member
objects: m_lControls (CObList base at panel+4), the embedded CVidMosaic
at panel+0x3e, and the list's base-class dtor.

Exe listing (0x4D2A60, 39 instrs, end 0x4D2AD9): SEH frame (handler
0x814726, state var [esp+0x14]); walk head [edi+8]: control=[node+8],
if non-null `push 1 / call [vptr]` (slot 0 deleting dtor);
CObList_RemoveAll([edi+4]) at 0x7fb278; state 0; CVidMosaic dtor on
[edi+0x3e] at 0x7b0b20; CObList_Destruct([edi+4]) at 0x7fb298; SEH
restore; bare ret (no stack args).

Ours (src/CUIPanel.cpp dtor) walks via compat CTypedPtrList
GetHeadPosition/GetNext deleting each control, then
m_lControls.RemoveAll(); the CVidMosaic member dtor and the list
member/base dtors are compiler-generated (ours INLINES all of them --
no RemoveAll/Destruct callees exist ours-side, and the inlined
RemoveAll free-walk calls the real static-CRT operator delete
??3@YAXPAXI@Z, which dives into the CRT heap and faults on planted
fake nodes). Fixture: exe-side RemoveAll + Destruct are one-sided
inline_ok stubs carrying store_this actions that mirror the inline
stores ours performs (head/tail/count zeros; Destruct adds the two
vptr restores -- member dtor then base dtor -- as exe-image pointer
values), ours-side operator delete is a one-sided inline_ok stub
(kills the CRT free chain; suppresses nothing exe-side, whose node
freeing lives inside the stubbed RemoveAll), CVidMosaic dtor is
stubbed BOTH sides (symmetric suppression -- its internals are out
of scope for this row), and the per-control deleting dtor is a
SHARED vstub at slot 0 (c405e00 pattern). Machine runs with
norm_vptr: the images store different CObList vtable values at
list+0 (ours 0xc508c8/0xc508b4, exe its own), so both sides'
image-pointer writes normalize to 0 and the comparison asks "was
the vptr slot restored, in this order". List head resolves live
from the build PDB ours-side; exe side uses the frozen literal 8.
The exe's SEH prologue/epilogue stores (TIB fs:[0] chain + state
var) have no ours counterpart -- a write-seq difference that can
only demote to EQUAL(state), never to DIFF. Sets cover one control,
two controls
(walk order), a null control pointer skipped by both, and an empty
list.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::~CUIPanel',
    'short': 'CUIPanel::~CUIPanel',
    'exe': 0x4D2A60,
    'ours': '??1CUIPanel@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rmall_orig': 0x7FB278,
        'destr_orig': 0x7FB298,
        'mosaic_orig': 0x7B0B20,
        'mosaic_ours': ('map', '??1CVidMosaic@@QAE@XZ'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    nulls = inp.get('nulls', set())
    this = blk_alloc(0x118)
    vt = blk_alloc(0x100)
    nodes = [blk_alloc(12) for _ in ids]
    ctrls = [blk_alloc(0x40) for _ in ids]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_off = (layout.our_offsets(pdb, 'CUIPanel')['m_lControls'][0]
                    + 4)
    else:
        head_off = 8

    # fake control vtable: slot 0 = deleting destructor, SHARED vstub.
    m.uc.mem_write(vt + 0x00, struct.pack('<I', STUB_PAGE + 0x00))
    chain = nodes + [0]
    for i, (node, ctrl) in enumerate(zip(nodes, ctrls)):
        if i in nulls:
            m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0, 0))
        else:
            m.uc.mem_write(ctrl, struct.pack('<I', vt))
            m.uc.mem_write(node,
                           struct.pack('<III', chain[i + 1], 0, ctrl))
    m.uc.mem_write(this + head_off,
                   struct.pack('<I', nodes[0] if nodes else 0))

    m.add_stub({'name': 'CUIControlBase::~CUIControlBase',
                'kind': 'code', 'addr': STUB_PAGE + 0x00,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    mos = addrs['mosaic_orig'] if side != 'ours' else addrs['mosaic_ours']
    m.add_stub({'name': 'CVidMosaic::~CVidMosaic',
                'kind': 'code', 'addr': mos,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})
    if side == 'ours':
        # inlined RemoveAll free-walk: operator delete(void*, size_t),
        # cdecl (caller `add esp,8`), one-sided + inline_ok (exe frees
        # nodes inside the stubbed RemoveAll instead). Suppresses the
        # static-CRT heap walk that faults on planted fake nodes.
        m.add_stub({'name': 'operator delete',
                    'kind': 'code', 'addr': addrs['del_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'arg_masks': [None, None], 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        # store_this offsets are list-relative (receiver ecx = this+4):
        # vptr@0, head@4, tail@8, count@0xc.
        m.add_stub({'name': 'CObList::RemoveAll',
                    'kind': 'code', 'addr': addrs['rmall_orig'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0},
                    'action': 'store_this',
                    'stores': [(4, 4, 0), (8, 4, 0), (0xc, 4, 0)],
                    'inline_ok': True})
        # mirrors ours' member-dtor vptr store + zero block + base-dtor
        # vptr store; pointer values are exe-image placeholders --
        # norm_vptr zaps both sides' image-pointer writes to 0.
        m.add_stub({'name': 'CObList::~CObList',
                    'kind': 'code', 'addr': addrs['destr_orig'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [None], 'default': {'ret': 0},
                    'action': 'store_this',
                    'stores': [(0, 4, addrs['destr_orig']),
                               (4, 4, 0), (8, 4, 0), (0xc, 4, 0),
                               (0, 4, addrs['destr_orig'])],
                    'inline_ok': True})
    return m


SETS = {
    # one control: deleting dtor fires once, then teardown
    'one-ctrl': dict(ids=[9]),
    # two controls: walk order (head -> tail)
    'two-ctrls': dict(ids=[3, 4]),
    # middle node carries a null control pointer: both sides skip the
    # vcall for it but keep walking
    'null-ctrl-middle': dict(ids=[3, 4, 5], nulls={1}),
    # empty list: no vcalls, teardown only
    'empty': dict(ids=[]),
}

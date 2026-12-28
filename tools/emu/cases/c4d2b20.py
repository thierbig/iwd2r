"""0x4D2B20 CUIPanel::RemoveControl(DWORD nID) -- find the control by
ID, kill capture if it holds focus, unlink it, delete it; return
whether it was found.

Exe listing (annotate 0x4D2B20, 47 instrs): head [this+8] NULL or ID
miss -> 0x4d2b44 xor eax,eax: FALSE.  Hit: manager = [this], if
[manager+0x14] == control -> ecx = control, vptr = [ecx], vcall
[vt+0xc] (KillFocus, 0 stack args), then [manager+0x14] = NULL (the
inline body ours factors into CUIManager::KillCapture, NOTE: Uninline
in src/CUIPanel.cpp).  Then CPtrList::RemoveAt(POSITION) as a REAL
call (0x7fb3e3), then vptr = [control], push 1, vcall [vt+0] (scalar
deleting dtor), eax = 1: TRUE.

Ours (0x816e70 disasm) inlines the RemoveAt unlink (head/tail
branches + neighbour cross-links + count--, exactly the machine
'remove_at' action) and calls the sized operator delete ??3@YAXPAXI@Z
(exe's free runs inside the remove_at stub -- both frees unrecorded,
c517210 pattern); the focus arm calls the real KillCapture which
performs the same gate/vcall/clear net effects.

FINDING (fixed in this row): ours' miss path at 0x816e94 returns
mov eax,1 (TRUE) where the exe's 0x4d2b44 is xor eax,eax (FALSE);
src/CUIPanel.cpp returned TRUE after the loop.  Sets drive every
unlink branch (head/middle/tail), both focus arms, and both miss
paths; 'u32' return.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::RemoveControl',
    'short': 'CUIPanel::RemoveControl',
    'exe': 0x4D2B20,
    'ours': '?RemoveControl@CUIPanel@@QAEHI@Z',
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x118,
    'members': (),
    'field_mapped': False,
    'extra': {
        'removeat_orig': 0x7FB3E3,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO

    ids = inp['ids']
    want = inp['want']
    mgr = blk_alloc(0x118)
    this = blk_alloc(0x118)
    vt = blk_alloc(0x100)
    nodes = [blk_alloc(12) for _ in ids]
    ctrls = [blk_alloc(0x40) for _ in ids]
    idcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x118,
                [('nID', idcell, 4, 'val')])
    m.uc.mem_write(idcell, struct.pack('<I', want))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mgr_off = layout.our_offsets(pdb, 'CUIPanel')['m_pManager'][0]
        lst_off = layout.our_offsets(pdb, 'CUIPanel')['m_lControls'][0]
        head_off = lst_off + 4
        tail_off = lst_off + 8
        count_off = lst_off + 0xC
        id_off = layout.our_offsets(pdb, 'CUIControlBase')['m_nID'][0]
        focus_off = layout.our_offsets(pdb, 'CUIManager')[
            'm_pFocusedControl'][0]
        # ours takes the manager's drawing lock (a DEVIATION); the inlined
        # CSingleLock calls the critical section's vtable: Lock +4, Unlock +8
        lock_off = layout.our_offsets(pdb, 'CUIManager')['field_36'][0]
        lock_vt = blk_alloc(0x20)
        m.uc.mem_write(mgr + lock_off, struct.pack('<I', lock_vt))
        for slot, name, nargs in ((4, 'Lock', 1), (8, 'Unlock', 0)):
            at = STUB_PAGE + 0x140 + slot * 8
            m.uc.mem_write(lock_vt + slot, struct.pack('<I', at))
            m.add_stub({'name': 'CCriticalSection::' + name, 'kind': 'code',
                        'addr': at, 'conv': 'thiscall', 'nargs': nargs,
                        'pop': 4 * nargs, 'inline_ok': True,
                        'default': {'ret': 1}})
    else:
        mgr_off, lst_off = 0x0, 0x4
        head_off, tail_off, count_off = 0x8, 0xC, 0x10
        id_off, focus_off = 0xA, 0x14

    chain = nodes + [0]
    for i, (node, ctrl) in enumerate(zip(nodes, ctrls)):
        m.uc.mem_write(ctrl + id_off,
                       struct.pack('<I', ids[i] if isinstance(ids[i],
                                                             int) else 0))
        m.uc.mem_write(ctrl, struct.pack('<I', vt))
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1],
                                         chain[i - 1] if i else 0, ctrl))
    m.uc.mem_write(this + mgr_off, struct.pack('<I', mgr))
    focused = ctrls[inp['focused']] if inp['focused'] is not None else 0
    m.uc.mem_write(mgr + focus_off, struct.pack('<I', focused))
    m.uc.mem_write(this + head_off,
                   struct.pack('<I', nodes[0] if nodes else 0))
    # the CPtrList tail/count fields are real inputs to both the exe's
    # RemoveAt helper and ours' inline unlink
    m.uc.mem_write(this + tail_off,
                   struct.pack('<I', nodes[-1] if nodes else 0))
    m.uc.mem_write(this + count_off, struct.pack('<I', len(nodes)))

    # fake control vtable: slot +0x00 scalar deleting dtor (push 1),
    # slot +0x0c KillFocus
    m.uc.mem_write(vt + 0x00, struct.pack('<I', STUB_PAGE + 0x00))
    m.uc.mem_write(vt + 0x0C, struct.pack('<I', STUB_PAGE + 0xC0))

    m.add_stub({'name': 'CUIControlBase::~CUIControlBase(deleting)',
                'kind': 'code', 'addr': STUB_PAGE + 0x00,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CUIControlBase::KillFocus',
                'kind': 'code', 'addr': STUB_PAGE + 0xC0,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': 0}})

    if side == 'ours':
        # ours inlines the unlink + sized delete; the stub only keeps the
        # delete off the compared call list
        m.add_stub({'name': 'op_delete_sized',
                    'kind': 'code', 'addr': addrs['opdel_ours'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
    else:
        # exe calls the real MFC helper; the action performs the unlink
        # with recorded stores exactly like ours' inline code
        m.add_stub({'name': 'CPtrListRemoveAt',
                    'kind': 'code', 'addr': addrs['removeat_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'action': 'remove_at', 'inline_ok': True})
    return m


SETS = {
    # three controls, remove the middle one, it holds focus:
    # KillFocus vcall + clear, neighbour cross-link unlink, dtor, TRUE
    'hit-middle-focus': dict(ids=[1, 2, 3], want=2, focused=1),
    # remove the head, a different control holds focus:
    # focus arm skipped, list-head branch of the unlink, dtor, TRUE
    'hit-first-nofocus': dict(ids=[1, 2, 3], want=1, focused=2),
    # remove the tail, it holds focus: tail branch of the unlink
    'hit-tail-focus': dict(ids=[4, 5, 6], want=6, focused=2),
    # populated list, no ID matches: FALSE (ours returned TRUE pre-fix)
    'miss': dict(ids=[1, 2], want=0xBEEF, focused=None),
    # empty list: FALSE
    'empty': dict(ids=[], want=7, focused=None),
}

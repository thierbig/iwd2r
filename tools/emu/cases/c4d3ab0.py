"""0x4D3AB0 CUIManager::~CUIManager - differential emu case.

Exe shape (objdump 0x4D3AB0-0x4D3B78):
  SEH frame (handler 0x8147d4); edi = ecx
  if [edi+4] (m_bInitialized) != 0:
    walk m_lPanels nodes from [edi+0xB2]: per node, data=[node+8];
      if data: ecx=data; call 0x4d2a60   ; CUIPanel::~CUIPanel (direct)
               push data; call 0x7fc984  ; operator delete (cdecl)
    lea ecx,[edi+0xAE]; call 0x7fb278     ; CPtrList::RemoveAll
    [edi+4] = 0
  always:
    lea ecx,[edi+0xAE]; call 0x7fb298     ; CPtrList deleting dtor
                                          ; (vtable 0x85f9a0 + RemoveAll)
    for +0x56 then +0x36: store vtable 0x848218, push crit+8,
      call [0x8472d0] (DeleteCriticalSection), call 0x7e6c89
                                          ; CCriticalSection dtor
  plain ret (this in ecx).

ours: ~CUIManager calls fUninit (real call - exe INLINED it, so the
ours-only fUninit call is not comparable; the call list is compared
around it), then the member dtors.  ours' `delete panel` goes direct
to the non-virtual scalar deleting dtor ??_GCUIPanel@@QAEPAXI@Z
(stubbed no-op inline_ok, symmetric with exe's ~CUIPanel + operator
delete pair); ours' crit teardown is inlined as a vtable store plus
operator delete(ptr, 0x30) via ??3@YAXPAXI@Z (stubbed no-op
inline_ok, symmetric with exe's DeleteCriticalSection + dtor pair).

CPtrList teardown runs REAL on both sides: exe 0x7fb298 (storing
vtable 0x85f9a0, zeroing head/tail/count/free) vs ours' compat
??1CPtrList@@UAE@XZ on the same planted 7-dword layout (vptr, head,
tail, count, free, blocks=0, blockSize=0xA) - blocks=0 keeps the
block-chain free out of both paths.

The 2-panel set proves the node walk (panel dtor/delete called once
per node, list emptied, m_bInitialized cleared); the empty set proves
the m_bInitialized==0 early-out still tears the members down; the
poison set proves the write set field-for-field.
"""

CASE = {
    'name': 'CUIManager::~CUIManager',
    'short': 'Dtor: panel walk + RemoveAll + list/crit member dtors',
    'exe': 0x4D3AB0,
    'ours': ('map', '??1CUIManager@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'panel_del_ours': ('map', '??_GCUIPanel@@QAEPAXI@Z'),
        'del2_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

LIST_OFF = 0xAE       # m_lPanels CPtrList member
HEAD_OFF = LIST_OFF + 4   # +0xB2


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    if inp.get('poison'):
        m.uc.mem_write(this, bytes([0xAA]) * CASE['this_size'])

    # planted m_lPanels: 2 nodes {pNext, pPrev, data} -> 2 panel blocks.
    p1 = m.preseed_heap(0x20, bytes(0x20), 0)
    p2 = m.preseed_heap(0x20, bytes(0x20), 0)
    n2 = m.preseed_heap(0xC, struct.pack('<3I', 0, 0, p2), 0)
    n1 = m.preseed_heap(0xC, struct.pack('<3I', n2, 0, p1), 0)
    m.uc.mem_write(this + HEAD_OFF,
                   struct.pack('<6I', n1, n2, 2, 0, 0, 0xA))
    m.uc.mem_write(this + 4, struct.pack('<I', inp.get('init', 1)))

    if side == 'ours':
        # non-virtual scalar deleting dtor of CUIPanel: covers the
        # whole `delete panel` (base dtor + operator delete) in one
        # no-op, symmetric with exe's ~CUIPanel + delete pair.
        m.add_stub({'name': 'CUIPanel::scalar deleting dtor',
                    'kind': 'code', 'addr': addrs['panel_del_ours'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 0}, 'inline_ok': True})
        # ours' crit teardown frees the shim block with the 2-arg
        # operator delete (ptr, 0x30); no-op inline_ok.
        m.add_stub({'name': 'operator_delete_2arg', 'kind': 'code',
                    'addr': addrs['del2_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CUIPanel::~CUIPanel', 'kind': 'code',
                    'addr': 0x4D2A60, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 0, 'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': 0x7FC984, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CCriticalSection::~CCriticalSection',
                    'kind': 'code', 'addr': 0x7E6C89, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D0, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
    return m


SETS = {
    'panels': {'init': 1},
    'empty': {'init': 0},
    'poison': {'init': 1, 'poison': 0xAA},
}

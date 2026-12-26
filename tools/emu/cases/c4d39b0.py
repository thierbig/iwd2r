"""0x4D39B0 CUIManager::CUIManager - differential emu case.

Exe shape (objdump 0x4D39B0-0x4D3AA2):
  SEH frame (handler 0x8147A6); esi = ecx
  ecx=[esi+8]  call 0x78a960           ; CResRef::CResRef (member +8)
  [esi+0x36]:  push 0; call 0x7e6c5e   ; CCriticalSection ctor (1 stack arg)
               main body stores vtable 0x848218 at +0x36, edi=+0x3E
               push edi; call [0x8472d4] ; InitializeCriticalSection (IAT)
  [esi+0x56]:  same three steps again
  [esi+0xAE]:  push 0xA; call 0x7fb239  ; CPtrList ctor, blockSize 10
               main body stores vtable 0x84c914 at +0xAE
  scalars: +0x18=1, dword +0x2E=1, byte +0x2D=1, +0x10=0 (m_pWarp),
  byte +0x2C=0, [+0]=0 (m_bHidden), [+4]=0 (m_bInitialized),
  +0x14=0 (focus), +0x1C/+0x20/+0x24/+0x28=0, dword +0x32=-1, +0x76=0,
  three CRect::SetRect(0,0,0,0) calls (callee read from ds:0x8474cc) for
  +0x7A/+0x8A/+0x9A, dword +0xAA=0 (m_bDoubleSize); returns this.

CResRef (+8) and the CPtrList (+0xAE) member ctors run REAL on both
sides: ours' compiled CResRef ctor and compat CTypedPtrList ctor write
the same bytes the exe's callees do (list = vptr,head,tail,count,free,
blocks,blockSize 10 on both layouts).  vptr_norm zaps the member vtable
stores on both sides.

CCriticalSection (+0x36/+0x56) is the c4400d0 seam: the exe ctor
0x7e6c5e ends in the KERNEL32 InitializeCriticalSection import
(iat-stubbed no-op) and ours' compat shim ctor allocates a heap block
(operator new, stubbed to return NULL inline_ok so ours' own guard
keeps the block pointer NULL).  ours' shim ctor is additionally stubbed
no-op inline_ok (covers the out-of-line shape; dead when inlined).

The 0xAA-poisoned set proves exactly which offsets the row flips and
that the crit members' untouched bytes stay put on both sides.
"""

CASE = {
    'name': 'CUIManager::CUIManager',
    'short': 'Ctor: CResRef + 2 crit + CPtrList members, scalar stores',
    'exe': 0x4D39B0,
    'ours': ('map', '??0CUIManager@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'returns': 'ptr',
    'vptr_norm': True,
    'extra': {
        'crit_ctor_ours': ('map', '??0CCriticalSection@@QAE@XZ'),
        'nw_ours': ('map', '??2@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    if side == 'ours':
        # Compat CCriticalSection ctor: no-op inline_ok (dead when the
        # shim is inlined), and operator new -> NULL drives ours' own
        # guard: the block stays NULL and no heap metadata is walked
        # (c4400d0 shape).
        m.add_stub({'name': 'CCriticalSection::CCriticalSection',
                    'kind': 'code', 'addr': addrs['crit_ctor_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'operator_new', 'kind': 'code',
                    'addr': addrs['nw_ours'], 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None], 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        # exe CCriticalSection ctor takes ONE stack arg (bInitiallyOwn)
        # and pops it itself (thiscall with stack args = callee pops).
        m.add_stub({'name': 'CCriticalSection::CCriticalSection',
                    'kind': 'code', 'addr': 0x7E6C5E, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 0}, 'inline_ok': True})
        # the main body's inlined InitializeCriticalSection IAT calls
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': 0x8472D4, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
        # three CRect::SetRect(rect, 0, 0, 0, 0) calls through the
        # function-pointer slot ds:0x8474CC -- on a raw image that slot
        # holds unbound data (0x4a3dd8, mid-function) and executing it
        # spins through a switch/rand loop (first run crashed there);
        # write_args stores the four zeros through the rect pointer so
        # the exe side writes field_7A/8A/9A like ours' inline SetRect.
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'cdecl', 'nargs': 5, 'pop': 0x14,
                    'action': 'write_args', 'ret': 1, 'inline_ok': True})

    if inp.get('poison'):
        m.uc.mem_write(this, bytes([0xAA]) * CASE['this_size'])
    return m


SETS = {
    'clean': {},
    'poison': {'poison': 0xAA},
}

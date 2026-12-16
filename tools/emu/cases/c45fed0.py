"""emu case 0x45FED0 CGameAIBase::StartTimer -- exe 0x45FED0 vs ours
?StartTimer@CGameAIBase@@QAEFXZ (src/CGameAIBase.cpp CGameAIBase::StartTimer).

Semantics (both sides fully disassembled; this-offsets identical):
  walk the CPtrList at this+0x44E from the head POSITION [this+0x452]:
    node = {next@0, prev@4, data@8}; timer = {LONG time@0, BYTE id@4};
    hit (timer->id == (BYTE)[this+0x52C]) -> timer->time = [this+0x530],
         return ACTION_DONE (0xFFFF).
    miss -> allocate a CGameTimer, time = [this+0x530], id = [this+0x52C],
         CPtrList::AddTail(this+0x44E, timer), return ACTION_DONE.

Documented divergences (fixture-visible, none behavioral):
  - allocator shape: the exe inlines malloc(6) (static CRT 0x7FC95B,
    cdecl), ours compiles operator new(8) (??2@YAPAXI@Z via the 0x40874C
    ILT thunk).  Both are stubbed under ONE name ret'ing the same
    preseeded block; the size arg is masked (arg_masks [0]): exe
    CGameTimer is 6 bytes, ours 8 (trailing padding), and no code reads
    past timer+4 so the padding is never observed.
  - miss-path init stores: the exe writes two dwords ([blk]=0 and
    [blk+4]=0, the +4 store crossing its 6-byte request by two bytes),
    ours zeroes all 8 bytes with one movq.  Final bytes are identical
    (the block is pre-zeroed and both sides then store time/id the same
    way), so miss sets settle at EQUAL(state) -- write-seq differs only
    by ours' single fused zero store.
  - ACTION_DONE: the exe reads the in-image word static 0x8485C4 (file
    bytes ffff... == 0xFFFF, planted here for determinism), ours folds
    the -1 immediate; returns 'u16' so both compare as 0xFFFF.
  - the malloc-fail arm (exe 0x45FF21): stores through the null pointer
    -- UB on both sides (ours zeroes then writes through the pointer too
    only after a successful new; the fail path is unreachable in ours) --
    not driven.

The walk is fully inlined on both sides (no GetHeadPosition/GetNext
calls); AddTail is the only outgoing call on the miss path (exe
in-image 0x7FBE4E, ours 0x8FD2E0 via the 0x41E245 ILT thunk), stubbed
ret 0.  Hit sets make no calls at all.

Expected verdict: hit sets EQUAL; miss sets EQUAL(state) (the movq).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::StartTimer',
    'short': 'CGameAIBase::StartTimer',
    'exe': 0x45FED0,
    'ours': ('map', '?StartTimer@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x540,
    'members': (),
    'field_mapped': False,
    'extra': {
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'alloc_orig': 0x7FC95B,
        'alloc_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'u16',
}

OFF_LIST = 0x44E     # the CPtrList object (AddTail's this)
OFF_HEAD = 0x452     # head POSITION (void*)
OFF_ID = 0x52C       # m_curAction.m_specificID (BYTE)
OFF_TIME = 0x530     # m_curAction.m_specificID2 (LONG)

SETS = {
    # walk hits the first node: no alloc, no AddTail
    'hit-first': {'id': 7, 'time': -5, 'nids': [7], 'ntimes': [99]},
    # walk skips one mismatching node, hits the second
    'hit-second': {'id': 9, 'time': 0x7F00, 'nids': [3, 9], 'ntimes': [1, 2]},
    # empty list (head 0): alloc + AddTail
    'miss-empty': {'id': 0x2A, 'time': 42, 'nids': [], 'ntimes': []},
    # one mismatching node, then alloc + AddTail
    'miss-after-miss': {'id': 2, 'time': -1, 'nids': [1], 'ntimes': [5]},
    # id 0xff, most-negative time, single-node hit
    'hit-255-min-int': {'id': 0xFF, 'time': -0x80000000,
                        'nids': [0xFF], 'ntimes': [-1]},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this_addr = blk_alloc(0x540)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x540, [])

    # The allocation target: reserved FIRST so both sides' deterministic
    # bump runs land on the same address; fresh memory is zero, matching
    # ours' movq init (the exe's two dword stores land on the same zeros).
    blk = blk_alloc(8)

    # Fixture list: nodes {next@0, prev@4, data@8} and timers {time@0,
    # id@4}, identical bump order both sides.
    timers, nodes = [], []
    for nid, ntime in zip(inp['nids'], inp['ntimes']):
        t = blk_alloc(8)
        m.uc.mem_write(t, struct.pack('<iB', ntime, nid))
        timers.append(t)
        nodes.append(blk_alloc(12))
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, timers[i]))

    # this-window plant: head POSITION, the action id byte, the action
    # time dword.  StartTimer reads fixed offsets only -- no vtable deref.
    m.uc.mem_write(this_addr + OFF_HEAD, struct.pack('<I',
                 nodes[0] if nodes else 0))
    m.uc.mem_write(this_addr + OFF_ID, bytes([inp['id']]))
    m.uc.mem_write(this_addr + OFF_TIME, struct.pack('<i', inp['time']))
    if side == 'orig':
        m.uc.mem_write(0x8485C4, struct.pack('<H', 0xFFFF))
    # Symmetric re-snapshot AFTER planting (Machine._build snapshots at
    # construction).
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['alloc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': blk}})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['addtail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m

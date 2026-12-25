"""CDimm::ReduceServicedList() -- drain the serviced low/medium lists, 0x787A70.

exe (0x787A70, thiscall, no args, returns u32):
  EnterCriticalSection(g_pChitin+0x2FC) (0x787a80, IAT 0x8472CC).
  ReduceFreedList(0x124F80) (0x787a8d, thiscall 0x7879C0, arg 1200000).
  Loop 1 over the low list (0x787a96-0x787b4d): while
  field_DA + 0x124F80 > field_D6 (unsigned, `jbe` exit 0x787aa9 -> 0x787b02)
  and pos = [esi+0xE] != NULL: node = pos; next = [node]; value = [node+8];
  skip silently if value == NULL (0x787aed) or [value+0x40] != 0
  (0x787ac0); otherwise virtual OnResourceFreed through value's vtable slot
  +0xC (0x787ac5); `push 0` is unconditional before the branch (0x787aca);
  non-zero return -> Dump(value, 1, 0) (0x785C10) then CRT free(value)
  (0x7e9689, caller-cleans); zero return -> Dump(value, 0, 0).  pos = next
  (no unlinking: the list head is never stored back, it keeps pointing at
  the drained/freed node).
  Loop 2 identical over the medium list head [esi+0x2A]
  (0x787b39-0x787b77, exits 0x787b72).
  LeaveCriticalSection(g_pChitin+0x2FC) (0x787b7f, IAT 0x8472C8).
  Return: field_D6 >= field_DA + 0x124F80 -> 1 (NOT almost full), else 0
  (`sbb eax,eax; inc eax` epilogue 0x787b8d).

ours (CDimm::ReduceServicedList, src/CDimm.cpp, ?ReduceServicedList@CDimm@
@@QAEHXZ 0x4B90C0):
  Instruction-for-instruction the same walk (guards 0x4b90e4/0x4b90f2,
  value/next loads 0x4b90f6/0x4b90f9, value-NULL 0x4b90fd, field_40 gate
  0x4b90ff, vcall 0x4b9109, unconditional `push 0` 0x4b910c, Dump+free /
  Dump arms, loop-2 at 0x4b913b, epilogue 0x4b91ac).  Known deviations,
  all fixture-level:
  - the exe inlines the almost-full predicate at every guard and in the
    epilogue, ours calls the real COMDAT ?MemoryAlmostFull@CDimm@@QAEHXZ
    (0x4B7C90 via ILT 0x402a45 at 0x4b90e9/0x4b9132/0x4b9140/0x4b9190/
    0x4b91ae).  ours-side-only stub, inline_ok=True (excluded from
    calls_eq), ret driven per set to the same predicate the exe inlines:
    (field_DA + 0x124F80) >u field_D6.  Both sides' control flow still
    compares through their own branches.
  - the exe calls CRT free directly (0x7e9689), ours through the free
    import (__imp__free).  Both stubbed under the name 'free', COMPARED;
    action 'plain' because the freed pointers are fixture blocks (the
    release itself is not executed; the call record compares).
  - the OnResourceFreed vcall: both sides actually use vtable slot +0xC
    (exe 0x787ac5, ours 0x4b9109).  The fixture still plants a fake
    vtable whose 16 slots all hold the same stub address on both sides,
    so the slot index is moot and the call itself compares.
  - the drained lists are NOT unlinked on either side (no store back to
    the heads), so the state dump compares stale heads pointing at freed
    nodes; mirrored by the fixture.

Stub plan (names match across sides where the stream is compared):
  EnterCriticalSection/LeaveCriticalSection: exe IAT slots 0x8472cc/
  0x8472c8 (stdcall, pop 4); ours' ?EnterCriticalSection/
  ?LeaveCriticalSection COMDATs (cdecl, pop 0).  COMPARED.
  CDimm::ReduceFreedList: exe 0x7879c0, ours ?ReduceFreedList@CDimm@@QAEXI
  @Z; both called with 0x124F80.  COMPARED (verified on its own in
  docs/evidence/7879C0.md).
  CDimm::Dump: exe 0x785c10, ours ?Dump@CDimm@@QAEHPAVCRes@@HH@Z; 3 stack
  args (pRes, flag, 0 -- the `push 0` is unconditional before the branch
  on both sides).  COMPARED (verified on its own in tools/emu/cases/
  c785c10.py).
  free: exe CRT 0x7e9689; ours the free import.  COMPARED, action 'plain'.
  CRes::OnResourceFreed: fake-vtable stub at STUB_PAGE+0x800, ret driven
  by the set ('onfreed').  COMPARED.
  CDimm::MemoryAlmostFull: ours-side only, inline_ok=True, ret = the
  exe's inlined predicate for the set.  Excluded from calls_eq.

Fixture:
  this = CDimm (blk); field_DA/field_D6 per set; list heads planted at
  this+0xE (low) / this+0x2A (medium) -- ours' PDB puts m_lServicedLow at
  0xA with m_pNodeHead nested at +0xE and m_lServicedMedium at 0x26 with
  head at +0x2A, the same addresses the exe reads.
  Nodes {next +0, prev +4, value +8}; values presA/presB CRes blocks
  (vptr -> fake vtable, field_40 per set).  g_pChitin -> chitin blk; the
  CS pointer lands at chitin+0x2FC on both sides.
  Blocks are allocated in one fixed order on both sides, so bump
  addresses are identical and blk-scratch writes compare in sequence.

Sets drive:
  s01/s02: low list, one node, OnResourceFreed returns 1 (Dump(pRes,1,0) +
  free) / 0 (Dump(pRes,0,0), no free); loops exit on the recheck
  (almost-full still true) -> return 0.
  s03: node value NULL -> silent skip, no vcall/Dump/free.
  s04: value->field_40 = 1 -> skip, no calls on the node.
  s05: field_D6 = 0x200000 -> predicate false, loops skipped, only
  ReduceFreedList + the CS pair run; return 1.
  s06: medium list, one node -> the medium loop drains it.
  s07: low list, two nodes -> ordered Dump/free pairs A then B.
  s08: both lists empty -> zero iterations, return 0.
"""

import struct

_EXE_HEADS = {'low': 0xE, 'med': 0x2A}

CASE = {
    'name': 'CDimm::ReduceServicedList',
    'short': 'CDimm::ReduceServicedList',
    'exe': 0x787A70,
    'ours': ('map', '?ReduceServicedList@CDimm@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('field_DA', 'field_D6', 'm_lServicedLow', 'm_lServicedMedium'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'enter_orig': 0x8472CC,
        'enter_ours': ('map',
                       '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'leave_orig': 0x8472C8,
        'leave_ours': ('map',
                       '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'rfree_orig': 0x7879C0,
        'rfree_ours': ('map', '?ReduceFreedList@CDimm@@QAEXI@Z'),
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'free_ours': ('import', 'free'),
        'maf_ours': ('map', '?MemoryAlmostFull@CDimm@@QAEHXZ'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

SETS = {
    's01-low-drain-onfreed1': dict(low='a', onfreed=1),
    's02-low-drain-onfreed0': dict(low='a', onfreed=0),
    's03-low-null-value': dict(low='null'),
    's04-low-busy-f40': dict(low='a', f40=1),
    's05-notfull-skips': dict(low='a', d6=0x200000),
    's06-medium-drain': dict(med='b', onfreed=1),
    's07-low-two-nodes': dict(low='ab', onfreed=1),
    's08-full-empty-lists': dict(),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx['our_end'])
    this = blk_alloc(size)
    pres_a = blk_alloc(0x60)
    pres_b = blk_alloc(0x60)
    vtbl = blk_alloc(0x40)
    chitin = blk_alloc(0x400)
    node_a = blk_alloc(0xC)
    node_b = blk_alloc(0xC)
    node_null = blk_alloc(0xC)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        heads = {'low': layout.nested_offset(pdb, 'CDimm',
                                             ('m_lServicedLow',
                                              'm_pNodeHead')),
                 'med': layout.nested_offset(pdb, 'CDimm',
                                             ('m_lServicedMedium',
                                              'm_pNodeHead'))}
        # The exe reads the low/medium heads at +0xE/+0x2A; ours' compiled
        # layout must agree (m_lServicedLow 0xA, m_lServicedMedium 0x26,
        # node head nested at +4).
        assert layout.nested_offset(pdb, 'CDimm', ('m_lServicedLow',)) == 0xA
        assert layout.nested_offset(pdb, 'CDimm',
                                    ('m_lServicedMedium',)) == 0x26
        assert heads['low'] == 0xE and heads['med'] == 0x2A
        assert layout.nested_offset(pdb, 'CDimm', ('field_D6',)) == 0xD6
        assert layout.nested_offset(pdb, 'CDimm', ('field_DA',)) == 0xDA
        assert layout.nested_offset(pdb, 'CRes', ('field_40',)) == 0x40
    else:
        heads = _EXE_HEADS
    off = ctx['off'][side]

    # The exe's inlined predicate: almost-full = field_DA + 0x124F80 >u
    # field_D6.  The ours-side MemoryAlmostFull stub returns exactly this.
    almost_full = 1 if (((inp.get('da', 0) + 0x124F80) & 0xFFFFFFFF)
                        > inp.get('d6', 0)) else 0

    # CRes fixtures: vptr -> fake vtable, field_40 per set.
    for res, f40 in ((pres_a, inp.get('f40', 0)), (pres_b, 0)):
        m.uc.mem_write(res, struct.pack('<I', vtbl))
        m.uc.mem_write(res + 0x40, struct.pack('<I', f40))

    # Fake vtable: 16 identical slots on both sides (both sides call slot
    # +0xC here anyway; identical slots make the index moot by design).
    for i in range(16):
        m.uc.mem_write(vtbl + 4 * i, struct.pack('<I', STUB_PAGE + 0x800))

    # CDimm fixture.
    m.set_this(off['field_DA'], struct.pack('<I', inp.get('da', 0)))
    m.set_this(off['field_D6'], struct.pack('<I', inp.get('d6', 0)))
    m.uc.mem_write(chitin + 0x2FC, struct.pack('<I', chitin + 0x300))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # List heads + nodes ({next, prev, value}).  Heads are planted, never
    # stored back -- the drained list keeps its stale head on both sides.
    low, med = inp.get('low'), inp.get('med')
    if low == 'a':
        m.uc.mem_write(node_a, struct.pack('<III', node_b if low == 'ab'
                                           else 0, 0, pres_a))
        m.uc.mem_write(this + heads['low'], struct.pack('<I', node_a))
    elif low == 'ab':
        m.uc.mem_write(node_a, struct.pack('<III', node_b, 0, pres_a))
        m.uc.mem_write(node_b, struct.pack('<III', 0, 0, pres_b))
        m.uc.mem_write(this + heads['low'], struct.pack('<I', node_a))
    elif low == 'null':
        m.uc.mem_write(node_null, struct.pack('<III', 0, 0, 0))
        m.uc.mem_write(this + heads['low'], struct.pack('<I', node_null))
    if med == 'b':
        m.uc.mem_write(node_b, struct.pack('<III', 0, 0, pres_b))
        m.uc.mem_write(this + heads['med'], struct.pack('<I', node_b))

    if side == 'orig':
        for name, slot in (('EnterCriticalSection', addrs['enter_orig']),
                           ('LeaveCriticalSection', addrs['leave_orig'])):
            # Not compared: ours also takes the key table lock (field_314).
            m.add_stub({'name': name, 'kind': 'iat', 'addr': slot,
                        'inline_ok': True,
                        'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                        'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'CDimm::ReduceFreedList', 'kind': 'code',
                    'addr': addrs['rfree_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                    'addr': addrs['dump_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'free', 'kind': 'code', 'addr': 0x7E9689,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'plain', 'ret': 0})
    else:
        for name, key in (('EnterCriticalSection', 'enter_ours'),
                          ('LeaveCriticalSection', 'leave_ours')):
            # Not compared: ours also takes the key table lock (field_314).
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'inline_ok': True,
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'CDimm::ReduceFreedList', 'kind': 'code',
                    'addr': addrs['rfree_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                    'addr': addrs['dump_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'free', 'kind': 'iat', 'addr': addrs['free_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'plain', 'ret': 0})
        # ours-only: the exe inlines this predicate at every guard and in
        # the epilogue; excluded from calls_eq (inline_ok), the control
        # flow it drives still compares through both sides' branches.
        m.add_stub({'name': 'CDimm::MemoryAlmostFull', 'kind': 'code',
                    'addr': addrs['maf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'action': 'plain', 'default': {'ret': almost_full}})
    # NOTE machine.py's plain-stub path reads default['ret'], not the
    # top-level 'ret' key -- the per-set value must ride in 'default'.
    m.add_stub({'name': 'CRes::OnResourceFreed', 'kind': 'code',
                'addr': STUB_PAGE + 0x800, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'default': {'ret': inp.get('onfreed', 0)}})
    return m

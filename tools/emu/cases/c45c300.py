"""Emulation case for exe CGameAIBase::InsertResponse 0x45C300.

Runs InsertResponse(CAIResponse&, BOOL checkCurrentResponse, BOOL
clearActions) on a zeroed 0x598 CGameAIBase (tmp/t201/45c300.txt):

- Guard 0x45C402-0x45C440: check!=0 && m_curResponseSetNum >= 0 &&
  m_curScriptNum >= 0 && both equal the response's -> fall-through does 4
  CString dtors and jmp 0x45C6EA (early return, nothing queued).  Any
  single condition false jumps 0x45C4A2 (proceed) -- negative set/script
  numbers PROCEED to insert, exactly ours' source condition.
- ClearActions vcall 0x45C4A2-0x45C4B0: `cmp [esp+0x144],ebp; je skip`,
  else virtual slot 0x6C with ebp=0 pushed -- the case plants the real
  per-side vtable at this+0 and stubs each side's own ClearActions so the
  call record (receiver=this, arg FALSE) compares; slot 0x6C is asserted
  to reach the stub address at build time (exe 0x8485EC -> 0x44D640
  directly; ours' slot holds an ILT jmp thunk that lands on 0x4c0a20 --
  ours' linker byte-packs thunks, so vtable slots are odd addresses and
  the assert follows the E9 chain).
- Assignments 0x45C4B3-0x45C4D4: WORD +0x46A <- response.m_responseNum,
  +0x46C <- m_responseSetNum, +0x46E <- m_scriptNum, dword +0x470 = 1
  (m_interrupt = TRUE) -- the this-lane state compare.
- Node loop 0x45C4DA-0x45C689: walks response.m_actionList head at
  [resp+0xC] (CList node {next,prev,data}), builds the temp CAIAction
  from *node (real CAIObjectType::Set 0x40B6E0 x3 on +2/+3E/+7A, real
  CString::op= obj 0x7FCD07 on +C2/+C6, raw scalars), `push 0xD6` +
  operator new 0x7FC95B (seam #2 -> per-side same preseeded heap
  blocks), real CAIObjectType ctors 0x40AE80 x3 (push -1 = m_nInstance
  plant), inline empty-CString plants [0x8C1758] + CString::op= str
  0x7FCD57 x2 with the "" literal 0x8C5CF8, then real CAIAction::op=
  0x405090 (temp -> new) and CPtrList::AddTail 0x7FBE4E on this+0x412.

Conventions:
1.  Layout: ours' live PDB offsets asserted equal to the exe literals
    (m_queuedActions 0x412, m_curResponseNum 0x46A, m_curResponseSetNum
    0x46C, m_curScriptNum 0x46E, m_interrupt 0x470).
2.  Heap lane: the response struct, both list nodes and both data blobs
    AND the two operator-new products live in preseed_heap() blocks, so
    every byte the loop copies into the new CAIAction (scalars, the
    fixture CString pointer values, the -1 m_nInstance plants) replays
    into the heap snapshot and compares; the fixture CString pointers
    (0x2000xxxx) are never dereferenced -- the CString primitives are
    stubbed and only move the object dword.  Set fixture values are
    out-of-image so nothing is vptr_norm-zapped except exe/ours' own
    empty-string literals.
3.  operator new seam: exe `push 0xD6` / ours sizeof land as the size
    arg; rets script gives iteration 1 and 2 distinct blocks (a third
    call would fall to the default ret -- none exists per set).
4.  AddTail seam: stubbed at each side's own address (exe 0x7FBE4E /
    ours ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z), inline_ok=True;
    the loop's proof of visitation is the heap-lane copy bytes, the
    node linkage itself is implementation detail (c44c4b0 doctrine).
5.  ClearActions stub: inline_ok left FALSE so the call record
    compares -- same receiver (this), same arg (FALSE) on both sides;
    exe pushes ebp=0, ours the FALSE literal.
6.  CString primitives, c41cd60/c44c4b0 doctrine -- stubbed at each
    side's own address, assign_ecx one-level stores, inline_ok=True:
    op=(const CString&) deref=True, op=(const char*) deref=False (real
    body tails into a static-CRT slot and faults), copy ctor deref=True
    (same fault shape), ~CString plain ret.  In-image stored values
    (exe 0x8C1758 / 0x8C5CF8 literals, ours' Empty() singleton) are
    vptr_norm-normalized.
7.  Ours declares an extra unused local `CAIObjectType actorType`
    (ctor+dtor stack traffic only, no state): stack writes are outside
    the state compare (machine.final_state replays this/arg/heap only),
    and the CString dtor records are inline_ok -- the path difference
    is tolerated the same way ours' two CAIAction::op= (action = *node,
    *newNode = action) compare against the exe's single temp -> new
    op=: real code both sides, byte-equal products.

Undriven: none -- the four sets hit guard-all-true (bail), guard
mismatch, and the loop at 1 and 2 nodes; the loop exit (node.next==0)
is the only conditional besides the guard chain.
"""

import struct
from pathlib import Path

# exe-side literals, frozen listing values (tmp/t201/45c300.txt)
EXE_QUEUE = 0x412
EXE_RESPNUM = 0x46A
EXE_RESPSET = 0x46C
EXE_SCRIPTNUM = 0x46E
EXE_INTERRUPT = 0x470

CASE = {
    'name': 'CGameAIBase::InsertResponse',
    'short': 'InsertResponse',
    'exe': 0x45C300,
    'ours': ('map', '?InsertResponse@CGameAIBase@@QAEXAAVCAIResponse@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'vtab_orig': 0x8485EC,
        'vtab_ours': ('map', '??_7CGameAIBase@@6B@'),
        'clear_orig': 0x44D640,
        'clear_ours': ('map', '?ClearActions@CGameAIBase@@UAEXH@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'cassign_orig': 0x7FCD07,
        'cassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'csassign_orig': 0x7FCD57,
        'csassign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ccopy_orig': 0x7FC98F,
        'ccopy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def action_blob(i):
    """One fixture CAIAction (0xD6): distinctive scalars, CString object
    slots holding never-dereferenced out-of-image pointers."""
    b = bytearray(0xD6)
    struct.pack_into('<H', b, 0x00, 0x0100 + i)
    for k, o in enumerate((0x02, 0x3E, 0x7A)):     # CAIObjectType blobs
        struct.pack_into('<I', b, o, 0x20000010 + 0x10 * k + i)  # m_sName obj
        struct.pack_into('<i', b, o + 0x0A, -7 - k)              # m_nInstance
        struct.pack_into('<I', b, o + 0x18, 0x51E00000 + k)      # m_nClassMask
        struct.pack_into('<I', b, o + 0x28, 0x77 + k)            # m_nRadius
    struct.pack_into('<I', b, 0xB6, 0xA10001 + i)  # m_specificID
    struct.pack_into('<I', b, 0xBA, 0xA20002 + i)
    struct.pack_into('<I', b, 0xBE, 0xA30003 + i)  # lint: ok (fixture scalar)
    struct.pack_into('<I', b, 0xC2, 0x20000040 + i)  # CString obj
    struct.pack_into('<I', b, 0xC6, 0x20000050 + i)
    struct.pack_into('<i', b, 0xCA, 100 + i)       # m_dest.x
    struct.pack_into('<i', b, 0xCE, 200 + i)       # m_dest.y
    struct.pack_into('<I', b, 0xD2, 0x80000004 + i)  # m_internalFlags
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    resp_cell = blk_alloc(4)
    ck_cell = blk_alloc(4)
    cl_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('response', resp_cell, 4, 'ref'),
                 ('check', ck_cell, 4, 'val'),
                 ('clear', cl_cell, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameAIBase')
        got = (oo['m_queuedActions'][0], oo['m_curResponseNum'][0],
               oo['m_curResponseSetNum'][0], oo['m_curScriptNum'][0],
               oo['m_interrupt'][0])
        assert got == (EXE_QUEUE, EXE_RESPNUM, EXE_RESPSET, EXE_SCRIPTNUM,
                       EXE_INTERRUPT), got

    # heap-lane fixtures (convention 2): data blobs, list nodes, response,
    # then the two operator-new products -- allocation order fixes addresses
    D = m.preseed_heap(0x200, action_blob(0) + action_blob(1), 0)
    N = m.preseed_heap(0x20, b'', 0)
    nb = bytearray(0x20)
    struct.pack_into('<I', nb, 0x00, (N + 12) if inp['nodes'] >= 2 else 0)
    struct.pack_into('<I', nb, 0x08, D)
    if inp['nodes'] >= 2:
        struct.pack_into('<I', nb, 16, N)
        struct.pack_into('<I', nb, 20, D + 0xD6)
    m.uc.mem_write(N, bytes(nb))
    resp = bytearray(0x40)
    struct.pack_into('<H', resp, 0x00, inp['weight'])
    struct.pack_into('<H', resp, 0x02, inp['respNum'])
    struct.pack_into('<H', resp, 0x04, inp['respSet'])
    struct.pack_into('<H', resp, 0x06, inp['respScript'])
    struct.pack_into('<I', resp, 0x08, 0)          # CObject vptr slot
    struct.pack_into('<I', resp, 0x0C, N)          # m_pNodeHead
    R = m.preseed_heap(0x40, bytes(resp), 0)
    NB1 = m.preseed_heap(0x100, b'', 0)
    NB2 = m.preseed_heap(0x100, b'', 0)

    # plant the real per-side vtable and prove slot 0x6C is ClearActions.
    # ours' link puts ILT jmp thunks in the slot (odd byte-packed addresses,
    # e.g. 0x40bb13 -> jmp 0x4c0a20); follow E9 rel32 hops to the target.
    vtab = addrs['vtab_' + side]
    m.uc.mem_write(this + 0, struct.pack('<I', vtab))
    tgt = addrs['clear_' + side]
    clr = struct.unpack('<I', m.uc.mem_read(vtab + 0x6C, 4))[0]
    for _ in range(4):
        if clr == tgt:
            break
        assert m.uc.mem_read(clr, 1) == b'\xe9', (side, hex(clr), 'not a thunk')
        rel = struct.unpack('<i', m.uc.mem_read(clr + 1, 4))[0]
        clr = clr + 5 + rel
    assert clr == tgt, (side, hex(clr), hex(tgt))

    # guard inputs live in the object (pre-run plants, not compared)
    m.uc.mem_write(this + EXE_RESPSET, struct.pack('<H', inp['setNum']))
    m.uc.mem_write(this + EXE_SCRIPTNUM, struct.pack('<H', inp['scriptNum']))
    m.uc.mem_write(ck_cell, struct.pack('<I', inp['check']))
    m.uc.mem_write(cl_cell, struct.pack('<I', inp['clear']))

    # the vcall lands on each side's own stub (convention 5)
    m.add_stub({'name': 'ClearActions', 'kind': 'code',
                'addr': addrs['clear_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': NB1}, 'rets': [NB1, NB2]})
    # receiver this+0x412 and the new-node arg; node linkage is seam-side
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['addtail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    # CString primitives (convention 6)
    m.add_stub({'name': 'CString::op= obj', 'kind': 'code',
                'addr': addrs['cassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': 'assign_ecx', 'deref': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::op= str', 'kind': 'code',
                'addr': addrs['csassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': 'assign_ecx', 'deref': False,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::copy ctor', 'kind': 'code',
                'addr': addrs['ccopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': 'assign_ecx', 'deref': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::dtor', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


SETS = {
    # plain: guard off (check FALSE), clearActions TRUE, one queued node
    'plain': dict(check=0, clear=1, setNum=3, scriptNum=7,
                  respSet=3, respScript=7, weight=12, respNum=42, nodes=1),
    # guard-bail: check TRUE and set/script match (both >= 0) -> early
    # return; nothing queued, no ClearActions call, this untouched
    'guard-bail': dict(check=1, clear=1, setNum=3, scriptNum=7,
                       respSet=3, respScript=7, weight=12, respNum=42,
                       nodes=1),
    # guard mismatch: check TRUE but responseSetNum differs -> full insert
    'guard-mismatch': dict(check=1, clear=1, setNum=3, scriptNum=7,
                           respSet=4, respScript=7, weight=12, respNum=42,
                           nodes=1),
    # two nodes, no clear: loop x2, two new CAIAction products, two
    # AddTail records' worth of heap-lane copy bytes, no ClearActions
    'two-nodes': dict(check=0, clear=0, setNum=0, scriptNum=0,
                      respSet=0, respScript=0, weight=0x1234, respNum=7,
                      nodes=2),
}

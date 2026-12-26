"""0x40DBA0 CAIResponse::Set(const CAIResponse& response) -- teardown + re-copy.

Exe (listing at docs/evidence/40DBA0.md): SEH frame, then a delete-walk over
this's action list (per node: data [eax+8]; live actions get five
CString_Destruct 0x7fcc1a at +0xc6/+0xc2/+0x7a/+0x3e/+2 -- the inlined
~CAIAction -- then operator_delete 0x7fc984; NULL data skips), then real
CObList_RemoveAll 0x7fb278, then the WORD weight copy ([src] -> [this], the
+2/+4/+6 SHORTs are NOT touched), then a copy-walk over the source list:
operator_new(0xd6) 0x7fc95b, NULL result still AddTail'd, else the whole
CAIAction copy inlined (WORD opcode, [0x8c1758] pre-store + CAIObjectType::Set
0x40b6e0 at +2/+0x3e/+0x7a, dwords +0xb6/+0xba/+0xbe, CString_Construct
0x7fc98f at +0xc2/+0xc6, dwords +0xca/+0xce/+0xd2), then real
CPtrList_AddTail 0x7fbe4e, loop, ret 4.

Ours (src/CAIResponse.cpp:31) is the same body decomposed into real calls:
the delete-walk through inline GetNext + delete (sized operator delete +
single-side ~CAIAction), compat RemoveAll, m_weight copy, and per copied
action `new CAIAction(*action)` through the real user copy ctor
(src/CAIAction.cpp:181) + compat CTypedPtrList::AddTail.

Symmetric plumbing stubs:
- operator new -> scripted per-call returns to fixed case blocks.  The exe
  allocates the copied action (0xd6) AND, inside AddTail's NewNode
  0x7fb2c1, one plex block when the free list is empty -- and it always is
  here: real CObList_RemoveAll 0x7fb278 zeroes head/tail/count AND the free
  slot, then FreeChain(m_pBlocks -- the seeded block, freed through the
  inline_ok delete stub), so the old nodes are not
  reused.  The plex loop (0x7fb2d8-0x7fb2f7) carves blocksize 10 nodes at
  ret+4+12k chaining high->low, leaving m_pNodeFree at the LOWEST node
  (ret+4), so the pops hand out ret+4, ret+16, ...  Ours' compat AddTail
  ignores the free list and `new CNode`s through the SAME stub, so ours'
  rets interleave [action, node] with node = the address the exe's pop
  hands out.  Both sides then write the identical node fields.

List state (compat-shim scope, c443570 precedent): ours' CList never reads
or writes m_pNodeFree/m_pBlocks -- compat/mfc_list.h AddTail walks real
CNodes, RemoveAll deletes them, and the dead MFC fields are kept only for
layout parity -- so those two slots are pure allocator bookkeeping with no
observable behavior.  They are planted where the exe's own allocator ENDS:
with a copy-walk, RemoveAll re-allocates one plex (FreeChain frees the
seeded block through the inline_ok delete stub, then blocks = plex and the
carve leaves free = plex+4, and n pops leave free = plex+4+12n); with none,
RemoveAll leaves both 0 and nothing rewrites them.  The case re-snapshots
this_init after planting so the state compare starts from the planted list
(Machine.__init__ zeroes 'this' and snapshots there, and ours never rewrites
the slots).  Verdicts are EQUAL(state): the same final bytes, reached by
different write sequences.
- CAIObjectType::Set -> copy_ecx of the 0x3c-byte member (exe 0x40b6e0 /
  ours ?Set@CAIObjectType@@QAEXABV1@@Z).
- CString copy (exe CString_Construct 0x7fc98f / ours copy ctor
  ??0CString@@QAE@ABV0@@Z) -> assign_ecx; ours' operator= ??4CString stubbed
  too (the copy ctor may lower to it).
- CString dtor 0x7fcc1a / ??1CString inline_ok no-op (exe's delete-walk
  fires it five times per live action; ours' ~CAIAction is a single-side
  inline_ok stub, as in c40dae0).
- operator delete: exe 0x7fc984 cdecl / ours sized ??3@YAXPAXI@Z stdcall,
  action 'free', inline_ok.

List state: m_pBlocks 0 both sides so RemoveAll's plex FreeChain never
heap-frees.

Sets cover: delete-walk with a NULL-skip between two live deletes + one
copy, two copies off a two-deep source list (second pop off the same plex),
a source list empty (teardown + weight only), and an empty this (no deletes,
straight to the plex copy).  The weight is varied across all shapes,
including a negative WORD.
"""

import struct

CASE = {
    'name': 'CAIResponse::Set(CAIResponse const&)',
    'short': 'CAIResponse::Set',
    'exe': 0x40DBA0,
    'ours': ('map', '?Set@CAIResponse@@QAEXABV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIResponse',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'aiset_orig': 0x40B6E0,
        'aiset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'cc_orig': 0x7FC98F,
        'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'ceq_orig': 0x7FCD07,
        'ceq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cd_orig': 0x7FCC1A,
        'cd_ours': ('map', '??1CString@@QAE@XZ'),
        'actd_ours': ('map', '??1CAIAction@@QAE@XZ'),
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}

SCAL = (0xB6, 0xBA, 0xBE, 0xCA, 0xCE, 0xD2)


def make_action(m, PCH, op, sc):
    """A live CAIAction: opcode word, PCH pointers through the object
    members, edge-value scalars."""
    a = 0
    blk = None

    from machine import blk_alloc
    blk = blk_alloc(0xE0)
    m.uc.mem_write(blk, struct.pack('<H', op))
    for off in (2, 0x3E, 0x7A):
        for i in range(0x3C, 0, -4):
            m.uc.mem_write(blk + off + i - 4, struct.pack('<I', PCH))
    for off, v in zip(SCAL, sc):
        m.uc.mem_write(blk + off, struct.pack('<i', v))
    for off in (0xC2, 0xC6):
        m.uc.mem_write(blk + off, struct.pack('<I', PCH))
    a = blk
    return a


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    src = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('response', src, 4, 'ref')])

    # one LOCKED CString buffer for every planted pchData
    sbuf = blk_alloc(0x20)
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12

    # this's SHORTs: markers to prove only the weight slot is copied
    for off, v in ((0, 111), (2, 222), (4, 333), (6, 444)):
        m.uc.mem_write(this + off, struct.pack('<H', v))
    m.uc.mem_write(src, struct.pack('<H', inp.get('weight', 7) & 0xFFFF))

    # the exe's plex block for the FIRST AddTail after RemoveAll (planted
    # before the lists so the free/blocks seed below can point at it)
    plex = blk_alloc(0x80)                  # 4 + 12*10 = 124 <= 0x80
    m.uc.mem_write(plex, struct.pack('<I', 0))      # empty plex chain

    # this's list: live/NULL actions.
    acts = inp.get('this_acts', [])
    nodes = [blk_alloc(12) for _ in acts]
    for i, live in enumerate(acts):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        data = make_action(m, PCH, 0x11, (1, 2, 3, 4, 5, 6)) if live else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, data))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    # m_pNodeFree/m_pBlocks are compat-shim scope (c443570 precedent): ours'
    # CList never reads or writes the slots (compat/mfc_list.h AddTail walks
    # a real CNode, RemoveAll deletes nodes; the dead MFC fields are kept for
    # layout parity only), so they are planted where the exe's allocator ends
    # up: with a copy-walk the fresh plex leaves blocks = plex and free =
    # plex+4+12*n after n pops; with none, RemoveAll leaves both 0 and
    # nothing rewrites them.
    ncopies = len(inp.get('src_acts', []))
    free_seed = plex + 4 + 12 * ncopies if ncopies else 0
    blocks_seed = plex if ncopies else 0
    m.uc.mem_write(this + 8, struct.pack('<7I', 0, head, tail, len(acts),
                                         free_seed, blocks_seed, 10))
    # Machine.__init__ zeroes 'this' and snapshots this_init there, so re-
    # snapshot after planting: the planted list (incl. the free/blocks seed)
    # is the INITIAL state the state compare must start from -- ours never
    # writes the free/blocks slots, so on our side they persist unchanged.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # source list: live actions only (the exe derefs every data pointer)
    sacts = inp.get('src_acts', [])
    snodes = [blk_alloc(12) for _ in sacts]
    dests = []
    for i, act in enumerate(sacts):
        nxt = snodes[i + 1] if i + 1 < len(snodes) else 0
        prv = snodes[i - 1] if i > 0 else 0
        data = make_action(m, PCH, act['op'], act['sc'])
        dests.append(data)
        m.uc.mem_write(snodes[i], struct.pack('<III', nxt, prv, data))
    shead = snodes[0] if snodes else 0
    stail = snodes[-1] if snodes else 0
    m.uc.mem_write(src + 8, struct.pack('<7I', 0, shead, stail, len(sacts),
                                        0, 0, 10))

    # --- symmetric plumbing: inline_ok, only writes/final state compare ---
    # The exe's free list is empty after RemoveAll, so its FIRST AddTail
    # plex-allocates one block (CPlex::Create carves blocksize nodes at
    # ret+4+12k chaining high->low, free head ends at the LOWEST carved node
    # ret+4); pops hand out ret+4, ret+16, ...  Ours' compat AddTail news its
    # own 12-byte node through the same stub at that popped address.
    rets_o = []
    rets_u = []
    for i, d in enumerate(dests):
        rets_o.append(d)
        if i == 0:
            rets_o.append(plex)             # CPlex::Create's operator new
        rets_u.append(d)
        rets_u.append(plex + 4 + 12 * i)    # ours' node = the exe's pop
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'rets': rets_o if side == 'orig' else rets_u,
                'inline_ok': True})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['aiset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'copy_ecx', 'n': 0x3C, 'ret': 'ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CString copy', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_' + side],
                'conv': 'cdecl' if side == 'orig' else 'stdcall',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'arg_masks': [0] if side == 'orig' else [0, 0xFF],
                'action': 'free', 'inline_ok': True})
    if side == 'ours':
        # ours' ~CAIAction fires only when compiled out-of-line; the exe
        # inlines it (five CString dtors + operator delete), so this stays a
        # harmless single-side stub
        m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                    'addr': addrs['actd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    else:
        # exe reads the CString::operator=(char const*) import shape when a
        # copy lowers to it; defensive, never fires in this body
        m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                    'addr': addrs['ceq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                    'addr': addrs['ceq_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    return m


SETS = {
    # delete-walk with a NULL-skip between two live deletes, then one copy
    'onto-populated': dict(
        this_acts=[1, 0, 1],
        src_acts=[dict(op=42, sc=(1, -1, 0x7FFFFFFF, -2, 5, -5))],
        weight=7),
    # two copies: first AddTail plex-allocates, second pops the same plex;
    # distinct opcodes/scalars per source action
    'two-copies': dict(
        this_acts=[1, 1],
        src_acts=[dict(op=0xFFFF, sc=(-1, 0x7FFFFFFF, -2, 5, -5, 0)),
                  dict(op=0x1234, sc=(-0x80000000, 7, -7, 9, -9, 3))],
        weight=0xFFFE),
    # source empty: teardown + weight copy only, no opnew at all
    'src-empty': dict(this_acts=[1], src_acts=[], weight=0x7FFF),
    # empty this: no delete-walk work, straight to the plex copy
    'empty-this': dict(
        this_acts=[],
        src_acts=[dict(op=1, sc=(-3, 3, 1, -1, 2, -2))],
        weight=0x8000),
}

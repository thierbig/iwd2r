"""0x40E5D0 CAIResponseSet::Add(const CAIResponse& response) -- copy + append.

Exe (listing at docs/evidence/40E5D0.md): SEH frame; operator_new(0x24)
0x7fc95b for a fresh CAIResponse; on NULL the je at 0x40e62f xor's esi and
STILL falls into the Set call with ecx=0 -- that arm faults in the real exe
and is not drivable (the stub always returns a real block); the live arm
runs CPtrList_Construct 0x7fb239 (inner CPtrList vptr + head/tail/count/
free/blocks zeroed + blocksize 0xa) plus four WORD -1 stores at +0/+2/+4/+6,
then the whole CAIResponse::Set 0x40dba0 (the row-1 body, natively: RemoveAll
no-op on the fresh list, per-action opnew(0xd6) + inlined CAIAction copy +
real CPtrList_AddTail 0x7fbe4e whose NewNode 0x7fb2c1 plex-allocates on the
first pop), then movsx of the weight WORD and `add [ebx+0x1c],ecx`
(m_weightTotal +=), then the OUTER real CPtrList_AddTail 0x7fbe4e appends
the copy, SEH restore, ret 4.

Ours (src/CAIResponse.cpp:158): `CAIResponse* copy = new CAIResponse();
copy->Set(response); m_weightTotal += copy->m_weight;
m_responseList.AddTail(copy);` -- the same body decomposed into real calls;
the inner Set is row 1's ours (?Set@CAIResponse@@QAEXABV1@@Z) and the outer
AddTail is compat CTypedPtrList -> CPtrList -> CList (mfc_list.cpp keeps the
out-of-line hop, c46d7e0 precedent).

Symmetric plumbing stubs (inherited verbatim from c40dba0, same opnew rets
script):
- operator new: exe [newresp, d_a0, plex1, d_a1, ...] -- the FIRST inner
  AddTail plex-allocates one block (CPlex::Create carves blocksize 10 nodes
  chaining high->low, free head ends at the lowest carved node plex1+4) and
  later pops come off that free list with no operator new; ours
  [newresp, d_a0, node0, d_a1, node1, ..., f_outer] -- ours' compat AddTail
  ignores the free list and news a real 12-byte CNode through the SAME stub
  at the address the exe's pop hands out.
- CAIObjectType::Set / CString copy / CString dtor / operator delete /
  ~CAIAction(ours, single-side): the same inline_ok plumbing as c40dba0;
  they fire inside the natively-run CAIResponse::Set interior exactly as in
  row 1 (and not at all when the source list is empty).

Outer-list seeding (c40dd90 recipe -- the exe READS m_pNodeFree at pop
time, so the slot cannot be pre-planted with end values): this's outer
m_pNodeFree is planted = f_outer, a 12-byte case block whose pNext slot is
planted = f_outer itself (self-pointing terminal), and m_pBlocks is 0, so
the outer NewNode takes the POP path -- free slot <- [f_outer] read BEFORE
the pNext overwrite at 0x7fb2fe/0x7fb30c, i.e. it ends at f_outer -- and no
plex allocation happens.  Ours' compat AddTail never reads or writes
m_pNodeFree/m_pBlocks (compat-shim scope, c443570 precedent) and news its
CNode AT f_outer through the same stub, so both sides end with
free = f_outer, blocks = 0 and identical node bytes at f_outer
(pNext 0 / pPrev old tail / data newresp).

Compared lanes: `this` (the 0x20 CAIResponseSet) is the only compared
region that changes -- head/tail/count move to f_outer and m_weightTotal
grows by the sign-extended weight WORD (movsx, so 0xffff adds -1).  The
fresh CAIResponse, its inner list, the copied actions, both plex/node
blocks and the source list all live in the blk arena, which final_state
never replays (machine._region classifies it 'other').  Verdicts are
EQUAL(state): same final bytes, different write sequences (the exe writes
the free slot on every pop and zeroes the node data before storing, ours
leaves the planted free value and lets the CNode ctor store data directly).

Sets cover: append onto an empty set, append onto a one-deep set (second
node chains off a live tail), a two-action source copy, an empty source
(no inner operator new at all), and a negative weight (0xffff movsx).
"""

import struct

CASE = {
    'name': 'CAIResponseSet::Add(CAIResponse const&)',
    'short': 'CAIResponseSet::Add',
    'exe': 0x40E5D0,
    'ours': ('map', '?Add@CAIResponseSet@@QAEXABVCAIResponse@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIResponseSet',
    'this_size': 0x20,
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
    return blk


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    src = blk_alloc(0x24)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('response', src, 4, 'ref')])

    # one LOCKED CString buffer for every planted pchData
    sbuf = blk_alloc(0x20)
    m.uc.mem_write(sbuf, struct.pack('<iii', -1, 4, 4))
    m.uc.mem_write(sbuf + 12, b'AC\x00\x00')
    PCH = sbuf + 12

    # the exe's plex for the FIRST AddTail inside CAIResponse::Set (planted
    # before the node blocks so the rets script below can point at it)
    plex = blk_alloc(0x80)                  # 4 + 12*10 = 124 <= 0x80
    m.uc.mem_write(plex, struct.pack('<I', 0))      # empty plex chain

    # the fresh CAIResponse both sides' operator new hands out (reserved so
    # the bump cursor never lands inside it)
    newresp = blk_alloc(0x24)

    # outer free node: pNext planted = f_outer (self-pointing terminal) so
    # the exe's post-pop m_pNodeFree equals ours' never-written planted
    # value; pPrev/data are overwritten by both sides' AddTail paths
    f_outer = blk_alloc(12)
    m.uc.mem_write(f_outer, struct.pack('<III', f_outer, 0, 0))

    # this (CAIResponseSet): outer CPtrList 7 dwords at +0, weightTotal
    # +0x1C.  m_pNodeFree = f_outer, m_pBlocks = 0 -> the outer NewNode pops
    # the seeded node instead of plex-allocating (c40dd90 recipe).
    pre = inp.get('pre_acts', 0)
    nodes = [blk_alloc(12) for _ in range(pre)]
    for i in range(pre):
        nxt = nodes[i + 1] if i + 1 < pre else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, 0))
    head = nodes[0] if pre else 0
    tail = nodes[-1] if pre else 0
    m.uc.mem_write(this, struct.pack('<7I', 0, head, tail, pre,
                                     f_outer, 0, 10))
    m.uc.mem_write(this + 0x1C, struct.pack('<i', 0))
    # Machine.__init__ zeroes 'this' and snapshots this_init there, so re-
    # snapshot after planting: the planted list IS the initial state the
    # state compare must start from.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # source CAIResponse: weight WORD at +0, inner CPtrList at +8
    sacts = inp.get('src_acts', [])
    m.uc.mem_write(src, struct.pack('<H', inp.get('weight', 7) & 0xFFFF))
    snodes = [blk_alloc(12) for _ in sacts]
    dests = []
    for i, act in enumerate(sacts):
        nxt = snodes[i + 1] if i + 1 < len(snodes) else 0
        prv = snodes[i - 1] if i > 0 else 0
        data = make_action(m, PCH, act['op'], act['sc'])
        dests.append(data)
        m.uc.mem_write(snodes[i], struct.pack('<III', nxt, prv, data))
    shead = snodes[0] if sacts else 0
    stail = snodes[-1] if sacts else 0
    m.uc.mem_write(src + 8, struct.pack('<7I', 0, shead, stail, len(sacts),
                                        0, 0, 10))

    # --- symmetric plumbing: inline_ok, only writes/final state compare ---
    rets_o = [newresp]
    rets_u = [newresp]
    for i, d in enumerate(dests):
        rets_o.append(d)
        if i == 0:
            rets_o.append(plex)             # CPlex::Create's operator new
        rets_u.append(d)
        rets_u.append(plex + 4 + 12 * i)    # ours' node = the exe's pop
    rets_u.append(f_outer)                  # ours' outer CNode (exe pops)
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
        # inlines it, so this stays a harmless single-side stub (c40dba0)
        m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                    'addr': addrs['actd_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    else:
        # defensive CString operator= shapes, never fire in this body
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
    # append onto an empty set: outer NewNode pops the seeded free node
    'add-to-empty': dict(
        src_acts=[dict(op=42, sc=(1, -1, 0x7FFFFFFF, -2, 5, -5))], weight=7),
    # append onto a one-deep set: pPrev = the live tail, tail->pNext store
    'add-second': dict(
        pre_acts=1,
        src_acts=[dict(op=0x1234, sc=(-0x80000000, 7, -7, 9, -9, 3))],
        weight=0xFFFE),
    # two-action source: first inner AddTail plex-allocates, second pops
    'src-two-actions': dict(
        src_acts=[dict(op=1, sc=(-3, 3, 1, -1, 2, -2)),
                  dict(op=0xFFFF, sc=(-1, 0x7FFFFFFF, -2, 5, -5, 0))],
        weight=0x7FFF),
    # empty source: no inner operator new, Set is a no-op walk
    'src-empty': dict(src_acts=[], weight=3),
    # negative weight: movsx of 0xffff makes weightTotal go DOWN by one
    'negative-weight': dict(
        src_acts=[dict(op=9, sc=(4, -4, 2, -2, 1, -1))], weight=0xFFFF),
}

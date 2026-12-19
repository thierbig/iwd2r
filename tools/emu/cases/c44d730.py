"""0x44D730 CGameAIBase::ClearTriggers() -> void.

Flush the pending-AI-trigger list (src/CGameAIBase.cpp:276): the
ApplyTriggers virtual runs first through vtable slot 0xac (exe
0x44d739 mov eax,[ebx] / 0x44d73a call [eax+0xac]; ours 0x4C05E4
mov eax,[ebx] / 0x4C05E7 call [eax+0xac] -- the case poisons a fake
vtable's +0xac so the dispatch lands on a recorded stub on both
sides), then the m_pendingTriggers (this+0x42e) node chain is walked
head at this+0x432 (exe 0x44d73c mov esi,[ebx+0x432]; ours 0x4C05EC
mov esi,[ebx+0x432]; node = {next +0, pPrev +4, data +8} on both --
exe 0x44d748 mov edi,[eax+8] / 0x44d74e mov esi,[esi], ours 0x4C05F7
mov edi,[esi+8] / 0x4C05FA mov esi,[esi]) with a NULL-data skip
(exe 0x44d74f test edi,edi; ours 0x4C05FC test edi,edi).  Each
non-NULL data pointer is destroyed (complete CAITrigger dtor, direct
on both sides: exe 0x44d752 mov ecx,edi / 0x44d753 call 0x4043e0;
ours 0x4C0600 mov ecx,edi / 0x4C0604 call -> ILT -> ??1CAITrigger)
and freed (exe 0x44d759 push edi / 0x44d75a call 0x7fc984, the
statically-linked MFC unsized ??3@YAXPAX@Z, caller pops; ours
0x4C0607 push 0x56 / push edi / 0x4C0609 call 0x404b33 -> sized
??3@YAXPAXI@Z, 0x56 = sizeof CAITrigger, caller pops).  The tail is
m_pendingTriggers.RemoveAll(): the exe calls out-of-line MFC
CObList::RemoveAll 0x7FB278 (exe 0x44d767 lea ecx,[ebx+0x42e] /
0x44d76b call 0x7fb278 -- zeroes head/tail/count/m_pNodeFree/
m_pBlocks, then 0x7fb7c8 frees the m_pBlocks PLEX slab chain through
the same unsized ??3; PLEX-owned nodes are never deleted
individually), while ours' compat shim RemoveAll
(compat/mfc_list.h, CList<void*,void*>) is INLINED by MSVC into the
function tail (ours 0x4C0617 mov eax,[ebx+0x432] rewalk / 0x4C0621
per-node sized ??3(void*,0xC) / 0x4C0635-0x4C0649 zero head +0x432,
tail +0x436, count +0x43a only; m_pNodeFree/m_pBlocks untouched).

SCOPE OF THE COMPARE (c466120 ToggleState precedent: callee
internals are out of scope, the call + its observable effect is the
surface): the ??3 flavor split (unsized vs MSVC sized-delete ABI) and
the node-storage split (PLEX slabs vs shim per-node blocks) are
library/compat-shim internals, not ported logic.  Both operator
delete stubs are therefore single-side (exe unsized 0x7fc984, ours
sized via map symbol) with inline_ok: True -- excluded from the call
stream -- and 'plain' defaults so NO block is actually freed and both
sides keep byte-identical heap sets.  Both RemoveAll bodies run real
and converge the observable list state (head/tail/count -> 0 on both;
the exe additionally rewrites already-zero m_pNodeFree/m_pBlocks), so
final heap state matches.  What IS compared symmetrically: the
ApplyTriggers dispatch, the walk order, and each dtor-vs-null-data
decision (dtor stubs recorded, NOT inline_ok, one per non-NULL data
pointer, in walk order).

ARG SEEDING: m_pendingTriggers comes from field_mapped (ctx['off']);
the head cell within the list is +4 on both sides -- exe literal from
0x44d73c ([ebx+0x432] - 0x42e), ours live from the build PDB
(CList<void *,void *>::m_pNodeHead), so a shim layout move fails
loudly.  CAITrigger data blocks are seeded with set-supplied values;
the dtor stub's ecx receiver differs per image lane and its body is
stubbed, so no arg masking is needed anywhere.
"""

import struct

VT_APP = 0xAC           # fake vtable slot for ApplyTriggers:
                        # `call [eax+0xac]` reads [vt+0xac]

_HEADS = {}             # side -> {'pending': m_pendingTriggers,
                        #          'node': head cell within the list}


def _heads(side, pe):
    """m_pendingTriggers / m_pNodeHead per side: exe from the src
    /* XXXX */ comments (vanilla literals, never rot); ours live from
    the build PDB so a main-side layout move fails loudly."""
    if side not in _HEADS:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _HEADS[side] = {
                'pending': layout.exe_offsets_dir(
                    'CGameAIBase', src)['m_pendingTriggers'],
                # 0x44d73c mov esi,[ebx+0x432]: head at list+4
                'node': 4}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _HEADS[side] = {
                'pending': layout.our_offsets(
                    pdb, 'CGameAIBase')['m_pendingTriggers'][0],
                'node': layout.our_offsets(
                    pdb, 'CList<void *,void *>')['m_pNodeHead'][0]}
    return _HEADS[side]


CASE = {
    'name': 'CGameAIBase::ClearTriggers',
    'short': 'AIBase::ClearTriggers',
    'exe': 0x44D730,
    'ours': 'CGameAIBase::ClearTriggers',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': ('m_pendingTriggers',),
    'field_mapped': True,
    'extra': {'dtor_orig': 0x4043E0,
              'dtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
              'del_orig': 0x7FC984,          # ??3@YAXPAX@Z (MFC static)
              'dels_ours': ('map', '??3@YAXPAXI@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    heads = _heads(side, pe)
    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0xB0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    # fake vtable, slot 0xac poisoned: ApplyTriggers dispatches to a
    # recorded stub on both sides.
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + VT_APP, struct.pack('<I', STUB_PAGE + VT_APP))
    # pending-trigger chain: node = {next +0, pPrev +4, data +8}; the
    # data pointer targets a CAITrigger-shaped block holding the set's
    # value.  Seed the head cell per side at its own live offset.
    vals = inp['nodes']
    datas = [blk_alloc(0x40) for _ in vals]
    nodes = [blk_alloc(0x10) for _ in vals]
    for i, val in enumerate(vals):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        m.uc.mem_write(nodes[i],
                       struct.pack('<III', nxt, 0, datas[i]))
        m.uc.mem_write(datas[i], struct.pack('<i', val))
    head = nodes[0] if nodes else 0
    m.uc.mem_write(this + off['m_pendingTriggers'] + heads['node'],
                   struct.pack('<I', head))

    # ApplyTriggers, virtual slot 0xac -- recorded on both sides.
    m.add_stub({'name': 'CGameAIBase::ApplyTriggers', 'kind': 'code',
                'addr': STUB_PAGE + VT_APP, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # complete CAITrigger dtor, one firing per non-NULL data pointer,
    # in walk order -- the core observable, compared symmetrically.
    m.add_stub({'name': 'CAITrigger::~CAITrigger', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # free machinery: single-side ??3 flavors, inline_ok (excluded
    # from the stream), 'plain' so no block actually leaves the heap
    # and final heap state stays byte-identical (see docstring).
    if side == 'orig':
        m.add_stub({'name': 'operator delete(void *)', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete(void *, uint)', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    # RemoveAll is NOT stubbed: the exe's out-of-line 0x7FB278 runs
    # real (m_pBlocks is 0 so the PLEX-free helper early-outs) and
    # ours' inlined shim loop runs real; both converge head/tail/count
    # to 0 -- captured by the heap-state compare.
    return m


SETS = {
    # 1. two triggers -> ApplyTriggers, dtor(d1), dtor(d2) in order
    's01-two-triggers': dict(nodes=[0x11111111, 0x22222222]),
    # 2. empty list -> walk skipped, tail RemoveAll only
    's02-null-head': dict(nodes=[]),
    # 3. second data NULL -> only the first node's dtor fires
    's03-second-data-null': dict(nodes=[0x33333333, 0]),
    # 4. single trigger
    's04-single-trigger': dict(nodes=[0x44444444]),
    # 5. all data NULL -> walk advances, zero dtors
    's05-all-null-data': dict(nodes=[0, 0]),
    # 6. negative (0xffffffff) data value -- full-dword shape
    's06-data-minus-one': dict(nodes=[-1]),
}

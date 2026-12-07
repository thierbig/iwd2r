"""0x5760B0 CProjectileArea8507C8::AIUpdate() -- the one-shot area
strike's per-tick self-destruct (evidence docs/evidence/5760B0.md;
scratch listings /tmp/task97-nsb10/{exe,ours}-5760B0.txt, all addresses
listing-verified).

Shape (both sides, listing-identical): SEH prologue; the body is three
virtual calls through the object's own vtable -- GetTargets [eax+0x90]
(std::list<LONG> BY VALUE, sret = `lea ecx,[esp+8]` exe / [ebp-0x14]
ours, the &sret pushed), ApplyToTargets [edx+0x94] (&list pushed),
RemoveSelf [edx+0x74] -- then the std::list<LONG> dtor INLINED: walk
sentinel->_Next, unlink each value node ({_Next @0, _Prev @4, value
@8}, 0xC bytes) and free it, then free the sentinel.  Exe: per node
`push eax; call 0x7FC984` (unsized operator delete, cdecl no-pop --
the function itself does `add esp,4`), counter = list _Size at [esp+
0x10] decremented per node.  Ours 0x6c0790: identical walk but the
frees are the C++14 SIZED delete `push 0xC; push eax; call 0x404bc4`
(ILT thunk `jmp 0xb9af83` = ??3@YAXPAXI@Z, build map) -- ours' STL
allocator deallocates with the sized flavor, the exe's VC6 STL with
the unsized one.  The stub records the freed POINTER only (nargs 1
both sides): the freed-pointer sequence (first->last, then sentinel)
is the behavioural payload of this row, the size argument is
allocator metadata, and normalizing the flavors away is the same
stdlib-codegen waiver class as the CString lowering pairs in c5596a0.
A rebuild that flips ours' delete ORDER (modern MSVC walks
sentinel->_Next forward, same as VC6 -- verified in the listing) or
free count lands as DIFF and is a finding.

Fixture: synthetic vtable blob on `this` (this_size 0x700, the
c576080 ctor row's measured size -- the class is memberless, the
parent is CProjectileArea) with the three slots stamped to
STUB_PAGE+0x100/0x104/0x108, registered per side under the same
names.  The GetTargets vstub builds the list per side: exe list
object is the 12-byte VC6 {_Imp empty base, _Head, _Size} (the dtor
reads _Head [esp+0xC] / _Size [esp+0x10]), ours' is {head, size} at
the sret slot -- each side's stub writes its OWN layout referencing
the SAME sentinel/node blobs, whose addresses are identical via
deterministic blk_alloc; the blobs are 'other'-region (exempt from
the state compare), the compared payload is the three recorded
virtual calls plus the operator-delete sequence.  The &list /
&sret arguments normalize to 'STACK*' on both sides.  Node values
are never read by AIUpdate (ApplyToTargets is a stub); planted for
realism only.

SETS cover: empty list (sentinel self-loop -- both dtors' je arms,
exactly one delete), one node, two nodes with edge values (0 and
negative), three nodes (full walk; delete order node1..node3,
sentinel).  n is the only branch input of the row.
"""

import struct
from pathlib import Path

# exe-side seam, frozen listing literal (evidence 5760B0.md, scratch
# listing 0x576117/0x576131)
EXE_OD = 0x7FC984    # unsized operator delete(void*)

CASE = {
    'name': 'CProjectileArea8507C8::AIUpdate',
    'short': 'CProjectileArea8507C8::AIUpdate',
    'exe': 0x5760B0,
    'ours': ('map', '?AIUpdate@CProjectileArea8507C8@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {
        'od_orig': 0x7FC984,
        'od_ours': ('map', '??3@YAXPAXI@Z'),   # sized operator delete
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # synthetic vtable: AIUpdate dispatches GetTargets/ApplyToTargets/
    # RemoveSelf through [this+0]+0x90/0x94/0x74 on both sides
    vt = blk_alloc(0x100)
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x90, struct.pack('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(vt + 0x94, struct.pack('<I', STUB_PAGE + 0x104))
    m.uc.mem_write(vt + 0x74, struct.pack('<I', STUB_PAGE + 0x108))

    # the std::list<LONG> GetTargets returns: value nodes + sentinel,
    # {_Next, _Prev, value} 0xC each, wired circularly (sentinel->Next =
    # first, first->Prev = sentinel, last->Next = sentinel, sentinel->Prev
    # = last; empty = self-loop)
    n = inp['n']
    nodes = [blk_alloc(0xC) for _ in range(n)]
    sentinel = blk_alloc(0xC)
    for i, nd in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < n else sentinel
        prv = nodes[i - 1] if i else sentinel
        val = inp['vals'][i] if i < len(inp['vals']) else 0
        m.uc.mem_write(nd, struct.pack('<IIi', nxt, prv, val))
    m.uc.mem_write(sentinel,
                   struct.pack('<IIi',
                               nodes[0] if n else sentinel,
                               nodes[-1] if n else sentinel, 0))

    # GetTargets (slot 0x90): fills the sret slot in each side's own
    # list layout -- exe 12-byte VC6 {_Imp base, _Head, _Size}, ours
    # {head, size} -- and returns &sret (STACK* both sides)
    if side == 'orig':
        wr = [(0, [0, sentinel, n])]
    else:
        wr = [(0, [sentinel, n])]
    m.add_stub({'name': 'CProjectileArea8507C8::GetTargets', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'arg0',
                'default': {'writes': wr}})
    # ApplyToTargets (slot 0x94) and RemoveSelf (slot 0x74): recorded,
    # body-less -- their invocation ORDER around the dtor is the point
    m.add_stub({'name': 'CProjectileArea8507C8::ApplyToTargets',
                'kind': 'code', 'addr': STUB_PAGE + 0x104,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {}})
    m.add_stub({'name': 'CProjectileArea8507C8::RemoveSelf',
                'kind': 'code', 'addr': STUB_PAGE + 0x108,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {}})
    # node deallocation: exe unsized delete 0x7FC984, ours sized delete
    # through the ILT thunk (the stub sits at the map-resolved real
    # ??3@YAXPAXI@Z, so the one-instruction thunk executes then lands
    # here).  nargs 1 both sides -- see docstring.
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['od_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    return m


W = dict(n=2, vals=(0x1234, -1))

SETS = {
    # empty list: sentinel self-loop, both dtors fall straight to the
    # sentinel free (exe je 0x57612c / ours je 0x6c0807) -- exactly one
    # operator delete
    'empty': dict(W, n=0, vals=()),
    # one target
    'one': dict(W, n=1, vals=(7,)),
    # two targets, edge values 0 and negative
    'two': dict(W),
    # three targets: full walk, delete order first..last then sentinel
    'three': dict(W, n=3, vals=(0x1234, -5, 100)),
}

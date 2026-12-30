"""CASE 0x403FB0 CAICondition::Set(const CAICondition&) -> void
(ours ?Set@CAICondition@@QAEXABV1@@Z, src/CAICondition.cpp:27; thiscall ret 4,
one 'ref' arg = the source CAICondition, m_triggerList.m_pHead at +4).

Shape: both sides walk the source CPtrList inline -- no GetHeadPosition/
GetNext calls on either side (exe `mov eax,[esp+0x18]; mov ebp,[eax+4]`
loads the head @0x403FC8-0x403FCC, loop advances `mov ebp,[ebp]` /
`mov edi,[eax+8]` (pNext +0, data +8) @0x403FD8-0x403FDE; ours
`mov esi,[ebp+8]; mov esi,[esi+4]` @0x46ba14, `mov edi,[esi+8];
mov esi,[esi]` @0x46ba17-0x46ba25 -- same node layout, traversal order of
the data-load vs advance differs only).  Per node: exe `push 0x56;
call 0x7FC95B` (operator new import) + `add esp,4` @0x403FE8-0x403FEF,
NULL-guard `test esi,esi; je 0x404060`; ours `push 0x56; call 0x408652`
(ILT -> ??2@YAPAXI@Z 0xb9c005) + `add esp,4` @0x46ba2E, same guard.
Copy of the 0x56-byte CAITrigger: exe INLINES the copy ctor (c4816b0
shape -- scalar stores, empty-CString init `mov edx,[0x8C1758]` into
new+6, `call 0x40B6E0` CAIObjectType::Set recv new+6 arg src+6, three
flag dwords +0x42/+0x46/+0x4A, two `call 0x7FC98F` op=CString recv
new+0x4E/new+0x52 @0x403FF0-0x404040); ours CALLS the real copy ctor
`call 0x412b7f` (ILT -> ??0CAITrigger@@QAE@ABV0@@Z 0x488800) @0x46ba3E,
whose internals stub exactly like the c4816b0 row (ours-only big ctor +
two ??0CString inline_ok; Set and op=CString shared pairs).  Then
`push esi; mov ecx,[esp+0xc]; call 0x7FBE4E` (exe MFC import
CPtrList::AddTail(void*), recv = this since m_triggerList sits at +0 and
CAICondition has no vptr) @0x40404F-0x40405B; ours `push eax;
mov ecx,ebx; call 0x41df0c` (ILT -> ?AddTail@CPtrList@@QAEPAU__POSITION@@
PAX@Z 0x902010) @0x46ba46.  Loop on the node pointer; `ret 4`.

Fixture doctrine (c4816b0): the copy's callees (CAIObjectType::Set,
CString op=CString) and the list/new contracts (operator new,
CPtrList::AddTail) are out-of-scope contracts stubbed under shared names
on BOTH sides -- the MFC import thunks 0x7FC95B/0x7FBE4E have no real
bodies in the exe, and ours' list node/heap machinery belongs to
mfc_list.obj/MSVCRT.  The operator::new stub hands back a scripted
per-call block pair (rets [nb1, nb2]) so each iteration copies into a
fresh heap block on both sides.  Ours' copy ctor runs REAL (0x488800 via
the ILT) so its construction calls pair per c4816b0.  Residual
asymmetry: the exe's ONE surviving inline store of [0x8C1758] at new+6
has no ours-side twin (the big ctor is silenced), so the write-seqs
differ by that one event while the final states match: vptr_norm zaps
the exe's own-image pointer to 0 (heap lane) and ours never writes
new+6.  Expected verdict: EQUAL(state) -- identical final states, the
single construction-store event documented as compiler traffic
(inline-vs-call + dead-store elision), same as c4816b0.

Expected final state: per iteration the new block holds the source
trigger's word id, dword specificID and the three flag dwords
+0x42/+0x46/+0x4A (last iteration wins for the shared rets pair when
two nodes carry different content), everything else 0 on both sides;
`this` untouched (AddTail stubbed), source untouched.
"""
import struct

CASE = {
    'name': 'CAICondition::Set(const CAICondition&)',
    'short': 'Set: inline list walk, per-node new+CAITrigger copy (exe inline ctor vs ours real ctor) + AddTail(this)',
    'exe': 0x403FB0,
    'ours': ('map', '?Set@CAICondition@@QAEXABV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAICondition',
    'this_size': 0x10,           # vptr + m_pHead + m_pTail + m_nCount (CPtrList base)
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # exe's [0x8C1758] store at new+6 vs ours' never-written slot
    'returns': 'void',
    'extra': {
        'new_orig': 0x7FC95B,    # exe operator new import thunk
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addtail_orig': 0x7FBE4E,  # exe MFC import CPtrList::AddTail(void*)
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'set_orig': 0x40B6E0,    # exe CAIObjectType::Set (field-copy)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'opcs_orig': 0x7FC98F,   # exe MFC operator=(const CString&)
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

THIS_SIZE = 0x10
TRIG_SIZE = 0x56


def _trig(t):
    """0x56-byte CAITrigger image: id word, specificID dword, filler in the
    cause span, three flag dwords, sentinel slots for the two string data
    pointers (never dereferenced: op=CString is stubbed)."""
    return (struct.pack('<H', t['id'])
            + struct.pack('<i', t['spec'])
            + bytes([0xAA]) * 0x3C
            + struct.pack('<III', t['f1'], t['f2'], t['f3'])
            + struct.pack('<II', 0x11111111, 0x22222222))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nb1 = blk_alloc(TRIG_SIZE)                 # operator::new rets[0]
    nb2 = blk_alloc(TRIG_SIZE)                 # operator::new rets[1]
    srcc = blk_alloc(THIS_SIZE)                # source condition (arg)
    n1 = blk_alloc(12)                         # CPtrList node: pNext/pPrev/data
    n2 = blk_alloc(12)
    t1 = blk_alloc(TRIG_SIZE)
    t2 = blk_alloc(TRIG_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('src', srcc, THIS_SIZE, 'ref')])

    # Source list chain: srcc.m_pHead (+4) -> n1 -> n2 (per inp['n']),
    # each node's data (+8) at its trigger block.  Heap addresses land at
    # identical pool offsets on both sides (same alloc order).
    nodes = [(n1, t1), (n2, t2)][:inp['n']]
    for i, (node, trig) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, trig))
        m.uc.mem_write(trig, _trig(trig if isinstance(trig, dict) else inp['t1']))
    m.uc.mem_write(t1, _trig(inp['t1']))
    m.uc.mem_write(t2, _trig(inp['t2']))
    head = nodes[0][0] if nodes else 0
    m.uc.mem_write(srcc, struct.pack('<II', 0, head))

    def stub(name, addr, nargs, pop, conv='thiscall', inline=False,
             rets=None, ret=0):
        d = {'name': name, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': ret},
             'inline_ok': inline}
        if rets is not None:
            d['rets'] = rets
        m.add_stub(d)

    which = 'orig' if side == 'orig' else 'ours'
    # out-of-scope contracts, paired on both sides.  operator new is
    # __cdecl -- the CALLER cleans (exe `add esp,4` @0x403FEF, ours same),
    # so the stub pops 0; a pop=4 here desyncs ESP by 4 per node and the
    # exe's [esp+0xc] this-reload @0x404062 reads the wrong slot.
    new_rets = [nb1, nb2]
    if inp.get('newfail'):
        # operator new returns NULL on the first call: both sides must take
        # the new-NULL arm (exe 0x403FF6 test esi,esi / je 0x404060 -> xor
        # esi,esi -> AddTail(NULL); ours 0x4A293A test eax,eax / je 0x4A2948
        # -> xor eax,eax -> AddTail(NULL)) and still copy node 2.
        new_rets = [0] + new_rets[1:]
    stub('operator::new', addrs['new_' + which], 1, 0, conv='cdecl',
         rets=new_rets)
    stub('CPtrList::AddTail', addrs['addtail_' + which], 1, 4)
    stub('CAIObjectType::Set', addrs['set_' + which], 1, 4)
    stub('CString::op=CString', addrs['opcs_' + which], 1, 4)
    if side != 'orig':
        # ours-only construction calls inside the real copy ctor; the exe
        # inlines them and elides the rest as dead stores vs Set / op=.
        stub('CAIObjectType::ctor', addrs['objctor_ours'], 11, 44, inline=True)
        stub('CString::ctor', addrs['cstrctor_ours'], 0, 0, inline=True)
    return m


def _zero():
    return dict(id=0, spec=0, f1=0, f2=0, f3=0)


SETS = {
    'plain': dict(n=2,
                  t1=dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC),
                  t2=dict(id=34, spec=-2, f1=0x14, f2=0x15, f3=0x16)),
    'empty': dict(n=0, t1=_zero(), t2=_zero()),
    'extreme': dict(n=2,
                    t1=dict(id=0x7FFF, spec=0x7FFFFFFF,
                            f1=0x7FFFFFFF, f2=0x80000001, f3=0xFFFF),
                    t2=dict(id=0, spec=-1,
                            f1=0x55AA55AA, f2=0xAA55AA55, f3=1)),
    'newfail': dict(n=2, newfail=True,
                    t1=dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC),
                    t2=dict(id=34, spec=-2, f1=0x14, f2=0x15, f3=0x16)),
}

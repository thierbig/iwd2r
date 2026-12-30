"""CASE 0x403F10 CAICondition::~CAICondition() -> void
(ours ??1CAICondition@@QAE@XZ, src/CAICondition.cpp; thiscall ret 0,
m_triggerList.m_pHead at +4).

Shape: the exe dtor opens with an SEH prologue (push -1 / push 0x803d3e /
fs:[0] link @0x403F10-1E, epilogue unlink -- all stack/TIB writes, dropped
from the comparison) then INLINES the trigger walk @0x403F40: per node
`mov esi,[eax+8]` (node->data) + `mov edi,[edi]` (advance), NULL-data guard
`test esi,esi; je 0x403f7f`, 3x `call 0x7FCC1A` (~CString, recv esi+0x52 /
esi+0x4E / esi+6) and `push esi; call 0x7FC984; add esp,4` (operator delete
on the 0x56 trigger) @0x403F76-7C; then `mov ecx,ebp; call 0x7FB278`
(CPtrList::RemoveAll -- EXECUTED REALLY) @0x403F84-86 and `mov ecx,ebp;
call 0x7FB298` (~CPtrList, stores vtable 0x85F9A0 @0x7FB2A6 and calls
RemoveAll again) @0x403F8B-95; plain `ret` @0x403FAA.  Ours' dtor 0x46b3f0
is FULLY inlined (no MFC calls survive): same walk shape, per node
`call 0x40c752` (ILT -> ??1CAITrigger@@QAE@XZ 0x488af0) + `push 0x56;
push edi; call 0x404b33` (ILT -> sized operator delete ??3@YAXPAXI@Z
0xb9bff3), then an inlined RemoveAll walk with 0xC sized deletes per node,
zero arms and vptr stores 0xc498a8 @0x46B457 / 0xc49894 @0x46B473 (both
zap under vptr_norm).

Fixture doctrine: the per-node destroys are out-of-scope teardown
contracts stubbed inline_ok on their own side -- the exe's 3x ~CString +
1-arg operator delete vs ours' single ??1CAITrigger + sized ??3 fires
(2/node: trigger 0x56 then node 0xC from the inlined RemoveAll) cannot
pair one-to-one (ours' compat list frees nodes individually while the
exe's MFC CPtrList owns nodes in CPlex blocks freed only via the block
chain), so both are marked inline_ok and excluded from the call-seq; the
walk itself still derefs the fixture chain on both sides (a broken chain
faults and ERRORs).  The exe's MFC RemoveAll/~/CPtrList run REALLY:
RemoveAll 0x7FB278 zeroes m_pHead/m_pTail/m_nCount/m_pNodeFree, calls
0x7FB7C8 with ecx=[esi+0x14] (m_pBlocks -- the fixture leaves 0, and
0x7FB7C8 is `test ecx,ecx; je ret` @0x7fb7c8-ca, so no block frees fire)
and zeroes m_pBlocks @0x7FB296; ~CPtrList 0x7FB298 re-runs it on the empty
list.  Ours' inline walk tail zeroes m_pHead/m_pTail/m_nCount itself.
The fixture pre-seeds m_pTail/m_nCount with sentinels so both sides must
actually zero them for the states to agree.

Expected verdict: EQUAL(state) -- identical final states (this all zero:
vptr stores zapped by vptr_norm, list fields zeroed by exe's real
RemoveAll vs ours' inline tail, +0x10/+0x14 untouched on ours' 0x10-byte
object and zeroed by RemoveAll on the exe's 0x1C-byte base; node/trigger
heap untouched by any write on either side), the write-seq differs by the
exe's extra m_pNodeFree/m_pBlocks events and ordering (real MFC calls vs
our inlined teardown -- compiler traffic, same as c403fb0).
"""
import struct

CASE = {
    'name': 'CAICondition::~CAICondition()',
    'short': 'dtor: inline trigger walk (3x ~CString + delete per node) '
             'then real MFC RemoveAll+~CPtrList vs ours fully-inlined '
             'per-node teardown',
    'exe': 0x403F10,
    'ours': ('map', '??1CAICondition@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAICondition',
    'this_size': 0x1C,           # exe CPtrList base incl. m_pNodeFree +0x10
                                 # and m_pBlocks +0x14, both written by the
                                 # real RemoveAll 0x7FB278
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # exe ~CPtrList 0x85F9A0 / ours 0xc498a8,
                                 # 0xc49894 -- "a vptr was stored at +0"
    'returns': 'void',
    'extra': {
        'cstrdtor_orig': 0x7FCC1A,   # exe ~CString (3x per node, exe-inline)
        'opdel_orig': 0x7FC984,      # exe operator delete (1-arg cdecl)
        'trigdtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),   # sized operator delete
    },
}

THIS_SIZE = 0x1C
TRIG_SIZE = 0x56


def _trig(t):
    """0x56-byte CAITrigger image (c403fb0 layout): id word, specificID
    dword, filler in the cause span, three flag dwords, sentinel slots for
    the two string data pointers (never dereferenced: ~CString is stubbed)."""
    return (struct.pack('<H', t['id'])
            + struct.pack('<i', t['spec'])
            + bytes([0xAA]) * 0x3C
            + struct.pack('<III', t['f1'], t['f2'], t['f3'])
            + struct.pack('<II', 0x11111111, 0x22222222))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    this = blk_alloc(size)
    n1 = blk_alloc(12)                 # CPtrList node: pNext/pPrev/data
    n2 = blk_alloc(12)
    t1 = blk_alloc(TRIG_SIZE)
    t2 = blk_alloc(TRIG_SIZE)
    nodes = [(n1, t1), (n2, t2)][:inp['n']]
    if inp.get('nullfirst'):
        # NULL trigger pointer in the first node: both sides must take the
        # data-NULL skip arm (exe 0x403F45 test esi,esi / je 0x403F7F, ours
        # `if (trigger != NULL)`) and still destroy the second node.
        nodes = [(n1, 0)] + nodes[1:]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    for i, (node, trig) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, trig))
    m.uc.mem_write(t1, _trig(inp['t1']))
    m.uc.mem_write(t2, _trig(inp['t2']))
    head = nodes[0][0] if nodes else 0
    # vptr 0 (vptr_norm normalizes stores only), head, tail/count sentinels
    # (both sides must zero them), m_pNodeFree 0, m_pBlocks 0 (real
    # RemoveAll's 0x7FB7C8 call then sees ecx=0 and returns immediately)
    m.uc.mem_write(this, struct.pack('<IIIIIII', 0, head, 0xDED0, inp['n'],
                                     0, 0, 0))

    def stub(name, addr, nargs, pop, conv='thiscall', inline=False,
             action=None):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if action is not None:
            d['action'] = action
            del d['default']
        m.add_stub(d)

    # out-of-scope teardown contracts, inline_ok on their own side (the
    # exe's per-node 3x ~CString + 1x 1-arg delete vs ours' ??1CAITrigger +
    # 2x sized delete cannot pair; see docstring)
    if side == 'orig':
        stub('CString::~CString', addrs['cstrdtor_orig'], 0, 0, inline=True)
        stub('operator delete', addrs['opdel_orig'], 1, 0, conv='cdecl',
             inline=True, action='free')
    else:
        stub('CAITrigger::~CAITrigger', addrs['trigdtor_ours'], 0, 0,
             inline=True)
        stub('operator delete', addrs['opdel_ours'], 2, 0, conv='cdecl',
             inline=True, action='free')
    return m


def _zero():
    return dict(id=0, spec=0, f1=0, f2=0, f3=0)


SETS = {
    'plain': dict(n=1,
                  t1=dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC),
                  t2=_zero()),
    'empty': dict(n=0, t1=_zero(), t2=_zero()),
    'extreme': dict(n=2,
                    t1=dict(id=0x7FFF, spec=0x7FFFFFFF,
                            f1=0x7FFFFFFF, f2=0x80000001, f3=0xFFFF),
                    t2=dict(id=0, spec=-1,
                            f1=0x55AA55AA, f2=0xAA55AA55, f3=1)),
    'nullfirst': dict(n=2, nullfirst=True,
                      t1=dict(id=21, spec=-1, f1=0xA, f2=0xB, f3=0xC),
                      t2=dict(id=7, spec=3, f1=1, f2=2, f3=3)),
}

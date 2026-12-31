"""0x530010 CProjectile84DE94::Fire() -- searing light launches a bounce child.

Exe (docs/evidence/530010.md): operator new(0x2EC) -> null-checked
CProjectileReboundingBolt ctor 0x57D390, then the shot's m_effectList
(this+0x7E, CPtrList head at +0x82) is walked read-only: each node's
CGameEffect* is copied through the effect's vtable slot 1 ([eax+4] --
CGameEffect::Copy, one concrete Copy per effect), the copy is stamped
[copyp+0x9C] = zero-extended WORD [child+0x6E] (the child's fresh
m_projectileType; the parent's type is NOT copied), and CPtrList::AddTail
0x7FBE4E appends the copy to the child's own list at child+0x7E.  The tail
shuffles the launch arguments -- pArea, source, source (target is never
read), targetPos.x/.y, nHeight, nType -- hands this+0x2A0 (m_nBounces) to
child+0x2B2, and dispatches the child vtable slot 0x6C: the child runs its
own rebound Fire.  No RNG, no delete; the parent stays in flight.

Ours (src/CProjectile.cpp, ?Fire@CProjectile84DE94@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z)
matches the shape instruction for instruction (thunk-checked): same slot-1
dispatch, same movzx stamp at +0x9C, same AddTail -- through the compat
CPtrList::AddTail (mfc_list.obj) instead of the exe's MFC one, same
argument shuffle, same +0x2A0 -> +0x2B2 bounce handoff, same slot-0x6C
child dispatch.

Symmetric plumbing stubs:
- operator new (exe 0x7FC95B / ours ??2@YAPAXI@Z) strict and compared,
  scripted return = the one child fixture block.  The size argument is
  masked (0): the exe allocates 0x2EC while ours allocates sizeof(its
  CProjectileReboundingBolt) = 0x2E2 -- the 0xA delta lives inside ours'
  IcewindCProjectileTargetMap embed (exe tracker 0x36 bytes ending at the
  +0x2E8 range field, ours 0x2C), a known layout deviation of the port;
  no body on either side writes past its own allocation and every offset
  this row touches (+0x6E/+0x7E/+0x9C/+0x2A0/+0x2B2) is identical.  Fixing
  it would change the tracker struct layout, which this task must not do.
- CProjectileReboundingBolt ctor strict and compared on both sides, but
  NOT run live: the exe ctor stamps exe-layout fields up to +0x2E8 that
  ours' smaller layout does not have, so the child interior is planted by
  the fixture instead -- vtable pointer (slot 0x6C = the per-side launch
  stub) and the fresh m_projectileType WORD at +0x6E.
- CGameEffect::Copy behind the payload vtable slot 1 strict and compared
  on both sides (c52a1a0 precedent: the concrete Copy is effect-specific
  and a mis-pinned exe virtual would skew esp), scripted to return the
  per-set copy fixture blocks.  Every node carries its OWN effect and its
  own vtable (slot 1 = its own hook answering its own copy block), so a
  round that copied the effect of another node would show in the calls.
- Not tested here: the bodies of Copy, AddTail and the child's Fire (the
  stubs only compare their arguments); a failed `new` (the exe goes on
  with a NULL child and faults at 0x530079 -- ours throws, kept).
- CPtrList::AddTail (exe 0x7FBE4E / ours ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z)
  strict and compared -- the pushed copy pointer is compared exactly, the
  POSITION result is a fixed sentinel (unused by the loop).
- CProjectileReboundingBolt::Fire (child launch) behind the child vtable
  slot 0x6C strict and compared on both sides with all seven stack
  arguments fully masked-in: the record is the proof of the shuffle
  (source twice, target dropped) and of the slot dispatch itself, without
  running either side's rebound Fire (the exe's is parked evidence, and
  ours' slot-0x6C target differs structurally -- both hand-offs take the
  same seven arguments).

Sets cover: empty parent list (loop skipped), one effect, two effects
(two Copy/AddTail rounds), with m_nBounces -1/1/6 handed down verbatim;
the stamp's high byte (type 0x8F01 must land as 0x00008F01: mov cx,
[edi+0x6E] 0x530079 zero-extends), type 0, and five rounds each behind
its own vtable.
"""

import struct

CASE = {
    'name': 'CProjectile84DE94::Fire() -- searing light bounce child',
    'short': 'CProjectile84DE94::Fire',
    'exe': 0x530010,
    'ours': ('map', '?Fire@CProjectile84DE94@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile84DE94',
    'this_size': 0x2A4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x57D390,
        'ctor_ours': ('map', '??0CProjectileReboundingBolt@@QAE@XZ'),
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}

# the seven stack arguments (pArea, source, target, targetPos.x/.y,
# nHeight, nType): distinct sentinels -- the launch record must show the
# source pushed twice and the target dropped on both sides
ARGS = [0x10000000, 0x11111111, 0x22222222, 0x33333333, 0x44444444,
        0x55555555, 0x6666]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    child = blk_alloc(0x2EC)      # the scripted operator-new return
    vt_child = blk_alloc(0x80)    # child vtable, slot 0x6C = launch hook
    # one CGameEffect fixture per node, each behind its own vtable
    effs = [blk_alloc(0x20) for _ in range(inp['nodes'])]
    vts_eff = [blk_alloc(0x8) for _ in range(inp['nodes'])]
    copies = [blk_alloc(0xA0) for _ in range(inp['nodes'])]
    nodes = [blk_alloc(12) for _ in range(inp['nodes'])]
    args = [blk_alloc(4) for _ in ARGS]

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('arg%d' % k, blk, 4, 'val') for k, blk in enumerate(args)])

    launch_hook = STUB_PAGE + 0x70

    # child fixture: vtable + the fresh m_projectileType the stamp reads
    # (the ctor stub does not run, so the fixture plants both)
    m.uc.mem_write(child, struct.pack('<I', vt_child))
    m.uc.mem_write(child + 0x6E, struct.pack('<H', inp['ptype']))
    m.uc.mem_write(vt_child + 0x6C, struct.pack('<I', launch_hook))

    # payload vtables + effect fixtures (hook i answers copy block i)
    copy_hooks = [STUB_PAGE + 0x80 + 0x10 * i for i in range(inp['nodes'])]
    for hook, vt, eff in zip(copy_hooks, vts_eff, effs):
        m.uc.mem_write(vt, struct.pack('<II', 0, hook))
        m.uc.mem_write(eff, struct.pack('<I', vt))

    # parent m_effectList at this+0x7E (CPtrList head at +0x82)
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, effs[i]))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.uc.mem_write(this + 0x7E, struct.pack('<7I', 0, head, tail,
                                            len(nodes), 0, 0, 10))

    # the bounce count handed to child+0x2B2
    m.uc.mem_write(this + 0x2A0, struct.pack('<I', inp['bounces']))

    # stack arguments
    for blk, val in zip(args, ARGS):
        m.uc.mem_write(blk, struct.pack('<I', val))

    # re-snapshot: the planted list/child are the INITIAL state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # strict, compared: the allocation, the construction, the copy loop,
    # the appends, and the child launch dispatch
    m.add_stub({'name': 'operator new', 'kind': 'code',
                      'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                      'nargs': 1, 'pop': 0, 'arg_masks': [0],
                      'rets': [child]})
    # the parent reloads the new pointer from eax after the ctor call
    # (mov edi,eax), so the stub must hand it back rather than clobber it
    m.add_stub({'name': 'CProjectileReboundingBolt::CProjectileReboundingBolt',
                      'kind': 'code', 'addr': addrs['ctor_' + side],
                      'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                      'default': {'ret': child}})
    for hook, cop in zip(copy_hooks, copies):
        m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                    'addr': hook, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': cop}})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                      'addr': addrs['addtail_' + side], 'conv': 'thiscall',
                      'nargs': 1, 'pop': 4, 'arg_masks': [0xFFFFFFFF],
                      'default': {'ret': 0xA0}})
    m.add_stub({'name': 'CProjectileReboundingBolt::Fire (child launch)',
                      'kind': 'code', 'addr': launch_hook, 'conv': 'thiscall',
                      'nargs': 7, 'pop': 28,
                      'arg_masks': [0xFFFFFFFF] * 7,
                      'default': {'ret': 0}})
    return m


SETS = {
    # empty parent list: opnew + ctor + launch only, unbounced -1 handed down
    'empty': dict(nodes=0, bounces=0xFFFFFFFF, ptype=207),
    # one effect copied, decoder bounce count 1
    'one': dict(nodes=1, bounces=1, ptype=207),
    # two effects copied, decoder bounce count 6
    'two': dict(nodes=2, bounces=6, ptype=207),
    # the stamp is the child's WORD at +0x6E, zero-extended (mov cx
    # 0x530079): a set high byte must NOT be sign-extended; count 0 down
    'ptype-high-byte': dict(nodes=2, bounces=0, ptype=0x8F01),
    # type 0 stamps 0 on every copy; the largest count down
    'ptype-zero': dict(nodes=3, bounces=0x7FFFFFFF, ptype=0),
    # five rounds, each node behind its own vtable; a negative count down
    'five-own-vtables': dict(nodes=5, bounces=0x80000000, ptype=0xFFFF),
}

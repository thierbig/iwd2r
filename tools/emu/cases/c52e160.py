"""0x52E160 CProjectileSparkleExplosion::Explode(this)

Evidence docs/evidence/52E160.md: the sparkle colour +0x9A maps through
the `dec`/`cmp $0xb`/`ja` range check + 12-entry jump table (0x52E1F4;
arms store childType-1, the shared tail `inc %eax` at 0x52E1AF
reconstructs it) to a child projectile type -- {1,9,10}->0xC4, 2->0xC5,
{3,11}->0xC8, 4->0xC6, 5->0xC7, 6->0xC9, {7,8}->0xCA, 12->0xCB -- and
any other colour returns without firing (0x52E1EF past the tail).  The
shared tail 0x52E1AD calls DecodeProjectile(type, NULL, 0) (cdecl, exe
`add esp, 0xc` at 0x52E1B8) and, on a non-NULL child (0x52E1BD), fires
it through the child's vtable slot 0x6C (0x52E1EC) with
Fire(m_pArea +0xEA, m_sourceId +0x72, m_targetId +0x76, m_targetPos
+0xC8 by value, 30, m_nSparkleColour zero-extended -- exe
`xor ecx,ecx; mov cx,[esi+0x9a]` at 0x52E1BF) and returns without
deleting the child (ret at 0x52E1F0).

Callees stubbed on both sides: CProjectile::DecodeProjectile 0x51EAF0
(cdecl, 3 stack args, `pop: 0` -- the caller cleans, exe
`add esp, 0xc` at 0x52E1B8, and a stub pop on top of it double-cleans:
the run ends fetching eip=0; ours the ported static at
CProjectile::DecodeProjectile); its type argument is compared at WORD
width and its NULL/0 tail args at BYTE/None, so the case verifies the
child type each side computes for every colour.  The stub's return is
the fake child block (a vtable pointer whose slot 0x6C holds that
side's CProjectile::Fire -- exe 0x52D9F0, ours the ported base
CProjectile::Fire, the override not being imported yet), or 0 for the
NULL-child set.  CProjectile::Fire itself (thiscall, 7 stack dwords
-- point by value -- pop 28) is recorded only: the child, area and id
values are seeded identically on both sides, so the full argument
tuple compares, with the SHORT colour masked to 16 bits.

Sets cover every colour arm (all eight child types, including the
three-way and two-way groups through different colours), the three
default shapes (colour 0 underflows the range check, 13 passes the
boundary with dec->12 > 0xb, 0xFFFF is negative through the movsx),
and the NULL-child skip.
"""

import struct

CASE = {
    'name': 'CProjectileSparkleExplosion::Explode',
    'short': 'ProjectileSparkle::Explode',
    'exe': 0x52E160,
    'ours': 'CProjectileSparkleExplosion::Explode',
    'convention': 'thiscall',
    'this_class': 'CProjectileSparkleExplosion',
    'this_size': 0x454,
    'members': ('m_nSparkleColour', 'm_pArea', 'm_sourceId', 'm_targetId',
                'm_targetPos'),
    'field_mapped': True,
    'extra': {'dp_orig': 0x51EAF0,
              'dp_ours': ('map', 'CProjectile::DecodeProjectile'),
              'fire_orig': 0x52D9F0,
              'fire_ours': ('map', 'CProjectile::Fire')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    off = ctx['off'][side]
    # one this size for both sides: the members sit behind CProjectileBAM's
    # tail on one side and not the other
    sz = max(max(ctx['off']['orig'].values()),
             max(ctx['off']['ours'].values())) + 0x100
    this = blk_alloc(sz)
    m = Machine(side, pe, addrs[side], 'thiscall', this, sz, [])
    m.set_this(off['m_nSparkleColour'], struct.pack('<H', inp['colour']))
    m.set_this(off['m_pArea'], struct.pack('<I', 0x10000))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0x55))
    m.set_this(off['m_targetId'], struct.pack('<I', 0x66))
    m.set_this(off['m_targetPos'], struct.pack('<II', 0x100, 0x200))
    # the fake child: a vtable pointer whose slot 0x6C is that side's
    # CProjectile::Fire stub -- `mov edx,[eax]; call [edx+0x6c]`
    vt = blk_alloc(0x80)
    child = blk_alloc(4)
    m.uc.mem_write(child, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x6C, struct.pack('<I', addrs['fire_' + side]))
    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'default': {'ret': child if inp['child'] else 0},
                'arg_masks': [0xFFFF, None, 0xFF]})
    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': addrs['fire_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0},
                'arg_masks': [None, None, None, None, None, None, None,
                              0xFFFF]})
    return m


SETS = {
    'set01-colour1-c4':     dict(colour=1, child=True),
    'set02-colour9-c4':     dict(colour=9, child=True),
    'set03-colour10-c4':    dict(colour=10, child=True),
    'set04-colour2-c5':     dict(colour=2, child=True),
    'set05-colour3-c8':     dict(colour=3, child=True),
    'set06-colour11-c8':    dict(colour=11, child=True),
    'set07-colour4-c6':     dict(colour=4, child=True),
    'set08-colour5-c7':     dict(colour=5, child=True),
    'set09-colour6-c9':     dict(colour=6, child=True),
    'set10-colour7-ca':     dict(colour=7, child=True),
    'set11-colour8-ca':     dict(colour=8, child=True),
    'set12-colour12-cb':    dict(colour=12, child=True),
    'set13-colour0-default':    dict(colour=0, child=True),
    'set14-colour13-default':   dict(colour=13, child=True),
    'set15-colourneg1-default': dict(colour=0xFFFF, child=True),
    'set16-colour5-nullchild':  dict(colour=5, child=False),
}

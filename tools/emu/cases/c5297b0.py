"""0x5297B0 CProjectileSparkleExplosion::CProjectileSparkleExplosion(this,
CResRef) -- pure forwarding ctor.

Vanilla: `mov eax,[esp+8]; push esi; mov esi,ecx; mov ecx,[esp+8];
push eax; push ecx; mov ecx,esi; call 0x52CCE0
(CProjectileExploding::CProjectileExploding); mov [esi],0x84D938;
mov eax,esi; pop esi; ret 8` -- same by-value re-push shape as 0x529A90,
then the SparkleExplosion vtable and EAX = this.  Ours
(src/CProjectileBAM.h:137): CProjectileSparkleExplosion(CResRef resRef) :
CProjectileExploding(resRef) {} -- leaf adds no members, only the vtable
store differs from the base call, normalized by vptr_norm.

The intermediate ctor is stubbed on both sides (exe 0x52CCE0; ours the
exact mangled single-arg CProjectileExploding ctor) with the two CResRef
dwords compared as call args, ret 'ecx' so its return normalizes to
'this'.  thiscall, callee pops 8 on both; returns 'ptr'.
"""

import struct

CASE = {
    'name': 'CProjectileSparkleExplosion::CProjectileSparkleExplosion',
    'short': 'SparkleExplosion::ctor',
    'exe': 0x5297B0,
    'ours': 'CProjectileSparkleExplosion::CProjectileSparkleExplosion',
    'convention': 'thiscall',
    'this_class': 'CProjectileSparkleExplosion',
    'this_size': 0x2B0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'base_orig': 0x52CCE0,
              'base_ours': ('map', '??0CProjectileExploding@@QAE@VCResRef@@@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    d0 = blk_alloc(4)
    d1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ref_d0', d0, 4, 'val'), ('ref_d1', d1, 4, 'val')])
    m.set_arg('ref_d0', 0, struct.pack('<I', inp['ref_d0']))
    m.set_arg('ref_d1', 0, struct.pack('<I', inp['ref_d1']))
    m.add_stub({'name': 'CProjectileExploding::CProjectileExploding',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    return m


SETS = {
    'set1-resref': dict(ref_d0=0x11223344, ref_d1=0x005566AA),
    'set2-zeroes': dict(ref_d0=0, ref_d1=0),
    'set3-ones': dict(ref_d0=0xFFFFFFFF, ref_d1=0x80000001),
}

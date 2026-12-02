"""0x52FE90 CProjectile84DE94::CProjectile84DE94(this) -- the SPLightB BAM
projectile (rebounding bolt launcher).

Vanilla: `push ecx; push esi; sub esp,8; mov esi,ecx; mov ecx,esp;
push 0x8ad0ac ("SPLightB"); call 0x78a9d0 (CResRef::CResRef(char*));
mov ecx,esi; call 0x52ad60 (CProjectileBAM::CProjectileBAM -- takes
the 8-byte stack temp by value); mov [esi],0x84de94;
mov dword [esi+0x2a0],0xffffffff; mov eax,esi; pop esi; pop ecx; ret`
-- no stack args; the bounce cell is hardcoded INVALID_INDEX.
Ours (src/CProjectileBAM.h:275): CProjectile84DE94() :
CProjectileBAM(CResRef("SPLightB")) { m_nBounces =
CGameObjectArray::INVALID_INDEX; }.

The CResRef temp ctor runs real on both sides (exe 0x78A9D0; ours
??0CResRef@@QAE@PBD@Z via the map) -- un-stubbed callees simply
execute and are invisible to the comparison; both write "SPLightB"
into their stack temps (stack writes are not kept).  The BAM ctor is
stubbed on both sides (exe 0x52AD60; ours the exact mangled
VCResRef ctor) NOT inline_ok so the two temp dwords are compared as
call args.  field_mapped through CProjectile84DE94: exe stores the
dword at +0x2A0, ours' m_nBounces lays out at +0x2A2 under the
reduced packing (src/CProjectileBAM.h:279 note) -- CGameObjectArray::
INVALID_INDEX is -1, the same 0xffffffff.  vptr_norm; returns 'ptr'.
"""

CASE = {
    'name': 'CProjectile84DE94::CProjectile84DE94',
    'short': 'CProjectile84DE94::ctor',
    'exe': 0x52FE90,
    'ours': 'CProjectile84DE94::CProjectile84DE94',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DE94',
    'this_size': 0x300,
    'members': ('m_nBounces',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x52AD60,
              'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    return m


SETS = {
    'set1-ctor': dict(),
}

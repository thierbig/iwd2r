"""0x5756C0 CProjectilePortalAnimFlip::CProjectilePortalAnimFlip(this) --
the door-overlay portal projectile.

Vanilla: SEH frame; `push 0x7d0; call 0x56edd0
(CProjectileArea::CProjectileArea); push 0x8c76c8 (NOT_SPRITE);
lea ecx,[esi+0x2be]; mov [esi],0x850420; call 0x40b6e0
(CAIObjectType::Set); mov eax,esi; ...; ret` -- base ctor at radius
2000, then retarget m_targetType to NOT_SPRITE.  Ours
(src/CProjectileArea.h:378) forwards 2000 and calls
m_targetType.Set(CAIObjectType::NOT_SPRITE).

The base ctor is stubbed on both sides (exe 0x56EDD0; ours the exact
mangled WORD ctor ??0CProjectileArea@@QAE@G@Z), NOT inline_ok so the
2000 argument is compared on the call.  CAIObjectType::Set is stubbed
inline_ok on both sides (exe 0x40B6E0; ours the map name
?Set@CAIObjectType@@QAEXABV1@@Z): the case measures the projectile
ctor, not the Set body, and the exe's source constant 0x8C76C8 lives in
a different image than ours'.  No stack args; plain ret on the exe
side, returns 'ptr' (eax = this).
"""

CASE = {
    'name': 'CProjectilePortalAnimFlip::CProjectilePortalAnimFlip',
    'short': 'CProjectilePortalAnimFlip::ctor',
    'exe': 0x5756C0,
    'ours': 'CProjectilePortalAnimFlip::CProjectilePortalAnimFlip',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'base_orig': 0x56EDD0,
              'base_ours': ('map', '??0CProjectileArea@@QAE@G@Z'),
              'set_orig': 0x40B6E0,
              'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.add_stub({'name': 'CProjectileArea::CProjectileArea', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 0, 'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}

"""0x529F40 CProjectile::DetermineHeight(CGameSprite*)

exe: [ecx+0x16A] m_bHasHeight==0 -> xor eax, ret; virtual call [vt+4]
GetObjectType, cmp al, byte [0x84C507] (= TYPE_SPRITE 0x31); != ->
mov eax,0x20; else [esi+0x50F0] pAnimation (exe asserts
"m_animation != NULL" via UtilAssert 0x780C00 when null and then
falls through into a null deref -- see note), virtual call
[edx+0xC4] GetCastHeight, movsx eax,ax; ret 4.
ours (0x6cc270): same shape -- [ecx+0x16A], virtual [vt+4],
cmp al,[TYPE_SPRITE global], mov eax,0x20, out-of-line real
CGameSprite::GetAnimation (lea [ecx+0x50EC]; the exe inlined its
field read: no call record either side), then a real out-of-line
CGameAnimation::GetCastHeight (thunk 0x40a097 -> 0x4dc4b0) which
loads m_pAnimationType from [+4], NULL-checks it, and tail-jumps
[vt+0xC4] -- so both sides dispatch virtual slot 0xC4 on the same
fixture animation vtable and the stub fires on each side under the
same name with the same this; then cwde (= movsx eax,ax); ret 4.

Note (Bart lane): the exe keeps a CGameAnimation* at +0x50F0 with an
inline NULL assert; ours embeds CGameAnimation by value
(src/CGameSprite.h:993) and GetAnimation returns its address, so a
NULL animation is unreachable in ours' shape -- that arm is not
driven.  GetCastHeight is stubbed both sides with the same name and
scripted ret at the synthetic animation vtable slot +0xC4 (the exe
reaches it straight from the +0x50F0 pointer; ours reaches it through
the real out-of-line forwarder 0x4dc4b0 after its m_pAnimationType
load): the callee's polymorphism (CGameAnimationType::GetCastHeight
UAE 0x4dcfa0, MonsterMulti override 0x519750) is dispatch mechanics
owned by the
animation lane; this row's own semantics -- branch structure, the
TYPE_SPRITE comparison against each side's own global, and the
sign extension -- run as ours/exe code both sides.

Stubbed (symmetric, compared): GetObjectType at the synthetic sprite
vtable +4 (both sides really do call [vt+4] on the same fixture
vtable) and GetCastHeight.  UtilAssert stubbed noreturn both sides
(exe calls it inline; ours-side entry kept symmetric).
"""
from pathlib import Path

CASE = {
    'name': 'CProjectile::DetermineHeight',
    'short': 'CProjectile::DetermineHeight',
    'exe': 0x529F40,
    'ours': 'CProjectile::DetermineHeight',
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x400,
    'members': ('m_bHasHeight',),
    'field_mapped': True,
    'pdb_sizeof': 402,
    'returns': 'u32',
    'extra': {
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    spr = blk_alloc(0x6000)     # fake CGameSprite
    anim = blk_alloc(0x40)      # fake animation object
    sprvt = blk_alloc(0x100)    # sprite vtable: +4 GetObjectType
    animvt = blk_alloc(0x100)   # animation vtable: +0xC4 GetCastHeight

    if side == 'orig':
        o = {'bheight': 0x16A, 'anim': 0x50F0}
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        sz = CASE['pdb_sizeof']
        o = {
            'bheight': layout.nested_offset(pdb, 'CProjectile',
                                            ('m_bHasHeight',), sizeof=sz),
            # ours never reads this field (GetAnimation returns the
            # embedded member's address); seeded anyway so the sprite
            # block bytes stay identical across the sides.
            'anim': 0x50F0,
        }

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('spr', spr, 4, 'ref'),
    ])

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    import struct
    pack = struct.pack
    w = lambda off, data: m.uc.mem_write(this + off, data)
    w(o['bheight'], pack('<B', inp['bheight']))
    m.uc.mem_write(spr + 0, pack('<I', sprvt))
    m.uc.mem_write(spr + o['anim'], pack('<I', anim))
    m.uc.mem_write(anim + 0, pack('<I', animvt))
    # vtable slots must point AT the stub trampolines (a code hook fires
    # only where execution actually lands)
    m.uc.mem_write(sprvt + 4, pack('<I', sprvt + 4))
    m.uc.mem_write(animvt + 0xC4, pack('<I', animvt + 0xC4))

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': sprvt + 4, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [inp['objtype']]})
    m.add_stub({'name': 'CGameAnimation::GetCastHeight', 'kind': 'code',
                'addr': animvt + 0xC4, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'rets': [inp['height']]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': a('assert'), 'conv': 'cdecl', 'nargs': 4, 'pop': 16,
                'action': 'noreturn'})
    return m


SETS = {
    # no height: ret 0, no calls at all
    'set1-no-height': dict(bheight=0, objtype=49, height=0x1234),
    # sprite path, negative short: pins the movsx/cwde sign extension
    'set2-sign-extend': dict(bheight=1, objtype=49, height=0xFFFE),
    # non-sprite: ret 32, GetCastHeight never reached
    'set3-non-sprite': dict(bheight=1, objtype=50, height=0x1234),
    # sprite path, positive short
    'set4-positive': dict(bheight=1, objtype=49, height=0x1234),
}

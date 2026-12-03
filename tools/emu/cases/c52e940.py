"""0x52E940 CProjectileExplodingWeapon::Explode(this)

Evidence docs/evidence/52E940.md, listing-verified: the weapon missile's
burst is the flame twin 0x52F1C0 with one difference -- the 7-byte
stack local is filled by replicating the leaf's own explosion colour
range byte *(BYTE*)(this+0x4BA) (m_explodeColorRange) instead of the
constant 0x43: the exe reads it at 0x52e95b and replicates it through
eax = (al<<16)|al into dword [esp+0xc] (0x52e972), word [esp+0x10]
(0x52e976), byte [esp+0x12] (0x52e97b).  Everything else is identical:
SEH frame, operator new(0x210) at 0x52e97f with `add esp, 4` at
0x52e984 (cdecl, caller cleans), the VC6 null test at 0x52e98b jumping
to 0x52e9d4 past the constructor, and the CGameObject85BFE8
constructor call 0x7105B0 at 0x52e9cf (ECX = the new block, callee
cleans 32 stack bytes) with the same 8-argument tuple (BYTE nType =
*0x85BD70 = 0, BYTE* colorRangeValues = &local, CGameArea* =
*(this+0xEA) (m_pArea), const CPoint& = this+0x0006 (m_pos), SHORT
nRadius = zero-extended *(WORD*)(this+0x2A0) (m_strikeRange), BYTE
nSpeed = *(BYTE*)(this+0x0070) >> 1, BYTE nWallMode = *0x85BD6D = 1,
WORD nDuration = 0).  No writes to `this`.

Callees stubbed on both sides: operator new (exe 0x7FC95B, ours
??2@YAPAXI@Z) stubbed PLAIN returning a fixed m._bump(0x210) block,
inline_ok, per the c5295d0 idiom -- the sizes genuinely drift (the
exe object is 0x210, pushed at 0x52e965; ours measures 0x21C:
class-layout codegen drift, not this row's behaviour) and the fixed
bump keeps the constructor's ECX at an identical heap offset on both
sides; and the CGameObject85BFE8 constructor (exe 0x7105B0, ours the
ported CGameObject85BFE8::CGameObject85BFE8 -- too heavy to run:
master bitmap, CVidCell, sounds) recorded only, all 8 stack arguments
width-masked (arg_masks aligns to [ECX] + stack args: entry 0 is the
this pointer, left full-width).  Same observability boundary as
c52f1c0: the fill bytes behind the colorRangeValues pointer are
outside the recorded tuple, so the m_explodeColorRange read itself is
covered only by seeding it per set (the read feeds nothing the stub
contract can see); and the m_pos& argument is compared at block-base
width (mask 0xFFFF0000) because our m_pos sits at this+0x8 vs the
exe's this+0x6 -- packing divergence that field_map reconciles for
this-region writes but not for call arguments.  What the case
measures is the allocation, the null-check branch, and the
constructor argument tuple at their true widths.

Sets mirror c52f1c0's speed/radius/area edges plus three
m_explodeColorRange values (0x00, 0x43, 0xFF -- the read's full byte
domain), and the operator-new-returns-NULL arm.
"""

import struct

CASE = {
    'name': 'CProjectileExplodingWeapon::Explode',
    'short': 'ProjectileExplodingWeapon::Explode',
    'exe': 0x52E940,
    'ours': 'CProjectileExplodingWeapon::Explode',
    'convention': 'thiscall',
    'this_class': 'CProjectileExplodingWeapon',
    'this_size': 0x4BC,
    'members': ('m_speed', 'm_pArea', 'm_pos', 'm_strikeRange',
                'm_explodeColorRange'),
    'field_mapped': True,
    'extra': {'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z'),
              'ctor_orig': 0x7105B0,
              'ctor_ours': ('map', 'CGameObject85BFE8::CGameObject85BFE8')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same addresses on both sides
    off = ctx['off'][side]
    # one this size for both sides: the members sit behind
    # CProjectileExploding's tail on one side and not the other
    sz = max(max(ctx['off']['orig'].values()),
             max(ctx['off']['ours'].values())) + 0x100
    this = blk_alloc(sz)
    m = Machine(side, pe, addrs[side], 'thiscall', this, sz, [])
    m.set_this(off['m_speed'], struct.pack('<H', inp['speed']))
    m.set_this(off['m_pArea'], struct.pack('<I', inp['area']))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['posx'], inp['posy']))
    m.set_this(off['m_strikeRange'], struct.pack('<H', inp['radius']))
    m.set_this(off['m_explodeColorRange'],
               struct.pack('<B', inp['colorrange']))
    if inp['newnull']:
        # the VC6/MSVC null-test arm: operator new returning NULL skips
        # the constructor on both sides (exe je 0x52e9d4); inline_ok for
        # the drifted size argument (0x210 vs 0x21C), the branch itself
        # stays observable via the absent constructor call and the ret
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': m._bump(0x210)}})
    m.add_stub({'name': 'CGameObject85BFE8::CGameObject85BFE8',
                'kind': 'code', 'addr': addrs['ctor_' + side],
                'conv': 'thiscall', 'nargs': 8, 'pop': 32,
                'ret': 'ecx',
                'arg_masks': [None, 0xFF, None, None, 0xFFFF0000,
                              0xFFFF, 0xFF, 0xFF, 0xFFFF]})
    return m


SETS = {
    'set01-colour43-speedff':  dict(speed=0x00FF, radius=0x1234,
                                    area=0x10000, posx=11, posy=22,
                                    colorrange=0x43, newnull=False),
    'set02-colour0':           dict(speed=0x0100, radius=0x1234,
                                    area=0x10000, posx=11, posy=22,
                                    colorrange=0x00, newnull=False),
    'set03-colourff':          dict(speed=0x0100, radius=0x1234,
                                    area=0x10000, posx=11, posy=22,
                                    colorrange=0xFF, newnull=False),
    'set04-speed1':            dict(speed=0x0001, radius=0x1234,
                                    area=0x10000, posx=11, posy=22,
                                    colorrange=0x43, newnull=False),
    'set05-speedffff':         dict(speed=0xFFFF, radius=0x1234,
                                    area=0x10000, posx=11, posy=22,
                                    colorrange=0x43, newnull=False),
    'set06-radius0':           dict(speed=0x0046, radius=0,
                                    area=0x10000, posx=33, posy=44,
                                    colorrange=0x43, newnull=False),
    'set07-radius7fff':        dict(speed=0x0046, radius=0x7FFF,
                                    area=0x10000, posx=33, posy=44,
                                    colorrange=0x43, newnull=False),
    'set08-radius8000':        dict(speed=0x0046, radius=0x8000,
                                    area=0x10000, posx=33, posy=44,
                                    colorrange=0x43, newnull=False),
    'set09-radiusffff':        dict(speed=0x0046, radius=0xFFFF,
                                    area=0x20000, posx=55, posy=66,
                                    colorrange=0x43, newnull=False),
    'set10-newnull':           dict(speed=0x0046, radius=0x1234,
                                    area=0x10000, posx=11, posy=22,
                                    colorrange=0x43, newnull=True),
}

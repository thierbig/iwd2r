"""0x52F1C0 CProjectileExplodingFlame::Explode(this)

Evidence docs/evidence/52F1C0.md, listing-verified: the flame missile's
burst allocates the fireball and fires nothing else.  The exe (SEH frame
0x52f1c0-0x52f1d5) fills a 7-byte stack local with the constant 0x43
(dword 0x43434343 at 0x52f1dd, word 0x4343 at 0x52f1e2, byte 0x43 at
0x52f1ee), calls operator new(0x210) at 0x52f1f2 (`add esp, 4` at
0x52f1f7 -- cdecl, caller cleans), and VC6-tests the result at
0x52f1fe: NULL jumps to 0x52f247 and skips the constructor.  Otherwise
it calls the CGameObject85BFE8 constructor 0x7105B0 at 0x52f242 (ECX =
the new block, callee cleans 32 stack bytes) with the 8-argument tuple
(BYTE nType = zero-extended *0x85BD70 = 0, BYTE* colorRangeValues =
&local [esp+0x20 -> the 7-byte local], CGameArea* = *(this+0xEA)
(m_pArea), const CPoint& = this+0x0006 (m_pos), SHORT nRadius =
zero-extended *(WORD*)(this+0x2A0) (m_strikeRange), BYTE nSpeed =
*(BYTE*)(this+0x0070) >> 1 (m_speed's low byte halved), BYTE nWallMode
= zero-extended *0x85BD6D = 1, WORD nDuration = 0), then restores the
SEH chain and returns; it writes nothing to `this`.

Callees stubbed on both sides: operator new (exe 0x7FC95B, ours the
statically-linked ??2@YAPAXI@Z) stubbed PLAIN returning a fixed
m._bump(0x210) block, inline_ok, per the c5295d0 idiom -- the sizes
genuinely drift (the exe object is 0x210, pushed at 0x52f1e7; ours
measures 0x21C: the CString-class tail m_sPieceSound lands after
0x20C under our reduced packing), which is class-layout codegen
drift, not this row's behaviour, and the fixed bump keeps the store
target -- hence the constructor's ECX -- at an identical heap offset
on both sides; and the CGameObject85BFE8 constructor (exe 0x7105B0,
ours the ported CGameObject85BFE8::CGameObject85BFE8 -- far too heavy
to run: it loads the master bitmap, a CVidCell, and plays sounds)
recorded only, all 8 stack arguments width-masked (BYTE nType,
SHORT nRadius, BYTE nSpeed/nWallMode, WORD nDuration; pointers
unmasked).  arg_masks aligns to [ECX] + stack args, so entry 0 is
the this pointer (left full-width) and the parameter masks start at
entry 1.

Observability note: the colorRangeValues argument normalizes to
'STACK*' (the pointed-to 0x43 fill is outside the stub contract's
recorded tuple), and the m_pos& argument is compared at block-base
width (mask 0xFFFF0000) because our m_pos sits at this+0x8 vs the
exe's this+0x6 -- packing divergence that run.py's field_map
reconciles for this-region writes but not for call arguments
(machine.py remaps only 'this' write tuples) -- so the pointer is
checked against the shared block base, not the intra-structure
offset.  The SEH-chain and local stores are stack writes (ABI noise
under the default normalization).  What the case measures is the
allocation-then-null-test branch shape and the full constructor
argument tuple derived from the seeded members at their true widths.

Sets cover the m_speed low-byte truncation and >>1 edges (0x0100 ->
0, 0x0001 -> 0, 0x00FF -> 0x7F, 0xFFFF -> 0x7F), the m_strikeRange
zero-extension edges (0, 1, 0x7FFF, the sign corner 0x8000, 0xFFFF --
all 16-bit identical through the exe's `xor ecx,ecx; mov cx,...` and
our SHORT pass-through), two m_pArea/m_pos identities, and the
operator-new-returns-NULL arm that skips the constructor on both
sides.
"""

import struct

CASE = {
    'name': 'CProjectileExplodingFlame::Explode',
    'short': 'ProjectileExplodingFlame::Explode',
    'exe': 0x52F1C0,
    'ours': 'CProjectileExplodingFlame::Explode',
    'convention': 'thiscall',
    'this_class': 'CProjectileExplodingFlame',
    'this_size': 0x4BC,
    'members': ('m_speed', 'm_pArea', 'm_pos', 'm_strikeRange'),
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
    if inp['newnull']:
        # the VC6/MSVC null-test arm: operator new returning NULL skips
        # the constructor on both sides (exe je 0x52f247); inline_ok for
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
    'set01-speed0':      dict(speed=0x0100, radius=0x1234,
                              area=0x10000, posx=11, posy=22,
                              newnull=False),
    'set02-speed1':      dict(speed=0x0001, radius=0x1234,
                              area=0x10000, posx=11, posy=22,
                              newnull=False),
    'set03-speedff':     dict(speed=0x00FF, radius=0x1234,
                              area=0x10000, posx=11, posy=22,
                              newnull=False),
    'set04-speedffff':   dict(speed=0xFFFF, radius=0x1234,
                              area=0x10000, posx=11, posy=22,
                              newnull=False),
    'set05-radius0':     dict(speed=0x0046, radius=0,
                              area=0x10000, posx=33, posy=44,
                              newnull=False),
    'set06-radius1':     dict(speed=0x0046, radius=1,
                              area=0x10000, posx=33, posy=44,
                              newnull=False),
    'set07-radius7fff':  dict(speed=0x0046, radius=0x7FFF,
                              area=0x10000, posx=33, posy=44,
                              newnull=False),
    'set08-radius8000':  dict(speed=0x0046, radius=0x8000,
                              area=0x10000, posx=33, posy=44,
                              newnull=False),
    'set09-radiusffff':  dict(speed=0x0046, radius=0xFFFF,
                              area=0x20000, posx=55, posy=66,
                              newnull=False),
    'set10-newnull':     dict(speed=0x0046, radius=0x1234,
                              area=0x10000, posx=11, posy=22,
                              newnull=True),
}

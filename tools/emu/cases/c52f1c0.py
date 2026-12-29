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
m._bump(0x210) block, strictly compared (second read: the inline_ok the
first version carried is dropped -- the note's "ours measures 0x21C" had
gone stale, our build pushes 0x210 as well, at 0x707C60 against the
exe's 0x52F1E7, so the size argument compares equal); and the
CGameObject85BFE8 constructor (exe 0x7105B0, ours the ported
CGameObject85BFE8::CGameObject85BFE8 -- far too heavy to run: it loads
the master bitmap, a CVidCell, and plays sounds) recorded only through
a Python stub action: all 8 stack arguments width-masked (BYTE nType,
SHORT nRadius, BYTE nSpeed/nWallMode, WORD nDuration; pointers
unmasked), and two of them by content (below).  arg_masks aligns to
[ECX] + stack args, so entry 0 is the this pointer (left full-width)
and the parameter masks start at entry 1.

Second read, whole listing 0x52F1C0-0x52F256 against the source
(src/CProjectile.cpp:3517) and our listing 0x707C30: same, no src
change.  GAP CLOSED: the seven colour-range bytes behind the stack
pointer were never compared (the argument token was 'STACK*') and
&m_pos was compared at block-base width only.  The constructor stub
now records colors=<7 bytes hex>, which is 43434343434343 on both sides
(exe dword 0x52f1dd, word 0x52f1e2, byte 0x52f1ee; ours the same three
stores at [ebp-0x18], [ebp-0x14], [ebp-0x12]), and requires &pos ==
this+m_pos exactly (this+6 on both sides: lea at 0x52f226 / 0x707c9e).
Proven: a changed colour byte, a &pos off by one, or a recorded new
size of 0x211 on one side alone each DIFF the 9 sets that reach the
constructor (set10 has no constructor call).  The two bytes the exe
reads instead of pushing literals are .rdata constants shared by many
call sites (0x85BD6D = 1, 0x85BD70 = 0), so the source's `1, 0` is
right.  Not observable here: the CGameObject85BFE8 constructor body
(it has its own case).  The SEH-chain and local stores are stack
writes (ABI noise under the default normalization).  What the case
measures is the allocation-then-null-test branch shape and the full
constructor argument tuple derived from the seeded members at their
true widths.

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
        # the constructor on both sides (exe je 0x52f247); the branch
        # itself stays observable via the absent constructor call
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    'default': {'ret': 0}})
    else:
        # second read: strict again (inline_ok dropped) -- our build now
        # asks for 0x210 as well (push 0x210 at 0x707C60), the size
        # argument the note called drifted compares equal
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_' + side], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    'default': {'ret': m._bump(0x210)}})
    ctor_spec = {'name': 'CGameObject85BFE8::CGameObject85BFE8',
                 'kind': 'code', 'addr': addrs['ctor_' + side],
                 'conv': 'thiscall', 'nargs': 8, 'pop': 32,
                 'arg_masks': [None, 0xFF, None, None, None,
                               0xFFFF, 0xFF, 0xFF, 0xFFFF]}

    def _ctor(mm, raw):
        # raw = [block, nType, &colors, area, &pos, radius, speed, wall,
        #        duration].  Second read: two arguments are recorded by
        # content instead of by pointer -- the seven colour-range bytes
        # behind &colors (a stack local: its fill was never compared, the
        # token was 'STACK*'), and &pos checked to be exactly this+m_pos
        # (it used to be compared at block-base width only).
        rec = mm._rec_args(ctor_spec, raw)
        rec[2] = 'colors=' + bytes(mm.uc.mem_read(raw[2], 7)).hex()
        rec[4] = ('this+m_pos' if raw[4] == this + off['m_pos']
                  else 'NOT this+m_pos: this+0x%x' % (raw[4] - this))
        return raw[0], rec
    ctor_spec['action'] = _ctor
    m.add_stub(ctor_spec)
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

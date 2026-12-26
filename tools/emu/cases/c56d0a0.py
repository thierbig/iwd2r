"""0x56D0A0 CGameObject84F0DC::AIUpdate, one tick of a spreading fireball.

The particles move, stop at or bounce off walls, mark the squares they enter,
throw a flying piece from each new square and now and then leave a lingering
one.  A particle is (x, y, speed x, speed y, state) in 1/1024 pixel units; `cost` is what
the line-of-sight lookups answer in turn (255 is a wall).  The two kinds of
pieces are stand-ins that record what they are made with; the list of
lingering places is filled for real and read back.

Not here: a finished fireball with an animation removes itself and the
original then reads the deleted object (ours returns, P4-10); in those sets
the animation still runs or there is none.
"""
import sequence

FN = sequence.functions(
    AIUpdate=(0x56D0A0, '?AIUpdate@CGameObject84F0DC@@UAEXXZ'),
    LOS=(0x547A00, '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAAFE@Z'),
    Flying=(0x56DF00, '??0CGameObject84F14C@@QAE@ABVCProjectileAreaExplosion2@@PAVCGameArea@@ABVCPoint@@H2GEE@Z'),
    Linger=(0x56E280, '??0CGameObject84F14C@@QAE@ABVCProjectileAreaExplosion3@@PAVCGameArea@@ABVCPoint@@H2GEE@Z'),
    IsEnd=(0x7AE010, '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
    rand=(0x7E8160, '?iwd2r_rand@@YAHXZ'),
    chitin=(0x8CF6DC, '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
)
C, E2, E3 = 'CGameObject84F0DC', 'CProjectileAreaExplosion2', 'CProjectileAreaExplosion3'
CASE = {'name': 'CGameObject84F0DC::AIUpdate', 'short': 'AIUpdate', 'exe': 0x56D0A0, 'ours': FN['AIUpdate_ours'],
        'convention': 'thiscall', 'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False,
        'returns': 'void', 'extra': FN}


def s32(v):
    return v - (1 << 32) if v >> 31 else v


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    orig = side == 'orig'
    chitin, game, area = q.block(0x4000), q.block(0x8000), q.block(0x2000)
    q.poke(addrs['chitin_' + side], chitin)
    q.poke(chitin + q.at(0x1C54, 'CBaldurChitin', 'm_pObjectGame'), game)
    q.poke(game + q.at(0x4B40, 'CInfGame', 'm_nTimeStop'), inp.get('stop', 0))
    q.poke(game + q.at(0x4B44, 'CInfGame', 'm_nTimeStopCaster'), inp.get('caster', 0))
    obj = q.block(0x600)
    parts = inp.get('parts', ())
    assert len(parts) == 4 * (inp['arcs'][0] + inp['arcs'][1])
    grid_x, grid_y = inp.get('grid', (3, 4))
    cells = (2 * grid_x + 1) * (2 * grid_y + 1)
    grid, particles, states = q.block(cells + 16), q.block(16 * len(parts) + 16), q.block(len(parts) + 16)
    q.m.uc.mem_write(grid, b'\xEE' * (cells + 8))
    for i, (x, y, vx, vy, state) in enumerate(parts):
        q.poke(particles + 16 * i, y, x, vy, vx)
        q.m.uc.mem_write(states + i, bytes([state]))

    def at(off, name):
        return obj + q.at(off, 'CGameObject' if off < 0x6E else C, name)

    def byte(a, v):
        q.m.uc.mem_write(a, bytes([v & 0xFF]))
    q.poke(at(6, 'm_pos'), *inp.get('pos', (400, 300)))
    q.poke(at(0x12, 'm_pArea'), area)
    q.poke(at(0x5C, 'm_id'), 0x51)
    for off, name, v in ((0x18C, 'm_nGridX', grid_x), (0x190, 'm_nGridY', grid_y), (0x194, 'm_pGrid', grid),
                         (0x198, 'm_nArc1', inp['arcs'][0]), (0x19C, 'm_nArc2', inp['arcs'][1]),
                         (0x1A0, 'm_pParticles', particles), (0x1A4, 'm_pStates', states),
                         (0x288, 'm_nPieces', inp.get('pieces', 0)), (0x28C, 'm_nTicks', inp.get('ticks', 4)),
                         (0x29C, 'm_nLingerCooldown', inp.get('cooldown', 0))):
        q.poke(at(off, name), v)
    q.half(at(0x188, 'm_nDuration'), inp.get('duration', 12))
    byte(at(0x18A, 'm_nExpandTicks'), inp.get('left', 5))
    byte(at(0x18B, 'm_nWallMode'), inp.get('wall', 0))
    byte(at(0x2A0, 'm_bAnimation'), inp.get('animation', 0))
    name = q.block(16)
    q.m.uc.mem_write(name, b'FIRE\0')

    def string(a, text):
        q.poke(a, 0, name if text else 0, len(text), 31 if text else 0)
    two, three = at(0x210, 'm_explosion2'), at(0x242, 'm_explosion3')
    string(two + q.at(0, 'CProjectileAreaExplosion', 'm_animation'), inp.get('flying', ''))
    string(three + q.at(0, 'CProjectileAreaExplosion', 'm_animation'), inp.get('linger', ''))
    q.poke(two + q.at(0x2E, E2, 'field_2E'), inp.get('most', 2))
    points = q.block(0x20)
    q.poke(three + q.at(0x2C, E3, 'm_pPoints'), points)
    for off, f, v in ((0x30, 'field_30', -1), (0x38, 'field_38', inp.get('chance', 0)), (0x3C, 'field_3C', 9),
                      (0x40, 'field_40', inp.get('slow', 3))):
        q.poke(three + q.at(off, E3, f), v)

    q.vtable(obj, {0x48: ('RemoveFromArea', 'thiscall', 0, lambda a: (0, []))})
    cell = at(0x8A, 'm_animation')
    q.vtable(cell, {0: ('FrameAdvance', 'thiscall', 0, lambda a: (0, [a[0] == cell]))})
    ends = list(inp.get('ends', ()))
    q.stub('IsEnd', 'thiscall', 1, lambda a: (ends.pop(0) if ends else 0, [a[0] == cell, a[1] & 0xFF]))
    costs = list(inp.get('cost', ()))
    q.stub('LOS', 'thiscall', 4, lambda a: (0xCCCCCC00 | (costs.pop(0) if costs else 5),
                                            [s32(q.u32(a[1])), s32(q.u32(a[1] + 4)), a[2] == at(0x6E, 'm_terrainTable'), a[4] & 0xFF]))
    rolls = list(inp.get('rolls', ()))
    q.stub('rand', 'cdecl', 0, lambda _a: (rolls.pop(0) if rolls else 0, []))

    def piece(which):
        return lambda a: (a[0], [a[1] == which, a[2] == area, s32(q.u32(a[3])), s32(q.u32(a[3] + 4)), a[4],
                                 s32(q.u32(a[5])), s32(q.u32(a[5] + 4)), a[6] & 0xFFFF, a[7] & 0xFF, a[8] & 0xFF])
    q.stub('Flying', 'thiscall', 8, piece(two))
    q.stub('Linger', 'thiscall', 8, piece(three))
    q.call('AIUpdate', obj)

    def look():
        first = points + (4 if orig else q.at(0, 'CProjectileAreaPoints', 'm_points'))
        lo, hi = q.u32(first), q.u32(first + 4)
        return {'grid': bytes(q.m.uc.mem_read(grid, cells + 8)).hex(), 'states': bytes(q.m.uc.mem_read(states, len(parts) + 1)).hex(),
                'particles': [q.i32(particles + 4 * i) for i in range(4 * len(parts))],
                'ticks': q.i32(at(0x28C, 'm_nTicks')), 'left': q.m.uc.mem_read(at(0x18A, 'm_nExpandTicks'), 1)[0],
                'pieces': q.i32(at(0x288, 'm_nPieces')), 'cooldown': q.i32(at(0x29C, 'm_nLingerCooldown')),
                'last': q.i32(three + q.at(0x30, E3, 'field_30')),
                'places': [(q.i32(p), q.i32(p + 4), q.m.uc.mem_read(p + 8, 1)[0]) for p in range(lo, hi, 12)]}
    q.see('fireball', look)
    return q.done()


U = 1024
OUT = ((0, 0, 5 * U, 0, 0), (U, U, 3 * U, 9 * U, 0), (-20 * U, 7 * U, -8 * U, 2 * U, 0), (0, -30 * U, -700, -4 * U, 0))
SETS = {
    'time-stands-still': {'arcs': (1, 0), 'parts': OUT, 'stop': 1, 'caster': 0x99},
    'its-own-time-stop': {'arcs': (1, 0), 'parts': OUT, 'stop': 1, 'caster': 0x51},
    'over': {'arcs': (1, 0), 'parts': OUT, 'left': 1},
    'over-animation-runs': {'arcs': (1, 0), 'parts': OUT, 'left': 1, 'animation': 1, 'ends': (0,)},
    'over-animation-ended': {'arcs': (1, 0), 'parts': OUT, 'left': 1, 'animation': 1, 'ends': (1,)},
    'spreads': {'arcs': (1, 0), 'parts': OUT, 'animation': 1},
    'animation-waits-at-its-end': {'arcs': (1, 0), 'parts': OUT, 'animation': 1, 'ends': (1,)},
    'no-particles': {'arcs': (0, 0)},
    'all-thrown': {'arcs': (0, 1), 'parts': tuple(p[:4] + (1,) for p in OUT)},
    'some-stopped': {'arcs': (1, 0), 'parts': (OUT[0], OUT[1][:4] + (2,), OUT[2], OUT[3][:4] + (2,))},
    'two-in-a-square': {'arcs': (1, 0), 'parts': (OUT[0], OUT[0], OUT[0], OUT[3])},
    'flying': {'arcs': (1, 1), 'parts': OUT + OUT, 'flying': 'FIRE'},
    'flying-one-left': {'arcs': (1, 0), 'parts': OUT, 'flying': 'FIRE', 'pieces': 1, 'most': 2},
    'lingers': {'arcs': (1, 0), 'parts': OUT, 'linger': 'FIRE', 'rolls': (3, 9999, 0, 6), 'chance': 0},
    'lingers-last-tick': {'arcs': (1, 0), 'parts': OUT, 'linger': 'FIRE', 'rolls': (6, 11, 10, 12), 'left': 2, 'chance': 0},
    'missed-places': {'arcs': (1, 0), 'parts': OUT, 'linger': 'FIRE', 'rolls': (9000, 10005, 32767, 5000), 'chance': 4},
    'linger-waits': {'arcs': (1, 0), 'parts': OUT, 'linger': 'FIRE', 'cooldown': 2, 'rolls': (0, 0)},
}
for mode in (0, 1, 2, 3):
    SETS[f'wall-{mode}'] = {'arcs': (1, 0), 'parts': OUT, 'wall': mode, 'cost': (255, 5, 255, 255)}
    SETS[f'wall-{mode}-fast'] = {'arcs': (1, 0), 'wall': mode, 'cost': (255, 255, 255, 255), 'grid': (8, 8), 'flying': 'FIRE',
                                 'parts': ((0, 0, 40 * U, 0, 0), (0, 0, 0, 40 * U, 0), (0, 0, -40 * U, -40 * U, 0), (0, 0, 1, 1, 1))}

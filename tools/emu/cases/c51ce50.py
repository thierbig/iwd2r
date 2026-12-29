"""0x51CE50 CGameObject84D624::GenerateExplosion(this) -> void.

Evidence docs/evidence/51CE50.md; survey row 225.  Exe body
0x51CE50..0x51D447.  Computes the eight-step direction from m_pos
(+0x06/+0x0A) to m_ptSource (+0xBE/+0xC2) relative to m_posZ (+0x0E):
below/level source y >= pos y -> E (12), SE (14) when dy*27 > dx*16,
S (0) when dy*7 > dx*38; west twins W/SW/S; above source y < pos y ->
E/NE/N and W/NW/N.  Bounding rect 50 around (m_pos.x, m_pos.y-m_posZ)
clamped at 0 via SetRect (exe IAT 0x8474CC; ours direct CRect stores);
velocity switch for the eight even directions; then three loops of 14
particles: each draws rand()%10 twice, position
((rx*2 + x-10)<<10, ((ry*2 + y-10)*4/3)<<10, m_posZ<<10), velocity
pair from the direction, velZ 1000, colour from ApplyFadeAmount then
ApplyBrightnessContrast of m_rgbColors[0], gravity 50 + 10*k reset per
loop, CONSTANT_VELOCITY, appended to m_particleList.

Fixture/stubs: chitin -> pActiveEngine (+0x3C4) -> pVidMode (+4) chain
seeded identically (both globals map to the same chitin block); fade/
brightness are compared stubs returning fixed distinct colours so the
CParticle colour argument is pinned; rand is scripted with a common
84-draw sequence; operator new returns a shared particle block with its
size argument masked (CParticle is 0x2E exe vs 0x34 ours -- class layout
drift); CParticle ctor is a compared stub (10 args) returning ECX so
AddTail receives the real particle pointer; CPtrList::AddTail masks its
list receiver (m_particleList offset +0x72 exe vs +0x74 ours) and
compares the particle pointer.  Exe-only SetRect is an inline_ok iat
stub using action write_args (records the four rect stores into this;
ours stores the same four dwords directly).  this fields are seeded per
side via ctx['off'] (field_mapped CGameObject84D624).

Sets drive all eight direction arms plus exact-threshold boundaries and
clamped bounds; expected verdicts EQUAL(state) where store order differs
(EQUAL elsewhere).
"""

import struct

CASE = {
    'name': 'CGameObject84D624::GenerateExplosion',
    'short': 'CGameObject84D624::GenerateExplosion',
    'exe': 0x51CE50,
    'ours': ('map', '?GenerateExplosion@CGameObject84D624@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84D624',
    'this_size': 0xD0,
    'members': ('m_pos', 'm_posZ', 'm_rgbColors', 'm_rBounding',
                'm_wType', 'm_particleList', 'm_ptSource', 'm_nGravity'),
    'field_mapped': True,
    'extra': {
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'particle_orig': 0x7C3540,
        'particle_ours': ('map', '??0CParticle@@QAE@HHHHHHIFHG@Z'),
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'fade_orig': 0x795FB0,
        'fade_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'bright_orig': 0x795E00,
        'bright_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'setrect_orig': 0x8474CC,
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

FADE_RET = 0x00123456
BRIGHT_RET = 0x00ABCDEF


def _draws(seed):
    return tuple((seed + i * 37) % 32768 for i in range(84))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x400)
    engine = blk_alloc(0x10)
    vmode = blk_alloc(0x10)
    particle = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vmode))

    m.set_this(off['m_pos'], pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], pack('<i', inp['pz']))
    m.set_this(off['m_ptSource'], pack('<ii', inp['sx'], inp['sy']))
    colors = inp.get('colors', (0x00112233, 0x00445566, 0x00778899,
                                0x00AABBCC, 0x00DDEEFF))  # lint: ok colours
    m.set_this(off['m_rgbColors'], pack('<IIIII', *colors))
    m.set_this(off['m_rBounding'], pack('<iiii', 0x11, 0x22, 0x33, 0x44))
    m.set_this(off['m_wType'], pack('<H', inp.get('wtype', 4)))
    m.set_this(off['m_nGravity'], pack('<i', inp.get('gravity', 50)))
    m.set_this(off['m_pVidMode'], pack('<I', vmode))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('rand', addrs['rand_' + side], 'cdecl', 0, 0,
         rets=list(inp['rand_rets']), default={'ret': 0})
    new_kw = {}
    if inp.get('new_rets'):
        # task 263: scripted rets exhaust to 0, so one 0 fails every news.
        new_kw['rets'] = list(inp['new_rets'])
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         arg_masks=[0], default={'ret': particle}, **new_kw)
    stub('CParticle::CParticle', addrs['particle_' + side], 'thiscall',
         10, 40, ret='ecx', default={'ret': 0})
    stub('CPtrList::AddTail', addrs['addtail_' + side], 'thiscall',
         1, 4, arg_masks=[0, None], default={'ret': 0})
    stub('CVidMode::ApplyFadeAmount', addrs['fade_' + side], 'thiscall',
         1, 4, default={'ret': FADE_RET})
    stub('CVidMode::ApplyBrightnessContrast', addrs['bright_' + side],
         'thiscall', 1, 4, default={'ret': BRIGHT_RET})
    if side == 'orig':
        stub('SetRect', addrs['setrect_orig'], 'cdecl', 5, 20,
             kind='iat', action='write_args', inline_ok=True)
    else:
        stub('@__security_check_cookie@4', addrs['sec_ours'], 'cdecl',
             0, 0, inline_ok=True, keep_eax=True, default={'ret': 0})
    return m


def _s(name, seed, px, py, pz, sx, sy, **kw):
    d = dict(name=name, rand_rets=_draws(seed), px=px, py=py, pz=pz,
             sx=sx, sy=sy)
    d.update(kw)
    return d


# positions chosen to hit every direction arm (pos=(x,y), source=(sx,sy))
SETS = {
    # below/level, due south: src.x == pos.x, src.y > pos.y -> S (0)
    's01-dir-south': _s('S', 1, 100, 100, 40, 100, 300),
    # below-east diagonal: 80*27 > 100*16, 80*7 <= 100*38 -> SE (14)
    's02-dir-se': _s('SE', 2, 100, 100, 40, 200, 180),
    # below-east shallow: 10*27 <= 100*16 -> E (12)
    's03-dir-east': _s('E', 3, 100, 100, 0, 200, 110),
    # below-west diagonal -> SW (2)
    's04-dir-sw': _s('SW', 4, 300, 100, 25, 200, 180),
    # below-west shallow -> W (4)
    's05-dir-west': _s('W', 5, 300, 100, 25, 200, 110),
    # above due north: src.x == pos.x, src.y < pos.y -> N (8)
    's06-dir-north': _s('N', 6, 150, 300, 60, 150, 100),
    # above-east diagonal -> NE (10)
    's07-dir-ne': _s('NE', 7, 100, 300, 60, 200, 220),
    # above-west diagonal -> NW (6)
    's08-dir-nw': _s('NW', 8, 300, 300, 60, 200, 220),
    # strict threshold: dy*27 == dx*16 (dx=27,dy=16) -> cardinal E, not SE
    's09-bound-diag-e': _s('bnd1', 9, 100, 100, 10, 127, 116),
    # strict threshold: dy*7 == dx*38 (dx=7,dy=38) -> SE, not S
    's10-bound-vert-se': _s('bnd2', 10, 100, 100, 10, 107, 138),
    # clamped bounds: y - posZ negative and x small; negative posZ too
    's11-clamp-bounds': _s('clamp', 11, 20, 100, 150, 20, 5000, gravity=77),
    's12-neg-posz': _s('neg', 12, 500, 500, -40, 10, 10, gravity=-5),
    # task 263: operator new fails on every call.  exe 0x51d21a je
    # 0x51d259 skips the CParticle ctor and AddTails null; ours must
    # null-check its new the same way.  rand still runs twice per
    # iteration, gravity still walks 50..180 in every loop.
    's13-new-null': _s('nullnew', 13, 100, 100, 40, 100, 300,
                       new_rets=(0,)),
}

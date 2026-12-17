"""0x51C3D0 CGameObject84D624::AddToArea(this, CGameArea*, CPoint&, LONG, BYTE)

Evidence docs/evidence/51C3D0.md; survey row 233.  Exe body
0x51C3D0..0x51C6D6 (ret 0x10).  Stores the four fade heights (posZ *
99/85/75/55 / 100 as bytes) at m_nFadeHeights; adds itself to the object
array via g_pBaldurChitin->m_pObjectGame->m_cObjectArray.Add(&m_id,
this, INFINITE); on failure (return != 0) calls the scalar deleting
destructor through [this] and returns.  On success calls
CGameObject::AddToArea (real on both sides) which copies pos/posZ/area/
listType and calls CGameArea::AddObject (stubbed both sides).  If
m_wType & TYPE_EXPLOSION (4) calls GenerateExplosion (stubbed; its own
case) and returns.  Else computes the puff origin and bounding rect:
TYPE_SHOWER (2): nX = m_pos.x+3, nY = m_pos.y-5, m_nPuff=0, bounds
max(m_pos.x-13,0), max(m_pos.y-posZ-13,0), m_pos.x+13, m_pos.y+13; else
nX=m_pos.x-5, nY=m_pos.y-5, bounds max(nX,0), max(nY-posZ,0), nX+9,
nY+9.  Then 14 particles (n=1..14): two rand()%10 draws, position
((rx+nX)<<10, ((ry+nY)*4/3)<<10, posZ<<10), velX 4 for odd n / -4 for
even, colour m_rgbColors[rx&1] through ApplyFadeAmount then
ApplyBrightnessContrast, gravities m_nGravity + 10*(n-1),
CONSTANT_VELOCITY appended to m_particleList.

Fixture/stubs: this fields seeded per side via ctx['off'] (field_mapped
CGameObject84D624); fake vtable slot 0 points at a scalar-deleting-dtor
stub (both sides) for the array-failure arm; chitin/game/vmode chain
seeded with per-side offsets (ours CInfGame::m_cObjectArray is +0x36F8
vs exe +0x372C, so the CGameObjectArray::Add receiver is masked); Add
returns scripted per set.  Base CGameObject::AddToArea runs real on both
sides (it only copies the four fields and calls the stubbed
CGameArea::AddObject).  GenerateExplosion, ApplyFade/Brightness, rand,
operator new (size masked: CParticle 0x2E/0x34), CParticle ctor and
CPtrList::AddTail (list receiver masked +0x72/+0x74) are compared stubs;
exe-only SetRect iat stub uses action write_args (ours stores the same
four dwords directly into m_rBounding).  Expected EQUAL(state) where
store order differs (EQUAL otherwise).
"""

import struct

CASE = {
    'name': 'CGameObject84D624::AddToArea',
    'short': 'CGameObject84D624::AddToArea',
    'exe': 0x51C3D0,
    'ours': ('map', '?AddToArea@CGameObject84D624@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84D624',
    'this_size': 0xD0,
    'members': ('m_objectType', 'm_pos', 'm_posZ', 'm_pArea',
                'm_posVertList', 'm_listType', 'm_id', 'm_pVidMode',
                'm_particleList', 'm_rgbColors', 'm_nFadeHeights',
                'm_rBounding', 'm_wType', 'm_nPuff', 'm_nPuffs',
                'm_ptSource', 'm_nGravity'),
    'field_mapped': True,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map',
                     '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'addobj_orig': 0x46A360,
        'addobj_ours': ('map', '?AddObject@CGameArea@@QAEXHE@Z'),
        'gen_orig': 0x51CE50,
        'gen_ours': ('map', '?GenerateExplosion@CGameObject84D624@@QAEXXZ'),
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
        'dtor_orig': 0x51C310,
        'dtor_ours': ('map', '??_ECGameObject84D624@@UAEPAXI@Z'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map',
                         '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

FADE_RET = 0x00123456
BRIGHT_RET = 0x00ABCDEF


def _draws(seed):
    return tuple((seed + i * 37) % 32768 for i in range(28))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    vtable = blk_alloc(0x10)
    area = blk_alloc(0x20)
    pos = blk_alloc(8)
    pzblk = blk_alloc(4)
    ltblk = blk_alloc(4)
    chitin = blk_alloc(0x400)
    game = blk_alloc(0x3800)
    engine = blk_alloc(0x10)
    vmode = blk_alloc(0x10)
    particle = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pNewArea', area, 0x20, 'ref'),
                 ('pos', pos, 8, 'ref'),
                 ('posZ', pzblk, 4, 'val'),
                 ('listType', ltblk, 4, 'val')])
    m.set_arg('pos', 0, pack('<ii', inp['px'], inp['py']))
    m.set_arg('posZ', 0, pack('<i', inp['pz']))
    m.set_arg('listType', 0, pack('<I', inp['lt']))

    # fake vtable slot 0 (scalar deleting dtor) for the Add-failure arm
    m.uc.mem_write(vtable, pack('<I', addrs['dtor_' + side]))
    m.set_this(0, pack('<I', vtable))

    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, pack('<I', game))
    m.uc.mem_write(chitin + 0x3C4, pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vmode))

    m.set_this(off['m_pos'], pack('<ii', 0x111, 0x222))
    m.set_this(off['m_posZ'], pack('<i', 0x333))
    m.set_this(off['m_id'], pack('<i', inp['id']))
    m.set_this(off['m_ptSource'], pack('<ii', 10, 20))
    m.set_this(off['m_rgbColors'], pack('<IIIII', *inp['colors']))
    m.set_this(off['m_nFadeHeights'], bytes([0xA5, 0xA5, 0xA5, 0xA5]))
    m.set_this(off['m_rBounding'], pack('<iiii', 0x11, 0x22, 0x33, 0x44))
    m.set_this(off['m_wType'], pack('<H', inp['wtype']))
    m.set_this(off['m_nPuff'], pack('<I', 7))
    m.set_this(off['m_nPuffs'], pack('<H', 9))
    m.set_this(off['m_nGravity'], pack('<i', inp['gravity']))
    m.set_this(off['m_pVidMode'], pack('<I', vmode))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('CGameObjectArray::Add', addrs['add_' + side], 'thiscall',
         3, 12, arg_masks=[0, None, None, None],
         default={'ret': inp['add_ret']})
    stub('CGameArea::AddObject', addrs['addobj_' + side], 'thiscall',
         2, 8, default={'ret': 0})
    stub('CGameObject84D624::GenerateExplosion', addrs['gen_' + side],
         'thiscall', 0, 0, default={'ret': 0})
    stub('CGameObject84D624::~CGameObject84D624 (scalar deleting)',
         addrs['dtor_' + side], 'thiscall', 1, 4,
         action='free', default={'ret': 0})

    stub('rand', addrs['rand_' + side], 'cdecl', 0, 0,
         rets=list(inp['rand_rets']), default={'ret': 0})
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         arg_masks=[0], default={'ret': particle})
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


COLORS = (0x00112233, 0x00445566, 0x00778899, 0x00AABBCC, 0x00DDEEFF)  # lint: ok fixture colour values


def _s(name, seed, px, py, pz, lt=1, wtype=1, gravity=50, add_ret=0,
       id=0x1234):
    return dict(name=name, rand_rets=_draws(seed), px=px, py=py, pz=pz,
                lt=lt, wtype=wtype, gravity=gravity, add_ret=add_ret,
                id=id, colors=COLORS)


SETS = {
    # plain sparkle (TYPE_SPARKLE=1 -> neither shower nor explosion)
    's01-plain': _s('plain', 1, 100, 200, 80, lt=1, wtype=1),
    # type 0 also takes the plain arm, different gravity/position
    's02-plain-type0': _s('plain0', 2, 60, 70, 0, lt=2, wtype=0,
                          gravity=17),
    # shower arm: +3/-5 origin, m_nPuff=0, 13-wide bounds
    's03-shower': _s('shower', 3, 50, 60, 40, lt=2, wtype=2, gravity=33),
    # shower with small coords/posZ: max(...,0) clamps fire
    's04-shower-clamp': _s('showerclamp', 4, 5, 4, 100, lt=3, wtype=3),
    # plain arm with negative posZ: signed fade-height division
    's05-plain-neg-posz': _s('negpz', 5, 100, 100, -150, lt=1, wtype=0,
                             gravity=50),
    # TYPE_EXPLOSION (4) -> GenerateExplosion stub, no particles here
    's06-explosion': _s('expl', 6, 120, 240, 60, lt=1, wtype=4),
    # explosion bit wins over shower bit (wtype 6)
    's07-explosion-shower-bit': _s('explsh', 7, 120, 240, 60, lt=2,
                                   wtype=6),
    # object array Add failure -> scalar deleting dtor through fake vtable
    's08-add-fail-dtor': _s('fail', 8, 100, 200, 80, lt=1, wtype=0,
                            add_ret=1),
}

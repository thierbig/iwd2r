"""0x51C6E0 CGameObject84D624::AIUpdate()

Evidence docs/evidence/51C6E0.md.  Exe body 0x51C6E0..0x51CBE9-ish
(vtable slot 0xC).  Asserts m_particleList non-empty (UtilAssert
0x780C00, CParticle.cpp:2143 -- never fires here, the planted lists all
have a particle); walks the list node chain (data node+8, next node+0):
per particle recomputes the fade colour from m_nFadeHeights
(+0xA2..+0xA5, compared below with (height>>10)) and m_rgbColors
(scale = (height&3)+1, components capped at 255, written to
particle+6; above the highest fade height the colour is kept); unless
TYPE_EXPLOSION (m_wType & 4) draws one rand and, on bit 2, bounces
(vx negated, vy * 3 >> 2); then vz -= gravity, z = max(z + vz, 0); a
particle with z < 1 is removed (CPtrList::RemoveAt 0x7FB3E3, real on
the exe side / inlined on ours) and deleted (exe: empty CParticle dtor
0x799CA0 shared with CBaldurEngine::CheckEnableLeftPanel + cdecl
operator delete 0x7FC984; ours: sized delete only, the empty dtor is
optimized away); when the list empties the object calls vtable slot
0x48 (RemoveFromArea -- both compilers dispatch through [vtable+0x48],
ours at 0x597021) and CGameObjectArray::Delete(m_id, 0, 0, -1)
(return 1 = not SUCCESS(0), so neither side deletes this); a live
particle adds vx/vy and keeps vz.  After the walk a TYPE_SHOWER
(m_wType & 2) with m_nPuff < m_nPuffs adds one puff: corner
(m_nPuff++ & 7) around m_pos (+6 x / +0xA y / +0xE z), colour
ApplyFadeAmount(ApplyBrightnessContrast(m_rgbColors[0])), then 14
particles with two rand()%10 draws each through operator_new(0x2E),
CParticle::CParticle (10 args) and CPtrList::AddTail.

Fixture/stubs: CParticle layout is pinned byte-identical to the exe
(m_rgbColor +6, m_pos +0x12..+0x1A, m_vel +0x1E..+0x26, m_nGravity
+0x2A, size 0x2E -- static_asserts cite the exe ctor stores), so
particle blocks are planted/read at the same offsets both sides.  List
nodes are 0xC blocks (pNext/pPrev/data, head list+4, tail +8, count
+0xC as both compiled bodies read them); landing sets always land the
TAIL particle only, so the exe's real RemoveAt FreeNode write
(node+0 <- m_pNodeFree, planted 0) hits an already-zero field and its
m_pNodeFree store lands outside ours' 0x10-byte m_particleList member
(unmapped, ignored).  RemoveFromArea is a compared no-op stub reached
through the fake vtable's slot 0x48 on both sides; slot 0 holds the
scalar deleting dtor stub (action free, unvisited: Delete returns
non-SUCCESS).  The chitin/game chain is seeded (chitin +0x1C54 both
sides; the game->object-array offset diverges, so the Delete receiver
is masked).  rand rets are scripted per set (all congruent 4 mod 8, so
every bounce check takes the bounce arm); operator new, CParticle ctor
and AddTail are compared no-op stubs (donor c51c3d0 vocabulary), so
puff particles append nothing real on either side.  Expected
EQUAL(state) on all sets.

MEASURED (oracle emu, 2026-12-20): see docs/evidence/51C6E0.md.
"""

import struct

CASE = {
    'name': 'CGameObject84D624::AIUpdate',
    'short': 'CGameObject84D624::AIUpdate',
    'exe': 0x51C6E0,
    'ours': ('map', '?AIUpdate@CGameObject84D624@@UAEXXZ'),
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
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'pdtor_orig': 0x799CA0,
        'pdtor_ours': ('map?', '??1CParticle@@QAE@XZ'),
        'rmat_orig': 0x7FB3E3,
        'delobj_orig': 0x59A530,
        'delobj_ours': ('map',
                        '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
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
        'dtor_orig': 0x51C310,
        'dtor_ours': ('map', '??_ECGameObject84D624@@UAEPAXI@Z'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

FADE_RET = 0x00123456
BRIGHT_RET = 0x00ABCDEF

# fixed-point z is height << 10 (CParticle::RESOLUTION_INC)
UNIT = 0x400


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    vtable = blk_alloc(0x50)
    chitin = blk_alloc(0x400)
    game = blk_alloc(0x3800)
    engine = blk_alloc(0x10)
    vmode = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # fake vtable: slot 0 scalar deleting dtor (unvisited), slot 0x48
    # RemoveFromArea -- both compilers call [vtable+0x48]
    m.uc.mem_write(vtable, pack('<I', addrs['dtor_' + side]))
    m.uc.mem_write(vtable + 0x48, pack('<I', addrs['rfa_' + side]))
    m.set_this(0, pack('<I', vtable))

    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, pack('<I', game))
    m.uc.mem_write(chitin + 0x3C4, pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vmode))

    # plant the particle list: 0xC nodes (pNext+0, pPrev+4, data+8),
    # one 0x30 particle block per entry (pinned layout), head list+4,
    # tail +8, count +0xC
    parts = [blk_alloc(0x30) for _ in inp['parts']]
    nodes = [blk_alloc(0xC) for _ in inp['parts']]
    for node, part, p in zip(nodes, parts, inp['parts']):
        i = nodes.index(node)
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, pack('<III', nxt, prv, part))
        # colour, x, y, z, vx, vy, vz, gravity (pinned exe offsets)
        m.uc.mem_write(part + 6, pack('<I', p['color']))
        m.uc.mem_write(part + 0x12, pack('<iiiii', p['x'], p['y'],
                                         p['z'] * UNIT, p['vx'], p['vy']))
        m.uc.mem_write(part + 0x26, pack('<ii', p['vz'], inp['gravity']))
    lst = off['m_particleList']
    if nodes:
        m.set_this(lst + 4, pack('<I', nodes[0]))
        m.set_this(lst + 8, pack('<I', nodes[-1]))
    m.set_this(lst + 0xC, pack('<I', len(nodes)))

    m.set_this(off['m_pos'], pack('<ii', 0x111, 0x222))
    m.set_this(off['m_id'], pack('<i', inp['id']))
    m.set_this(off['m_rgbColors'], pack('<IIIII', *inp['colors']))
    m.set_this(off['m_nFadeHeights'], bytes(inp['fh']))
    m.set_this(off['m_wType'], pack('<H', inp['wtype']))
    m.set_this(off['m_nPuff'], pack('<I', inp['puff']))
    m.set_this(off['m_nPuffs'], pack('<H', inp['puffs']))
    m.set_this(off['m_pVidMode'], pack('<I', vmode))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    stub('CGameObject::RemoveFromArea', addrs['rfa_' + side], 'thiscall',
         0, 0, default={'ret': 0})
    # Delete's BYTE thread-flag arg is pushed at full ECX width by ours
    # (mov cl,[flag]; push ecx) -- compare it at the byte (c533a50
    # pattern); the flag reads 0 (THREAD_ASYNCH) on both sides
    stub('CGameObjectArray::Delete', addrs['delobj_' + side], 'thiscall',
         4, 16, arg_masks=[None, None, 0xFF, None, None],
         default={'ret': inp['del_ret']})
    # exe-only: MFC RemoveAt at its real address -- the 'remove_at'
    # action performs the recorded unlink stores ours makes natively
    # (inline); the real MFC body's extra stores (m_pNodeFree at
    # list+0x10, outside ours' member, and the FreeNode free-list
    # write into the node) have no ours-side counterpart
    if side == 'orig':
        stub('CPtrList::RemoveAt', addrs['rmat_orig'], 'thiscall',
             1, 4, action='remove_at', inline_ok=True,
             default={'ret': 0})
    # CParticle's empty dtor (linker-shared with
    # CBaldurEngine::CheckEnableLeftPanel): real exe call on the landing
    # path, optimized away on ours -- one-sided hook
    stub('CParticle::~CParticle', addrs['pdtor_' + side], 'thiscall',
         0, 0, inline_ok=True, default={'ret': 0})
    # delete: exe plain cdecl (1 arg), ours sized cdecl (2 args) --
    # per-side arity, no-op on both so the deleted particle's block
    # keeps its final physics state for comparison
    stub('operator delete', addrs['del_' + side], 'cdecl',
         1 if side == 'orig' else 2, 0, inline_ok=True,
         arg_masks=[0] if side == 'orig' else [0, None],
         default={'ret': 0})
    stub('rand', addrs['rand_' + side], 'cdecl', 0, 0,
         rets=list(inp['rand_rets']), default={'ret': 0})
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         arg_masks=[0], default={'ret': blk_alloc(0x30)})
    stub('CParticle::CParticle', addrs['particle_' + side], 'thiscall',
         10, 40, ret='ecx', default={'ret': 0})
    stub('CPtrList::AddTail', addrs['addtail_' + side], 'thiscall',
         1, 4, arg_masks=[0, None], default={'ret': 0})
    stub('CVidMode::ApplyFadeAmount', addrs['fade_' + side], 'thiscall',
         1, 4, default={'ret': FADE_RET})
    stub('CVidMode::ApplyBrightnessContrast', addrs['bright_' + side],
         'thiscall', 1, 4, default={'ret': BRIGHT_RET})
    stub('CGameObject84D624::~CGameObject84D624 (scalar deleting)',
         addrs['dtor_' + side], 'thiscall', 1, 4,
         action='free', default={'ret': 0})
    if side == 'ours':
        stub('@__security_check_cookie@4', addrs['sec_ours'], 'cdecl',
             0, 0, inline_ok=True, keep_eax=True, default={'ret': 0})
    return m


COLORS = (0x00112233, 0x00445566, 0x00778899, 0x00AABBCC, 0x00DDEEFF)  # lint: ok fixture colour values
FH = (40, 30, 20, 10)


def _p(color=0x336699, x=100, y=200, z=10, vx=8, vy=-4, vz=0):
    return dict(color=color, x=x, y=y, z=z, vx=vx, vy=vy, vz=vz)


def _draws(n):
    # every draw congruent 4 mod 8: (rand & 4) != 0 -> bounce arm
    return tuple(4 + 8 * i for i in range(n))


def _s(name, parts, nrand, wtype=1, puff=0, puffs=0, gravity=1,
       del_ret=1, id=0x1234):
    return dict(name=name, parts=parts, rand_rets=_draws(nrand),
                wtype=wtype, puff=puff, puffs=puffs, gravity=gravity,
                del_ret=del_ret, id=id, colors=COLORS, fh=FH)


SETS = {
    # single particle already at z 0: colour fade arm rgb[4], bounce,
    # lands, RemoveAt, list empties -> RemoveFromArea + array Delete
    # (returns non-SUCCESS, object survives)
    's01-land-empty': _s('land', [_p(z=0, x=0x1000, y=0x2000)], 1),
    # shower puff: one airborne particle (colour fade rgb[2] arm),
    # corner 0 around m_pos, 14 puff particles (28 draws), m_nPuff 0->1
    's02-shower-puff': _s('puff', [_p(z=10)], 1 + 28, wtype=2,
                          puff=0, puffs=2),
    # three airborne particles at heights 45/25/5: no colour write
    # (above all fade heights), rgb[2] and rgb[4] arms, all bounce
    's03-three-airborne': _s('three', [_p(z=45), _p(z=25), _p(z=5)],
                             3, wtype=1),
    # tail particle lands, two stay airborne; shower bound early-out
    # (m_nPuff == m_nPuffs): RemoveAt of the tail node without emptying
    's04-tail-lands': _s('tail', [_p(z=10), _p(z=10), _p(z=0)], 3,
                         wtype=2, puff=5, puffs=5),
}

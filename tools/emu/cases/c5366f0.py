"""0x5366F0 CProjectile84E9C0::Fire differential case.

Shape (exe 0x5366F0, thiscall, ret 0x1C) -- SIMPLER than the 84E940 twin
(0x535D20, row 4 of this task): this subclass loaded its fire sound in the
CTOR (row 5), so Fire has no CResHelper selection block at all.
  void CProjectile84E9C0::Fire(CGameArea* pArea, LONG source, LONG target,
                              CPoint targetPos /* 2 dword slots */,
                              LONG nHeight, SHORT nType)
  - stores m_sourceId / m_targetId / m_pArea, DeliverEffects() vcall
    [this+0x78]
  - Add(&m_id, this, INFINITE) on the shared CGameObjectArray; a non-SUCCESS
    result byte -> deleting-dtor vcall slot 0 with flag 1, bare return
  - m_targetId != INVALID_INDEX -> GetSourcePosition(m_targetId, &pt, FALSE)
    (STATIC __cdecl 3-slot helper 0x52A640, stub plants (tpx,tpy) in the
    caller's &pt slot); else the passthrough arm copies targetPos' two arg
    slots into the local pt natively on both sides
  - CSound::Play(m_sound, pt.x, pt.y, 0, FALSE) on the EMBEDDED m_sound
    (exe 0x7A9DB0 / ours' map symbol) -- compared call, strict both sides
  - ptTarget.y++ (native inc; row 4's twin DECREMENTED -- subclass delta)
  - CGameObject::AddToArea(pArea, &pt, nHeight, LIST_FRONT) -- the exe's
    4-arg/16-byte contract, 3rd arg is the nHeight lane (row 4's twin
    passed a literal 0), listType low-byte-masked (exe reads the game-state
    byte 0x84C50C into eax, stale upper bits masked)

Fixtures (row-4 precedent): g_pBaldurChitin -> +0x1C54 exe / live
CBaldurChitin::m_pObjectGame ours -> game; game + 0x372C exe / game padded
by ours' live CInfGame::m_cObjectArray offset so both arrays share one
absolute address.  SUCCESS and INFINITE are planted on both sides (exe
literals / ours-side map symbols).  No empty-ResRef/g_pChitin plants --
nothing gates on the sound here.

Sets cover: normal hit (GetSourcePosition + Play + AddToArea), the
INVALID_INDEX passthrough arm (no GetSourcePosition, pt = targetPos
lanes), and Add denied (deleting dtor only).  targetPos/nHeight/nType:
nHeight feeds AddToArea on both sides; nType is dead on both sides.
The pt.y++ lands in the dropped 'stack' region on both sides
(store_this precedent): honesty comes from the compared call list and the
identical native control flow it drives.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile84E9C0::Fire',
    'short': 'CProjectile84E9C0::Fire',
    'exe': 0x5366F0,
    'ours': 'CProjectile84E9C0::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E9C0',
    'this_size': 0x346,
    'members': ('m_id', 'm_sourceId', 'm_targetId', 'm_pArea'),
    'field_mapped': True,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ply_orig': 0x7A9DB0,
        'ply_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),  # 4-arg overload (map)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ii_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
    },
    'returns': 'void',
}

# exe-side member offsets (CProjectile base, from header comments); ours-side
# members are read live from the build PDB.
EXE_OFF = {
    'm_id': 0x5C,
    'm_sourceId': 0x72,
    'm_targetId': 0x76,
    'm_pArea': 0xEA,
}
THIS_ALLOC = 0x400  # exe live end 0x346

GAME_LIST_BYTE = 0x84C50C
Z4 = b'\x00' * 4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    DELIV = STUB_PAGE + 0x100
    DTORV = STUB_PAGE + 0x120

    this = blk_alloc(THIS_ALLOC)
    tvt = blk_alloc(0x80)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    pa, src, tgt, tpx, tpy, hgt, typ = (blk_alloc(4) for _ in range(7))

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_ALLOC,
                [('pArea', pa, 4, 'val'), ('source', src, 4, 'val'),
                 ('target', tgt, 4, 'val'), ('tpx', tpx, 4, 'val'),
                 ('tpy', tpy, 4, 'val'), ('height', hgt, 4, 'val'),
                 ('ptype', typ, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert ctx.get('our_end', 0) <= THIS_ALLOC

        def moff(cls, name):
            oo = layout.our_offsets(pdb, cls)
            if name in oo:
                return oo[name][0]
            return layout.our_offsets(pdb, 'CProjectile')[name][0]

        off = {name: moff('CProjectile84E9C0', name) for name in EXE_OFF}
        game_in_chitin = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = 0x372C - array_off
        suc, ii = addrs['suc_ours'], addrs['ii_ours']
    else:
        off = EXE_OFF
        game_in_chitin, game_pad = 0x1C54, 0
        suc, ii = 0x85186C, 0x851878
        # game-state flag byte the exe reads for AddToArea's listType argument
        m.uc.mem_write(GAME_LIST_BYTE, bytes([0]))

    # projectile vtable: slot 0 deleting dtor, 0x78 DeliverEffects
    m.uc.mem_write(tvt + 0x00, struct.pack('<I', DTORV))
    m.uc.mem_write(tvt + 0x78, struct.pack('<I', DELIV))
    m.uc.mem_write(this, struct.pack('<I', tvt))

    m.uc.mem_write(this + off['m_sourceId'], struct.pack('<i', 0))
    m.uc.mem_write(this + off['m_targetId'], struct.pack('<i', 0))
    m.uc.mem_write(this + off['m_pArea'], struct.pack('<I', 0))
    # 'val' lanes pass the block ADDRESS; seed the scalar lanes' contents
    # so the exe's arg3/arg2 stores land the real ids in m_sourceId/
    # m_targetId and the INVALID_INDEX gate is genuinely driven
    m.uc.mem_write(src, struct.pack('<i', inp['src']))
    m.uc.mem_write(tgt, struct.pack('<i', inp['tgt']))
    m.uc.mem_write(tpx, struct.pack('<i', inp['tpx']))
    m.uc.mem_write(tpy, struct.pack('<i', inp['tpy']))
    m.uc.mem_write(pa, struct.pack('<I', 0x6000))
    m.uc.mem_write(hgt, struct.pack('<i', inp['hgt']))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))
    m.uc.mem_write(ii, struct.pack('<i', -1))

    add = {'name': 'CGameObjectArray::Add', 'kind': 'code',
           'addr': addrs['add_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12}
    if inp.get('add', 'success') == 'success':
        add['default'] = {'writes': [(0, [inp['pid']])], 'ret': 0}
    else:
        add['default'] = {'writes': [(0, [0xFFFFFFFF])], 'ret': 5}
    m.add_stub(add)

    gsp = {'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
           'addr': addrs['gsp_' + side], 'conv': 'cdecl',
           'nargs': 3, 'pop': 0,
           'default': {'writes': [(1, [inp['tpx'], inp['tpy']])], 'ret': 0}}
    m.add_stub(gsp)

    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_masks': [None, None, None, None, 0xFF]})

    m.add_stub({'name': 'CSound::Play(int,int,int,int)', 'kind': 'code',
                'addr': addrs['ply_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_masks': [0, None, None, None, None]})

    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame()',
                'kind': 'code', 'addr': addrs['og_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': game + game_pad}})

    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': DELIV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::~CProjectile(deleting)', 'kind': 'code',
                'addr': DTORV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})

    return m


W = dict(pid=0x2222, src=0x4321, tgt=0x1234, tpx=100, tpy=80, hgt=7, typ=3)

SETS = {
    # normal hit: Add ok, GetSourcePosition, Play, pt.y++, AddToArea
    'hit': dict(W),
    # same but different planted coords, pins the gsp write lane + Play args
    'hit-coords': dict(W, tpx=300, tpy=200, hgt=9),
    # m_targetId == INVALID_INDEX -> pt = targetPos lanes, no gsp call
    'passthrough': dict(W, tgt=-1),
    # Add denied -> deleting dtor only
    'add-denied': dict(W, add='denied'),
}

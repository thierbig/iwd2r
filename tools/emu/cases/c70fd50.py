"""0x70FD50 CGameObject85BF7C::CGameObject85BF7C(animationID, colorRangeValues,
sSound, pArea, ptExact, posZ, velocity, nLife, nFade, nWallMode)

Constructor of a CGameChunk piece (the fire/cloud debris chunk, vtable
0x85BF7C, src/CGameChunk.cpp:232): base CGameObject ctor (0x4C7B30);
embedded CGameAnimation at +0x7E -- the exe writes its vptr 0x84F1B8,
zeroes the m_animation pointer (+0x82) and m_nSequence word (+0x86)
inline, then runs the whole inlined CGameAnimation::SetAnimationType:
GetDirection(CPoint(0,0), velocity) (0x706DD0, cdecl), the dead
delete-old vcall (gated on the just-zeroed +0x82, never taken in a
fresh ctor), CGameAnimationType::SetAnimationType (0x6A1800, cdecl
caller-pop 0xC) and stores its return at +0x82; embedded CSound ctor
(0x7A8BB0) at +0xA0; the sound resref compare against the fresh CResRef
temp (0x78A970) -- with the fixture's all-zero resref state the compare
is equal and the 7-callee manager dance (0x78AB40/0x77E370/0x78ABB0/
0x786DF0/0x77E610/0x78AD40/0x78AC30, the CSound::SetResRef body,
Bart-lane CSound.cpp) is SKIPPED on the exe; ours CALLS its
CResHelper<CResWave,4>::SetResRef once, stubbed inline_ok no-op here --
the dance internals are scoped out both sides, only the skip decision
is covered (same doctrine as the committed sibling c56e280.py).  Then
SetChannel(14, pArea) (0x7AA4B0, compared); m_bVisible=1 (+0x88); the
param copies (+0x8C/+0x94/+0x9C word/+0x9E/+0x9F); the 16-byte terrain
memcpy from 0x8A8154; CGameObjectArray::Add(&m_id, this, INFINITE)
(0x59A0F0) -- on SUCCESS (byte global 0x85186C == 0) the sar >>10
shifts of ptExact with the LIST_FRONT byte 0x84C50C into AddToArea
(0x4C7BE0), on failure `delete this` through vtable slot 0 = 0x70FFE0
(raw dword read of 0x85BF7C).

Fixture contract:
- `this` plants zero-filled; the CSound ctor stub is action-less so
  m_sound stays zero on both sides (its vptr store absorbed by
  vptr_norm, which also absorbs the CGameAnimation vptr at +0x7E and
  the main vptr 0x85BF7C).  The zero plant also keeps ours' explicit
  zero-init of the CGameObject tail reading as the exe's fresh zeros.
- The CResRef ctor stub writes 8 zero bytes at its temp receiver (and
  returns the receiver: ours' compiler reuses the ctor's EAX) so the
  exe's inline compare takes the skip path.  The sSound CString
  parameter is planted zero-filled and never dereferenced (the CResRef
  ctor is stubbed before any allocation on both sides); ours' compat
  CString therefore never allocates.
- The animation factory is stubbed on both sides under one name
  ('CGameAnimationType::SetAnimationType', the compared pair): the exe
  calls 0x6A1800 directly and stores eax at +0x82 in the ctor; ours
  calls the member wrapper ?SetAnimationType@CGameAnimation@@QAEXGPAEG@Z
  (NOTE:Uninline, src/CGameChunk.cpp:236), which RUNS REAL here --
  wrapper internals (null check on the fresh m_animation, then the
  m_animation = factory(...) store) reproduce the exe's [this+0x82]=eax
  exactly -- and both sides call the SAME-shaped static factory
  (cdecl (G, PAE, G) -> CGameAnimationType*; ours'
  ?SetAnimationType@CGameAnimationType@@SAPAV1@GPAEG@Z from the build
  map).  The factory's internals (the anim-type allocation and the %16
  fold inside 0x6A1800) are scoped out on both sides; its stub returns
  the planted factory block.  Stub args are compared: the id at WORD
  width (declared G), the colours pointer exactly, the direction at
  BYTE width (the exe callee consumes a BYTE; ours passes a WORD
  facing, so both ride dead high-word garbage above bit 8 that must
  not leak into the compare).
- EXACT_SCALE is not read here (the exe shifts by the immediate 0xa
  at 0x70FFB4/0x70FFBD); the terrain table (exe 0x8A8154 bytes equal
  ours DEFAULT_VISIBLE_TERRAIN_TABLE, src/CGameObject.cpp:79) is REAL
  image data on both sides -- read at runtime, equal values, no
  planting.  LIST_FRONT (exe byte 0x84C50C) is planted 0 == ours'
  CGAMEOBJECT_LIST_FRONT (src/CGameObject.h:11).
- Add chain: exe inlines the getters (deref chain [0x8CF6DC] ->
  +0x1C54 -> +0x372C planted); ours stubs GetObjectGame/GetObjectArray
  inline_ok returning the SAME planted game/game+0x372C, so the Add
  receiver, &m_id (CGameObject base, 0x5C on both sides), this and the
  INFINITE timeout all compare.  Add's stub writes the 2-byte group id
  through the &m_id arg (slot 0) on both sides and its return byte
  drives the success/failure branch (set add-fails flips it to 1: the
  deleting-dtor stub 0x70FFE0 / ??_ECGameObject85BF7C fires compared on
  both sides and AddToArea must NOT be reached -- the control-flow
  proof).  ours' compiler may inline the empty deleting dtor and call
  operator delete ??3@YAXPAXI@Z directly; that stub is registered
  ours-side inline_ok so either shape absorbs.
- The ctor's `delete this` on Add failure is a NOTE deviation we keep
  (the exe deletes the piece in its own constructor; the caller drops
  the pointer) -- compared as the delete call itself, not the aftermath.
- Offsets: exe listing literals from the 0x70FD50 decode on orig;
  layout.our_offsets on ours (they coincide: the header pins
  m_terrainTable 0x6E, m_animation 0x7E, m_bVisible 0x88, m_ptExact
  0x8C, m_velocity 0x94, m_nLife 0x9C, m_nFade 0x9E, m_nWallMode 0x9F,
  m_sound 0xA0).
returns 'void' (both epilogues return the receiver in eax; the state
compare carries it).
"""
from pathlib import Path
from struct import pack

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54
EXE_GOA_IN_GAME = 0x372C
EXE_LIST_FRONT = 0x84C50C

ANIMBLK = 0x00217000

CASE = {
    'name': 'CGameObject85BF7C::CGameObject85BF7C',
    'short': 'CGameObject85BF7C::ctor-chunk-piece',
    'exe': 0x70FD50,
    'ours': ('map',
             '??0CGameObject85BF7C@@QAE@GPAEABVCString@@PAVCGameArea@@'
             'ABVCPoint@@H3GEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x104,
    'members': (),
    'field_mapped': False,
    # ctor case: exe writes 0x85BF7C/0x84F1B8 vptrs, ours its own
    'vptr_norm': True,
    'extra': {
        'gobj_orig': 0x4C7B30,   # CGameObject::CGameObject
        'gobj_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'sndc_orig': 0x7A8BB0,   # CSound::CSound
        'sndc_ours': ('map', '??0CSound@@QAE@XZ'),
        'gdir_orig': 0x706DD0,   # CGameSprite::GetDirection
        'gdir_ours': ('map', '?GetDirection@CGameSprite@@SAFABVCPoint@@0@Z'),
        'animf_orig': 0x6A1800,  # CGameAnimationType::SetAnimationType
        'animf_ours': ('map', '?SetAnimationType@CGameAnimationType@@SAPAV1@GPAEG@Z'),
        'crrefc_orig': 0x78A970,  # CResRef::CResRef(CString const&)
        'crrefc_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'setres_ours': ('map',
                        '?SetResRef@?$CResHelper@VCResWave@@$03@@QAE'
                        'XABVCResRef@@HH@Z'),
        'setchan_orig': 0x7AA4B0,  # CSound::SetChannel
        'setchan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'add_orig': 0x59A0F0,    # CGameObjectArray::Add
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,    # CGameObject::AddToArea
        'ata_ours': ('map',
                     '?AddToArea@CGameObject@@UAEXPAVCGameArea@@'
                     'ABVCPoint@@HE@Z'),
        'dels_orig': 0x70FFE0,   # vtable slot 0 deleting dtor
        'dels_ours': ('map', '??_ECGameObject85BF7C@@UAEPAXI@Z'),
        'del3_ours': ('map', '??3@YAXPAXI@Z'),  # operator delete(ptr, size)
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, blk_alloc, Machine

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)

    this = blk_alloc(size)
    colours = blk_alloc(0x18)
    sndobj = blk_alloc(0xC)
    area = blk_alloc(0x40)
    ptex = blk_alloc(8)
    vel = blk_alloc(8)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    goa = game + EXE_GOA_IN_GAME

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('animationID', blk_alloc(4), 4, 'val'),
                 ('colorRangeValues', blk_alloc(4), 4, 'val'),
                 ('sSound', blk_alloc(4), 4, 'val'),
                 ('pArea', blk_alloc(4), 4, 'val'),
                 ('ptExact', blk_alloc(4), 4, 'val'),
                 ('posZ', blk_alloc(4), 4, 'val'),
                 ('velocity', blk_alloc(4), 4, 'val'),
                 ('nLife', blk_alloc(4), 4, 'val'),
                 ('nFade', blk_alloc(4), 4, 'val'),
                 ('nWallMode', blk_alloc(4), 4, 'val')])
    m.set_arg('animationID', 0, pack('<H', inp['id']))
    m.set_arg('colorRangeValues', 0, pack('<I', colours))
    m.set_arg('sSound', 0, pack('<I', sndobj))
    m.set_arg('pArea', 0, pack('<I', area))
    m.set_arg('ptExact', 0, pack('<I', ptex))
    m.set_arg('posZ', 0, pack('<i', inp['posz']))
    m.set_arg('velocity', 0, pack('<I', vel))
    m.set_arg('nLife', 0, pack('<H', inp['life']))
    m.set_arg('nFade', 0, pack('<B', inp['fade']))
    m.set_arg('nWallMode', 0, pack('<B', inp['wmode']))

    # per-side offsets: exe decode literals on orig, layout on ours
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        o_terr, o_anim, o_vis = 0x6E, 0x7E, 0x88
        o_ptex, o_vel = 0x8C, 0x94
        o_life, o_fade, o_wmode = 0x9C, 0x9E, 0x9F
        o_snd = 0xA0
    else:
        og = layout.our_offsets(pdb, 'CGameObject85BF7C')
        o_terr = og['m_terrainTable'][0]
        o_anim = og['m_animation'][0]
        o_vis = og['m_bVisible'][0]
        o_ptex = og['m_ptExact'][0]
        o_vel = og['m_velocity'][0]
        o_life = og['m_nLife'][0]
        o_fade = og['m_nFade'][0]
        o_wmode = og['m_nWallMode'][0]
        o_snd = og['m_sound'][0]

    m.uc.mem_write(colours, bytes(0x18))
    m.uc.mem_write(ptex, pack('<ii', *inp['ptex']))
    m.uc.mem_write(vel, pack('<ii', *inp['vel']))
    m.uc.mem_write(area, pack('<I', 0xDEAD0007))

    # Add chain: exe derefs the planted globals; ours reads its own
    # g_pBaldurChitin (planted via the map) then stubbed getters that
    # return the same planted game / game+0x372C
    if side == 'orig':
        m.uc.mem_write(EXE_GCHITIN, pack('<I', chitin))
        m.uc.mem_write(chitin + EXE_GAME_IN_CHITIN, pack('<I', game))
        m.uc.mem_write(EXE_LIST_FRONT, pack('<B', 0))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], pack('<I', chitin))

    def _crref(mm, raw):
        # 8 zero bytes at the temp receiver -> the exe's inline
        # resref compare is equal and skips the manager dance;
        # ours' compiler reuses the ctor's EAX, so return the receiver
        mm.uc.mem_write(raw[0], bytes(8))
        return raw[0], None

    m.add_stub({'name': 'CGameObject::CGameObject', 'kind': 'code',
                'addr': addrs['gobj_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                'addr': addrs['sndc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::GetDirection', 'kind': 'code',
                'addr': addrs['gdir_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'inline_ok': True,
                'default': {'ret': inp['dir']}})
    # Both sides call the CGameAnimationType::SetAnimationType static
    # factory (exe: 0x6A1800 at the [this+0x82]=eax store; ours: out-of-line
    # inside the CGameAnimation::SetAnimationType wrapper, which runs real
    # here and performs the m_animation store itself). Same cdecl shape:
    # (USHORT id, BYTE* colors, WORD facing) -> CGameAnimationType*.
    m.add_stub({'name': 'CGameAnimationType::SetAnimationType',
                'kind': 'code', 'addr': addrs['animf_' + side],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [0xFFFF, None, 0xFF],
                'default': {'ret': ANIMBLK}})
    m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                'addr': addrs['crrefc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': _crref})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setchan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(0, [(inp['gid'], 2)])],
                            'ret': inp['addrc']}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'deleting dtor', 'kind': 'code',
                'addr': addrs['dels_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines CResHelper::SetResRef (and skips it); ours calls it
        m.add_stub({'name': 'CResHelper<CResWave,4>::SetResRef',
                    'kind': 'code', 'addr': addrs['setres_ours'],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': goa}})
        # ours may inline the empty deleting dtor and call operator
        # delete (2-arg form) directly; absorb either shape
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del3_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(id=35, addrc=0, posz=42, gid=0x2A, dir=35,
                ptex=(0x2468ACE, 0x13579BDF), vel=(-64, 192),
                life=200, fade=30, wmode=2)
    base.update(kw)
    return base


SETS = {
    # base: full success path (animation factory, SetChannel, AddToArea)
    'base': _s(),
    # Add returns 1 != SUCCESS -> delete this through vtable slot 0,
    # no AddToArea (the control-flow flip proof)
    'add-fails': _s(addrc=1),
    # negative direction rides GetDirection's stub ret into the
    # BYTE-width dir arg
    'dir-negative': _s(dir=-35),
    # zero direction
    'dir-zero': _s(dir=0),
    # residue boundary: 47 % 16 = 15 inside the stubbed factory
    'dir-residue': _s(dir=47),
    # exact multiple: 16 % 16 = 0, with byte-param maxima and
    # boundary life
    'dir-multiple-16': _s(dir=16, life=0x7FFF, fade=0xFF, wmode=0xFF),
    # animation id boundaries (WORD param)
    'id-zero': _s(id=0),
    'id-max': _s(id=0xFFFF),
    # negative ptExact: the sar >>10 shifts must be arithmetic on both
    # sides
    'ptex-negative': _s(ptex=(-1234567, -7654321), vel=(-500, -500)),
    # zero ptExact: >>10 of 0
    'ptex-zero': _s(ptex=(0, 0)),
    # min boundary params, posz 0, direction 1
    'zero-params': _s(life=0, fade=0, wmode=0, posz=0, dir=1),
}

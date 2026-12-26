"""0x56E280 CGameObject84F14C::CGameObject84F14C(explosion, pArea,
ptExact, posZ, velocity, nLife, nFade, nWallMode)

Constructor of an area-explosion piece (src/CGameObject84F14C.cpp:58):
base CGameObject ctor; embedded CGameAnimation zeroed (+0x7E) with the
exe writing its vptr inline; embedded CSound ctor (+0xA0); m_bVisible=1;
the param copies; the 16-byte terrain memcpy from the DEFAULT table;
then g_pBaldurChitin->GetObjectGame()->GetObjectArray()->Add(&m_id,
this, INFINITE) -- on SUCCESS (byte global 0x85186C == 0, al from Add)
it shifts ptExact by the EXACT_SCALE word global 0x85BB74 (sar, i.e.
arithmetic on negative coords) with the LIST_FRONT byte 0x84C50C into
AddToArea, and only THEN copies the explosion's points chain (+0x2C ->
this+0x104 with an INLINE m_nRefCount++ at points+0x10, +0x30 ->
m_nPoint, +0x34 -> m_bWander, +0x44 -> m_bIncendiary); on failure it
`delete this` through vtable slot 0 = 0x56E260 (raw-byte read of
0x84F14C).  The direction for the animation ctor comes from
CGameSprite::GetDirection(CPoint(0,0), velocity) (0x706DD0, cdecl
caller-pop) folded by the VC6 signed %16 idiom (movsx/and/jns/dec/or/
inc at 0x56E321-0x56E337) -> AnimType ctor 0x55D3A0 (callee-pop 8).
operator new(0x606) 0x7FC95B for the animation object.  The sound resref
dance: CString ctor 0x7FCC88 from [explosion+0x14] (NULL -> the ""
default pointer [0x8485BC]), CResRef ctor 0x78A970, ~CString 0x7FCC1A;
the exe INLINES CResHelper::SetResRef and compares the fresh CResRef
against m_sound's own resref [esi+0xac/+0xb0] -- with the fixture's
all-zero resref state the compare is equal and the 7-callee manager
dance (0x78AB40/0x77E370/0x78ABB0/0x786DF0/0x77E610/0x78AD40/0x78AC30,
the CSound::SetResRef body, Bart-lane CSound.cpp) is SKIPPED on the exe;
ours CALLS its SetResRef once, stubbed inline_ok no-op here -- the dance
internals are scoped out both sides, only the skip decision is covered.

Fixture contract:
- `this` plants zero-filled; the CSound ctor stub is action-less so
  m_sound stays zero on both sides (vptr stores absorbed by
  vptr_norm).  The zero plant also MASKS the deliberate P4-10 deviation
  (ours zero-inits m_pPoints/m_nPoint/m_bWander/m_bIncendiary up front
  while the exe leaves them uninitialized until Add succeeds): under a
  zeroed plant the exe's garbage reads as the same zeros, so the
  add-failure set compares clean; ours' explicit init is the deviation
  we keep, noted rather than compared.
- The CResRef ctor stub writes 8 zero bytes at its receiver so the
  exe's inline compare takes the skip path; the CString ctor arg
  (planted "" pointer vs ours' c_str() result vs the exe default
  [0x8485BC]) is inline_ok-absorbed.  Sound names stay EMPTY/NULL so
  ours' compat CString never allocates (empty strings don't hit
  operator new) and each side allocates exactly once.  The opNew size
  arg is masked (committed shape: c40dba0/c40dd90/c40ded0) because ours'
  trailing std::string m_sAnimation (0x5F6 + 24 -> sizeof 0x610) is
  wider than the exe's (push 0x606) -- representation-only divergence,
  one allocation per side either way.  The AnimType ctor dir arg is
  masked at WORD width (declared param, mangle G): the exe's %16 idiom
  leaves sign-extension garbage above bit 16 (dir-negative:
  0xFFFFFFFD vs ours 0x0000FFFD, low word equal).
- EXACT_SCALE (exe word 0x85BB74 = 10, ours CGameSprite.cpp:118 = 10)
  and the terrain table (exe 0x8A8154 bytes equal ours
  DEFAULT_VISIBLE_TERRAIN_TABLE, src/CGameObject.cpp:79) are REAL image
  data on both sides -- read at runtime, equal values, no planting.
- Add chain: exe inlines the getters (deref chain [0x8CF6DC] ->
  +0x1C54 -> +0x372C planted); ours stubs GetObjectGame/GetObjectArray
  inline_ok returning the SAME planted game/game+0x372C, so the Add
  receiver, &m_id, this and the INFINITE timeout all compare.  Add's
  stub writes the 2-byte group id through the &m_id arg (slot 0) on
  both sides and its return byte drives the success/failure branch
  (set add-fails flips it to 1: the deleting-dtor stub 0x56E260 /
  ??_ECGameObject84F14C fires compared on both sides and AddToArea
  must NOT be reached -- the control-flow proof).
- GetDirection stub is inline_ok (stack-temp arg), its return feeds
  the %16 fold into the compared AnimType-ctor direction arg:
  dir-negative rides the exe jns-not-taken sign branch (-35 -> -3)
  against ours' C++ % semantics; 0 and 47->15 cover the residues.
- Offsets: exe listing literals from the 0x56E280 decode on orig;
  layout.our_offsets / layout.nested_offset on ours (they coincide:
  the header pins m_animation 0x7E, m_sound 0xA0, m_pPoints 0x104,
  m_nTicks 0x10E; CProjectileAreaPoints.m_nRefCount 0x10).
returns 'void' (both epilogues return the receiver in eax; the state
compare carries it).
"""
import sys
from pathlib import Path
from struct import pack

EXE_GCHITIN = 0x8CF6DC
EXE_GAME_IN_CHITIN = 0x1C54
EXE_GOA_IN_GAME = 0x372C
EXE_LIST_FRONT = 0x84C50C

CASE = {
    'name': 'CGameObject84F14C::CGameObject84F14C',
    'short': 'CGameObject84F14C::ctor-explosion3',
    'exe': 0x56E280,
    'ours': ('map',
             '??0CGameObject84F14C@@QAE@ABVCProjectileAreaExplosion3@@'
             'PAVCGameArea@@ABVCPoint@@H2GEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x140,
    'members': (),
    'field_mapped': False,
    # ctor case: exe writes 0x84F14C/0x84F1B8 vptrs, ours its own
    'vptr_norm': True,
    'extra': {
        'gobj_orig': 0x4C7B30,   # CGameObject::CGameObject
        'gobj_ours': ('map', '??0CGameObject@@QAE@XZ'),
        'sndc_orig': 0x7A8BB0,   # CSound::CSound
        'sndc_ours': ('map', '??0CSound@@QAE@XZ'),
        'new_orig': 0x7FC95B,    # operator new
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'gdir_orig': 0x706DD0,   # CGameSprite::GetDirection
        'gdir_ours': ('map', '?GetDirection@CGameSprite@@SAFABVCPoint@@0@Z'),
        'animc_orig': 0x55D3A0,  # CGameAnimationType84EEB8 ctor
        'animc_ours': ('map',
                       '??0CGameAnimationType84EEB8@@QAE@'
                       'ABVCProjectileAreaExplosion3@@G@Z'),
        'cstrc_orig': 0x7FCC88,  # CString::CString(char const*)
        'cstrc_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'crrefc_orig': 0x78A970,  # CResRef::CResRef(CString const&)
        'crrefc_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'cstrd_orig': 0x7FCC1A,  # ~CString
        'cstrd_ours': ('map', '??1CString@@QAE@XZ'),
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
        'dels_orig': 0x56E260,   # vtable slot 0 deleting dtor
        'dels_ours': ('map', '??_ECGameObject84F14C@@UAEPAXI@Z'),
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
    explosion = blk_alloc(0x48)
    points = blk_alloc(0x14)
    area = blk_alloc(0x40)
    ptex = blk_alloc(8)
    vel = blk_alloc(8)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    goa = game + EXE_GOA_IN_GAME
    newblk = blk_alloc(0x606)
    sdata = blk_alloc(8)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('explosion', blk_alloc(4), 4, 'val'),
                 ('pArea', blk_alloc(4), 4, 'val'),
                 ('ptExact', blk_alloc(4), 4, 'val'),
                 ('posZ', blk_alloc(4), 4, 'val'),
                 ('velocity', blk_alloc(4), 4, 'val'),
                 ('nLife', blk_alloc(4), 4, 'val'),
                 ('nFade', blk_alloc(4), 4, 'val'),
                 ('nWallMode', blk_alloc(4), 4, 'val')])
    m.set_arg('explosion', 0, pack('<I', explosion))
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
        o_anim, o_snd, o_vis = 0x7E, 0xA0, 0x88
        o_ptex, o_vel = 0x8C, 0x94
        o_life, o_fade, o_wmode = 0x9C, 0x9E, 0x9F
        o_pts, o_npt, o_wnd = 0x104, 0x108, 0x10C
        o_inc, o_ticks = 0x10D, 0x10E
        e_snd, e_pts, e_f30, e_f34, e_f44 = 0x14, 0x2C, 0x30, 0x34, 0x44
        pts_rc = 0x10
    else:
        og = layout.our_offsets(pdb, 'CGameObject84F14C')
        o_anim = og['m_animation'][0]
        o_snd = og['m_sound'][0]
        o_vis = og['m_bVisible'][0]
        o_ptex = og['m_ptExact'][0]
        o_vel = og['m_velocity'][0]
        o_life = og['m_nLife'][0]
        o_fade = og['m_nFade'][0]
        o_wmode = og['m_nWallMode'][0]
        o_pts = og['m_pPoints'][0]
        o_npt = og['m_nPoint'][0]
        o_wnd = og['m_bWander'][0]
        o_inc = og['m_bIncendiary'][0]
        o_ticks = og['m_nTicks'][0]
        e_snd = layout.nested_offset(pdb, 'CProjectileAreaExplosion3',
                                     ('m_sound',))
        e_pts = layout.nested_offset(pdb, 'CProjectileAreaExplosion3',
                                     ('m_pPoints',))
        e_f30 = layout.nested_offset(pdb, 'CProjectileAreaExplosion3',
                                     ('field_30',))
        e_f34 = layout.nested_offset(pdb, 'CProjectileAreaExplosion3',
                                     ('field_34',))
        e_f44 = layout.nested_offset(pdb, 'CProjectileAreaExplosion3',
                                     ('field_44',))
        pts_rc = layout.nested_offset(pdb, 'CProjectileAreaPoints',
                                      ('m_nRefCount',))

    # explosion: sound CString (NULL -> exe default-string branch),
    # points chain + the three scalars the ctor copies on success
    sndptr = 0 if inp['sndnull'] else sdata
    if not inp['sndnull']:
        m.uc.mem_write(sdata, b'\0')
    m.uc.mem_write(explosion + e_snd, pack('<I', sndptr))
    m.uc.mem_write(explosion + e_pts, pack('<I', points))
    m.uc.mem_write(explosion + e_f30, pack('<i', 7))
    m.uc.mem_write(explosion + e_f34, pack('<B', 1))
    m.uc.mem_write(explosion + e_f44, pack('<B', 3))
    m.uc.mem_write(points + pts_rc, pack('<i', 5))
    m.uc.mem_write(ptex, pack('<ii', *inp['ptex']))
    m.uc.mem_write(vel, pack('<ii', *inp['vel']))
    m.uc.mem_write(area, pack('<I', 0xDEAD0003))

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
        # exe reads the returned receiver at 0x56E379 ([edi])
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
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': newblk}})
    m.add_stub({'name': 'CGameSprite::GetDirection', 'kind': 'code',
                'addr': addrs['gdir_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'inline_ok': True,
                'default': {'ret': inp['dir']}})
    m.add_stub({'name': 'CGameAnimationType84EEB8::CGameAnimationType84EEB8',
                'kind': 'code', 'addr': addrs['animc_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString', 'kind': 'code',
                'addr': addrs['cstrc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                'addr': addrs['crrefc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'action': _crref})
    m.add_stub({'name': '~CString', 'kind': 'code',
                'addr': addrs['cstrd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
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
    return m


def _s(**kw):
    base = dict(dir=35, addrc=0, posz=42, gid=0x2A,
                ptex=(0x2468ACE, 0x13579BDF), vel=(-64, 192),
                life=200, fade=30, wmode=2, sndnull=True)
    base.update(kw)
    return base


SETS = {
    # base: NULL explosion sound -> exe default-string branch; full
    # success path (SetChannel, AddToArea, points copies, refcount++)
    'base-null-sound': _s(),
    # non-NULL (empty) sound name -> the exe takes the normal CString
    # ctor branch instead of the [0x8485BC] default
    'base-named-sound': _s(sndnull=False),
    # Add returns 1 != SUCCESS -> delete this through vtable slot 0,
    # no AddToArea, points chain untouched
    'add-fails': _s(addrc=1),
    # negative direction: exe jns-not-taken sign idiom, -35 -> -3
    'dir-negative': _s(dir=-35),
    # zero direction
    'dir-zero': _s(dir=0),
    # residue boundary: 47 % 16 = 15
    'dir-residue': _s(dir=47),
    # exact multiple: 16 % 16 = 0, with byte-param maxima and
    # boundary life
    'dir-multiple-16': _s(dir=16, life=0x7FFF, fade=0xFF, wmode=0xFF),
    # negative ptExact: the sar shifts must be arithmetic on both sides
    'ptex-negative': _s(ptex=(-1234567, -7654321), vel=(-500, -500)),
    # zero ptExact: >>10 of 0
    'ptex-zero': _s(ptex=(0, 0)),
    # min boundary params, posz 0, direction 1
    'zero-params': _s(life=0, fade=0, wmode=0, posz=0, dir=1),
}

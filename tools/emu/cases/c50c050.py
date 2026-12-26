"""0x50C050 CMessageSpritePetrify::Run().

    do {
        rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE);
    } while (rc == SHARED || rc == DENIED);
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == 0x31) {      // TYPE_SPRITE,
            if (m_bPetrify == TRUE) {                // vtable byte 4
                CGameEffectPetrification petrify;    // type 0x86 arm
                petrify.ApplyEffect(pSprite);
            } else {
                CGameEffectStoneToFlesh unpetrify;   // type 0x2b arm
                unpetrify.ApplyEffect(pSprite);
            }
        }
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
    }

Evidence 50C050.md.  Chassis is c50b3a0/c4f8ca0 (Run family, committed
EQUAL): fake vtable blob for the denied sprite, GetDeny rets-scripted
through the SHARED/DENIED arms, live .data enum probes both sides
(SUCCESS=0, SHARED=4, DENIED=5, THREAD_ASYNCH=0) plus ours' TYPE_SPRITE
static (probed == 0x31; the exe compares the immediate 0x31), inline_ok
chitin walk stubs on ours.  The one structural addition vs Death: the
effect arm is picked by m_bPetrify (this+0xC, BYTE, gate ==1 on both
sides), so there are TWO ApplyEffect callees -- petrify 0x4BAFE0 /
stone-to-flesh 0x4B2070 on the exe, the matching virtuals on ours --
stubbed under their own names so each set's calls lane carries exactly
the arm that fired.

Exe body: GetDeny receiver [g_pBaldurChitin(0x8CF6DC)+0x1C54]+0x372C,
retry loop vs SHARED 0x851870 / DENIED 0x851871, SUCCESS vs 0x85186C,
threadNum byte .data 0x851873; both arms run the outlined
CGameEffectBase_Construct 0x4C26A0 + CSound member ctor 0x7A8BB0 /
dtor 0x7A8E20 teardown (evidence decompile lines 57-91), petrify arm
stores effect type 0x86 (uStack_318), stone arm 0x2b (uStack_18c), and
the flags member 1 on both (uStack_258 / uStack_cc).

Construction/teardown internals are Bart-lane code (CGameEffect*) and
both sides inline the effect ctor/dtor into Run, reaching the outlined
base ctor and the CSound member ctor/dtor by direct call -- those
stubs are inline_ok on their own side and drop from the calls lane
(c403f10 precedent: out-of-scope teardown contracts).  COMPARED spine:
GetDeny retry / GetObjectType gate / m_bPetrify arm pick /
ApplyEffect(pSprite) / ReleaseDeny.  The effect-type and flags stores
land in the stack-local effect whose consumer ApplyEffect is stubbed,
so they are not observable in the final-state compare (stack content
writes are not compared) -- the source-level match is cited above.

this is 0x10 (CMessage head + m_targetId 4 + m_sourceId 8 + BOOLEAN
m_bPetrify at 0xC).  Returns 'void'.
"""

import struct
from pathlib import Path

GAME_ARRAY_ORIG = 0x372C   # embedded CGameObjectArray (exe constant)
TYPE_SPRITE = 0x31
THIS_SIZE = 0x10

CASE = {
    'name': 'CMessageSpritePetrify::Run',
    'short': 'CMessageSpritePetrify::Run',
    'exe': 0x50C050,
    'ours': 'CMessageSpritePetrify::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSpritePetrify',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_bPetrify'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'applyp_orig': 0x4BAFE0,
              'applyp_ours': ('map',
                              '?ApplyEffect@CGameEffectPetrification@@UAEHPAVCGameSprite@@@Z'),
              'applys_orig': 0x4B2070,
              'applys_ours': ('map',
                              '?ApplyEffect@CGameEffectStoneToFlesh@@UAEHPAVCGameSprite@@@Z'),
              'ctor_orig': 0x4C26A0,
              'basector_ours': ('map', '??0CGameEffectBase@@QAE@XZ'),
              'csoundctor_orig': 0x7A8BB0,
              'csounddtor_orig': 0x7A8E20,
              'csoundctor_ours': ('map', '??0CSound@@QAE@XZ'),
              'csounddtor_ours': ('map', '??1CSound@@UAE@XZ'),
              'success_orig': 0x85186C,
              'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
              'shared_orig': 0x851870,
              'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
              'denied_orig': 0x851871,
              'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
              'asynch_orig': 0x851873,
              'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
              'typesprite_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getarr_ours': ('map',
                              '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_side = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = 0x1C54, GAME_ARRAY_ORIG
        game_side = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)
    pobj = blk_alloc(0x4A0)                 # fake CGameSprite blob
    vt = blk_alloc(0x80)                    # fake vtable
    vt_gotype = blk_alloc(0x10)             # GetObjectType slot body
    game_side += game
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.set_this(off(ctx, side, 'm_targetId'),
               struct.pack('<I', inp['targetId'] & 0xFFFFFFFF))
    m.set_this(off(ctx, side, 'm_bPetrify'),
               struct.pack('<B', inp['petrify'] & 0xFF))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + GAME_ARRAY_ORIG, struct.pack('<I', 0))
    m.uc.mem_write(pobj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 4, struct.pack('<I', vt_gotype))   # slot 1: vtbl+4
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': {'writes': [(2, [pobj])], 'ret': 0},
          # masks per c42dcf0: threadNum / ppObject -- exe &stack-local vs
          # ours arg-home garbage
          'arg_masks': [None, None, 0, 0, None]}
    if inp.get('deny'):
        gd['rets'] = list(inp['deny'])     # scripted: SHARED/DENIED arms
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None] * 4})
    for nm, key in (('CGameEffectPetrification::ApplyEffect', 'applyp'),
                    ('CGameEffectStoneToFlesh::ApplyEffect', 'applys')):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': vt_gotype, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['otype']}})
    # construction/teardown internals: Bart-lane, inlined on both sides
    # down to direct CSound member calls -> inline_ok per side, out of
    # the calls lane
    for nm, key in (('exe.CGameEffectBase_Construct', 'ctor_orig'),
                    ('exe.CSound::CSound', 'csoundctor_orig'),
                    ('exe.CSound::~CSound', 'csounddtor_orig')):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
    if side == 'ours':
        # ours' inlined effect ctor reaches the real base ctor, whose body
        # (nested member ctor chain) is Bart-lane code the case must not
        # exercise -- same role as the exe's outlined CGameEffectBase_Construct
        m.add_stub({'name': 'ours.CGameEffectBase::Ctor', 'kind': 'code',
                    'addr': addrs['basector_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        for nm, key in (('ours.CSound::CSound', 'csoundctor_ours'),
                        ('ours.CSound::~CSound', 'csounddtor_ours')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side + game_array}})
    # live asserts: enum constants read from each side's own .data; ours
    # compares TYPE_SPRITE against its static byte, the exe against the
    # immediate 0x31
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + '_' + side], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if side == 'ours':
        got = bytes(m.uc.mem_read(addrs['typesprite_ours'], 1))
        assert got == bytes([TYPE_SPRITE]), ('ours', 'typesprite', got.hex())
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # hit + TYPE_SPRITE + petrify: Petrification::ApplyEffect, ReleaseDeny
    'set1-petrify': dict(targetId=0x1234, petrify=1, otype=TYPE_SPRITE,
                         deny=[]),
    # hit + TYPE_SPRITE + not petrify: StoneToFlesh::ApplyEffect
    'set2-stone': dict(targetId=0x1234, petrify=0, otype=TYPE_SPRITE,
                       deny=[]),
    # flag 2 is not TRUE: stone arm -- proves the gate is ==1, not !=0
    'set3-flag-two': dict(targetId=0x1234, petrify=2, otype=TYPE_SPRITE,
                          deny=[]),
    # hit + wrong type (not TYPE_SPRITE): no effect at all,
    # ReleaseDeny still runs
    'set4-wrong-type': dict(targetId=0x1234, petrify=1, otype=0x20,
                            deny=[]),
    # DENIED arm then hit
    'set5-retry-denied': dict(targetId=-2, petrify=0, otype=TYPE_SPRITE,
                              deny=[5, 0]),
    # miss (rc 2): no GetObjectType, no effect, no ReleaseDeny
    'set6-miss': dict(targetId=0, petrify=1, otype=TYPE_SPRITE,
                      deny=[2]),
}

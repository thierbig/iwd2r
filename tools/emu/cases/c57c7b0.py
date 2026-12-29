"""0x57C7B0 IcewindCProjectileChainLightning::DeliverEffects(this) -- the
chain hop (imported from Deoroot/iwd2-re; ours src/CProjectile.cpp).

Exe 0x57C7B0 (thiscall): set insert (0x4C4690) of m_targetId into the
struck set (VC6 std::set<LONG> at +0x2AE: _Myhead +4, _Mysize +0xC, NIL
global 0x8D48B4); GetShare(m_targetId) miss -> base DeliverEffects
(0x52A1A0); hit: area = obj->m_pArea (+0x12), UtilAssert when it is NULL
(0x57C841), ReleaseShare.  Loop: local CAIObjectType copy of ANYONE (Set
0x40B6E0) with m_nEnemyAlly stamped EA_ENEMY (0x57C8A4 mov cl,[0x847C40],
0x57C8BA mov [type+4],cl), GetNearest(m_targetId, type, 0x7FFF, terrain,
TRUE, TRUE, TRUE, nNearest, FALSE) (0x46B160); exit to the base delivery
when the result repeats the previous one, is -1, or nNearest > 20 (0x57C8FA
cmp bl,0x14 / ja); nNearest++; set find (0x570620) != end -> CString
destruct 0x7FCC1A and the next round, == end leaves the loop.  new 0x2BE +
ctor 0x57C510; GetShare(new target) miss -> child slot-0 delete; hit:
GetPos (slot 0x1C), m_id, ReleaseShare, effect walk (Copy slot 1; damage
id 12: halve m_numDice with a LOGICAL shift (0x57CA50 shr) when the set
holds one id; size >= caster level byte (0x57CA5A cmp/jae) -> delete child,
base delivery), AddEffect 0x51EA90, child Fire (slot 0x6C), base
DeliverEffects.

Second read (Task 259), 15 -> 27 sets.
FOUND AND FIXED (8e5c61ab4): the exe stamps EA_ENEMY on the copy of
ANYONE before every GetNearest; ours handed GetNearest the plain copy
(EA_ALL), so the next arc looked for ANY creature near the last target -- a
party member or a neutral standing closer than the next enemy took the arc.
GetNearest's type argument is now compared by content (+4 on; +0 is the
side's own "" data pointer) and the stubs that stand in for the copy plant
ANYONE's content, so before the fix 14 of the 15 sets were DIFF at +4 (exe
ff, ours 00).  New comparisons: AddEffect's argument by content (id, dice,
caster level -- the halving lands on a BLK block, invisible to the final
state), the insert's key read through the pointer the caller passed (the
struck id is m_targetId).  New sets: both cap edges (20 struck rounds then
a fresh target at nNearest 20 chains; 21 rounds then a fresh one at 21 ends
the chain without a hop -- two equal ids in a row would end it earlier by
the repeats-the-previous test), odd / 1 / -3 / INT_MIN dice (logical shift),
caster level 0 / 0x101 (byte) / 255, two damage effects, a NULL target area
(assert), negative Fire arguments, no memory for the child with a share
miss, a hop after three struck.

Stub waivers (the standing VC6-vs-MSVC std::set family, c57c510 /
c57be80):
- set insert: exe 0x4C4690 and ours' out-of-line _Tree::insert are
  stubbed BOTH sides under one name with their (sret, &key) stack pointers
  masked; the record holds the key value read through the caller's pointer.
  The fixture plants each side's set ALREADY holding m_targetId (the
  post-insert state), so both finds see the same set.
- set find runs REAL on both sides over equivalent planted trees (VC6
  nodes {left, parent, right, value +0xC} with the global NIL; MSVC nodes
  {left, parent, right, color, isnil, value +0x10} with an isnil head).
- the CAIObjectType local: exe Set/CString_Destruct and ours' copy
  ctor/dtor are side-only inline_ok stubs (same object, different
  spelling); the two copy stubs plant ANYONE's runtime content (every
  field zero but the int m_nInstance -1 at +0xA).  GetNearest's terrain
  pointer is masked (stack local; m_visibleTerrainTable is an interior of
  the drifting CGameArea).
- operator new's size is masked: 0x2BE native vs ours' sizeof (the set
  member drift); the ctor's set pointer is masked (+0x2AE vs ours).
- UtilAssert's four arguments are masked (line number and string RVAs
  differ between the images); the call itself compares.
- the abort arm: ours also deletes the effect copy (slot-0 call on the
  copy) that the exe leaks (0x57CA63) -- an ours-only inline_ok stub, the
  deliberate no-leak difference.  The child delete compares.
returns 'void'.
"""

import struct
from pathlib import Path

INVALID = -1
TARGET = 0x2001

CASE = {
    'name': 'IcewindCProjectileChainLightning::DeliverEffects',
    'short': 'ChainLightning::deliver',
    'exe': 0x57C7B0,
    'ours': ('map', '?DeliverEffects@IcewindCProjectileChainLightning@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileChainLightning',
    'this_size': 0x2BE,
    'members': ('m_targetId', 'm_pArea', 'm_effectList', 'm_id', 'm_posZ',
                'm_struckTargets'),
    'field_mapped': True,
    'extra': {
        'ins_orig': 0x4C4690,
        'ins_ours': ('map',
                     '??$insert@$0A@$0A@@?$_Tree@V?$_Tset_traits@HU?$less@H@std@@'
                     'V?$allocator@H@2@$0A@@std@@@std@@QAE?AU?$pair@V?$_Tree_const_'
                     'iterator@V?$_Tree_val@U?$_Tree_simple_types@H@std@@@std@@@std'
                     '@@_N@1@ABH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'near_orig': 0x46B160,
        'near_ours': ('map', '?GetNearest@CGameArea@@QAEHHABVCAIObjectType@@FPBEHHHEH@Z'),
        'aset_orig': 0x40B6E0,
        'csd_orig': 0x7FCC1A,
        'acpy_ours': ('map', '??0CAIObjectType@@QAE@ABV0@@Z'),
        'adtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_orig': 0x57C510,
        'ctor_ours': ('map', '??0IcewindCProjectileChainLightning@@QAE@ABV?$set@HU?$less'
                             '@H@std@@V?$allocator@H@2@@std@@@Z'),
        'ae_orig': 0x51EA90,
        'ae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'base_orig': 0x52A1A0,
        'base_ours': ('map', '?DeliverEffects@CProjectile@@UAEXXZ'),
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
    'returns': 'void',
}

EXE_NIL = 0x8D48B4
EXE_EMPTY = 0x8C1758  # the exe's "" data (CString::GetEmptyString)
EXE_GAME_IN_CHITIN = 0x1C54
# Exe-side literals (shared constants on the exe image): CGameObject's
# m_pArea, CGameEffect's id / dice / caster level.
EXE_OBJ_AREA = 0x12
EXE_EFF = {'m_effectID': 0xC, 'm_numDice': 0x34, 'm_casterLevel': 0xC4}


def _plant_vc6(m, blk_alloc, setaddr, ids):
    p = struct.pack
    nil = blk_alloc(0x20)
    m.uc.mem_write(nil, p('<III', nil, nil, nil))
    m.uc.mem_write(EXE_NIL, p('<I', nil))
    head = blk_alloc(0x20)
    nodes = [blk_alloc(0x20) for _ in ids]
    for i, (n, v) in enumerate(zip(nodes, ids)):
        parent = nodes[i - 1] if i else head
        right = nodes[i + 1] if i + 1 < len(nodes) else nil
        m.uc.mem_write(n, p('<IIIi', nil, parent, right, v))
    root = nodes[0] if nodes else nil
    m.uc.mem_write(head, p('<III', nodes[0] if nodes else head, root,
                           nodes[-1] if nodes else head))
    m.uc.mem_write(setaddr + 4, p('<IiI', head, 0, len(ids)))


def _plant_msvc(m, blk_alloc, setaddr, ids):
    p = struct.pack
    head = blk_alloc(0x20)
    nodes = [blk_alloc(0x20) for _ in ids]
    for i, (n, v) in enumerate(zip(nodes, ids)):
        parent = nodes[i - 1] if i else head
        right = nodes[i + 1] if i + 1 < len(nodes) else head
        m.uc.mem_write(n, p('<IIIBBxxi', head, parent, right, 1, 0, v))
    root = nodes[0] if nodes else head
    m.uc.mem_write(head, p('<IIIBB', nodes[0] if nodes else head, root,
                           nodes[-1] if nodes else head, 1, 1))
    m.uc.mem_write(setaddr, p('<II', head, len(ids)))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x20)
    myarea = blk_alloc(0x20)
    obj = blk_alloc(0x80)
    nxt = blk_alloc(0x80)
    objvt = blk_alloc(0x40)
    pt1 = blk_alloc(8)
    pt2 = blk_alloc(8)
    chb = blk_alloc(EXE_GAME_IN_CHITIN + 4)
    game = blk_alloc(0x10)
    child = blk_alloc(0x400)
    childvt = blk_alloc(0x100)
    effvt = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    o = ctx['off'][side]

    if side == 'orig':
        objarea = EXE_OBJ_AREA
        eff = dict(EXE_EFF)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        objarea = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        eo = layout.our_offsets(pdb, 'CGameEffect')
        eff = {k: eo[k][0] for k in EXE_EFF}

    m.set_this(o['m_targetId'], p('<i', TARGET))
    m.set_this(o['m_pArea'], p('<I', myarea))
    m.set_this(o['m_id'], p('<i', 0x1000))
    m.set_this(o['m_posZ'], p('<i', inp.get('z', 7)))

    # effect list + copies (shared BLK blocks, per-side field offsets)
    effs = inp.get('effs', [])
    if effs:
        enodes = [blk_alloc(0x10) for _ in effs]
        srcs = [blk_alloc(0x100) for _ in effs]
        for i in range(len(effs)):
            m.uc.mem_write(srcs[i], p('<I', effvt))
            n2 = enodes[i + 1] if i + 1 < len(effs) else 0
            m.uc.mem_write(enodes[i], p('<III', n2, 0, srcs[i]))
        base = o['m_effectList']
        m.uc.mem_write(this + base + 4, p('<II', enodes[0], enodes[-1]))
        m.uc.mem_write(this + base + 0xC, p('<I', len(effs)))
    copies = []
    for e in effs:
        c = blk_alloc(0x100)
        m.uc.mem_write(c, p('<I', effvt))
        m.uc.mem_write(c + eff['m_effectID'], p('<I', e[0]))
        m.uc.mem_write(c + eff['m_numDice'], p('<I', e[1] & 0xFFFFFFFF))
        m.uc.mem_write(c + eff['m_casterLevel'], p('<I', e[2]))
        copies.append(c)
    m.uc.mem_write(effvt, p('<II', STUB_PAGE + 0x400, STUB_PAGE + 0x300))
    # last: the VC6 plant takes one more block (its NIL) than the MSVC one
    struck = sorted(set([TARGET] + inp.get('struck', [])))
    if side == 'orig':
        _plant_vc6(m, blk_alloc, this + o['m_struckTargets'], struck)
    else:
        _plant_msvc(m, blk_alloc, this + o['m_struckTargets'], struck)

    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chb))
    m.uc.mem_write(chb + EXE_GAME_IN_CHITIN, p('<I', game))
    m.uc.mem_write(obj, p('<I', objvt))
    m.uc.mem_write(obj + objarea, p('<I', 0 if inp.get('noarea') else area))
    m.uc.mem_write(nxt, p('<I', objvt))
    m.uc.mem_write(nxt + o['m_id'], p('<i', inp.get('nid', 0x3003)))
    m.uc.mem_write(objvt + 0x1C, p('<I', STUB_PAGE + 0x200))
    m.uc.mem_write(pt2, p('<ii', 300, 400))
    m.uc.mem_write(child, p('<I', childvt))
    m.uc.mem_write(childvt, p('<I', STUB_PAGE + 0x500))
    m.uc.mem_write(childvt + 0x6C, p('<I', STUB_PAGE + 0x600))

    def read_key(mch, raw):
        # the id recorded as struck: the insert's key (its third argument)
        # is what the compared call stream records
        return 0, [struct.unpack('<i', mch.uc.mem_read(raw[2], 4))[0]]
    m.add_stub({'name': 'std::set::insert', 'kind': 'code',
                'addr': addrs['ins_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                'action': read_key})
    shares = inp.get('shares', [0, 0])
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, None, 0xFF, 0, None],
                'rets': shares,
                'rets_writes': [[(2, [ob])] if rc == 0 else []
                                for rc, ob in zip(shares, [obj, nxt])]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameArea::GetNearest', 'kind': 'code',
                'addr': addrs['near_' + side], 'conv': 'thiscall',
                'nargs': 9, 'pop': 36,
                'arg_masks': [None, None, None, 0xFFFF, 0, None, None, None,
                              0xFF, None],
                # the CAIObjectType temp by content (+4 on: +0 is the
                # side's own "" data pointer)
                'arg_dwords': {2: list(range(4, 0x3C, 4))},
                'rets': inp['near']})

    # The copy of ANYONE the stubs below stand in for: the 11-arg ctor
    # (0,0,0,0,0,0,0,0,-1,0,0) leaves every field zero but m_nInstance.
    anyone = bytearray(0x3C)
    struct.pack_into('<i', anyone, 0xA, -1)
    struct.pack_into('<I', anyone, 0, EXE_EMPTY if side == 'orig' else 0)

    def plant_type(mch, raw):
        mch.uc.mem_write(raw[0], bytes(anyone))
        return 0, None
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x200, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': pt2}})
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': STUB_PAGE + 0x300, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': copies})
    new_ret = 0 if inp.get('nonew') else child
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': new_ret}})
    m.add_stub({'name': 'IcewindCProjectileChainLightning::ctor', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0], 'ret': 'ecx'})
    m.add_stub({'name': 'child::~dtor', 'kind': 'code',
                'addr': STUB_PAGE + 0x500, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'child::Fire', 'kind': 'code',
                'addr': STUB_PAGE + 0x600, 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'arg_masks': [None, None, None, None, None, None, None, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::AddEffect', 'kind': 'code',
                'addr': addrs['ae_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                # the copy by content: id, dice, caster level
                'arg_dwords': {1: [eff['m_effectID'], eff['m_numDice'],
                                   eff['m_casterLevel']]}})
    m.add_stub({'name': 'CProjectile::DeliverEffects', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})   # line/file/expr RVAs drift
    if side == 'orig':
        m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                    'addr': addrs['aset_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True, 'action': plant_type})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['csd_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CAIObjectType::CAIObjectType(copy)', 'kind': 'code',
                    'addr': addrs['acpy_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True, 'action': plant_type})
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['adtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
        # ours-only: the abort arm frees the copy the exe leaks
        m.add_stub({'name': 'CGameEffect::~CGameEffect(deleting)', 'kind': 'code',
                    'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


DMG, OTHER = 12, 3


def _s(**kw):
    base = dict(shares=[0, 0], near=[0x3003], struck=[], effs=[(OTHER, 4, 9)])
    base.update(kw)
    return base


SETS = {
    'A-hop-one-effect': _s(),
    'B-target-share-miss': _s(shares=[2]),
    'C-nearest-invalid': _s(near=[INVALID]),
    'D-nearest-zero-repeats-start': _s(near=[0]),
    'E-skip-struck-then-hop': _s(struck=[0x3001], near=[0x3001, 0x3003]),
    'F-nearest-repeats-struck': _s(struck=[0x3001], near=[0x3001, 0x3001]),
    'G-nNearest-cap': _s(struck=[0x3001, 0x3002], near=[0x3001, 0x3002] * 12),
    'H-next-share-miss': _s(shares=[0, 2]),
    'I-damage-first-hop-halved': _s(effs=[(DMG, 9, 5)]),
    'J-damage-abort-level': _s(effs=[(DMG, 9, 1)]),
    'K-damage-abort-later-hop': _s(struck=[0x3001], effs=[(DMG, 9, 2)]),
    'L-damage-not-halved': _s(struck=[0x3001], effs=[(DMG, 9, 6)]),
    'M-two-effects': _s(effs=[(OTHER, 4, 9), (DMG, 8, 7)]),
    'N-no-effects': _s(effs=[]),
    'O-abort-after-add': _s(effs=[(OTHER, 4, 9), (DMG, 8, 1)]),
    'P-two-damage-both-halved': _s(effs=[(DMG, 9, 5), (DMG, 7, 5)]),
    'Q-dice-one-and-minus-three': _s(effs=[(DMG, 1, 5), (DMG, -3, 6)]),
    'R-dice-min-int': _s(effs=[(DMG, -2147483648, 5)]),
    'S-caster-level-high-bytes': _s(effs=[(DMG, 9, 0x101)]),
    'T-caster-level-zero': _s(effs=[(DMG, 9, 0)]),
    'U-caster-level-255': _s(struck=[0x3001], effs=[(DMG, 9, 255)]),
    # 20 struck rounds alternating, then a fresh one at nNearest 20: chains
    'V-cap-20-still-chains': _s(struck=[0x3001, 0x3005],
                                near=[0x3001, 0x3005] * 10 + [0x3003]),
    # 21 struck rounds, then a fresh one at nNearest 21: the cap ends it
    'W-cap-21-exits-on-a-fresh-target': _s(struck=[0x3001, 0x3005],
                                           near=[0x3001, 0x3005] * 10
                                           + [0x3001, 0x3003]),
    'X-fire-args': _s(nid=-559038737, z=-5),
    'Y-no-memory-share-miss': _s(nonew=1, shares=[0, 2]),
    'Z-hop-after-three-struck': _s(struck=[0x3001, 0x3005],
                                  near=[0x3005, 0x3001, 0x3005, 0x3003]),
    'AA-target-area-null-assert': _s(noarea=1),
}

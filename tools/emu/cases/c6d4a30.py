"""0x6D4A30 CGameAnimationTypeCharacterOld::ChangeDirection(this, SHORT nDirection)

Exe 0x6D4A30-0x6D4FBF (1423 B), ours
src/CGameAnimationTypeCharacterOld.cpp:626.  Entry UTIL_ASSERT(
m_currentVidCell != NULL && m_currentVidCellBase != NULL) (UtilAssert
0x780C00, line 0x546B) noreturn both sides.

Stores m_currentBamDirection; reads nFrame before any pointer changes (exe
reads word [current+0xC4]; ours calls CVidCell::GetCurrentFrameId, stubbed
on ours only as an inline_ok call returning the planted word).  If
(m_currentVidCellBase == &m_g1VidCellBase && m_currentBamSequence == 0) ||
m_currentVidCellBase == &m_w2VidCellBase, selects the g1 or w2 family by
dir % 2 and rewrites base/extend (and non-NULL gear base/extend plus the
shadow base/extend) to that family's embedded cells.  Then picks the body
current cell from extend iff !MIRROR_BAM && dir > m_extendDirectionTest
else base, and SequenceSet:
  MIRROR_BAM && dir > test:
    family base is g1 (seq 0) or w2 -> 8*seq + ((16 - dir) % 16) / 2
    otherwise                     -> 8*seq + ((17 - dir) % 16) / 2
  otherwise -> 8*seq + dir / 2
followed by FrameSet(nFrame) on the chosen body cell.  Shadow current is
extend iff dir > test (no MIRROR gate), SequenceSet(8*seq + dir/2), then
FrameSet on the SHADOW cell.  Each non-NULL weapon/shield/helmet repeats
selection, the family/seq-gated MIRROR formula gated on m_currentVidCellBase
(not the gear's own base pointer) and SequenceSet + FrameSet.  Two port
divergences found by this case are fixed in the branch: the port called
FrameSet on the body instead of the shadow, and compared gear base pointers
instead of m_currentVidCellBase.

Derived layout drift: every tracked member sits 4 bytes lower on ours
(ours m_currentVidCell 0x414 vs exe 0x410, uniform shift -4), so this
fixture uses the c6e7df0 this-shift: external blocks are allocated
identically on both sides, then the exe's `this` is anchored 4 bytes above
ours so every internal &m_g1/&m_w2 pointer VALUE coincides; field_map
reconciles write offsets.  MIRROR_BAM planted exe 0x8F8E14 / ours map
static.  SequenceSet (exe 0x7AE290 / ours ?SequenceSet@CVidCell@@QAEHF@Z)
and FrameSet (exe 0x7ADFF0 / ours ?FrameSet@CVidCell@@QAEHF@Z) stubbed on
both sides; ordered receiver tokens and args compare.

Sets sweep external base/extend, MIRROR_BAM 0/1, dir edges, g1/w2 switch
arms (even/odd, reset/stay), seq 0/non-zero gating, non-NULL gear layers
(internal switch targets and external), dir15/test10 N=16-vs-N=17 gear
probes, zero and large seq (28 sets; all EQUAL after the two fixes).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::ChangeDirection',
    'short': 'CharacterOld::ChangeDirection',
    'exe': 0x6D4A30,
    'ours': ('map', '?ChangeDirection@CGameAnimationTypeCharacterOld@@UAEXF@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x3500,
    'members': (
        'm_currentVidCell', 'm_currentVidCellBase', 'm_currentVidCellExtend',
        'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_w2VidCellBase',
        'm_w2VidCellExtend',
        'm_currentVidCellShadow', 'm_currentVidCellShadowBase',
        'm_currentVidCellShadowExtend', 'm_g1VidCellShadowBase',
        'm_g1VidCellShadowExtend', 'm_w2VidCellShadowBase',
        'm_w2VidCellShadowExtend',
        'm_currentVidCellWeapon', 'm_currentVidCellWeaponBase',
        'm_currentVidCellWeaponExtend', 'm_g1VidCellWeaponBase',
        'm_g1VidCellWeaponExtend', 'm_w2VidCellWeaponBase',
        'm_w2VidCellWeaponExtend',
        'm_currentVidCellShield', 'm_currentVidCellShieldBase',
        'm_currentVidCellShieldExtend', 'm_g1VidCellShieldBase',
        'm_g1VidCellShieldExtend', 'm_w2VidCellShieldBase',
        'm_w2VidCellShieldExtend',
        'm_currentVidCellHelmet', 'm_currentVidCellHelmetBase',
        'm_currentVidCellHelmetExtend', 'm_g1VidCellHelmetBase',
        'm_g1VidCellHelmetExtend', 'm_w2VidCellHelmetBase',
        'm_w2VidCellHelmetExtend',
        'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest',
    ),
    'field_mapped': True,
    'extra': {
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getframe_ours': ('map?', '?GetCurrentFrameId@CVidCell@@QAEGXZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'mirror_orig': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    off_o = ctx['off']['orig']
    shift = off_o['m_currentVidCell'] - ctx['off']['ours']['m_currentVidCell']
    size = max(CASE['this_size'], ctx.get('our_end') or 0)

    cur = blk_alloc(0x100)            # current body cell: frame word +0xC4
    base_ext = blk_alloc(0x10)
    ext_ext = blk_alloc(0x10)
    sh_cur = blk_alloc(0x10)
    sh_base = blk_alloc(0x10)
    sh_ext = blk_alloc(0x10)
    w_cur = blk_alloc(0x10)
    w_base = blk_alloc(0x10)
    w_ext = blk_alloc(0x10)
    s_cur = blk_alloc(0x10)
    s_base = blk_alloc(0x10)
    s_ext = blk_alloc(0x10)
    h_cur = blk_alloc(0x10)
    h_base = blk_alloc(0x10)
    h_ext = blk_alloc(0x10)
    arg = blk_alloc(4)
    # shared anchor; exe this sits -shift above ours so internal pointers
    # coincide (off_o - off_u == shift)
    anchor = blk_alloc(size + 32)
    this = anchor + 8 - (shift if side == 'orig' else 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nDirection', arg, 4, 'val')])
    m.set_arg('nDirection', 0, pack('<i', inp['dir']))

    def internal(name):
        return this + off[name]

    mode = inp['base_mode']
    if mode == 'g1':
        base_val = internal('m_g1VidCellBase')
        ext_val = internal('m_g1VidCellExtend')
    elif mode == 'w2':
        base_val = internal('m_w2VidCellBase')
        ext_val = internal('m_w2VidCellExtend')
    else:
        base_val, ext_val = base_ext, ext_ext

    def gear_vals(prefix, bblk, eblk, mode_key):
        gm = inp.get(mode_key, 'ext')
        if gm == 'g1':
            return (internal('m_g1VidCell%sBase' % prefix),
                    internal('m_g1VidCell%sExtend' % prefix))
        if gm == 'w2':
            return (internal('m_w2VidCell%sBase' % prefix),
                    internal('m_w2VidCell%sExtend' % prefix))
        return bblk, eblk

    wb, we = gear_vals('Weapon', w_base, w_ext, 'wbase_mode')
    sb, se = gear_vals('Shield', s_base, s_ext, 'sbase_mode')
    hb, he = gear_vals('Helmet', h_base, h_ext, 'hbase_mode')

    m.uc.mem_write(cur + 0xC4, pack('<H', inp['frame'] & 0xFFFF))
    m.set_this(off['m_currentVidCell'],
               pack('<I', 0 if inp['gate_null'] else cur))
    m.set_this(off['m_currentVidCellBase'], pack('<I', base_val))
    m.set_this(off['m_currentVidCellExtend'], pack('<I', ext_val))
    m.set_this(off['m_currentVidCellShadow'], pack('<I', sh_cur))
    m.set_this(off['m_currentVidCellShadowBase'], pack('<I', sh_base))
    m.set_this(off['m_currentVidCellShadowExtend'], pack('<I', sh_ext))
    m.set_this(off['m_currentVidCellWeapon'],
               pack('<I', 0 if inp['wnull'] else w_cur))
    m.set_this(off['m_currentVidCellWeaponBase'], pack('<I', wb))
    m.set_this(off['m_currentVidCellWeaponExtend'], pack('<I', we))
    m.set_this(off['m_currentVidCellShield'],
               pack('<I', 0 if inp['snull'] else s_cur))
    m.set_this(off['m_currentVidCellShieldBase'], pack('<I', sb))
    m.set_this(off['m_currentVidCellShieldExtend'], pack('<I', se))
    m.set_this(off['m_currentVidCellHelmet'],
               pack('<I', 0 if inp['hnull'] else h_cur))
    m.set_this(off['m_currentVidCellHelmetBase'], pack('<I', hb))
    m.set_this(off['m_currentVidCellHelmetExtend'], pack('<I', he))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_currentBamDirection'], pack('<H', inp['dir'] & 0xFFFF))
    m.set_this(off['m_extendDirectionTest'], pack('<B', inp['test'] & 0xFF))
    m.uc.mem_write(addrs['mirror_' + side], pack('<I', inp['mirror']))

    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    if side == 'ours' and addrs.get('getframe_ours') is not None:
        m.add_stub({'name': 'CVidCell::GetCurrentFrameId', 'kind': 'code',
                    'addr': addrs['getframe_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inp['frame']}})
    return m


_W = dict(seq=3, dir=2, test=15, mirror=0, base_mode='ext',
          wnull=True, snull=True, hnull=True, gate_null=0, frame=77)
_G = dict(_W, wnull=False, snull=False, hnull=False)
SETS = {
    'mirror0-noextend-ext': dict(_W),
    'mirror0-extend-ext': dict(_W, dir=16),
    'mirror0-dir-eq-test': dict(_W, dir=15, test=15),
    'mirror0-test0-dir1': dict(_W, dir=1, test=0),
    'mirror1-noextend-ext': dict(_W, mirror=1),
    'mirror1-dir-eq-test': dict(_W, mirror=1, dir=15, test=15),
    'mirror1-extend-ext': dict(_W, mirror=1, seq=5, dir=16),
    'mirror1-extend-ext-dir14': dict(_W, mirror=1, seq=4, dir=14, test=10),
    'mirror1-extend-ext-dir15-test10': dict(_W, mirror=1, seq=0, dir=15, test=10),
    'g1-even-switch-noextend': dict(_W, base_mode='g1', seq=0, dir=2, frame=321),
    'g1-even-switch-extend-gear': dict(_G, base_mode='g1', seq=0, dir=16, frame=654),
    'g1-odd-switch-extend-gear': dict(_G, base_mode='g1', seq=0, dir=17),
    'g1-odd-switch-noextend': dict(_W, base_mode='g1', seq=0, dir=3),
    'w2-even-reset-g1': dict(_W, base_mode='w2', seq=2, dir=4, mirror=1),
    'w2-even-reset-g1-gear': dict(_G, base_mode='w2', seq=2, dir=4, mirror=1),
    'w2-odd-stays-w2': dict(_W, base_mode='w2', seq=0, dir=5),
    'g1-mirror1-extend-special': dict(_G, base_mode='g1', seq=0, dir=16, mirror=1),
    'w2-mirror1-extend-special': dict(_G, base_mode='w2', seq=0, dir=17, mirror=1),
    'g1-mirror1-dir15-test10-gear': dict(_G, base_mode='g1', seq=0, dir=15, test=10, mirror=1),
    'w2-mirror1-dir15-test10-gear': dict(_G, base_mode='w2', seq=0, dir=15, test=10, mirror=1),
    'g1-seq-nonzero-no-switch': dict(_W, base_mode='g1', seq=3, dir=2, mirror=1),
    'g1-seq-nonzero-mirror-extend': dict(_W, base_mode='g1', seq=2, dir=16, mirror=1),
    'w2-seq-nonzero-no-switch': dict(_W, base_mode='w2', seq=3, dir=2, mirror=1),
    'ext-mirror1-extend-gear': dict(_G, seq=4, dir=16, mirror=1),
    'neg-dir-ext': dict(_W, seq=3, dir=-1),
    'zero': dict(_W, seq=0, dir=0, test=0),
    'large-seq': dict(_W, seq=3600, dir=16),
    'gate-null': dict(_W, gate_null=1),
}

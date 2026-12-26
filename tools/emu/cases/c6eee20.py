"""0x6EEE20 CGameAnimationTypeMonsterIcewindNew::SetSequence(SHORT nSequence)

Exe 0x6EEE20-0x6EF3E1 (1473 B), ours 0x50D6A0-0x50D91B.
Starts m_renderWeapons = TRUE (+0x34DE).  Switch: 1 gu seq0; 2 if animID &1
-> ca seq0 (else no change); 3 if animID &1 -> sp seq0; 4 gh seq0; 5 de seq0
with weapon de pair, FALLS THROUGH into 6: cond (bamseq!=0 || base!=&sd) then
sd seq0 with weapon sd pair -- the fallthrough makes case 5 always dirty
(base was set to &de); 6 standalone cond (bamseq!=0 || base!=&sd) -> sd seq0;
7 cond (bamseq!=0 || base!=&sc) -> sc seq0; 8 if animID &2 -> a4 seq0
(nSequence stays 8); 9 tw seq0; 10 wk seq0; 11 a1 seq0 return 0; 12 if animID
&4 a3 else a1 (weapon pair follows) seq0 return 0; 13 if animID &8 a2 else a1
(weapon follows) seq0 return 0; 14/15 remap 7 then cond (bamseq!=0 ||
base!=&sc) -> sc seq0; 17 a1 base/ext seq0 but weapon base/ext set to the sl
pair when weapon present; default asserts line 29268.  Tail virtual
ChangeDirection (exe 0x6EBA10, vtable 0x85BA60 slot 0xC); random frame via
GetSequenceLength/rand when cond; FrameSet body; if renderWeapons &&
weapon != NULL && IsValid (exe 0x78AA20 / ours IsValid stub returns vstr)
FrameSet weapon; virtual DecrementFrame (exe 0x6EB350) for returned nSeq 1.
Fixture: this-shift +2 aligns 14 embedded cell pairs + weapon pairs; fake
current/weapon cells, vstr 'A' block, clean base sd/sc internal addresses.
Sets cover all 17 sequences, animationID gates for 2/3/8/12/13, the case 5
fallthrough, clean/dirty 6/7/14/15, len 0/non-zero, weapon null/present valid
and IsValid-reject, and four default edges."""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterIcewindNew::SetSequence',
    'short': 'MonsterIcewindNew::SetSequence',
    'exe': 0x6eee20,
    'ours': 'CGameAnimationTypeMonsterIcewindNew::SetSequence',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x34f0,
    'members': (
        'm_currentVidCell',
        'm_currentVidCellBase',
        'm_currentVidCellExtend',
        'm_currentVidCellWeapon',
        'm_currentVidCellWeaponBase',
        'm_currentVidCellWeaponExtend',
        'm_currentBamSequence',
        'm_currentBamDirection',
        'm_renderWeapons',
        'm_animationID',
        'm_guVidCellBase',
        'm_guVidCellExtend',
        'm_caVidCellBase',
        'm_caVidCellExtend',
        'm_spVidCellBase',
        'm_spVidCellExtend',
        'm_ghVidCellBase',
        'm_ghVidCellExtend',
        'm_deVidCellBase',
        'm_deVidCellExtend',
        'm_sdVidCellBase',
        'm_sdVidCellExtend',
        'm_scVidCellBase',
        'm_scVidCellExtend',
        'm_a1VidCellBase',
        'm_a1VidCellExtend',
        'm_a2VidCellBase',
        'm_a2VidCellExtend',
        'm_a3VidCellBase',
        'm_a3VidCellExtend',
        'm_a4VidCellBase',
        'm_a4VidCellExtend',
        'm_twVidCellBase',
        'm_twVidCellExtend',
        'm_wkVidCellBase',
        'm_wkVidCellExtend',
        'm_slVidCellBase',
        'm_slVidCellExtend',
        'm_guVidCellWeaponBase',
        'm_guVidCellWeaponExtend',
        'm_caVidCellWeaponBase',
        'm_caVidCellWeaponExtend',
        'm_spVidCellWeaponBase',
        'm_spVidCellWeaponExtend',
        'm_ghVidCellWeaponBase',
        'm_ghVidCellWeaponExtend',
        'm_deVidCellWeaponBase',
        'm_deVidCellWeaponExtend',
        'm_sdVidCellWeaponBase',
        'm_sdVidCellWeaponExtend',
        'm_scVidCellWeaponBase',
        'm_scVidCellWeaponExtend',
        'm_a1VidCellWeaponBase',
        'm_a1VidCellWeaponExtend',
        'm_a2VidCellWeaponBase',
        'm_a2VidCellWeaponExtend',
        'm_a3VidCellWeaponBase',
        'm_a3VidCellWeaponExtend',
        'm_a4VidCellWeaponBase',
        'm_a4VidCellWeaponExtend',
        'm_twVidCellWeaponBase',
        'm_twVidCellWeaponExtend',
        'm_wkVidCellWeaponBase',
        'm_wkVidCellWeaponExtend',
        'm_slVidCellWeaponBase',
        'm_slVidCellWeaponExtend',
    ),
    'field_mapped': True,
    'returns': 'u16',
    'extra': {
        'frameset_orig': 0x7adff0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getseq_orig': 0x7adae0,
        'getseq_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
        'rand_orig': 0x7e8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'assert_orig': 0x780c00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chg_orig': 0x6eba10,
        'chg_ours': ('map', '?ChangeDirection@CGameAnimationTypeMonsterIcewindNew@@UAEXF@Z'),
        'vtable_orig': 0x85ba60,
        'vtable_ours': ('map', '??_7CGameAnimationTypeMonsterIcewindNew@@6B@'),
        'dec_orig': 0x6eb350,
        'dec_ours': ('map', '?DecrementFrame@CGameAnimationTypeMonsterIcewindNew@@UAEXXZ'),
        'resref_orig': 0x78aa20,
        'resref_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
    },
}

THIS_SIZE = 0x34f0

_CELL_MEMBERS = (
    'm_currentVidCell',
    'm_currentVidCellBase',
    'm_currentVidCellExtend',
    'm_currentVidCellWeapon',
    'm_currentVidCellWeaponBase',
    'm_currentVidCellWeaponExtend',
    'm_a1VidCellBase',
    'm_a1VidCellExtend',
    'm_a2VidCellBase',
    'm_a2VidCellExtend',
    'm_a3VidCellBase',
    'm_a3VidCellExtend',
    'm_a4VidCellBase',
    'm_a4VidCellExtend',
    'm_deVidCellBase',
    'm_deVidCellExtend',
    'm_ghVidCellBase',
    'm_ghVidCellExtend',
    'm_slVidCellBase',
    'm_slVidCellExtend',
    'm_guVidCellBase',
    'm_guVidCellExtend',
    'm_spVidCellBase',
    'm_spVidCellExtend',
    'm_caVidCellBase',
    'm_caVidCellExtend',
    'm_scVidCellBase',
    'm_scVidCellExtend',
    'm_sdVidCellBase',
    'm_sdVidCellExtend',
    'm_twVidCellBase',
    'm_twVidCellExtend',
    'm_wkVidCellBase',
    'm_wkVidCellExtend',
)

SETS = {
    's01-gu-seq0': {'dir': 4, 'seq': 1},
    's01-wv-invalid': {'dir': 4, 'wv': 0, 'seq': 1},
    's01-wnull': {'dir': 4, 'wnull': 1, 'seq': 1},
    's02-gate0': {'dir': 4, 'anim': 0, 'seq': 2},
    's02-gate1': {'dir': 4, 'anim': 1, 'seq': 2},
    's03-gate0': {'dir': 4, 'anim': 0, 'seq': 3},
    's03-gate1': {'dir': 4, 'anim': 1, 'seq': 3},
    's04-gh-seq0': {'dir': 4, 'seq': 4},
    's04-wnull': {'dir': 4, 'wnull': 1, 'seq': 4},
    's05-de-then-sd-fallthrough': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 5},
    's06-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_sdVidCellBase', 'seq': 6},
    's06-dirty-len5': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 6},
    's06-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 6},
    's07-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_scVidCellBase', 'seq': 7},
    's07-dirty-len5': {'dir': 4, 'bamseq': 0, 'seqlen': 5, 'rand': 7, 'seq': 7},
    's07-dirty-len0': {'dir': 4, 'bamseq': 1, 'seqlen': 0, 'seq': 7},
    's08-gate0': {'dir': 4, 'anim': 0, 'seq': 8},
    's08-gate2': {'dir': 4, 'anim': 2, 'seq': 8},
    's09-tw-seq0': {'dir': 4, 'seq': 9},
    's10-wk-seq0': {'dir': 4, 'seq': 10},
    's11-a1-seq0-ret0': {'dir': 4, 'seq': 11},
    's11-wnull': {'dir': 4, 'wnull': 1, 'seq': 11},
    's12-anim0-a1': {'dir': 4, 'anim': 0, 'seq': 12},
    's12-anim4-a3': {'dir': 4, 'anim': 4, 'seq': 12},
    's13-anim0-a1': {'dir': 4, 'anim': 0, 'seq': 13},
    's13-anim8-a2': {'dir': 4, 'anim': 8, 'seq': 13},
    's14-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_scVidCellBase', 'seq': 14},
    's14-remap7-dirty-len5': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 14},
    's14-remap7-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 14},
    's15-remap7-clean': {'dir': 4, 'bamseq': 0, 'base': 'm_scVidCellBase', 'seq': 15},
    's15-remap7-dirty-len5': {'dir': 4, 'bamseq': 1, 'seqlen': 5, 'rand': 7, 'seq': 15},
    's15-remap7-dirty-len0': {'dir': 4, 'bamseq': 0, 'seqlen': 0, 'seq': 15},
    's17-sl-seq0-ret17': {'dir': 4, 'seq': 17},
    's17-wnull': {'dir': 4, 'wnull': 1, 'seq': 17},
    'd-zero': {'seq': 0},
    'd-16': {'seq': 16},
    'd-18': {'seq': 18},
    'd-neg': {'seq': -2},
}


def _pv(fmt, v):
    if fmt == "<B":
        v &= 0xFF
    elif fmt == "<H":
        v &= 0xFFFF
    else:
        v &= 0xFFFFFFFF
    return struct.pack(fmt, v)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    size = max(THIS_SIZE, ctx.get('our_end') or 0)
    shift = ctx['off']['ours']['m_currentVidCellBase'] - ctx['off']['orig']['m_currentVidCellBase']
    assert shift > 0, shift
    for n in _CELL_MEMBERS:
        assert ctx['off']['ours'][n] - ctx['off']['orig'][n] == shift, n
    base = blk_alloc(size + shift + 16)
    this = base + (shift if side == 'orig' else 0)
    b_seq = blk_alloc(4)
    curcell = blk_alloc(0x100)
    weapon = blk_alloc(0x100)
    vstr = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nSequence', b_seq, 4, 'val')])
    m.set_arg('nSequence', 0, pack('<i', inp['seq']))
    if 'vtable_' + side in addrs:
        m.set_this(0, pack('<I', addrs['vtable_' + side]))
    m.set_this(off['m_animationID'], _pv('<H', inp.get('anim', 0)))
    m.set_this(off['m_currentBamSequence'], _pv('<H', inp.get('bamseq', 0)))
    m.set_this(off['m_currentBamDirection'], _pv('<H', inp.get('dir', 1)))
    m.set_this(off['m_currentVidCell'], pack('<I', curcell))
    m.uc.mem_write(curcell + 0xC6, pack('<H', inp.get('cellseq', 1) & 0xFFFF))
    bsel = inp.get('base')
    if bsel:
        m.set_this(off['m_currentVidCellBase'], pack('<I', this + off[bsel]))
    m.set_this(off['m_currentVidCellWeapon'], pack('<I', 0 if inp.get('wnull', 0) else weapon))
    m.uc.mem_write(vstr, b'A\0')
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::GetSequenceLength', 'kind': 'code',
                'addr': addrs['getseq_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFFFF, 0xFF],
                'default': {'ret': inp.get('seqlen', 0)}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp.get('rand', 0)}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'ChangeDirection', 'kind': 'code',
                'addr': addrs['chg_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'DecrementFrame', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::IsValid', 'kind': 'code',
                'addr': addrs['resref_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'ret_by_ecx': {weapon + 0xac: {'ret': vstr if inp.get('wv', 0) else 0}},
                'default': {'ret': 0}})
    return m

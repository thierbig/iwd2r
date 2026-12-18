"""0x533E10 CProjectileFollowUp::~CProjectileFollowUp (differential-emulation case).

Exe listing (0x533E10..0x533F3B): SEH frame; CString_Destruct 0x7fcc1a on
this+0x2b2 (0x533e3c, m_targetType's inlined ~CAIObjectType: no
derived-class vtable stamp first); then the inlined ~CProjectileBAM, the
same sequence c52b030.py drives: stamp [this]=0x84d9c4 (0x533e41);
m_animation [this+0x192] != 0 -> CVidCell dtor 0x7ad0f0 + operator delete
0x7fc984 (0x533e5b/0x533e61); m_shadow [this+0x196] the same
(0x533e75/0x533e7b); CVidBitmap dtor 0x7b2db0 on this+0x1e2 (0x533e8e);
CVidPalette dtor 0x7beee0 on this+0x19a (0x533e9e); stamp 0x84d7b8
(0x533ea3); effect-list walk from [this+0x82] (0x533ebb-0x533ece);
CObList::RemoveAll 0x7fb278 on this+0x7e (0x533ed5); CString_Destruct on
this+0x17e (0x533ee5); CSound dtor 0x7a8e20 on this+0xee (0x533ef5);
CObList dtor 0x7fb298 on this+0x7e (0x533f01); stamp 0x8486b0 (0x533f06);
CGameObject::RemoveFromArea 0x4c7f60 (0x533f16); CString_Destruct on
this+0x20 (0x533f26); plain ret (0x533f3b).  The deleting wrapper 0x533DF0
is the stock `call dtor; test [esp+8],1; operator delete` shape.

Ours: ??1CProjectileFollowUp@@UAE@XZ, a declared-empty body whose
compiler-generated teardown destroys m_targetType (??1CAIObjectType ->
the ??1CString hook) and then runs ??1CProjectileBAM.  Stubs and their
masks are c52b030.py's; the first CString dtor event is m_targetType
(exe this+0x2b2, masked).  The effect-list WALK arm is not exercised for
the c52b030.py reason (compat CList, row-3 ruling a9991322f).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileFollowUp::~CProjectileFollowUp',
    'short': 'CProjectileFollowUp::dtor',
    'exe': 0x533E10,
    'ours': '??1CProjectileFollowUp@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'dtor_vid_orig': 0x7AD0F0, 'dtor_vid_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'del_orig': 0x7FC984, 'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dtor_bmp_orig': 0x7B2DB0, 'dtor_bmp_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'dtor_pal_orig': 0x7BEEE0, 'dtor_pal_ours': ('map', '??1CVidPalette@@QAE@XZ'),
        'dtor_str_orig': 0x7FCC1A, 'dtor_str_ours': ('map', '??1CString@@QAE@XZ'),
        'dtor_snd_orig': 0x7A8E20, 'dtor_snd_ours': ('map', '??1CSound@@UAE@XZ'),
        'dtor_lst_orig': 0x7FB298, 'dtor_lst_ours': ('map', '??1CGameEffectList@@UAE@XZ'),
        'rmv_orig': 0x4C7F60, 'rmv_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'rmall_orig': 0x7FB278,
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    anim = blk_alloc(0x40)
    shadow = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('anim', anim, 0x40, 'val'), ('shadow', shadow, 0x40, 'val')])
    # m_animation / m_shadow: exe this+0x192/0x196 (0x533E47/0x533E69);
    # ours resolves live from the build PDB (inherited CProjectileBAM
    # members, so the base class record gives the offsets).
    if side == 'orig':
        anim_off, shadow_off = 0x192, 0x196
    else:
        import layout
        bam = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                 CASE['this_class'])
        anim_off, shadow_off = bam['m_animation'][0], bam['m_shadow'][0]
    if inp['anim']:
        m.set_this(anim_off, struct.pack('<I', anim if not inp['swap'] else shadow))
    if inp['shadow']:
        m.set_this(shadow_off, struct.pack('<I', shadow if not inp['swap'] else anim))

    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['dtor_vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                'addr': addrs['dtor_bmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['dtor_pal_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_str_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['dtor_snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    # inline_ok: as in c52b030.py, ours may inline the CObList member dtor
    # while the exe calls it (0x533F01).
    m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                'addr': addrs['dtor_lst_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rmv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    if side == 'orig':
        m.add_stub({'name': 'CObList::RemoveAll', 'kind': 'code',
                    'addr': addrs['rmall_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    return m


SETS = {
    'set1-both-null': dict(anim=False, shadow=False, swap=False),
    'set2-anim-only': dict(anim=True, shadow=False, swap=False),
    'set3-shadow-only': dict(anim=False, shadow=True, swap=False),
    'set4-both': dict(anim=True, shadow=True, swap=False),
    'set5-both-swapped': dict(anim=True, shadow=True, swap=True),
}

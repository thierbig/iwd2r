"""0x52B030 CProjectileBAM::~CProjectileBAM (differential-emulation case).

Exe listing (0x52B030..0x52B148): SEH frame; stamp [this]=0x84d9c4 (0x52b04e);
m_animation at [this+0x192] != 0 -> CVidCell dtor 0x7ad0f0 (0x52b068) +
operator delete 0x7fc984 (0x52b06e); m_shadow at [this+0x196] != 0 -> same
pair (0x52b082/0x52b088); CVidBitmap dtor 0x7b2db0 on this+0x1e2 (0x52b09b);
CVidPalette dtor 0x7beee0 on this+0x19a (0x52b0ab); stamp [this]=0x84d7b8
(0x52b0b0); effect-list walk from [this+0x82], node data at [node+8], vcall
[ecx] with push 1 (0x52b0c8-0x52b0d7); CObList::RemoveAll 0x7fb278 on
this+0x7e (0x52b0e2); CString_Destruct 0x7fcc1a on this+0x17e (0x52b0f2);
CSound dtor 0x7a8e20 on this+0xee (0x52b102); CObList dtor 0x7fb298 on
this+0x7e (0x52b10e); stamp [this]=0x8486b0 (0x52b113); CGameObject::
RemoveFromArea 0x4c7f60 (0x52b123); CString_Destruct on this+0x20
(0x52b133, the ~CAIObjectType tail the exe inlines); plain ret (0x52b148).

Ours (iwd2r.map, ILT thunks resolved): ??1CProjectileBAM@@UAE@XZ 0x6db0f0
-> m_animation at [this+0x1a8] (ILT 0x40360c -> ??1CVidCell@@QAE@XZ
0x81b810, sized ??3@YAXPAXI@Z 0xb98b53 via ILT 0x404bc9); m_shadow at
[this+0x1ac]; CVidBitmap on this+0x1fc (ILT 0x41d863 -> 0x816f70);
CVidPalette on this+0x1b0 (ILT 0x41319c -> 0x842ae0); jmp 0x41cbc0 ->
??1CProjectile@@UAE@XZ 0x6bd3e0: effect walk from [this+0x8c] (vcall shape
identical), per-node ??3, inline nulls [this+0x8c/0x90/0x94], ??1CString
(ILT 0x420581 -> 0x8fda60) on this+0x194, ??1CSound (ILT 0x40e043 ->
0x7d3220) on this+0x100, ??1CGameEffectList (ILT 0x41f1ef -> 0x594730) on
this+0x88, jmp 0x406d4d -> ??1CGameObject@@UAE@XZ 0x597e00: SEH frame,
RemoveFromArea (ILT 0x41f4c9 -> 0x598810), ??1CAIObjectType 0x4730c0 on
this+0x24 (bare jmp 0x420581 -> the ??1CString hook).

Stub plan (all compared cross-side unless noted):
- CVidCell::~CVidCell both sides (ecx = the freed CVidCell, identical blk
  address both sides -> unmasked arg proves the same object is destroyed).
- operator delete both sides, cdecl nargs 1 (exe `push esi; call; add esp,4`
  at 0x52b06d; ours `push 0xda; push edi; call; add esp,8`), action 'free'.
- CVidBitmap/CVidPalette/CString/CSound/CObList(~CGameEffectList) dtors
  both sides, thiscall nargs 0, arg_masks [0] (embedded-member ecx drifts:
  0x1e2->0x1fc, 0x19a->0x1b0, 0x17e->0x194 and 0x20->0x24, 0xee->0x100,
  0x7e->0x88).  CString covers BOTH exe sites (m_sVisualEffect 0x52b0f2 +
  inlined ~CAIObjectType tail 0x52b133) via the same hook; ours matches
  site-for-site (0x420581 from both callers).
- CObList::RemoveAll exe-only, inline_ok=True (ours' teardown nulls the
  three list fields inline instead).
- CGameObject::RemoveFromArea both sides, ecx = this identical -> unmasked.

The effect-list WALK arm (nonempty list) is deliberately not exercised:
exe MFC CObList pools freed nodes (RemoveAll writes m_pNodeFree and the
node-internal free pointer), ours' compat CGameEffectList frees 12-byte
nodes directly with ??3 and nulls head/tail/count inline (row-3 ruling
a9991322f, compat/mfc_list.h).  A nonempty fixture cannot reach EQUAL at
parity (exe-only m_pNodeFree writes with no ours counterpart); every set
below runs an empty list, so coverage is the null/anim/shadow arms of the
deletes, the member-dtor chain and the base teardown.

MEASURED: python3 tools/oracle.py emu 0x52B030 --build -> 5/5 sets
EQUAL(state).  set2 verbose: calls 9/9 ours vs 10 exe (RemoveAll
inline-ok; CVidCell dtor + operator delete both take arg:anim, proving the
same fixture object is destroyed and freed), writes 32/30, the extra three
ours stores being the compat list field nulls at this+0x8c/0x90/0x94.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileBAM::~CProjectileBAM',
    'short': 'CProjectileBAM::dtor',
    'exe': 0x52B030,
    'ours': '??1CProjectileBAM@@UAE@XZ',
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
    # m_animation / m_shadow: exe this+0x192/0x196 (frozen listing
    # literals); ours resolves LIVE from the build PDB -- the landing
    # literals 0x1a8/0x1ac drifted +0xC with the layout move (c509730 rot
    # pattern), so the dtor's NULL guards fire on the right members.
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
    # inline_ok: the post-task-107 build inlines the base ??1CProjectile
    # (itself with the member CObList dtor inlined) into the compiled BAM
    # dtor, so this stub event is one-sided (exe out-of-line inside the
    # base) -- the real teardown stores stay compared via the write log.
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

"""0x5356C0 CProjectile84E940::~CProjectile84E940 (differential-emulation case).

Exe listing (0x5356C0..0x5357A9): SEH frame; CString_Destruct 0x7fcc1a on
m_sAnimation at this+0x32c (0x5356ec); CVidBitmap dtor 0x7b2db0 on the
embedded m_palette at this+0x26c (0x5356fc); CVidCell dtor 0x7ad0f0 on
the embedded m_animation at this+0x192 (0x53570c, unconditional, NO
operator delete); stamp [this]=0x84d7b8 (0x535711); effect-list walk from
[this+0x82], vcall [ecx] push 1 (0x535729-0x535738); CObList::RemoveAll
0x7fb278 on this+0x7e (0x535743); CString_Destruct 0x7fcc1a on
this+0x17e (0x535753); CSound dtor 0x7a8e20 on this+0xee (0x535763);
CObList_Destruct 0x7fb298 on this+0x7e (0x53576f); stamp [this]=0x8486b0
(0x535774); CGameObject::RemoveFromArea 0x4c7f60 (0x535784);
CString_Destruct on this+0x20 (0x535794, the inlined ~CAIObjectType
tail); plain ret (0x5357a9).

Ours (iwd2r.map): ??1CProjectile84E940@@UAE@XZ 0x6d2090 -> stamp
0xc630a0, ??1CString (ILT 0x420581) on m_sAnimation at this+0x344,
??1CVidBitmap 0x816f70 on m_palette at this+0x284 (ILT 0x41d863),
??1CVidCell 0x81b810 on m_animation at this+0x1a8 (ILT 0x40360c), jmp
0x41cbc0 -> ??1CProjectile@@UAE@XZ 0x6bd3e0 (same chain as c52b030.py:
effect walk from this+0x8c, ??1CString on this+0x194, ??1CSound 0x7d3220
on this+0x100, ??1CGameEffectList 0x594730 on this+0x88, ??1CGameObject
0x597e00 -> RemoveFromArea 0x598810 + ??1CAIObjectType 0x4730c0 -> jmp
??1CString).

Stub plan: CString dtor compared with arg_masks [0] (covers the exe's
THREE sites - m_sAnimation 0x32c, m_sVisualEffect 0x17e and the inlined
~CAIObjectType tail 0x20 - via one hook, matching ours site-for-site via
0x420581 from each caller); CVidBitmap/CVidCell/CSound/CObList dtors
compared with arg_masks [0]; RemoveFromArea compared unmasked (ecx =
this); exe-only CObList::RemoveAll inline_ok.  No operator delete.  The
exe stamps one fewer vtable than ours (no derived-class stamp; ours
stamps 0xc630a0 first) - all stamps zap under vptr_norm, leaving ours'
extra write-seq entry, so the expected verdict is EQUAL(state).

The effect-list WALK arm is not exercised (compat-CList lane as
c52b030.py: MFC CObList RemoveAll pools freed nodes, ours frees 12-byte
nodes inline - row-3 ruling a9991322f, compat/mfc_list.h).  All arms of
this dtor are otherwise unconditional; set2 fills the embedded members
with 0xAA to show nothing downstream reads their contents, with
identical bytes on both sides.

MEASURED: python3 tools/oracle.py emu 0x5356C0 --build -> 2/2 sets
EQUAL(state).  set1 verbose: calls 8 ours vs 9 exe (CString x3, CVidBitmap,
CVidCell, CSound, CObList, RemoveFromArea; the exe's RemoveAll is
inline-ok), writes 29/26, the extra three ours stores being the compat
effects-list field nulls at this+0x8c/0x90/0x94.
"""
CASE = {
    'name': 'CProjectile84E940::~CProjectile84E940',
    'short': 'CProjectile84E940::dtor',
    'exe': 0x5356C0,
    'ours': '??1CProjectile84E940@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E940',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'dtor_bmp_orig': 0x7B2DB0, 'dtor_bmp_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'dtor_vid_orig': 0x7AD0F0, 'dtor_vid_ours': ('map', '??1CVidCell@@QAE@XZ'),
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp['fill']:
        m.set_this(0x100, b'\xaa' * (CASE['this_size'] - 0x100))

    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                'addr': addrs['dtor_bmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['dtor_vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_str_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['dtor_snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    # inline_ok: the post-task-107 build inlines the base ??1CProjectile
    # (with the member list dtor inlined too) into the compiled subclass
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
    'set1-zeroed': dict(fill=False),
    'set2-filled': dict(fill=True),
}

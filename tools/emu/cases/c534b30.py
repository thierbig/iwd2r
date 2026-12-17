"""0x534B30 CProjectileShaft::~CProjectileShaft (differential-emulation case).

Exe listing (0x534B30..0x534C09): SEH frame; CVidPalette dtor 0x7beee0 on
the embedded m_palette at this+0x26c (0x534b5c); CVidCell dtor 0x7ad0f0 on
the embedded m_animation at this+0x192 (0x534b6c, unconditional, NO
operator delete - both are members destructed in place); stamp
[this]=0x84d7b8 (0x534b71); effect-list walk from [this+0x82], vcall [ecx]
push 1 (0x534b89-0x534b98); CObList::RemoveAll 0x7fb278 on this+0x7e
(0x534ba3); CString_Destruct 0x7fcc1a on this+0x17e (0x534bb3); CSound dtor
0x7a8e20 on this+0xee (0x534bc3); CObList_Destruct 0x7fb298 on this+0x7e
(0x534bcf); stamp [this]=0x8486b0 (0x534bd4); CGameObject::RemoveFromArea
0x4c7f60 (0x534be4); CString_Destruct on this+0x20 (0x534bf4, the inlined
~CAIObjectType tail); plain ret (0x534c09).

Ours (iwd2r.map): ??1CProjectileShaft@@UAE@XZ 0x6defb0 -> ??1CVidPalette
0x842ae0 on m_palette at this+0x284 (ILT 0x41319c), ??1CVidCell 0x81b810
on m_animation at this+0x1a8 (ILT 0x40360c), jmp 0x41cbc0 ->
??1CProjectile@@UAE@XZ 0x6bd3e0 (same chain as c52b030.py: effect walk
from this+0x8c, ??1CString 0x8fda60 on this+0x194, ??1CSound 0x7d3220 on
this+0x100, ??1CGameEffectList 0x594730 on this+0x88, ??1CGameObject
0x597e00 -> RemoveFromArea 0x598810 + ??1CAIObjectType 0x4730c0 ->
jmp ??1CString).

Stub plan: CVidPalette and CVidCell dtors compared with arg_masks [0]
(exe this+0x26c/0x192 vs ours this+0x284/0x1a8); CString/CSound/CObList
dtors compared with arg_masks [0]; RemoveFromArea compared unmasked
(ecx = this); exe-only CObList::RemoveAll inline_ok.  No operator delete
(no heap members are freed).  The exe stamps one fewer vtable than ours
(no derived-class stamp at entry; ours stamps 0xc64c44 before the
palette dtor, then CProjectile and CGameObject in the base chain) - all
stamps zap under vptr_norm, leaving ours' extra write-seq entry, so the
expected verdict is EQUAL(state).

The effect-list WALK arm is not exercised (compat-CList lane as
c52b030.py: MFC CObList RemoveAll pools freed nodes, ours frees 12-byte
nodes inline - row-3 ruling a9991322f, compat/mfc_list.h).  All arms of
this dtor are otherwise unconditional; set2 fills the embedded members
with 0xAA to show nothing downstream reads their contents (the stubbed
destructors do not), with identical bytes on both sides.

MEASURED: python3 tools/oracle.py emu 0x534B30 --build -> 2/2 sets
EQUAL(state).  set1 verbose: calls 7 ours vs 8 exe (CVidPalette, CVidCell,
CString, CSound, CObList, RemoveFromArea, CString; the exe's RemoveAll is
inline-ok), writes 27/25, the extra three ours stores being the compat
effects-list field nulls at this+0x8c/0x90/0x94.
"""
CASE = {
    'name': 'CProjectileShaft::~CProjectileShaft',
    'short': 'CProjectileShaft::dtor',
    'exe': 0x534B30,
    'ours': '??1CProjectileShaft@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectileShaft',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'dtor_pal_orig': 0x7BEEE0, 'dtor_pal_ours': ('map', '??1CVidPalette@@QAE@XZ'),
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

    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['dtor_pal_' + side], 'conv': 'thiscall',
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

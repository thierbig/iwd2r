"""0x530B60 CProjectile84E030::~CProjectile84E030 (differential-emulation case).

Exe listing (0x530B60..0x530C8B): SEH frame; CObList_Destruct 0x7fb298 on
this+0x2a2 = m_projectiles (CTypedPtrList<CPtrList,CProjectile*>) FIRST
(0x530b7e/0x530b8c); stamp [this]=0x84d9c4 (0x530b91); then exactly the
0x52B030 arm sequence: m_animation [this+0x192] -> CVidCell dtor 0x7ad0f0 +
operator delete 0x7fc984 (0x530bab/0x530bb1); m_shadow [this+0x196] same
pair (0x530bc5/0x530bcb); CVidBitmap 0x7b2db0 on this+0x1e2 (0x530bde);
CVidPalette 0x7beee0 on this+0x19a (0x530bee); stamp 0x84d7b8 (0x530bf3);
effect-list walk from [this+0x82], vcall [ecx] push 1 (0x530c0b-0x530c1a);
CObList::RemoveAll 0x7fb278 on this+0x7e (0x530c25); CString_Destruct
0x7fcc1a on this+0x17e (0x530c35); CSound 0x7a8e20 on this+0xee (0x530c45);
CObList_Destruct on this+0x7e (0x530c51); stamp 0x8486b0 (0x530c56);
RemoveFromArea 0x4c7f60 (0x530c66); CString_Destruct on this+0x20
(0x530c76); plain ret (0x530c8b).

Ours (iwd2r.map, re-verified 2026-12-05 in the linked RelWithDebInfo exe
after Task 92's compat CList grew to the MFC 0x1C-byte layout -- every
ours member behind m_effectList moved +0xC): ??1CProjectile84E030@@UAE@XZ
0x6dc800 -> ??1?$CList@PAXPAX@@UAE@XZ 0x46b790 on m_projectiles at
this+0x2cc (ILT 0x410ca3; compat CList frees 12-byte nodes with ??3, no
MFC free pool), stamp 0xc66874, jmp 0x403409 -> ??1CProjectileBAM@@UAE@XZ
0x6dc850: m_animation [esi+0x1b4] and m_shadow [esi+0x1b8] (was
+0x1a8/+0x1ac pre-MFC; `mov edi,[esi+0x1b4]` / `mov edi,[esi+0x1b8]`
at 0x6dc850), then the chain cased at c52b030.py: ??1CVidCell 0x81da70 /
??3@YAXPAXI@Z 0xb9af33 / ??1CVidBitmap 0x8191d0 (on this+0x208) /
??1CVidPalette 0x844c90 (on this+0x1bc) / ??1CProjectile 0x6bead0 ->
??1CString 0x8ffe40 / ??1CSound 0x7d5020 / ??1CGameEffectList 0x5956c0 /
??1CGameObject 0x598dc0 -> RemoveFromArea 0x5997d0 + ??1CAIObjectType
0x473360 -> jmp ??1CString.  The base ??1CProjectile also walks the
effects list from its m_pNodeHead +0x8C, frees the 12-byte nodes
(`push 0xc; call ??3`), then nulls +0x8C/+0x90/+0x94 (head/tail/count)
-- three ours-only zero stores the exe never makes (the exe's list
teardown runs inside the stubbed hooks); zeros keep final state equal,
so the verdict stays EQUAL(state).

Stub plan: same as c52b030 (CVidCell dtor + operator delete compared
unmasked on arg:anim; CVidBitmap/CVidPalette/CString/CSound compared with
arg_masks [0]; RemoveFromArea compared unmasked; exe-only RemoveAll
inline_ok).  The list dtor needs one exe hook at 0x7fb298 (BOTH sites —
the leading m_projectiles teardown and the effects-list teardown share
that address) matched by TWO ours hooks under the same name:
??1?$CList@PAXPAX@@UAE@XZ for m_projectiles (exe this+0x2a2 vs ours
this+0x2cc) and ??1CGameEffectList@@UAE@XZ for the effects list (exe
this+0x7e vs ours this+0x88); all arg_masks [0].

The m_projectiles NODE-WALK arm is not exercised (same compat-CList lane
as c52b030: MFC RemoveAll pools freed nodes via m_pNodeFree, ours frees
12-byte nodes directly — row-3 ruling a9991322f, compat/mfc_list.h); the
projectiles in the list are never destructed on either side (src/
CProjectileBAM.cpp:1312 NOTE: Fire empties the list).  All sets run empty
lists, so coverage is the unconditional m_projectiles teardown, the
null/anim/shadow delete arms, the member-dtor chain and the base
teardown.

MEASURED (re-run 2026-12-05 after moving ours' anim/shadow seeds to the
post-MFC offsets 0x1b4/0x1b8): python3 tools/oracle.py emu 0x530B60
--build -> 5/5 sets EQUAL(state), calls 8/8 (both-null), 10/10 (one
pointer), 12/12 (both) -- ours now takes the same null/anim/shadow arms
as the exe site-for-site via the CList@PAXPAX and CGameEffectList hooks
under the same name.  Writes 34/33: the extra ours store is the
effects-list field nulls at +0x8C/+0x90/+0x94 (three zero stores) minus
the zapped-vtable accounting; state equal on every compared cell.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile84E030::~CProjectile84E030',
    'short': 'CProjectile84E030::dtor',
    'exe': 0x530B60,
    'ours': '??1CProjectile84E030@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E030',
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
        'dtor_lst_orig': 0x7FB298,
        'dtor_lst_ours': ('map', '??1CGameEffectList@@UAE@XZ'),
        'dtor_plst_ours': ('map', '??1?$CList@PAXPAX@@UAE@XZ'),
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
    # literals); ours resolves LIVE from the build PDB -- the pinned
    # literals 0x1ac/0x1b0 drifted with the task-107 projectile-family
    # relayout, so the dtor's NULL guards fired on the wrong members and
    # the anim/shadow delete arms went dark on ours (c52b030 pattern).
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
    # (with the member list dtor inlined too) into the compiled subclass
    # dtor, so this stub event is one-sided (exe out-of-line inside the
    # base) -- the real teardown stores stay compared via the write log.
    m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                'addr': addrs['dtor_lst_orig' if side == 'orig'
                               else 'dtor_lst_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        # inline_ok: ours-only template CList<void*> member dtor stub -- the
        # compiled ??1CProjectile84E030 inlines it (post-task-107 build), so
        # the event is one-sided; its stores stay compared via the write log.
        m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                    'addr': addrs['dtor_plst_ours'], 'conv': 'thiscall',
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

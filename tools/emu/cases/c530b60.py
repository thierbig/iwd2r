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

Ours (iwd2r.map + objdump of the CURRENT linked RelWithDebInfo build,
re-verified 2026-12-29 for this row; the 2026-12-05 build this case was
written against carried the post-task-92 +0xC MFC drift -- anim/shadow at
+0x1b4/+0x1b8, m_projectiles +0x2cc, effects list +0x88 -- but a later
task relaid the projectile family out again: ours now MATCHES the exe,
src/CProjectile.h:53 static_asserts m_effectList at 0x7E, and build()
resolves ours' offsets LIVE from the build PDB so any future drift moves
the case instead of going dark):  ??1CProjectile84E030@@UAE@XZ 0x717a00:
CList@PAXPAX dtor via ILT 0x41364c on m_projectiles this+0x2a2, stamp
0xd3549c, tail jmp 0x403a17 -> ??1CProjectileBAM@@UAE@XZ 0x717a50:
m_animation [esi+0x192] -> ??1CVidCell via ILT 0x403c5b + ??3 (push 0xda)
via ILT 0x405588, m_shadow [esi+0x196] same pair, ??1CVidBitmap via ILT
0x422377 on this+0x1e2, ??1CVidPalette via ILT 0x4161bc on this+0x19a,
tail jmp 0x4214ae -> ??1CProjectile@@UAE@XZ 0x6f5ae0 -- FULLY INLINED (no
call to ??1CGameEffectList 0x5c9910 anywhere in the dtor chain): the
effects walk reads the head [edi+0x82] (0x6f5ae4, exe-identical offset),
advances BEFORE the vcall, skips null data, then `mov eax,[ecx]; push 1;
call [eax]` (0x6f5afd-0x6f5b01) -- the deleting-dtor vcall at vtable slot
0, same shape as the exe's 0x530c0b-0x530c1a; then the inline RemoveAll
node walk frees the 12-byte nodes with ??3 (`push 0xc; call ILT 0x405588`,
0x6f5b07-0x6f5b22); CString_Destruct via ILT 0x4258f1 on this+0x17e;
CSound via ILT 0x4101ae on this+0xee; head/tail/count zeroed at
+0x82/+0x86/+0x8a (0x6f5b2a-0x6f5b45) -- three ours-only zero stores the
exe never makes (the exe's list teardown runs inside the stubbed hooks;
zeros keep final state equal, so the verdict stays EQUAL(state)); a dead
SECOND node walk re-reads the already-zeroed head (0x6f5b58-0x6f5b81,
never runs); base teardown stamps and jmp 0x407cb1 ->
RemoveFromArea.

Stub plan: same as c52b030 (CVidCell dtor compared unmasked on arg:anim;
CVidBitmap/CVidPalette/CString/CSound compared with arg_masks [0];
RemoveFromArea compared unmasked; exe-only RemoveAll inline_ok).  The
list dtor needs one exe hook at 0x7fb298 (BOTH sites -- the leading
m_projectiles teardown and the effects-list teardown share that address)
matched by TWO ours hooks under the same name:
??1?$CList@PAXPAX@@UAE@XZ for m_projectiles (exe this+0x2a2 = ours
this+0x2a2 now) and ??1CGameEffectList@@UAE@XZ for the effects list; all
arg_masks [0], inline_ok (ours inlines both teardowns into ??1CProjectile
-- proven above -- so the stub events are one-sided).

operator delete is a CALLABLE on both sides (was a plain 'free' before
this row): ours' ??3 hook sits on ONE address (ILT 0x405588 -> ??3) for
BOTH the anim/shadow CVidCell deletes AND the inline node frees, so the
node frees must be absorbed one-sided without silencing the compared
deletes.  del_action absorbs only raw[0] in the planted node set ON OURS
(rec=None -> inline_ok record) and otherwise returns rec = [ptr token],
which replaces the args slot on BOTH sides (a callable record is
[name, rec, None, False] vs the plain tail's [name, args, ret, False] --
ret slot None on both sides keeps the streams comparable).  The exe's
node churn stays inside the absorbed RemoveAll/CObList-dtor hooks.

The m_projectiles NODE-WALK arm stays not exercised (same compat-CList
lane as c52b030: MFC RemoveAll pools freed nodes via m_pNodeFree, ours
frees 12-byte nodes directly -- row-3 ruling a9991322f, compat/
mfc_list.h); the projectiles in the list are never destructed on either
side (src/CProjectileBAM.cpp:1312 NOTE: Fire empties the list).

Effects-walk drive (added this row; every set before it ran an EMPTY
effects list, so the walk at exe 0x530c0b / ours 0x6f5ae4-0x6f5b05 had
run ZERO rounds ever -- untested code): set6-effect-one plants ONE
effect, set7-effect-two TWO (loop round 2 + continuation past a
successful vcall), set8-effect-nullfirst plants node1 with data=NULL
then node2 with data=effect (the null-data skip arm AND continuation
past a null node -- exactly the shape the 0x4E2E20 lesson warns about).
The effect object is a 4-byte stand-in whose only
read field is the vptr: [+0] -> effvt, [+0] slot 0 -> a SHARED vstub at
STUB_PAGE+0x400 registered on both sides under the name
'CGameEffect::~CGameEffect' (thiscall, nargs 1 = receiver + the pushed
flag 1, pop 4 -- the scalar-deleting-dtor shape both vcalls make; the
c405e00 shared-vstub pattern: one STUB_PAGE target for both sides'
vtable slots, so the compared receiver tokens agree by construction).
The chain nodes (CNode pNext/pPrev/data at +0/+4/+8, identical layout
both sides) and the vtable live in the non-compared blk region.

MEASURED (2026-12-29, current build, --verbose record counts): 8 sets,
all EQUAL(state) 0 DIFF -- set6 records 1 'CGameEffect::~CGameEffect'
vcall per side, set7 records 2 per side (the walk's SECOND round, both
sides advance-before-vcall and continue), set8 records 1 per side
(node1's data==NULL skipped at exe 0x530c14/ours' skip, then node2's
vcall).  set1-5 unchanged EQUAL.  world.py --one cannot drive this case
without the inert size/object/chitin/base keys (added; oracle.py emu is
the authoritative verdict path).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile84E030::~CProjectile84E030',
    'short': 'CProjectile84E030::dtor',
    'exe': 0x530B60,
    'size': 0x130,              # 0x530B60..0x530C90, 304 bytes
    'ours': '??1CProjectile84E030@@UAE@XZ',
    'object': None,             # custom build(): world.assemble/settle need the key
    'convention': 'thiscall',
    'this_class': 'CProjectile84E030',
    'this_size': 0x400,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        # world.py search() requires chitin_ours/base_ours in extra even
        # when the case never reads them (inert on the oracle emu path,
        # c52d430 pattern -- this case never touches the game object).
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'base_orig': 0x8CF6D8,
        'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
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

# shared scalar-deleting-dtor vstub target for both sides' effect-vtable
# slot 0 (c405e00 pattern); STUB_PAGE has no iat allocations in this case.
EFFDTOR = 0x61000000 + 0x400


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    anim = blk_alloc(0x40)
    shadow = blk_alloc(0x40)
    effobj = blk_alloc(0x4)    # CGameEffect stand-in: [+0] = vptr
    effvt = blk_alloc(0x4)     # vtable: [+0] = slot 0 = EFFDTOR
    n1 = blk_alloc(0xC)        # CNode {pNext, pPrev, data}
    n2 = blk_alloc(0xC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('anim', anim, 0x40, 'val'), ('shadow', shadow, 0x40, 'val')])
    # m_animation / m_shadow: exe this+0x192/0x196 (frozen listing
    # literals); ours resolves LIVE from the build PDB (currently the same
    # values -- see the docstring's relayout note).  The effects-list HEAD
    # is list_offset + 4 (c405f60 idiom): exe literal 0x82; ours
    # m_effectList + 4 (0x7E + 4 today).
    if side == 'orig':
        anim_off, shadow_off = 0x192, 0x196
        head_off = 0x82
    else:
        import layout
        bam = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                 CASE['this_class'])
        anim_off, shadow_off = bam['m_animation'][0], bam['m_shadow'][0]
        head_off = bam['m_effectList'][0] + 4
    if inp['anim']:
        m.set_this(anim_off, struct.pack('<I', anim if not inp['swap'] else shadow))
    if inp['shadow']:
        m.set_this(shadow_off, struct.pack('<I', shadow if not inp['swap'] else anim))

    # effects-list chain (CGameEffectList = CTypedPtrList<CPtrList,
    # CGameEffect*>; walk exe 0x530c0b-0x530c1a / ours 0x6f5ae4-0x6f5b05)
    eff = inp.get('eff', 'none')
    if eff != 'none':
        m.uc.mem_write(effvt, struct.pack('<I', EFFDTOR))
        m.uc.mem_write(effobj, struct.pack('<I', effvt))
        if eff == 'one':
            m.uc.mem_write(n1, struct.pack('<III', 0, 0, effobj))
        else:                       # 'two' | 'nullfirst'
            d1 = 0 if eff == 'nullfirst' else effobj
            m.uc.mem_write(n1, struct.pack('<III', n2, 0, d1))
            m.uc.mem_write(n2, struct.pack('<III', 0, n1, effobj))
        m.set_this(head_off, struct.pack('<I', n1))

    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['dtor_vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    nodes = {n1, n2} if eff != 'none' else set()

    def del_action(mm, raw):
        # ours' inline RemoveAll/CList-dtor node frees (push 0xc; call ??3)
        # are the ruled compat lane (row-3 ruling a9991322f: MFC pools
        # freed list nodes, ours frees 12-byte nodes directly; the exe's
        # node churn happens inside the absorbed RemoveAll/CObList-dtor
        # hooks) -- absorb them one-sided (rec=None).  Every other ??3
        # (the anim/shadow CVidCell deletes) compares with rec = [ptr
        # token], replacing the args slot on BOTH sides (callable records
        # are [name, rec, None, False] vs the plain tail's
        # [name, args, ret, False]; ret slot None on both sides keeps the
        # streams comparable -- the exe never hits the absorb branch).
        if side == 'ours' and raw[0] in nodes:
            return 0, None
        return 0, [mm._norm(raw[0])]

    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': del_action})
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
    # inline_ok: ours inlines the base ??1CProjectile (with the member
    # list dtors inlined too) into the compiled subclass dtor -- proven
    # above -- so these stub events are one-sided (exe out-of-line inside
    # the base); the real teardown stores stay compared via the write log.
    m.add_stub({'name': 'CObList::~CObList', 'kind': 'code',
                'addr': addrs['dtor_lst_orig' if side == 'orig'
                               else 'dtor_lst_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    if side == 'ours':
        # inline_ok: ours-only template CList<void*> member dtor stub --
        # the compiled ??1CProjectile84E030 inlines it, so the event is
        # one-sided; its stores stay compared via the write log.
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
    # SHARED vstub (both sides, no 'side' key): the deleting-dtor vcall
    # target planted in the effect stand-in's vtable slot 0.  thiscall,
    # nargs 1 records [effobj token, '0x00000001'] (receiver + pushed
    # flag), pop 4 (callee cleans), ret 0.
    m.add_stub({'name': 'CGameEffect::~CGameEffect', 'kind': 'code',
                'addr': EFFDTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-both-null': dict(anim=False, shadow=False, swap=False),
    'set2-anim-only': dict(anim=True, shadow=False, swap=False),
    'set3-shadow-only': dict(anim=False, shadow=True, swap=False),
    'set4-both': dict(anim=True, shadow=True, swap=False),
    'set5-both-swapped': dict(anim=True, shadow=True, swap=True),
    'set6-effect-one': dict(anim=False, shadow=False, swap=False, eff='one'),
    'set7-effect-two': dict(anim=False, shadow=False, swap=False, eff='two'),
    'set8-effect-nullfirst': dict(anim=False, shadow=False, swap=False,
                                  eff='nullfirst'),
}

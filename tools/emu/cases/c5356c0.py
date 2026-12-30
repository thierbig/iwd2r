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

Ours (iwd2r.map, build of 2026-12-29): ??1CProjectile84E940@@UAE@XZ
0x70dfd0 -> stamp 0xd33e28, ??1CString (ILT 0x4258f1) on m_sAnimation at
this+0x330, ??1CVidBitmap (ILT 0x422377) on m_palette at this+0x26c,
??1CVidCell (ILT 0x403c5b) on m_animation at this+0x192, jmp 0x4214ae ->
??1CProjectile@@UAE@XZ 0x6f5ae0 (effect walk from [this+0x82], the same
12-byte nodes {next, prev, data} and the same `push 1; call [eax]`; then
every node freed inline by operator delete (ILT 0x405588, 12 bytes) and
head/tail/count zeroed; ??1CString on this+0x17e; ??1CSound 0x4101ae on
this+0xee; stamp 0xd15fe8 on the list object; a second, empty free loop;
stamp 0xd15fd4; jmp 0x407cb1 -> ??1CGameObject, which ends in
RemoveFromArea and the inlined ~CAIObjectType tail).  Every member offset
and the call order are the exe's.

Stub plan: CString dtor compared with arg_masks [0] (covers the exe's
THREE sites - m_sAnimation 0x32c, m_sVisualEffect 0x17e and the inlined
~CAIObjectType tail 0x20 - via one hook, matching ours site-for-site);
CVidBitmap/CVidCell/CSound/CObList dtors compared with arg_masks [0];
RemoveFromArea compared unmasked (ecx = this); exe-only
CObList::RemoveAll inline_ok with an action that does its five zero
stores; ours-only operator delete(ptr, 12) inline_ok; the walk's vcall
goes to a shared vstub (thiscall, the callee pops the flag), receiver
compared, so the record shows which object each round deleted.  All
vtable stamps zap under vptr_norm; ours stamps the list object twice
(0xd15fe8/0xd15fd4, the inlined CObList dtor) and walks/frees once more
over the empty list, so the write-seq lane differs and the expected
verdict is EQUAL(state).

Second read (2026-12-29): whole listing against src/CProjectile84E940.cpp
(empty body), src/CProjectile.cpp ~CProjectile (the walk + RemoveAll) and
our compiled chain - same, store for store, call for call.  The effect
list has the exe's layout again (the old compat-CList lane with the list
at this+0x8c is gone), so the WALK is exercised now: set3 one node,
set4 three with a NULL payload in the middle, set5 five (a payload
deleted twice, a trailing NULL), set6 the same as set4 over filled
members.  set2 fills the embedded members with 0xAA to show nothing
downstream reads their contents.  NOT TESTED: the bodies behind the
stubs (the five member destructors, RemoveFromArea, the effect's scalar
deleting destructor, CObList::RemoveAll's block free 0x7fb7c8, ours'
operator delete) and the SEH unwind path; a NULL payload is the only
branch inside the walk.

MEASURED: python3 tools/oracle.py emu 0x5356C0 --build -> 6/6 sets
EQUAL(state), 14/14 blocks (11/14 before set3-6; the walk's three
leaders 0x535729/0x535734/0x53573a were never reached).  set5 verbose:
calls 11/11 (CString x3, CVidBitmap, CVidCell, four scalar deleting
dtor calls A B A C with flag 1, RemoveAll inline-ok, CSound, CObList
inline-ok, RemoveFromArea), ours adds five inline-ok operator delete
calls of 12 bytes; writes 42/52.
"""
import struct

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
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp['fill']:
        m.set_this(0x100, b'\xaa' * (CASE['this_size'] - 0x100))

    # The effect list at this+0x7E (CPtrList: vptr +0, head +4, tail +8,
    # count +0xC; MFC nodes {next, prev, data}, 12 bytes).  Same offsets and
    # node layout on both sides (second read 2026-12-29: the old compat
    # CList lane is gone, ours walks [this+0x82] exactly like the exe).
    # Every listed object carries one fake vtable whose slot 0 is the
    # shared scalar-deleting-destructor vstub, so each round of the walk
    # records WHICH object it deleted.
    p = struct.pack
    vdtor = STUB_PAGE + 0x100
    vt = blk_alloc(4)
    m.uc.mem_write(vt, p('<I', vdtor))
    objs = {k: blk_alloc(8) for k in 'ABC'}
    for o in objs.values():
        m.uc.mem_write(o, p('<I', vt))
    nodes = []
    for name in inp['list']:
        node = blk_alloc(12)
        m.uc.mem_write(node, p('<III', 0, 0, objs[name] if name else 0))
        nodes.append(node)
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, p('<II', nodes[i + 1] if i + 1 < len(nodes) else 0,
                               nodes[i - 1] if i else 0))
    if nodes:
        m.set_this(0x82, p('<III', nodes[0], nodes[-1], len(nodes)))

    if nodes:
        m.add_stub({'name': 'CGameEffect scalar deleting destructor',
                    'kind': 'code', 'addr': vdtor, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None],
                    'default': {'ret': 0}})
        if side == 'ours':
            # ours frees every node inline where the exe calls RemoveAll
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': addrs['opdel_ours'], 'conv': 'cdecl',
                        'nargs': 2, 'pop': 0, 'arg_masks': [None, 0xFF],
                        'inline_ok': True, 'action': 'free'})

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
        # the real RemoveAll (0x7fb278) zeroes count, m_pNodeFree, tail,
        # head, frees the node blocks and zeroes m_pBlocks (list object
        # offsets 0xC/0x10/8/4/0x14); ours does the head/tail/count stores
        # inline and has no pool
        def rmall(mm, raw):
            for off in (4, 8, 0xC, 0x10, 0x14):
                mm.uc.mem_write(raw[0] + off, b'\0' * 4)
                mm._rec_write_bytes(raw[0] + off, b'\0' * 4)
            return 0, None
        m.add_stub({'name': 'CObList::RemoveAll', 'kind': 'code',
                    'addr': addrs['rmall_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True, 'action': rmall})
    return m


SETS = {
    'set1-zeroed': dict(fill=False, list=[]),
    'set2-filled': dict(fill=True, list=[]),
    # second read 2026-12-29: the effect-list walk, list of node payloads
    'set3-one-effect': dict(fill=False, list=['A']),
    'set4-walk-three': dict(fill=False, list=['A', None, 'B']),
    'set5-walk-five': dict(fill=False, list=['A', 'B', 'A', None, 'C']),
    'set6-walk-filled': dict(fill=True, list=['A', None, 'B']),
}

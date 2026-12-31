"""0x52CE30 CProjectileExploding::~CProjectileExploding() -- generated teardown.

Exe (docs/evidence/52CE30.md): the compiler-generated complete dtor runs the
whole chain in one body -- ~CVidCell on the embedded m_explodeCell2 (0x3D8)
and m_explodeCell1 (0x2FA), ~CString(0x2B4), stamp the CProjectileBAM vtable
0x84D9C4, null-guarded ~CVidCell + operator delete on the heap m_animation
(0x192) / m_shadow (0x196), ~CVidBitmap, ~CVidPalette, stamp the CProjectile
vtable 0x84D7B8, inlined m_effectList walk at +0x7E (payload = node+8,
dispatch payload vtable slot 0 with flag 1 -- the deleting dtor), real
CObList_RemoveAll 0x7FB278, ~CString(0x17E), ~CSound, real CObList_Destruct
0x7FB298, stamp the CGameObject vtable 0x8486B0, real CGameObject::
RemoveFromArea 0x4C7F60, ~CString(0x20).

Ours (src/CProjectile.cpp, ported empty-body dtor) splits the same order
across the generated base chain -- verified by disassembly of the ours
build: ??1CProjectileExploding 0x6bb880 (stamp derived vtable, ~CVidCell
0x3D8/0x2FA, ~CString 0x2B4, jmp ??1CProjectileBAM 0x6db940: stamp,
null-guarded ~CVidCell + push 0xDA sized delete on 0x192/0x196, ~CVidBitmap
0x1E2, ~CVidPalette 0x19A, jmp ??1CProjectile 0x6bb4b0: stamp, the same
inlined walk (payload [node+8], slot 0, flag 1), inline node free via sized
delete + list zeroing, ~CString 0x17E, ~CSound 0xEE, inline embedded-list
vtable stamps, jmp ??1CGameObject 0x5956d0: stamp, real RemoveFromArea
0x5960e0, ~CString 0x20).

The evidence note claimed no case was possible ("an emulation would stub the
entire member/base dtor chain"); instead this case stubs only the LEAF
member dtors under identical names on both sides and runs both generated
chains live, so the strict call records prove the teardown order and count
(stub-visible sequence is identical: ~CVidCell x4 / ~CString x3 / bitmap /
palette / sound / RemoveFromArea / one deleting-dtor per list node) and the
final state proves the member/list stores.  The remaining shape difference
is allocator strategy only: the exe frees nodes inside real
CObList_RemoveAll/CObList_Destruct calls while ours inlines the node free +
vtable stamps -- operator delete is inline_ok on both sides and the
EQUAL(state) verdict covers it (c52a1a0 / Task-152 precedent, same teardown
pair).  The payload deleting dtor is a strict per-side hook (exe nop-pad
trampoline 0x52A47E / ours real ??_ECGameEffect@@UAEPAXI@Z) planted in the
payload vtable slot 0 -- row-5 lesson: never pin an unrelated exe virtual
into a slot.

Sets cover: fully-empty teardown (guards closed, list empty), heap
m_animation only (one null guard open), and everything live (both heap
CVidCells + a two-node effect list).

Second read (listing 0x52CE30-0x52CF4C against the source): same.  The two
embedded cells, the string, the stamp 0x84D9C4, each heap cell guarded on
its own, the bitmap, the palette, the stamp 0x84D7B8, the walk of the
effect list (the next node read before the deleting call of the payload,
a NULL payload skipped), then RemoveAll and the rest.  New sets: the shadow
guard alone, lists of one and five nodes, a node without an effect in the
middle and at the end.  8 sets EQUAL, 24 of 24 blocks.  Not tested: the
bodies of the member destructors and of RemoveFromArea; the freeing of the
list nodes (the exe's RemoveAll frees nothing here, ours inlines the free).
"""

import struct

CASE = {
    'name': 'CProjectileExploding::~CProjectileExploding()',
    'short': 'CProjectileExploding::~CProjectileExploding',
    'exe': 0x52CE30,
    'ours': ('map', '??1CProjectileExploding@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
    'this_size': 0x4B2,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'vc_orig': 0x7AD0F0,
        'vc_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'cs_orig': 0x7FCC1A,
        'cs_ours': ('map', '??1CString@@QAE@XZ'),
        'vb_orig': 0x7B2DB0,
        'vb_ours': ('map', '??1CVidBitmap@@QAE@XZ'),
        'vp_orig': 0x7BEEE0,
        'vp_ours': ('map', '??1CVidPalette@@QAE@XZ'),
        'snd_orig': 0x7A8E20,
        'snd_ours': ('map', '??1CSound@@UAE@XZ'),
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'gdtor_orig': 0x52A47E,
        'gdtor_ours': ('map', '??_ECGameEffect@@UAEPAXI@Z'),
        'opdel_orig': 0x7FC984,
        'opdel1_ours': ('map', '??3@YAXPAXI@Z'),
        'opdel2_ours': ('map', '??3@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # our_end only ever ENLARGES a block (c4022b0 pattern)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    anim = blk_alloc(0xDA) if inp['anim'] else 0
    shad = blk_alloc(0xDA) if inp['shad'] else 0
    nodes = [blk_alloc(12) for _ in range(inp['nodes'])]
    eff = blk_alloc(0x20) if nodes else 0
    vt = blk_alloc(4) if nodes else 0

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    gdtor = addrs['gdtor_orig'] if side == 'orig' else addrs['gdtor_ours']
    if nodes:
        m.uc.mem_write(vt, struct.pack('<I', gdtor))
        m.uc.mem_write(eff, struct.pack('<I', vt))
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        # a node may carry no effect: the walk must step over it
        pay = 0 if i == inp.get('nullpay', -1) else eff
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, pay))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    # CObList at +0x7E: vptr, head, tail, count (+5 dwords of padding the
    # exe's real RemoveAll/Destruct touch on the orig side)
    m.uc.mem_write(this + 0x7E, struct.pack('<7I', 0, head, tail,
                                            len(nodes), 0, 0, 10))
    if anim:
        m.uc.mem_write(this + 0x192, struct.pack('<I', anim))
    if shad:
        m.uc.mem_write(this + 0x196, struct.pack('<I', shad))

    # the planted pointers/list ARE the initial state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # strict, compared leaf member dtors (identical names both sides)
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                      'addr': addrs['vc_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                      'addr': addrs['cs_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidBitmap::~CVidBitmap', 'kind': 'code',
                      'addr': addrs['vb_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                      'addr': addrs['vp_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                      'addr': addrs['snd_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                      'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameEffect::~CGameEffect (deleting)',
                      'kind': 'code', 'addr': gdtor, 'conv': 'thiscall',
                      'nargs': 1, 'pop': 4, 'arg_masks': [0xFFFFFFFF],
                      'default': {'ret': 0}})

    # inline_ok plumbing: operator delete (exe unsized cdecl; ours sized
    # ??3@YAXPAXI@Z cdecl caller-balanced + unsized ??3@YAXPAX@Z).  Counts
    # differ by design (ours inlines the node free; the exe's MFC
    # RemoveAll frees nothing).
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                      'addr': addrs['opdel_orig'],
                      'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                      'arg_masks': [0], 'action': 'free', 'inline_ok': True}
                     if side == 'orig' else
                     {'name': 'operator delete', 'kind': 'code',
                      'addr': addrs['opdel1_ours'], 'conv': 'cdecl',
                      'nargs': 2, 'pop': 0, 'arg_masks': [0, 0xFF],
                      'action': 'free', 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'operator delete (unsized)', 'kind': 'code',
                          'addr': addrs['opdel2_ours'], 'conv': 'cdecl',
                          'nargs': 1, 'pop': 0, 'arg_masks': [0],
                          'action': 'free', 'inline_ok': True})
    return m


SETS = {
    # guards closed (no heap CVidCells), empty effect list
    'empty': dict(anim=0, shad=0, nodes=0),
    # m_animation live -> ~CVidCell + delete on the heap block
    'heap-anim': dict(anim=1, shad=0, nodes=0),
    # both heap CVidCells + a two-node effect list (walk + frees live)
    'full': dict(anim=1, shad=1, nodes=2),
    # second read: the other guard alone, the list of one and of five, a
    # node without an effect in the middle and at both ends
    'heap-shadow': dict(anim=0, shad=1, nodes=0),
    'one-node': dict(anim=0, shad=0, nodes=1),
    'five-nodes': dict(anim=1, shad=1, nodes=5),
    'null-middle': dict(anim=1, shad=0, nodes=3, nullpay=1),
    'null-ends': dict(anim=0, shad=1, nodes=4, nullpay=3),
}

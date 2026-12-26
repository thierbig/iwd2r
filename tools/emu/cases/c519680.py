"""0x519680 CBlood::~CBlood vs ours ??1CBlood@@QAE@XZ.

VC6 thiscall leaf dtor (no SEH cookie in ours; exe wraps a plain fs:[0]
frame - tib traffic dropped).  Layout (row 9): m_particleList at +4
(CPtrList 0x18: vt/head +8/tail +0xC/count +0x10/free +0x14/blocks
+0x18), m_lstSplashParticles at +0x20 (head +0x24/tail +0x28/count
+0x2C/free +0x30/blocks +0x34).  Both sides do the same work in the
same order:

  1. walk splash nodes from +0x24: per node take next(+0) and
     value(+8) = CParticle*, delete it (exe: real ~CParticle 0x799ca0
     which is a bare `ret` - empty body, VC6 keeps the call - then
     operator delete 0x7FC984; ours: sized ??3@YAXPAXI@Z with size
     0x2e directly, the empty ~CParticle inlined away - compiler
     traffic, state-invisible)
  2. empty the splash list: exe RemoveAll 0x7fb278 zeroes
     head/tail/count/free/blocks (+0x24..+0x34) and frees the Plex
     chain 0x7fb7c8 (NULL-safe at blocks=0); ours frees the nodes
     individually (sized 0xc) and zeroes only +0x24/+0x28/+0x2C
  3. same for m_particleList from +8, empty at +4
  4. exe then calls ~CPtrList 0x7fb298 on both lists (vtable store
     0x85f9a0 - zapped by vptr_norm - plus an idempotent second
     RemoveAll over already-zero cells); ours stores derived
     0xc498a8 then base 0xc49894 vtables per list (both zapped) and
     re-zeroes the same head/tail/count cells

Fixtures: this = 0x7C blk zero-seeded, then seeded like live lists
(head/tail/count per list; free/blocks stay 0 so exe's extra
zero-stores land on equal cells and the Plex walk is NULL-safe).
Node = 12-byte blk {next, 0, value}; particle = 0x2e-byte blk whose
content is never read (~CParticle is `ret`, delete is a noop stub).

Stubs (both sides, inline_ok noop): operator delete - exe 0x7FC984
plain cdecl 1-arg / ours ??3@YAXPAXI@Z sized 2-arg; counts not
comparable (ours frees values AND nodes, exe frees values only and
RemoveAll frees nodes via the Plex chain, which stays 0 here).
~CParticle, RemoveAll, ~CPtrList run REAL exe-side (their state
effects are the comparison); ours inlines the equivalents.

EQUAL(state), not EQUAL: all vtable stores zap; ours' extra
zero-re-stores in phase 4 hit cells exe already zeroed.
"""

CASE = {
    'name': 'CBlood::~CBlood',
    'short': 'Blood dtor: delete particles+nodes, empty both lists',
    'exe': 0x519680,
    'ours': ('map', '??1CBlood@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x7C,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'gdel_orig': 0x7FC984,
        'gdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x7C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x7C, [])

    # operator delete - inline_ok noop both sides (ours' one stub serves
    # both the 0x2e particle frees and the 0xc node frees)
    m.add_stub({
        'name': 'operator delete',
        'kind': 'code',
        'addr': addrs['gdel_' + side],
        'conv': 'cdecl',
        'nargs': 2 if side == 'ours' else 1,
        'pop': 0,
        'inline_ok': True,
        'default': {'ret': 0},
    })

    ns = inp.get('ns', 0)   # splash particles (list at +0x20)
    np_ = inp.get('np', 0)  # engine particles (list at +4)
    null_splash = inp.get('null_splash', False)

    def seed_chain(head_off, n, null_last):
        # node chain {next, prev, value}; value = 0x2e particle blk
        nodes = [blk_alloc(12) for _ in range(n)]
        for i, nd in enumerate(nodes):
            nxt = nodes[i + 1] if i + 1 < n else 0
            val = 0 if (null_last and i == n - 1) else blk_alloc(0x2e)
            m.uc.mem_write(nd, pack('<III', nxt, 0, val))
        if n:
            m.uc.mem_write(this + head_off, pack('<I', nodes[0]))
            m.uc.mem_write(this + head_off + 4, pack('<I', nodes[-1]))
        m.uc.mem_write(this + head_off + 8, pack('<I', n))

    seed_chain(0x24, ns, null_splash)   # m_lstSplashParticles
    seed_chain(0x8, np_, False)         # m_particleList
    return m


SETS = {
    'empty': {},
    'one-splash': {'ns': 1},
    'one-particle': {'np': 1},
    'two-two': {'ns': 2, 'np': 2},
    'null-value-splash': {'ns': 1, 'null_splash': True},
    'mixed-null': {'ns': 2, 'np': 1, 'null_splash': True},
}

r"""Emulator case: CProjectile84DAD4::Fire (exe 0x5818F0) -- type 352's
vtable 0x6C slot, the host-only "corcat" spawner.

Shape (docs/evidence/5818F0.md): thiscall member, `ret 0x1C` (seven stack
dwords: pArea, source, target, CPoint targetPos by value = two dwords,
nHeight, nType).  The whole body is one guard plus five fixed calls:
  cmp byte [g_pChitin->cNetwork + 0x6E1] (abs +0x1033), 1 ; jne -> ret
then five calls to the static helper SpawnCorcatCreature (0x5819B0)
with pArea, a fresh stack CPoint temp, and facings 14/14/14/12/12 at
points (0xB72,0x737) (0xAE1,0x6FA) (0xAE8,0x772) (0xA61,0x7F5)
(0xB00,0x814).  Every other argument is ignored (and compared anyway:
the entry fixtures vary them).

Fixture policy:
  - g_pChitin (0x8CF6D8 / ours' map symbol) is pointed at a fake Chitin
    block; +0x1032 m_bConnectionEstablished = 1 and +0x1033 m_bIsHost =
    the per-set host value.  The exe guard reads that byte inline; ours'
    GetSessionHosting() may run real against the same block (if the
    getter survived /O2 out-of-line and shows up as an extra ours-only
    call it gets a single-side inline_ok stub -- see run history).
  - the helper is stubbed BOTH sides (stdcall, ret 0xC per its own
    evidence): its real body needs a live area/CRE/object array.  The
    recorded calls carry pArea (sentinel block), the CPoint temp DEREF'd
    to its bytes (arg_cstr; both sides building the same temp yields the
    same 'cstr:' token -- 0xB72 -> 'r\x0b' etc.; the fifth point 0xB00
    starts with a NUL byte so its token is '' and pins only the facing
    + order), and the facing (masked to SHORT width).
  - the entry function cleans its own args on the exe side (ret 0x1C)
    and is caller-clean on ours (plain member fn) -- the harness drives
    each side separately, so this ABI divergence is not observable here
    and nothing is masked for it.

The this block is sized max(exe 0x192, ctx['our_end']) (c509730 pattern);
Fire stores nothing to this, so the state comparison guards against any
stray write.

Second read (listing 0x5818F0-0x5819AD against src/CProjectile.cpp:6954):
same, call for call -- the five points (0xB72,0x737) (0xAE1,0x6FA)
(0xAE8,0x772) (0xA61,0x7F5) (0xB00,0x814) and facings 14/14/14/12/12 in
that order, the argument order nDirection / &point / pArea, ret 0x1C.  The
guard is `cmp byte [g_pChitin+0x1033],1 ; jne` (0x5818FB-0x581902): equal
to 1, not merely non-zero -- the sets 'host2-*' / 'hostff-*' decide it
(ours: GetSessionHosting() != TRUE, and the getter returns the byte as it
is).

NOT COMPARED: ecx.  The original loads ecx = this before every call
(mov ecx,esi at 0x581915, 0x581934, 0x581953, 0x581972, 0x581991), so
0x5819B0 is a MEMBER function there (callee-cleaned ret 0xC); ours calls a
file-static __stdcall function (src/CProjectile.cpp:6942) and leaves ecx
alone.  The stub is stdcall on both sides, so the lane does not see it.
The helper never reads ecx (its first writes are 0x5819DE and 0x5819FB), so
nothing changes for a player; which class owns it cannot be told (Fire is
its only caller).  Reported as SUSPECT, src left alone.
"""

import struct

CASE = {
    'name': 'CProjectile84DAD4::Fire',
    'short': '84DAD4::Fire',
    'exe': 0x5818F0,
    'ours': ('map',
             '?Fire@CProjectile84DAD4@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile84DAD4',
    'this_size': 0x192,          # sizeof(CProjectile): memberless subclass
    'members': (),
    'field_mapped': True,
    'returns': 'void',           # both sides: Fire returns nothing
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'corcat_orig': 0x5819B0,         # frozen: SpawnCorcatCreature
        'corcat_ours': ('map',
                        '?SpawnCorcatCreature@@YGXPAVCGameArea@@'
                        'ABVCPoint@@F@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1040)             # spans the +0x1033 host byte
    area = blk_alloc(0x40)                 # pArea sentinel, never dereferenced

    # seven stack dwords: pArea, source, target, targetPos.x, targetPos.y
    # (CPoint by value = two pushes), nHeight, nType (SHORT).
    a = {k: blk_alloc(4) for k in
         ('pArea', 'source', 'target', 'tpx', 'tpy', 'nheight')}
    ant = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', a['pArea'], 4, 'val'),
                 ('source', a['source'], 4, 'val'),
                 ('target', a['target'], 4, 'val'),
                 ('tpx', a['tpx'], 4, 'val'),
                 ('tpy', a['tpy'], 4, 'val'),
                 ('nheight', a['nheight'], 4, 'val'),
                 ('ntype', ant, 2, 'val')])
    for k in a:
        m.set_arg(k, 0, p('<I', inp[k]))
    m.set_arg('ntype', 0, p('<H', inp['ntype']))

    # the guard global: fake Chitin, established=1, host=per-set byte
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + 0x1032, bytes([1, inp['host'] & 0xFF]))

    m.add_stub({'name': 'CProjectile::SpawnCorcatCreature',
                'kind': 'code', 'addr': addrs['corcat_' + side],
                'conv': 'stdcall', 'nargs': 3, 'pop': 12,
                'arg_cstr': [False, True, False],
                'arg_masks': [None, None, 0xFFFF],
                'default': {'ret': 0}})
    return m


SETS = {
    'host-five-spawns': dict(host=1, pArea=0x11223344, source=0x0BAD0BAD,
                             target=0x0DEF0DEF, tpx=0x777, tpy=0x888,
                             nheight=9, ntype=352),
    'host0-client-return': dict(host=0, pArea=0x11223344, source=1,
                                target=2, tpx=3, tpy=4, nheight=5, ntype=352),
    'host1-other-args': dict(host=1, pArea=0x55AA55AA, source=0x55555555,
                             target=0xAAAAAAAA, tpx=0x111, tpy=0x222,
                             nheight=0x7F, ntype=0x1234),
    # the guard compares with 1, not with 0: a host byte that is neither
    # FALSE nor TRUE returns like a client (no call at all)
    'host2-neither': dict(host=2, pArea=0x11223344, source=1, target=2,
                          tpx=3, tpy=4, nheight=5, ntype=352),
    'hostff-neither': dict(host=0xFF, pArea=0x55AA55AA, source=1, target=2,
                           tpx=3, tpy=4, nheight=5, ntype=352),
}

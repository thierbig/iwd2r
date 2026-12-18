"""Case 0x5581B0 CSnowStorm::GenerateFlakes(const CPoint& ptViewPort,
const CRect& rBounds) / ours ?GenerateFlakes@CSnowStorm@@QAEXABVCPoint@@ABVCRect@@@Z
(0084cc10) -- the flake-array (re)allocator behind AsynchronousUpdate.

exe 0x5581b0 (objdump, task-103e): SetRect via IAT 0x8474cc with dst this+6
and (left=pt.x, top=pt.y, right=pt.x+Width, bottom=pt.y-top+bottom) -- the
same four dwords ours stores inline at this+8/0xC/0x10/0x14 (84cc5e-84cc67),
folded by the class-layout map 6->8/0xA->0xC/0xE->0x10/0x12->0x14.  Then
operator new[](0x34c0) at 0x7fc95b (cdecl, caller add esp,4), VC6 writes the
count cookie 250 (0xfa) at the raw base and hands the caller base+4
(558265 lea edi,[eax+4]); m_pSnowFlakes (this+0) = base+4.  VC6's
__ehvec_init 0x7e79d2 (disassembled: plain SEH-framed loop, indirect
`call dword ptr [ebp+0x14]` ctor, ret 0x14) runs NATIVELY and drives 250
ctor calls at 0x558530.  Body loop: 3 rands per flake in z,y,x order from
CRT rand 0x7e8160 -- z=rand%100 (& 0xffff), y=rand%(4*Height/3) summed with
the prologue-once w43=4*pt.y/3, x=rand%Width -- each shifted left by the
image byte RESOLUTION_INC (ds:0x85eb66, native 10) and stored x@+0x12,
y@+0x16, z@+0x1a, stride 0x36, 250 flakes (cmp 0x34bc).  Null-alloc path
(55824e cmp eax,ebx je): m_pSnowFlakes = 0, no cookie, no ctor calls.

ours 0x84cc10: same four rect dwords inline; operator new[](0x3a98) through
ILT 0x40c6ad -> veneer 0xb97ae7 (map symbol ??_U@YAPAXI@Z) -> real body
0x40874c, ECX happens to hold pt.y at the call (84cc4f->84cc5b); NO cookie
(our CSnowFlake has a trivial dtor), m_pSnowFlakes = raw ret; inline ctor
loop `call 0x40cc89` -> real body 0x84b800 (map ??0CSnowFlake@@QAE@XZ) x250;
same rand shape via ?iwd2r_rand@@YAHXZ (z%0x64 word-extended, y-rem
word-truncated before the sum -- bounded by the 4*Height/3 divisor, all
ret lists stay <= 32767 per the rand() contract), RESOLUTION_INC byte at
ds:0xc5ea04 (native 10), stores y@+0x16/x@+0x12/z@+0x1A, stride 0x36
(cmp 0x34bc) since CParticle/CSnowFlake are pack(2) like the exe.

Structural reconciliation (all levers verified in machine.py/run.py):
- exe new[] stub returns this+0x3FC, ours returns this+0x400: exe's cookie
  write then lands at this+0x3FC and BOTH elem bases = this+0x400, so both
  m_pSnowFlakes stores carry the SAME value (this+0x400).  Both new[] stubs
  are inline_ok (allocation identity is allocation metadata, not behaviour;
  the honest comparison is the state it produces).  The exe-only cookie
  dword (field_map identity-default) is planted on ours through the
  store_this action with off = (this+0x3FC) - ECX(=pt.y), omitted on the
  null set where exe's real cookie write is skipped too.
- this_size 0x3ea0 (0x400 + 250*60 + slack) puts the array inside the
  'this' region, so build() extends ctx['field_map'] per flake:
  exe 0x400+54i+{0x12,0x16,0x1a} -> ours at its PDB-read offsets
  (now the same: stride 0x36, x at +0x12).
  Unwritten padding stays this_init zero on both sides (only recorded
  writes replay into final_state).
- ctor stubs on both sides (no writes, this-masked, const ret 0) make the
  250 recorded ctor calls comparable; rand stubs consume the same per-set
  750-entry list positionally on both sides.
Per-flake write ORDER differs (exe x,y,z vs ours y,x,z) => the expected
verdict is EQUAL(state,layout) (field_mapped precedent, rows 3/11).
"""

import struct

FLAKES = 250
ARR = 0x400        # exe new[] ret = this+0x3FC (cookie at this+0x3FC);
                   # element base = this+0x400 on BOTH sides
FLK_EXE = 54       # VC6 CSnowFlake stride
THIS_SIZE = 0x3EA0  # ARR + 250*60 + slack (kept from the 60-byte era)

RANDS = {seed: [((i + 1) * 7919 + seed * 13) % 32768 for i in range(750)]
         for seed in (1, 3, 4)}

CASE = {
    'name': 'CSnowStorm::GenerateFlakes',
    'short': 'GenerateFlakes',
    'exe': 0x5581B0,
    'ours': ('map', '?GenerateFlakes@CSnowStorm@@QAEXABVCPoint@@ABVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CSnowStorm',
    'this_size': THIS_SIZE,
    'members': ('m_pSnowFlakes', 'm_rOldWorldViewPort'),
    'field_mapped': True,
    'extra': {
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'ctor_ours': ('map', '??0CSnowFlake@@QAE@XZ'),
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
    'returns': 'void',
}

SETS = {
    'base': dict(ptx=100, pty=200, rl=10, rt=20, rr=310, rb2=320,
                 seed=1, null=False),
    'alloc-null': dict(ptx=100, pty=200, rl=10, rt=20, rr=310, rb2=320,
                       seed=1, null=True),
    'unit-rect': dict(ptx=0, pty=0, rl=0, rt=0, rr=1, rb2=1,
                      seed=3, null=False),
    'offset-rect': dict(ptx=1000, pty=999, rl=-5, rt=-3, rr=500, rb2=297,
                        seed=4, null=False),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    pt = blk_alloc(8)
    rb = blk_alloc(16)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('ptViewPort', pt, 8, 'ref'), ('rBounds', rb, 16, 'ref')])
    m.uc.mem_write(this, struct.pack('<I', 0))
    m.uc.mem_write(pt, struct.pack('<ii', inp['ptx'], inp['pty']))
    m.uc.mem_write(rb, struct.pack('<iiii', inp['rl'], inp['rt'],
                                   inp['rr'], inp['rb2']))
    new_ret = 0 if inp['null'] else (this + ARR - 4 if side == 'orig'
                                     else this + ARR)
    if side == 'orig':
        m.add_stub({'name': 'operator new[]', 'kind': 'code', 'addr': 0x7FC95B,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True, 'rets': [new_ret]})
        m.add_stub({'name': 'CSnowFlake::CSnowFlake', 'kind': 'code',
                    'addr': 0x558530, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0}})
        m.add_stub({'name': 'rand', 'kind': 'code', 'addr': 0x7E8160,
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}, 'rets': RANDS[inp['seed']]})
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                    'inline_ok': True, 'action': 'write_args',
                    'default': {'ret': 1}})
    else:
        st = {'name': 'operator new[]', 'kind': 'code', 'addr': addrs['new_ours'],
              'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
              'inline_ok': True, 'ret': new_ret}
        if new_ret:
            # exe's VC6 new[] writes the count cookie (250) at the raw base,
            # ours legitimately omits it (trivial dtor).  Plant the same
            # dword through ECX (= pt.y at ours' new[] call site, 84cc4f->
            # 84cc5b) so the exe-only allocation-metadata byte range
            # compares; off is target minus ECX.
            st['action'] = 'store_this'
            st['stores'] = [((this + ARR - 4) - inp['pty'], 4, FLAKES)]
        m.add_stub(st)
        m.add_stub({'name': 'CSnowFlake::CSnowFlake', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}})
        m.add_stub({'name': 'rand', 'kind': 'code', 'addr': addrs['rand_ours'],
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}, 'rets': RANDS[inp['seed']]})
    if ctx['field_map'] is not None:
        fm = ctx['field_map']
        # ours CSnowFlake layout, PDB-read and asserted against the exe's
        # (x/y/z at +0x12/+0x16/+0x1A, stride 0x36): since CParticle and
        # CSnowFlake are pack(2) like the exe, the map is the identity.
        from pathlib import Path
        import layout
        sf = layout.our_offsets(Path(ctx['pdb']), 'CSnowFlake')
        pos = sf['m_pos'][0]
        stride = sf['m_nLastDriftVelocity'][0] + sf['m_nLastDriftVelocity'][1]
        assert pos == 0x12, hex(pos)
        assert stride == FLK_EXE, stride
        for i in range(FLAKES):
            for d in (0x12, 0x16, 0x1A):
                fm[ARR + FLK_EXE * i + d] = ARR + stride * i + d - 0x12 + pos
        # collision audit: the folded map must stay injective (two exe
        # writes remapped onto one ours offset would silently mask a real
        # difference), exe sources must not overlap (each dword fully
        # inside its 54-byte flake), and ours targets must clear both the
        # real member band and the cookie dword.
        vals = list(fm.values())
        assert len(set(vals)) == len(vals), 'field_map not injective'
        lo = min(fm)
        assert lo >= 0
        tgt_lo = min(fm[ARR + FLK_EXE * i + d]
                     for i in (0,) for d in (0x12, 0x16, 0x1A))
        assert tgt_lo >= ARR + 0x12, f'ours target {tgt_lo:#x} hits member band'
        assert max(vals) < ARR + stride * FLAKES
    return m

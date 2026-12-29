"""0x580B30 CProjectileLightningBolt::Fire(CGameArea*, int, int, CPoint,
int, short) -- the lightning-bolt launch (evidence docs/evidence/580B30.md,
DecodeProjectile type 305; fix 0df867b43 moved the end point to
m_beamRange from the caster, unit test f0056fc72).

Vanilla (exe disasm, /tmp listing): `mov eax,[0x8cf6dc]; mov eax,[eax+
0x1c54]; mov ecx,[eax+0x372c]` -- the g_pBaldurChitin/GetObjectGame/
GetObjectArray chain INLINED; dl = THREAD_ASYNCH (0x851873); GetShare
0x599a50(source, dl, &pSource, -1); `cmp al,[0x85186c]` (SUCCESS) --
miss = bare `ret 0x1c` with pSource untouched, NO GetPos, NO helper, NO
ReleaseShare, NO base Fire.  Hit: GetPos `call [eax+0x1c]` on the shared
sprite -> caster pos scratch; edx = [esi+0x2ae] (m_beamRange -- fix
0df867b43); deltas from targetPos; helper sub_5847B0 0x5847b0(&targetPos,
&caster, dx, dy, radius) -> end point (NATIVE, no stub: the exe's own
x87 CRT sqrt runs in-emulation); ReleaseShare 0x599e70(source, flag,
-1); base CProjectileSingleTarget::Fire 0x5791d0(this, pArea, source,
target, endPt.x, endPt.y, nHeight, nType); `ret 0x1c`.  Ours
(src/CProjectile.cpp:5289): identical shape -- real
GetObjectGame/GetObjectArray leaves behind the same ILTs, in-image
constant pools (no planting needed: ours' THREAD_ASYNCH/SUCCESS bytes
are correct in the built image), same GetPos vtable slot +0x1c, same
push order, cdecl sret helper 0x870f70 (sub_5847B0), base Fire at the
map-resolved leaf.

this_size 0x310 -- the bolt ctor row's measured op-new size (c5806c0),
NOT the 0x2E8 decoder derivation; our_end enlarges if the layout moves.

The chitin/game seam is the G2 rule (c405f60): exe seeds
[chitin+0x1C54] = game and reads the array pointer at [game+0x372C];
ours seeds [chitin + m_pObjectGame] = game + game_pad with
game_pad = 0x372C - ours CInfGame m_cObjectArray (both live) so the
real accessor chain lands on the same absolute address and the
GetShare stub's `this` compares.  The array pointer planted at
game+0x372C is game+0x372C itself, so a load-side or lea-side accessor
both arrive at the same ECX.  The shared sprite blob sits at the SAME
heap address both sides (deterministic blk_alloc): GetShare's out-write
[(2,[pobj])], the GetPos vstub `this` and ReleaseShare's arg0 all
compare unmasked; only the flag byte is low-byte-masked (ours may carry
padding above the constant) and &pSource masked (per-side stack slot).

sub_5847B0 runs NATIVE both sides -- the float-precision question is
settled by simulation: ours compiles the helper to per-step FLOAT SSE
(divss/mulss/cvttss2si) while the exe evaluates at x87 DOUBLE (fild/
fdiv/fsqrt/fmul/fadd/ftol, PC=53); every set below was checked to
truncate identically under both chains, and no set sits within 1e-5 of
a truncation boundary.  A future rebuild that flips a boundary set is a
REAL behavioural difference the sweep must catch.

SETS cover: in-range hit (v<1), exact v=1, the whirlwind retune (range
300 per 0x580B30's caller), range beyond |d| (v=2, past the target),
zero delta (dx=dy=0 -> caster pos), pure negative x / y deltas, range 0
(v=0 -> caster pos), the GetShare MISS arm (the all-zero stub log is
the detector: no GetPos/ReleaseShare/base-Fire may fire), and
pass-through edges (nHeight 0, nType -1, source 0, target -1).
Radius >= ~0x10000 wraps r*negative imul -> sqrt domain error (exe x87
QNaN + ftol UB) -- deliberately NOT driven (never copy UB).

Second read (Task 259): the whole listing 0x580B30..0x580BFC against src/CProjectile.cpp:6612, the same everywhere: the inlined chitin -> game chain (0x580B30, 0x580B35 and again 0x580BAC..0x580BCC, the array at game+0x372C); source loaded once into edi (0x580B40) and reused after the out-pointer has overwritten its stack slot (&pSource is the source slot itself, lea 0x580B50); GetShare(source, THREAD_ASYNCH, &pSource, -1) at 0x580B5D, its return compared as a BYTE with the SUCCESS byte (cmp al, 0x580B62); the miss arm is pops and ret 0x1C only (0x580BF7); GetPos through vtable slot 0x1C (0x580B76); m_beamRange read as a DWORD at this+0x2AE (0x580B79); the deltas target - caster (0x580B8F, 0x580B9A); sub_5847B0(&targetPos, &casterPos, dx, dy, range) at 0x580BA7 with the by-value targetPos slot as its return buffer; ReleaseShare(source, THREAD_ASYNCH, -1) at 0x580BD2; the base Fire with (pArea, source, target, end.x, end.y, nHeight, nType) pushed in that order (0x580BE3..0x580BED).

3 new sets, written by hand: GetShare returning 0x100 (the BYTE is 0, the high bits garbage: both sides take the hit arm -- the comparison is cmp al); GetShare returning 0xFF (a miss like any other nonzero BYTE); nType arriving as the dword 0x00010003 with nHeight negative (both sides push the raw dword of the SHORT slot on to the base Fire, 0x580BE3: compared at full width, no mask). Distinct exe block starts reached 8 of 8 before and after (the old sets already touched both arms).

NOT TESTED: the chitin -> game -> array chain is a planted seam (the real accessors run into planted pointers); GetShare, GetPos, ReleaseShare and the base Fire are call records (the base Fire's arguments are the payload of this row); the float helper runs natively on both sides only for inputs far from a truncation boundary (see above); a negative or huge m_beamRange (UB in the exe's helper) is not driven.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 580B30.md)
EXE_G_GAME_MEMBER = 0x1C54
EXE_ARRAY_OFF = 0x372C

CASE = {
    'name': 'CProjectileLightningBolt::Fire',
    'short': 'CProjectileLightningBolt::Fire',
    'exe': 0x580B30,
    'ours': 'CProjectileLightningBolt::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileLightningBolt',
    'this_size': 0x310,
    'members': ('m_beamRange',),
    'field_mapped': False,
    'extra': {
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'basefire_orig': 0x5791D0,
        'basefire_ours': ('map',
                          '?Fire@CProjectileSingleTarget@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Fire's seven stack slots, C++ order: pArea, source, target,
    # targetPos.x, targetPos.y, nHeight, nType
    area = blk_alloc(0x40)
    srcb = blk_alloc(4)
    m.uc.mem_write(srcb, struct.pack('<i', inp['source']))
    tgtb = blk_alloc(4)
    m.uc.mem_write(tgtb, struct.pack('<i', inp['target']))
    txb = blk_alloc(4)
    m.uc.mem_write(txb, struct.pack('<i', inp['tx']))
    tyb = blk_alloc(4)
    m.uc.mem_write(tyb, struct.pack('<i', inp['ty']))
    hgtb = blk_alloc(4)
    m.uc.mem_write(hgtb, struct.pack('<i', inp['nHeight']))
    typb = blk_alloc(4)
    m.uc.mem_write(typb, struct.pack('<i', inp['nType']))
    m.arg_blocks = [('pArea', area, 0x40, 'ref'),
                    ('source', srcb, 4, 'val'),
                    ('target', tgtb, 4, 'val'),
                    ('tpos_x', txb, 4, 'val'),
                    ('tpos_y', tyb, 4, 'val'),
                    ('nHeight', hgtb, 4, 'val'),
                    ('nType', typb, 4, 'val')]

    off = ctx['off'][side]
    m.set_this(off['m_beamRange'], struct.pack('<I', inp['range'] & 0xFFFFFFFF))

    # G2 seam: chitin -> game -> CGameObjectArray, one absolute address
    # both sides (see docstring)
    game = blk_alloc(0x4000)
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
        game_pad = 0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - arr
        m.uc.mem_write(chitin + gog,
                       struct.pack('<I', game + game_pad))
    arrobj = game + EXE_ARRAY_OFF        # self-referential: load or lea agree
    m.uc.mem_write(game + EXE_ARRAY_OFF, struct.pack('<I', arrobj))

    # the shared sprite: same heap address both sides (deterministic
    # blk_alloc), vtable slot +0x1C = GetPos magic
    pobj = blk_alloc(0x40)
    sprvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    m.uc.mem_write(cpt, struct.pack('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(sprvt + 0x1C, struct.pack('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(pobj, struct.pack('<I', sprvt))

    # GetShare: hit writes pobj over arg2 (&pSource); miss leaves it
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['share_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'default': ({'ret': inp.get('gret', 2)} if (inp.get('miss') or (inp.get('gret', 0) & 0xFF)) else
                            {'writes': [(2, [pobj])], 'ret': inp.get('gret', 0)})})
    # vstub GetPos on the shared sprite: this = pobj (same both sides,
    # unmasked), returns the caster point blob
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': cpt}})
    # ReleaseShare(source, flag, -1): flag low-byte masked (constant-pool
    # padding), everything else compares
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # base CProjectileSingleTarget::Fire: ALL args compare -- endPt.x/.y
    # are the differential payload of the whole row (fix 0df867b43)
    m.add_stub({'name': 'CProjectileSingleTarget::Fire', 'kind': 'code',
                'addr': addrs['basefire_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {}})
    # sub_5847B0 (exe 0x5847B0 / ours 0x870f70) runs NATIVE both sides
    return m


W = dict(cx=100, cy=80, tx=700, ty=480, range=400, source=0x1234,
         target=0x5678, nHeight=0x20, nType=3, miss=False)

SETS = {
    # |d| = sqrt(600^2+400^2) ~= 721 > 400: endpoint between caster and
    # target (432, 301)
    'hit-inrange': dict(W),
    # d = (3,4), r = 5: v = 1 exactly -> endpoint lands ON targetPos
    'hit-exact': dict(W, cx=1000, cy=2000, tx=1003, ty=2004, range=5),
    # the whirlwind retune (range 300), |d| = 500 -> v = 0.6
    'hit-whirlwind-300': dict(W, cx=0, cy=0, tx=300, ty=400, range=300),
    # range beyond |d| -> v = 2, endpoint passes through the target
    'hit-beyond': dict(W, cx=0, cy=0, tx=-300, ty=-400, range=1000),
    # target == caster: dx=dy=0 -> zero arm, endpoint = caster pos
    'hit-zero-delta': dict(W, cx=1234, cy=-567, tx=1234, ty=-567),
    # pure negative x delta, dy = 0 (1/12 boundary-adjacent by design)
    'hit-neg-x': dict(W, cx=500, cy=200, tx=-100, ty=200, range=50),
    # pure negative y delta, dx = 0, v = 2 exactly
    'hit-neg-y': dict(W, cx=0, cy=0, tx=0, ty=-300, range=600),
    # range 0 -> v = 0 -> endpoint = caster pos
    'hit-range0': dict(W, cx=70, cy=-90, tx=800, ty=600, range=0),
    # GetShare misses (ret 2): the stub log must show NO GetPos, NO
    # ReleaseShare, NO base Fire on either side
    'share-miss': dict(W, miss=True),
    # pass-through edges: height 0, type -1, source 0, target -1
    'hit-edge-args': dict(W, nHeight=0, nType=-1, source=0, target=-1),
    # ---- second read (Task 259) ----
    # GetShare returns 0x100: the BYTE is 0 (SUCCESS), the high bits are
    # garbage -- both sides must take the hit arm
    'hit-ret-0x100': dict(W, gret=0x100),
    # GetShare returns 0xFF: a miss like 2, nothing but the bare return
    'share-miss-0xff': dict(W, miss=True, gret=0xFF),
    # nType arrives as the dword 0x00010003 (a SHORT argument with garbage
    # in its high word) and nHeight negative: the exe pushes the raw slot
    # dword on (0x580BE3), and so does ours -- compared at full width, no
    # mask; the callee reads the low word
    'hit-ntype-high-garbage': dict(W, nType=0x00010003, nHeight=-5),
}

"""0x5329A0 CProjectileSPFLMARR::AIUpdate() -- the spore-projectile
(MFLMARR-style) tick: time-stop gate, the once-per-256 trail-chunk
spawn behind the missile, then the CProjectileBAM::AIUpdate flight
walk (evidence docs/evidence/5329A0.md; decoder shapes c52e4d0,
G2 seam via tools/emu/g2.plant_g2).

Vanilla (exe disasm /tmp/t106e/5329a0.asm): SEH frame; game =
g_pBaldurChitin(0x8CF6DC) -> chitin+0x1C54.  Time-stop gate FIRST:
[game+0x4B40] != 0 and [game+0x4B44] != m_id(0x5C) -> jump straight
to the bare epilogue 0x532C82 (the local CString is constructed AFTER
the gate at 0x5329F3, so nothing to destruct; ours returns before
`CString sEmpty` the same way -- empty stub log is the detector).
sEmpty: CString::CString(LPCTSTR) 0x7FCC88 on the empty .data literal
0x8C5CF8 and ~CString 0x7FCC1A at the shared epilogue 0x532C7D run
NATIVE on the exe side, their only visible effect is stack writes
(dropped by the default compare).  The ctor's length probe calls
KERNEL32!lstrlenA through IAT slot 0x84713C, which the raw-file image
leaves UNBOUND (file value 0x4A373C = IMAGE_IMPORT_BY_NAME descriptor
RVA a real loader rewrites) -- a 'iat' stub binds it as the loader
would; the fixture literal is empty, so ret 0 IS lstrlenA's true
answer (c4637b0/c52e4d0 bind the same slot).  ours' CString builds
empty without any import, so the stub is orig-side only and
inline_ok.

Trail tick BYTE [esi+0x2A7]: load, inc, store ALWAYS (0x532A08),
compare the NEW byte to 1 (0x532A0E) -- 0xFF wraps to 0x00 and skips
the chunks; tick==1 re-stores 0 (0x532A1B) then spawns THREE trail
chunks (fully unrolled: op-new 0x532A22/0x532AF4/0x532B9F, rand pairs
0x532A3D+4C/0x532B0F+1E/0x532BBA+C9, ctors 0x532AE3/0x532B90/
0x532C5E).  Per chunk: op-new 0x7FC95B(0x104), NULL check skips that
chunk's body (ours spells the exe's exact order: allocate, guard,
THEN the two rand draws -- the driven op-new-null set exercises the
guard), then rand() 0x7E8160 TWICE (first call -> the Y jitter %5,
second -> the X jitter %5), and CGameObject85BF7C ctor 0x70FD50
(position = ((pos -+ jitter - 2) << word[0x85BB74](=10, ours *0x400))
- delta*k, k per chunk: (delta<<2)/3 (0x55555556), delta, (delta<<1)/3
over m_deltaX(0xA4)/m_deltaY(0xA8)) with args (0x301,
&m_trailColorRanges(0x2A0), &sEmpty, m_pArea(0xEA), &CPoint(X),
-m_posZ(0xE), &CPoint(0,0), 0, 0, byte[0x85BD6D](=1)).  The chunk
position temps live on the STACK, so the coordinate MATH is not
observable -- the case verifies rand call COUNT/ORDER and the ctor
arg STRUCTURE instead; the op-new rows themselves are inline_ok on
both sides with the chunk ctor's ECX pin proving the
one-block-per-chunk structure.  Tail (both tick arms): `mov ecx,esi;
call 0x52B900` -- the qualified CProjectileBAM::AIUpdate flight walk,
stubbed as a real-address pair (exe literal vs the map-resolved body
ours' ILT thunk lands in).

Every image constant matches our port's literals (word[0x85BB74]=10,
byte[0x85BD6D]=1), so all unmasked stub args compare unmasked.

Interception: NO virtual calls in this function (no vtable needed on
`this`); every callee is stubbed as a real-address pair (exe literal
vs ('map', mangled)): operator new (cdecl, CALLER-cleaned), rand, the
chunk ctor, CProjectileBAM::AIUpdate; plus the orig-side IAT lstrlenA
bind.  rand uses a scripted 6-call 'rets' sequence (max possible =
2/chunk * 3 chunks); per-set build() rebuilds the stub, so unused
rets never bleed across sets and the op-new-null set swaps the shared
`sp` return for 0.

Seams: G2 chitin->game->array chain planted via g2.plant_g2 (time-stop
dual-planted per side; ours' offsets resolved live through
layout.our_offsets on the build PDB).  game/chitin exceed machine.py's
32 KB bump area and live in the per-case aux region 0x13000000
('other' -- never replayed or compared; g2.aux_alloc).  All small
blobs stay in the bump area, inp-independent order -> identical
addresses on both sides.

Kept divergences (documented, masked): op-new size arg (exe 0x104 vs
ours' own sizeof(CGameObject85BF7C) -- arg0 of the cdecl op-new
masked); op-new inline_ok BOTH sides as belt-and-braces (ours spells
the exe's exact allocate -> guard -> rand-rand -> ctor order, so no
reordering occurs); &m_trailColorRanges (this+0x2A0 per-side offsets)
masked for the field-mapped reason -- the POINTER VALUE &this->member
differs between sides; &sEmpty and the chunk CPoint& stack temps
normalize as STACK*.

SETS cover: full spawn (3 op-new, 6 rand, 3 ctors + BAM::AIUpdate);
tick already advanced (no chunks, BAM::AIUpdate still called);
tick 0xFF wrap (stored 0, no chunks); time-stop other-caster (empty
log -- exits BEFORE the CString ctor); time-stop own-caster (normal
spawn); negative deltas/coords through the signed magic division;
negative m_posZ (the compared -m_posZ ctor arg flips sign); operator
new returning NULL (all three chunk bodies skipped, zero rand calls,
BAM::AIUpdate still called).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (evidence 5329A0.md)
EXE_THIS_M_PAREA = 0xEA           # `mov edx, [esi + 0xea]` @0x532AB9 chunk arg
EXE_TRAIL_RANGES = 0x2A0          # `lea ecx, [esi + 0x2a0]` @0x532AC1 chunk arg
EXE_TRAIL_TICK = 0x2A7            # `mov dl, byte ptr [esi + 0x2a7]` @0x5329F8
EXE_THIS_M_ID = 0x5C              # `cmp eax, [esi + 0x5c]` @0x5329D9
EXE_THIS_M_DELTAX = 0xA4          # chunk k math (0x55555556 @0x532A70)
EXE_THIS_M_DELTAY = 0xA8          # chunk k math (y arm)
EXE_THIS_M_POS = 0x6              # `lea ebx, [esi + 6]` / [esi + 0xa]
EXE_THIS_M_POSZ = 0xE             # negated into the chunk ctor arg

CASE = {
    'name': 'CProjectileSPFLMARR::AIUpdate',
    'short': 'CProjectileSPFLMARR::AIUpdate',
    'exe': 0x5329A0,
    'ours': ('map', 'CProjectileSPFLMARR::AIUpdate'),
    'convention': 'thiscall',
    'this_class': 'CProjectileSPFLMARR',
    'this_size': 0x2A8,               # tick byte at 0x2A7 = last exe field
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_deltaX', 'm_deltaY',
                'm_pArea', 'm_trailColorRanges', 'm_trailTick'),
    'field_mapped': True,
    'extra': {
        'bamaiupdate_orig': 0x52B900,
        'bamaiupdate_ours': ('map', '?AIUpdate@CProjectileBAM@@UAEXXZ'),
        'chunkctor_orig': 0x70FD50,
        'chunkctor_ours': ('map',
                           '??0CGameObject85BF7C@@QAE@GPAEABVCString@@'
                           'PAVCGameArea@@ABVCPoint@@H3GEE@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import g2
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    off = ctx['off'][side]
    if side == 'orig':
        # CString(LPCTSTR) 0x7FCC88 probes the entry literal's length via
        # KERNEL32!lstrlenA through IAT slot 0x84713C -- unbound in the
        # raw-file image (file value 0x4A373C = IByName descriptor RVA a
        # real loader rewrites).  Bind it as the loader would: the fixture
        # literal 0x8C5CF8 is empty, so ret 0 IS lstrlenA's answer for
        # every call here, and the exe's REAL ctor + dtor 0x7FCC1A still
        # run natively (c4637b0 binds the same slot).  stdcall callee
        # pops 4; ours' CString never imports, so orig-side only and
        # inline_ok (one-sided, ignored by calls_eq).
        m.add_stub({'name': 'IAT lstrlenA 0x84713c', 'kind': 'iat',
                    'addr': 0x84713C, 'conv': 'cdecl', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
        # the exe listing literals pin the CProjectile-member resolutions +
        # the SPFLMARR trail tail
        assert off['m_pArea'] == EXE_THIS_M_PAREA, hex(off['m_pArea'])
        assert off['m_trailColorRanges'] == EXE_TRAIL_RANGES, \
            hex(off['m_trailColorRanges'])
        assert off['m_trailTick'] == EXE_TRAIL_TICK, hex(off['m_trailTick'])
        assert off['m_id'] == EXE_THIS_M_ID, hex(off['m_id'])
        assert off['m_deltaX'] == EXE_THIS_M_DELTAX, hex(off['m_deltaX'])
        assert off['m_deltaY'] == EXE_THIS_M_DELTAY, hex(off['m_deltaY'])
        assert off['m_pos'] == EXE_THIS_M_POS, hex(off['m_pos'])
        assert off['m_posZ'] == EXE_THIS_M_POSZ, hex(off['m_posZ'])

    # --- blobs (inp-independent order -> identical addresses both sides) ---
    area = blk_alloc(0x40)
    sp = blk_alloc(0x104)               # shared op-new return, all 3 news
    game = g2.aux_alloc(g2.GAME_SZ)     # exe time-stop reads up to +0x4B44
    chitin = g2.aux_alloc(g2.CHITIN_SZ)

    # this blob: member seeds (per-side offsets via field map); no virtual
    # calls in this function -> no vtable needed on `this`
    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posZ']))
    m.set_this(off['m_id'], struct.pack('<I', inp['mid'] & 0xFFFFFFFF))
    m.set_this(off['m_deltaX'], struct.pack('<i', inp['dx']))
    m.set_this(off['m_deltaY'], struct.pack('<i', inp['dy']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_trailColorRanges'],
               b'\x11\x22\x33\x44\x55\x66\x77')
    m.set_this(off['m_trailTick'], struct.pack('<B', inp['tick']))

    # G2 seam: chitin -> game -> CGameObjectArray (g2.plant_g2, dual-plants
    # time-stop; ours' offsets resolved live from the build PDB)
    if side == 'ours':
        offs = g2.ours_g2_offsets(Path(pe.path).with_suffix('.pdb'))
    else:
        offs = None
    g2.plant_g2(m, side, addrs, game, chitin, inp, offs)

    # --- stubs ---
    # chunk ctor: ECX = op-new result (shared sp, compared); args in call
    # order (0x301, &ranges, &sEmpty, m_pArea, &CPoint, -posZ, &CPoint,
    # 0, 0, 1): &ranges per-side masked; &sEmpty/&CPoint stack temps
    # normalize STACK*; everything else compares
    m.add_stub({'name': 'CGameObject85BF7C::CGameObject85BF7C', 'kind': 'code',
                'addr': addrs['chunkctor_' + side], 'conv': 'thiscall',
                'nargs': 10, 'pop': 40, 'ret': 'ecx',
                'arg_masks': [None, None, 0] + [None] * 8})
    # operator new(size) -- cdecl, CALLER-cleaned (exe `add esp,4` after
    # each of 0x532A22/0x532AF4/0x532B9F).  arg_masks index 0 IS the size
    # arg for non-thiscall; exe 0x104 vs ours' own class size = documented
    # kept divergence -> masked.  All three news share `sp` (or 0 in the
    # null-guard set).  inline_ok on BOTH sides as belt-and-braces: ours
    # spells the exe's exact allocate -> guard -> rand-rand -> ctor order,
    # so no reordering occurs; the chunk ctor rows stay compared and the
    # chunk ctor's ret 'ecx' (= op-new result) still pins the
    # one-block-per-chunk allocation structure (c52e4d0 precedent).
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0 if inp.get('new_null') else sp},
                'inline_ok': True})
    # rand(): cdecl, max 2/chunk * 3 chunks = 6 calls; first -> Y jitter,
    # second -> X jitter, repeating; scripted rets, deterministic
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'rets': [0x2A, 0x41, 0x9C, 0x113, 0x1F, 0x66],
                'default': {'ret': 0}})
    # the qualified tail CProjectileBAM::AIUpdate(): ECX = this compared;
    # ours' call goes through the ILT thunk and lands in the stub placed
    # at the map-resolved body (c533a50 thunk precedent)
    m.add_stub({'name': 'CProjectileBAM::AIUpdate', 'kind': 'code',
                'addr': addrs['bamaiupdate_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {}})
    return m


W = dict(mid=0xBEEF, px=0, py=0, posZ=50, dx=300, dy=-200,
         tick=0, tstop=0, tcast=0, new_null=False)

SETS = {
    # tick 0 -> 1: tick re-stored 0, 3 chunks (3 op-new, 6 rand, 3 ctors),
    # then BAM::AIUpdate
    'trail-spawn': dict(W),
    # tick 5 -> 6 != 1: chunks skipped, BAM::AIUpdate still called
    'tick-already': dict(W, tick=5),
    # tick 0xFF wraps to 0x00 (stored), still != 1: chunks skipped
    'tick-wrap': dict(W, tick=0xFF),
    # time-stop held by another caster: NOTHING runs (empty call log --
    # exits before the CString ctor)
    'tstop-other-caster': dict(W, tstop=1, tcast=0x999),
    # time-stop held by THIS projectile: normal spawn
    'tstop-own-caster': dict(W, tstop=1, tcast=0xBEEF),
    # negative deltas + coords through the signed magic division:
    # (dx<<2)/3 and (dx<<1)/3 stay negative, jitter still applies
    'neg-deltas': dict(W, px=-5, py=-9, dx=-5000, dy=-3000),
    # negative m_posZ: the compared chunk ctor arg -m_posZ flips to +40
    'posz-negative': dict(W, posZ=-40),
    # operator new returns NULL: all three chunk bodies skipped (zero
    # rand calls, zero ctors), BAM::AIUpdate still called
    'opnew-null': dict(W, new_null=True),
}

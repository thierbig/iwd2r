"""0x52F760 CProjectileSkullTrap::Explode -- the skull-trap death burst (evidence
docs/evidence/52F760.md).  Both sides: default-construct a CSound local, build a
CResRef temp from the m_explodeSound member, SetResRef(&temp, TRUE, TRUE),
SetFireForget(TRUE), SetChannel(14, m_pArea), Play(m_pos.x, m_pos.y, 0, 0), then
draw rand()%16+10 chunks and per chunk operator-new the CGameChunk FIRST
(VC6 order: allocate, NULL-check, then the argument rands and the ctor) --
rand()%3 (rise = 3*(rem+1)), rand()%11-5 (velocity.y), rand()%11-5
(velocity.x), construct it (nType, &scratch, &sSound, m_pArea, &m_pos,
&velocity, -m_posZ, rise, nLife = (CHUNK_DURATION+1)<<2 = 128, nFade = 32);
finally dtor the sSound CString and the CSound.  nLife/nFade both derive from their side's OWN global
(exe .data 0x84C510 = 0x1F / ours 0xc543e0 = 31 -- verified equal), so they
compare equal by construction, not by script.

The SetResRef body is the witness and is left REAL on both sides: the exe
INLINES it (temp ctor 0x78a970, member-vs-temp compare at 0x52f7b7, pRes guard
0x52f7cf, op==(PBD) 0x78abb0 empty-test, op=(CResRef&) 0x78ad40 /
GetResObject 0x786df0 + Request 0x77e610 + two-arg op= 0x78ac30) while ours
runs its out-of-line CResHelper<CResWave,4>::SetResRef COMDAT 0x4db140 -- the
standing parity waiver in docs/evidence/52F760.md.  Ours' temp CResRef comes
from the CString member through the REAL CResRef(const CString&) wrapper
0x6ee5c0 -> worker 0x6ee6b0 (reads the CString data pointer, length at ptr-8,
memcpy min(len,8), uppercases into the temp) -- so the fixture seeds the name
UPPERCASE and <= 8 bytes and both sides' temps are bit-identical WITHOUT any
scripted compare outcome: the branch decisions are made by real seeded data
(op!= member-temp -> proceed, pRes == 0 -> skip cancel, temp != "" ->
GetResObject path) and a wrong branch anywhere flips the stub call sequence.

Stub waivers, none hiding a semantic diff:
- CSound ctor/dtor, CString ctor/dtor, SetFireForget/SetChannel/Play stubbed
  BOTH sides: audio/CSound-owned bodies (their interior state is the CSound
  row, not this one).  The stubbed CSound ctor leaves the CSound stack local
  zeroed on BOTH sides (Unicorn zero-fill), so pRes/cResRef/bLoading are zero
  and the CANCEL arm of SetResRef is skipped identically by the exe's inline
  guard (pRes == 0 je at 0x52f7cf) and ours' real `pRes != NULL` guard -- that
  arm is undrivable without a real CSound ctor (CSound's own row) and is
  documented here, not dodged: it is skipped by the same real condition on
  both sides.
- GetResObject stubbed BOTH sides, arg_masks [0, 0, None, None]: index 0 this
  (exe reads g_pChitin global 0x8cf6d8 -> cDimm+0x542; ours reads its own
  zeroed g_pChitin -- garbage interior this, absorbed); index 1 is the temp
  CResRef& (per-side stack slot).  The constant args 4 and 1 compare IN FULL.
  default ret = the fakeRes block (nonzero -> the success arm on both sides);
  Request then runs with this = fakeRes on both sides, unmasked.
- operator new stubbed BOTH sides (cdecl, caller pops), arg_masks [0]: the
  size arg is the KNOWN CGameChunk layout drift (exe 0x100 / ours 0x10C --
  CGameChunk's own row); default ret = the shared chunk block.
- CGameChunk ctor stubbed BOTH sides, arg_masks [None, 0xFFFF, 0, 0, None, 0,
  0, None, None, 0xFF, 0xFF]: this (shared chunk block) and m_pArea compare;
  nType at WORD width; &sSound / &scratch / &velocity are per-side stack
  slots (masked); &m_pos is a drifted pointer VALUE (exe this+0x6 / ours
  this+0x8) -- masked as pointer, but the m_pos CONTENTS both sides push to
  Play and the chunk are the seeded-equal values; -m_posZ and rise compare in
  full; nLife/nFade at byte width.
- ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in VC6).
- ours-only memcpy IAT stub (action 'copy', inline_ok): our REAL
  CResRef(const CString&) worker memcpy's min(len,8) name bytes through the
  CRT import thunk; the exe's VC6 CRT is statically linked and does the same
  copy inline.  'copy' performs the actual copy and records the writes --
  without it the temp stays zero and the request path would be skipped.

Layout: exe native 0x4B8 (the decoder's operator-new size; m_explodeSound at
+0x4B4 is the 4-byte VC6 CString), ours larger (member tail m_nType +0x4E4 /
m_explodeSound +0x4E8 ends 0x4EC), so this_size covers both (0x4F0).  Task-76b
layout rule: no member offset hard-coded here -- all five seeds come from
ctx['off'][side], the exe side the frozen listing-verified header comments
(m_pos 0x0006, m_posZ 0x000E, m_pArea 0x00EA, m_nType 0x04B2, m_explodeSound
0x04B4), ours live from the build PDB at run time (the pre-fix ours literals
0x8/0x10/0xFC/0x4D8/0x4DC were build-specific and drifted with the layout
move -- the stale 0x4DC CString seed handed ours' real CResRef(const CString&)
wrapper a NULL data pointer and faulted at its ptr-8 length read).

The rand()%16+10 loop-skip arm is dead on both sides: rem+10 is in [10, 25]
(rem negative goes through the same and/dec/or/inc fixup), never 0 -- the je
at 0x52f8c5 / 0x6cd01e can only be a compiler artifact, no set drives it.

MEASURED (oracle emu --build, 2026-12-03): EQUAL(layout) on both sets (set1:
name "EFF_M01", nType 96, nChunks 10 -> 31 rands; set2: name "EFF_P22B",
nType 100, m_pos/m_posZ/m_pArea varied, nChunks 15 -> 46 rands).  Matched
calls per set: CSound ctor, CString ctor, GetResObject(&temp, 4, 1),
Request(fakeRes), SetFireForget(1), SetChannel(14, area), Play(x, y, 0, 0),
rand x31/x46, (operator new, CGameChunk(nType, area, -m_posZ, rise, 128, 32))
x10/x15, CString dtor, CSound dtor -- ours' real SetResRef COMDAT pairing
the exe's inlined burst call-for-call with the compare outcomes decided by
the seeded member bytes, and ours' real CResRef ops (op!= member-temp, op!=
PBD, op=(CResRef&)) consuming the same values.

FINDING, fixed in src (commit 3bb249dec, this case's first build): the first
run DIFFed both sets on call ORDER only -- ours drew the three rands BEFORE
operator new while the exe allocates first (exe 0x52f8df new, NULL check je
0x52f8f7, then rands 0x52f8fd/90c/91b).  VC6 compiles `new CGameChunk(...)`
as allocate -> NULL-check-skip-everything -> evaluate args -> construct;
clang evaluates the ctor arguments before allocating, drawing the rands
earlier and even on the allocation-failure arm.  The port now spells the
exe's order out in src/CProjectile.cpp (::operator new, NULL check, rands
inside it, placement-new ctor) -- the case here did not change.

Report: EQUAL(layout) -- the observable call/argument surface matches
call-for-call after the ordering fix; the residual delta the differ folds
into "layout" is the documented drift set (this_size 0x4B8 exe / ours live,
CGameChunk 0x100/0x10C, &m_pos pointer value) and the undrivable cancel arm (pRes == 0
on both sides by the stubbed CSound ctor's zero-fill -- same real condition,
same skip).
"""

import struct

CASE = {
    'name': 'CProjectileSkullTrap::Explode',
    'short': 'SkullTrap::Explode',
    'exe': 0x52F760,
    'ours': 'CProjectileSkullTrap::Explode',
    'convention': 'thiscall',
    'this_class': 'CProjectileSkullTrap',
    'this_size': 0x4F0,     # exe members end 0x4B8; ours' tail ends 0x4EC
    'members': ('m_pos', 'm_posZ', 'm_pArea', 'm_nType', 'm_explodeSound'),
    'field_mapped': True,
    'extra': {
        'csndctor_orig': 0x7A8BB0,
        'csndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'csnddtor_orig': 0x7A8E20,
        'csnddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'strctor_orig': 0x7FCC88,
        'strctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'strdtor_orig': 0x7FCC1A,
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'sff_orig': 0x7A8F60,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'rnd_orig': 0x7E8160,
        'rnd_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'newop_orig': 0x7FC95B,
        'newop_ours': ('map', '??2@YAPAXI@Z'),
        'chunkctor_orig': 0x70F4F0,
        'chunkctor_ours': ('map',
                           '??0CGameChunk@@QAE@GPAEABVCString@@PAVCGameArea@@'
                           'ABVCPoint@@3HHEE@Z'),
        # ours-only /GS cookie check (inline_ok)
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        # ours' real CResRef ops copy the name through CRT memcpy (import);
        # the exe's VC6 CRT is statically linked so orig never leaves its image
        'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(CASE['this_size'])    # zero-filled
    area = blk_alloc(0x20)                 # m_pArea pointee (compared)
    fakeres = blk_alloc(0x10)              # GetResObject's success return
    chunk = blk_alloc(0x100)               # shared operator-new return
    namebuf = blk_alloc(0x10)              # compat CString header + data

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    def seed(addr, fmt, *vals):
        m.uc.mem_write(addr, struct.pack(fmt, *vals))

    nb = list(inp['name'])                 # uppercase, len <= 8
    seed(namebuf, '<II', len(nb), 0x40)    # nDataLength @ptr-8 (nAlloc unread)
    m.uc.mem_write(namebuf + 8, bytes(nb))

    # m_pos / m_posZ / m_pArea / m_nType at the per-side offsets: a side
    # reading a wrong offset would consume unseeded zero instead.
    px, py, pz = inp['posx'], inp['posy'], inp['posz']
    # VC6 CString and compat CString share the MFC representation: a single
    # data pointer whose length header lives at ptr-8 -- so BOTH sides' member
    # is seeded as a pointer into the same-shaped namebuf block.  Offsets are
    # ctx['off'][side]: exe = frozen header comments, ours = live build PDB.
    off = ctx['off'][side]
    seed(this + off['m_pos'], '<ii', px, py)
    seed(this + off['m_posZ'], '<i', pz)
    seed(this + off['m_pArea'], '<I', area)
    seed(this + off['m_nType'], '<H', inp['nType'])
    seed(this + off['m_explodeSound'], '<I', namebuf + 8)

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CSound::CSound', addrs['csndctor_' + side], 'thiscall', 0, 0,
         [0], ret=0)
    stub('CSound::~CSound', addrs['csnddtor_' + side], 'thiscall', 0, 0,
         [0], ret=0)
    stub('CString::CString', addrs['strctor_' + side], 'thiscall', 1, 4,
         [0, 0], ret=0)                    # "" literals differ per side
    stub('CString::~CString', addrs['strdtor_' + side], 'thiscall', 0, 0,
         [0], ret=0)
    stub('CSound::SetFireForget', addrs['sff_' + side], 'thiscall', 1, 4,
         [0], ret=0)                       # TRUE compares
    stub('CSound::SetChannel', addrs['chan_' + side], 'thiscall', 2, 8,
         [0], ret=0)                       # 14 and m_pArea compare
    stub('CSound::Play', addrs['play_' + side], 'thiscall', 4, 16,
         [0], ret=0)                       # x, y, 0, 0 compare
    stub('CDimm::GetResObject', addrs['getres_' + side], 'thiscall', 3, 12,
         [0, 0, None, None],               # garbage this + stack temp&
         default={'ret': fakeres})         # 4 and 1 compare in full
    stub('CRes::Request', addrs['req_' + side], 'thiscall', 0, 0, ret=0)
    stub('iwd2r_rand', addrs['rnd_' + side], 'cdecl', 0, 0,
         rets=inp['rand_rets'], default={'ret': 0})
    stub('operator new', addrs['newop_' + side], 'cdecl', 1, 0,
         [0],                              # CGameChunk size drift 0x100/0x10C
         default={'ret': chunk})
    stub('CGameChunk::CGameChunk', addrs['chunkctor_' + side], 'thiscall',
         10, 40,
         [None,        # this chunk block (compared)
          0xFFFF,      # nType, WORD width
          0,           # &scratch colorRangeValues, per-side stack
          0,           # &sSound CString, per-side stack
          None,        # m_pArea (compared)
          0,           # &velocity, per-side stack
          0,           # &m_pos -- drifted pointer VALUE (this+6 / this+8)
          None,        # -m_posZ (compared)
          None,        # rise (compared)
          0xFF,        # nLife byte
          0xFF],       # nFade byte
         ret=0)
    if side == 'ours':
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, ret=0, inline_ok=True)
        # ours' real CResRef operator=(const CString&) memcpy's min(len,8)
        # name bytes into the temp through the CRT import (jmp [IAT]) --
        # action 'copy' performs the actual copy and records the writes;
        # the exe's VC6 static CRT does the same copy for real, inline.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    # ours' CResHelper<CResWave,4>::SetResRef COMDAT stays REAL (exe inlines
    # it -- standing parity waiver docs/evidence/52F760.md); its stubbed
    # GetResObject/Request calls pair with the exe burst, and every CResRef
    # branch decision runs on the real seeded bytes on both sides.
    return m


def _rand_script(r0, per_chunk):
    return [r0] + [v for trio in per_chunk for v in trio]


SETS = {
    # set1: type 96 skull, 7-char name, rand 0 -> (0 % 16) + 10 = 10 chunks
    'set1-eff-m01': dict(
        name=b'EFF_M01', nType=96, posx=6, posy=10, posz=-4,
        rand_rets=_rand_script(0, [(0, 3, 7), (2, 9, 1), (1, 5, 5),
                                   (0, 10, 2), (2, 4, 8), (1, 7, 0),
                                   (0, 2, 10), (2, 6, 3), (1, 8, 6),
                                   (0, 1, 4)])),
    # set2: type 100 glyph, full 8-char name, rand 21 -> 21 % 16 = 5 + 10
    # = 15 chunks (negative-velocity arms via %11 < 5)
    'set2-eff-p22b': dict(
        name=b'EFF_P22B', nType=100, posx=-3, posy=42, posz=-18,
        rand_rets=_rand_script(21, [(1, 4, 10), (2, 0, 6), (0, 9, 2),
                                    (2, 3, 7), (1, 10, 0), (0, 5, 9),
                                    (2, 2, 4), (1, 8, 11), (0, 6, 1),
                                    (2, 7, 5), (1, 1, 3), (0, 10, 8),
                                    (2, 4, 2), (1, 9, 6), (0, 3, 10)])),
}

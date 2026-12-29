"""0x579EF0 CProjectile850DDC::Fire(pArea, source, target, targetPos,
nHeight, nType) -- the cone projectile's launch (evidence
docs/evidence/579EF0.md).

Exe 0x579EF0 (thiscall, ret 0x1c): stores m_nHeight, m_nType, m_sourceId,
m_pArea; GetShare(source, THREAD, &pSource, -1) retried while
SHARED/DENIED; non-SUCCESS returns. GetSourcePosition(m_sourceId,
&m_ptSource, TRUE) (0x52A640, pointer into this member); ReleaseShare
(source). m_nPuffs = m_nWidth / m_nPuffSpacing / 2. Then the cone math in
x87 doubles truncated with __ftol (0x7E8034 CUtil_Hypotenuse +
0x7E812C): corners 0/1 around m_ptSource by m_nHalfWidth, ptFar along
the target vector by m_nHalfWidth+m_nLength, m_ptEnd by m_nLength,
corners 2/3 around ptFar by m_nHalfWidth+m_nWidth/2, and the puff points
pushed (FUN_0057AB70 vector insert) for n in [-m_nPuffs, m_nPuffs) then
m_ptEnd. Finally CProjectileSingleTarget::Fire(0x5791D0) with all seven
args.

Ours (src/CProjectileSingleTarget.cpp:924) is the same body (SSE double
sqrt + its Ftol helper); the vector push_back compiles inline to MSVC
std::vector emplace calling operator new, so both sides' allocators are
stubbed with the deterministic bump allocator (exe 0x7FC95B/0x7FC984,
ours ??2/??3, inline_ok) and both sides' m_puffPoints vector (12 bytes
at each side's own offset) receives the same point sequence. Stubs:
GetShare/ReleaseShare/GetSourcePosition (writes through the real
&m_ptSource pointer, field-mapped) and the trailing base Fire call (all
seven args compared). Geometry sets choose exact/integer cone values
(3-4-5, axis aligned, zero puffs) so both arithmetic paths agree.
returns 'void'.

Second read (Task 259), whole listing 0x579EF0-0x57A523 against the
source: same, no src change.  What the six sets never ran, now sets:
(1) every cone was integer-exact, so Ftol never truncated a non-integer
sum: G/H/J/L have no exact scale and run the exe's x87 (control word
0x27F) against ours' SSE2 doubles for real; I has target == source (0/0,
x/0, every sum NaN -> 0 on both sides).  (2) GetShare always answered
SUCCESS at once, so the retry loop (0x579F4C..0x579F62) and the
not-SUCCESS return (0x57A51A) never ran: M/N/P script rc 4 (SHARED) / 5
(DENIED) then 0 -- call lane shows 3, 4 and 4 GetShare calls with the
same four arguments each round; O/P return after the four member stores.
Mutation proof: half width +1 in ours' fixture only -> G, H, J, L, M, N
DIFF (I stays EQUAL: every sum is NaN there, 0 on both sides).
exe __ftol 0x7E812C is fistp QWORD with the low dword taken, so NaN or
out of range gives 0, as ours' Ftol does.  NOT RUN: squares overflowing
32 bits (|dx| >= 46341) send the CRT sqrt 0x7E8034 down its DOMAIN path
(_matherr; the per-thread CRT data is absent in emu -> ERROR); no area
is that wide.
"""

import struct
from pathlib import Path

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54}
OURS_OFF = {}

CASE = {
    'name': 'CProjectile850DDC::Fire',
    'short': 'Projectile850DDC::fire',
    'exe': 0x579EF0,
    'ours': ('map', '?Fire@CProjectile850DDC@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x360,
    'members': ('m_nHeight', 'm_nType', 'm_sourceId', 'm_pArea',
                'm_corners', 'm_nWidth', 'm_nLength', 'm_nPuffs',
                'm_nHalfWidth', 'm_puffPoints', 'm_nPuffSpacing',
                'm_ptSource', 'm_ptEnd'),
    'field_mapped': True,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gsp_orig': 0x52A640,
        'gsp_ours': ('map', '?GetSourcePosition@CProjectile@@SAXHAAVCPoint@@E@Z'),
        'basefire_orig': 0x5791D0,
        'basefire_ours': ('map',
                          '?Fire@CProjectileSingleTarget@@UAEXPAVCGameArea@@HHVCPoint@@HF@Z'),
        'new_orig': 0x7FC95B, 'del_orig': 0x7FC984,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'dels_ours': ('map', '??3@YAXPAX@Z'),
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x40)
    psource = blk_alloc(0x40)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    aarea = blk_alloc(4)
    asrc = blk_alloc(4)
    atgt = blk_alloc(4)
    ax = blk_alloc(4)
    ay = blk_alloc(4)
    ah = blk_alloc(4)
    an = blk_alloc(4)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', aarea, 4, 'val'), ('source', asrc, 4, 'val'),
                 ('target', atgt, 4, 'val'), ('tx', ax, 4, 'val'),
                 ('ty', ay, 4, 'val'), ('nHeight', ah, 4, 'val'),
                 ('nType', an, 4, 'val')])
    m.set_arg('pArea', 0, p('<I', area))
    m.set_arg('source', 0, p('<i', inp['source']))
    m.set_arg('target', 0, p('<i', inp['target']))
    m.set_arg('tx', 0, p('<i', inp['tx']))
    m.set_arg('ty', 0, p('<i', inp['ty']))
    m.set_arg('nHeight', 0, p('<i', inp['nHeight']))
    m.set_arg('nType', 0, p('<i', inp['nType']))

    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])
    o = ctx['off'][side]
    def O(n):
        return o[n]
    m.set_this(O('m_pArea'), p('<I', 0xDEADBEEF))
    m.set_this(O('m_sourceId'), p('<I', 0xDEADBEEF))
    m.set_this(O('m_nWidth'), p('<i', inp['width']))
    m.set_this(O('m_nLength'), p('<i', inp['length']))
    m.set_this(O('m_nHalfWidth'), p('<i', inp['halfwidth']))
    m.set_this(O('m_nPuffSpacing'), p('<i', inp['spacing']))
    # the vector starts empty with room for every point, so neither side
    # reallocates: the growth policy is the library's, the points are the
    # game's.  0x2F6 is past VC6's allocator word: {first, last, end} on
    # both sides.
    buf = blk_alloc(0x80)
    vec = O('m_puffPoints')
    m.set_this(vec, p('<III', buf, buf, buf + 0x80))
    m.uc.mem_write(off['gchitin'], p('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], p('<I', game))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, 0, None],
          'default': {'writes': [(2, [psource])], 'ret': 0}}
    if inp.get('gs_rets'):                 # per-call rc script (Task 259)
        gs['rets'] = inp['gs_rets']
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::GetSourcePosition', 'kind': 'code',
                'addr': addrs['gsp_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, 0, 0xFF],
                'default': {'writes': [(1, [inp['sx'], inp['sy']])],
                            'ret': 0}})
    m.add_stub({'name': 'CProjectileSingleTarget::Fire', 'kind': 'code',
                'addr': addrs['basefire_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dels_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


def _s(**kw):
    base = dict(source=0x1234, target=0x5678, tx=400, ty=400,
                nHeight=30, nType=1, sx=100, sy=100,
                width=0, length=100, halfwidth=10, spacing=10)
    base.update(kw)
    return base


SETS = {
    # source (100,100) -> target (400,400): dx=300 dy=300; width 0 -> 0 puffs
    'A-3-4-5-axis': _s(tx=400, ty=700, sy=100),
    # diagonal, 0 puffs
    'B-diagonal-zero-puffs': _s(),
    # width 40 spacing 10 -> 2 puffs, exercises the puff loop and vector
    'C-two-puffs': _s(width=40, spacing=10),
    # one puff (width 20 spacing 10 -> nPuffs=1)
    'D-one-puff': _s(width=20, spacing=10),
    # negative coords, length 0
    'E-negative': _s(sx=-50, sy=-60, tx=-350, ty=-260,
                     length=0, halfwidth=5, width=0),
    # nHeight/nType edges
    'F-edges': _s(nHeight=-1, nType=-1, tx=40, ty=20, sx=10, sy=10, width=0),
    # Second read (Task 259): every set above has an integer-exact cone, so
    # the truncation of a non-integer result never ran.  These have no exact
    # scale: exe x87 (control word 0x27F, 53-bit, as MSVC's start-up leaves
    # it) against ours' SSE2 doubles, both really executed.
    'G-irrational': _s(sx=13, sy=7, tx=301, ty=187, width=37, spacing=11,
                       halfwidth=13, length=97),
    'H-irrational-puffs': _s(sx=-3, sy=511, tx=999, ty=-77, width=90,
                             spacing=7, halfwidth=25, length=333),
    # target == source: every length is 0 -> 0/0 and x/0 reach Ftol
    'I-zero-length': _s(tx=100, ty=100),
    'J-one-pixel': _s(sx=0, sy=0, tx=1, ty=0, halfwidth=10, length=100,
                      width=30, spacing=10),
    # 70/10/2 = 3 puffs: n runs -3..2, one more negative than positive
    'L-three-puffs': _s(width=70, spacing=10),
    # Second read: GetShare always answered SUCCESS at once, so the retry
    # loop and the not-SUCCESS return never ran.  gs_rets is the per-call
    # rc (0 SUCCESS, 4 SHARED, 5 DENIED); the call lane counts the calls.
    'M-retry-shared-shared': _s(gs_rets=[4, 4]),
    'N-retry-denied-shared-denied': _s(gs_rets=[5, 4, 5]),
    'O-not-success': _s(gs_rets=[3]),
    'P-retries-then-fail': _s(gs_rets=[5, 5, 4, 255]),
    # NOT RUN: squares overflowing 32 bits (dx >= 46341) make the exe's CRT
    # sqrt take its DOMAIN path (_matherr), which needs the per-thread CRT
    # data emu lacks (ERROR).  No area is that wide.
}

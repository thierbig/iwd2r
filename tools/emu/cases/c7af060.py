"""0x7AF060 CVidCell::Render -- differential emu case.

thiscall, 8 stack args (pSurface unsigned short*, lPitch, nRefPtX,
nRefPtY, const CRect& rClip, bDemanded BOOLEAN, dwFlags, const CPoint&
ptSource), BOOL.  Flow (exe 0x7AF060 / ours built 0x0081fde0, identical
shape): m_pFrame (this+0xD0 exe) NULL -> GetFrame(bDemanded) VIRTUAL
call [vtable+0x18], bDemanded pushed, callee rets 4 on BOTH sides;
fetch fail -> clean ret FALSE, no assert (exe 0x7AF07F movsx-free
epilogue ret 0x20).  Then pRes (this+0xA8, CResHelper<CResCell,1000>
template base +0x8) NULL -> UtilAssert GARBAGE arm, ret FALSE, and
m_pFrame is NOT zeroed (early return).  pt = (nRefPtX-nCenterX,
nRefPtY-nCenterY) from the FRAMEENTRY shorts at frame+4/+6 (shared
typedef frameTableEntry_st, ChDataTypes.h).  Switch g_pChitin->m_nBpp
(word at chitin+0x7EA exe): 16 -> Blt8To16, 24 -> Blt8To24,
32 -> Blt8To32 with one extra pushed 0, default -> bResult=FALSE no
blit.  Tail: m_pFrame = NULL, !bDemanded -> direct (non-virtual)
pRes->Release(), then UTIL_ASSERT(bResult) fires only when bResult==0,
ret bResult.

Stubs: GetFrame is a per-set CODE stub behind a fake vtable at this+0
(slot +0x18 -> fail stub ret 0 / fetch stub that plants m_pFrame via
store_this and rets 1 -- both sides call the same slot with the same
push shape).  Blt8To16/24/32, CRes::Release and CUtil::UtilAssert are
kind-func stubs on the real callee addresses (ours arrives through the
0x40229d/0x41fdcf/0x41c22e/0x4090ac thunks; thunk hops are
transparent).  All blit args masked: &pt is a stack-local address whose
frame layout differs between compilers; UtilAssert args fully masked
because __LINE__/__FILE__ are compile artifacts (exe 0x8f1/0x913 vs
ours 1048) and the strings live in per-image data -- the call presence
plus count is the contract (row-7 arg_masks pattern).

Known coverage limit: the point arithmetic nRefPtX-nCenterX is
invisible through opaque blit stubs (pt is a stack local; stack writes
are excluded from the kept write-seq and &pt is masked) -- the
center-offset correctness is pinned by the paired disassembly decode
(both sides movsx word [frame+4]/[frame+6]).

Sets cover: bpp 16/24/32 dispatch, bad bpp -> assert no blit,
bDemanded=0 -> Release runs, pRes NULL -> GARBAGE assert with m_pFrame
left set, GetFrame fail -> bare FALSE, GetFrame fetch -> proceeds to
blit, blit failure -> assert + FALSE.
"""

from struct import pack

CASE = {
    'name': 'CVidCell::Render',
    'short': 'c7af060',
    'exe': 0x7AF060,
    # mangled: 'CVidCell::Render' is ambiguous (3 overloads in the map).
    'ours': '?Render@CVidCell@@UAEHPAGHHHABVCRect@@EIABVCPoint@@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'blit16_orig': 0x7AF3C0,
        'blit16_ours': ('map', '?Blt8To16@CVidCell@@QAEHPAGHABVCPoint@@ABVCRect@@I1@Z'),
        'blit24_orig': 0x7CEEB0,
        'blit24_ours': ('map', '?Blt8To24@CVidCell@@QAEHPAEHABVCPoint@@ABVCRect@@I1@Z'),
        'blit32_orig': 0x7CFDF0,
        'blit32_ours': ('map', '?Blt8To32@CVidCell@@QAEHPAIHABVCPoint@@ABVCRect@@I1H@Z'),
        'release_orig': 0x77F820,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u32',       # BOOL in full EAX (mov eax,edi) both sides
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'pRes': 0xA8,      # 0x7AF09B cmp dword [esi+0xa8],0
    'm_pFrame': 0xD0,  # 0x7AF060 cmp dword [esi+0xd0],0
    'bpp': 0x7EA,      # chitin word; 0x7AF0B4 movzx eax,word [eax+0x7ea]
}

_SETS_BASE = {
    'nrx': 200, 'nry': 150,      # ref point passed by value
    'pitch': 1280,               # lPitch
    'flags': 0,                  # dwFlags
    'dem': 1,                    # bDemanded
    'bpp': 16,                   # g_pChitin->cVideo.m_nBpp
    'frame': 1,                  # m_pFrame preset (0 -> GetFrame path)
    'gfetch': 1,                 # GetFrame stub: 0 fail / 1 fetch+plant
    'pres': 1,                   # pRes non-NULL
    'blit': 1,                   # Blt8To* return value
}

SETS = {
    'b16': dict(_SETS_BASE),
    'b24': {**_SETS_BASE, 'bpp': 24},
    'b32': {**_SETS_BASE, 'bpp': 32},
    'badbpp': {**_SETS_BASE, 'bpp': 8},
    'released': {**_SETS_BASE, 'dem': 0},
    'garbage': {**_SETS_BASE, 'pres': 0},
    'fetchfail': {**_SETS_BASE, 'frame': 0, 'gfetch': 0},
    'fetchok': {**_SETS_BASE, 'frame': 0, 'gfetch': 1},
    'blitfail': {**_SETS_BASE, 'blit': 0},
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vc = layout.our_offsets(pdb, 'CVidCell')
        off = {
            'pRes': vc['pRes'][0],
            'm_pFrame': vc['m_pFrame'][0],
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # g_pChitin -> one chitin block; only the m_nBpp word is read.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['bpp'], pack('<H', inp['bpp']))

    # FRAMEENTRY with nonzero centre shorts at +4/+6 (both sides read
    # the same shared-typedef offsets); pRes fake object (never read,
    # Release is stubbed).  Deterministic bump => same addresses both
    # sides.
    frame = blk_alloc(0x10)
    m.uc.mem_write(frame + 4, pack('<hh', 0x1122, 0x3344))
    pres = blk_alloc(0x10)
    m.uc.mem_write(this + off['pRes'], pack('<I', pres if inp['pres'] else 0))
    m.uc.mem_write(this + off['m_pFrame'], pack('<I', frame if inp['frame'] else 0))

    # Fake vtable at this+0: slot +0x18 = GetFrame (same slot, same
    # pushed-bDemanded shape on both sides).  Per set: fail stub or the
    # fetch stub that plants m_pFrame.
    vt = blk_alloc(0x20)
    g_addr = STUB_PAGE + (0x140 if inp['gfetch'] else 0x100)
    m.uc.mem_write(vt + 0x18, pack('<I', g_addr))
    m.uc.mem_write(this, pack('<I', vt))

    # Stack args, left-to-right arg0..arg7 (start() pushes reversed).
    surf = blk_alloc(0x40)
    rect = blk_alloc(0x10)
    m.uc.mem_write(rect, pack('<4i', 0, 0, 100, 80))
    ptsrc = blk_alloc(8)
    m.uc.mem_write(ptsrc, pack('<2i', 7, 9))
    vals = {}
    for nm, v in (('pitch', inp['pitch']), ('nrx', inp['nrx']),
                  ('nry', inp['nry']), ('dem', inp['dem']),
                  ('flags', inp['flags'])):
        b = blk_alloc(4)
        m.uc.mem_write(b, pack('<I', v & 0xFFFFFFFF))
        vals[nm] = b
    m.arg_blocks = [
        ('pSurface', surf, 0x40, 'ref'),
        ('lPitch', vals['pitch'], 4, 'val'),
        ('nRefPtX', vals['nrx'], 4, 'val'),
        ('nRefPtY', vals['nry'], 4, 'val'),
        ('rClip', rect, 0x10, 'ref'),
        ('bDemanded', vals['dem'], 4, 'val'),
        ('dwFlags', vals['flags'], 4, 'val'),
        ('ptSource', ptsrc, 8, 'ref'),
    ]

    # GetFrame code stubs (behind the fake vtable slot).
    m.add_stub({
        'name': 'CVidCell::GetFrame fail', 'kind': 'code',
        'addr': STUB_PAGE + 0x100, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [0, 0],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidCell::GetFrame fetch', 'kind': 'code',
        'addr': STUB_PAGE + 0x140, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [0, 0],
        'action': 'store_this',
        'stores': [(off['m_pFrame'], 4, frame)],
        'default': {'ret': 1},
    })

    # Blt8To16/24/32: call presence + order + return is the contract;
    # every arg masked (&pt stack-local frame layout differs, the rest
    # is fixture traffic).
    for key, nargs, pop in (('blit16', 6, 24), ('blit24', 6, 24),
                            ('blit32', 7, 28)):
        m.add_stub({
            'name': f'CVidCell::{key[4:]}', 'kind': 'func',
            'addr': addrs[key + '_' + side], 'conv': 'thiscall',
            'nargs': nargs, 'pop': pop, 'arg_masks': [0] * (nargs + 1),
            'default': {'ret': inp['blit']},
        })

    # CRes::Release: direct non-virtual call with pRes in ECX both
    # sides (exe 0x77F820 / ours 0x6e86c0 via 0x4090ac thunk).
    m.add_stub({
        'name': 'CResCell::Release', 'kind': 'func',
        'addr': addrs['release_' + side], 'conv': 'thiscall',
        'nargs': 0, 'pop': 0, 'arg_masks': [0],
        'default': {'ret': 1},
    })

    # CUtil::UtilAssert (static cdecl void): mask all four args --
    # __LINE__ is a compile artifact (exe 0x8f1/0x913 vs ours 1048)
    # and __FILE__/#cond/text point into per-image string data; the
    # call presence plus count pins the assert arms.
    # noreturn on both sides: ours' UtilAssert is __declspec(noreturn)
    # (src/CUtil.cpp ends in abort()), so our compiled assert arms merge
    # into int3 tails; the exe's UtilAssert returns but its post-assert
    # `ret 0x20` is dead code (the real dialog/abort never returns).
    # Both real implementations never return to Render, so the stub
    # stops emulation at the call and run_case's terminated-compare
    # (same callee + masked args) gives EQUAL.
    m.add_stub({
        'name': 'CUtil::UtilAssert', 'kind': 'func',
        'addr': addrs['assert_' + side], 'conv': 'cdecl',
        'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
        'default': {'ret': 0}, 'noreturn': True,
    })

    return m

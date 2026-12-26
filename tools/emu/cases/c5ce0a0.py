"""0x5CE0A0 CInfinity::FXBltFrom -- differential emu case.

exe: thiscall, ret 0x1C, (INT nDestSurface, CRect& rFXRect, INT x,
INT y, INT nRefPointX, INT nRefPointY, DWORD dwFlags).  Listing
/tmp/task113/5CE0A0.asm; ours src/CInfinity.cpp:1824-1843
`// 0x5CE0A0`.  Shape:

  0x5CE0A0 mov eax,[0x8CF6D8] g_pChitin; +0x3C4 pActiveEngine;
  test/je -> xor eax,eax (NO null guard, but no null-engine set here:
  the je arm then reads [eax+4] of NULL, UB); [ENGINE+4] pVidMode;
  0x5CE0B9 mov cl,[eax+0x49] m_nFade; test/jne.  m_nFade == 0 ->
  0x5CE0C3 mov eax,1; pop esi; ret 0x1C (TRUE, nothing else).
  Else 0x5CE0C9 mov eax,[esp+8] (nDestSurface, after push esi);
  test je; non-zero -> 4 cdecl pushes (0xC5B line 3163, 0x8B28BC
  "C:\\Projects\\Icewind2\\src\\Baldur\\Infinity.cpp", 0x8B2960
  "nDestSurface == CVIDINF_SURFACE_BACK", 0) -> 0x5CE0E6 call
  0x780C00 CUtil::UtilAssert; 0x5CE0EB add esp,0x10 and CONTINUES --
  the exe's UtilAssert returns and the caller falls through to the
  FXBltToBack tail.  Tail: 7 reverse pushes (rFXRect = arg2,
  rViewPort.left + x - [esi+0x90] nCurrentX, rViewPort.top + y -
  [esi+0x94] nCurrentY, nRefPointX, nRefPointY, lea [esi+0x48]
  &rViewPort, dwFlags); 0x5CE10B mov ecx,[esi+0x1C] pVidMode member;
  0x5CE110 call 0x79CC90 CVidInf::FXBltToBack; pop esi; ret 0x1C.

Ours matches instruction for instruction (same order, same
forwarding); ours calls g_pChitin->GetCurrentVideoMode() OUT-OF-LINE
(row 17 pattern) so that stub is inline_ok with planted ret VM; the
exe inlines the chain over the CHITIN/ENGINE/VM plants.  m_nFade is
byte [VM+0x49] in the exe; ours' header pins the same 0x49 (the
fixture writes ours' byte via the live PDB layout anyway).

UtilAssert stub: cdecl nargs 4 pop 0, noreturn TRUE both sides --
the machine's fix-3 mechanism ends each side's run AT the call and
compares the two terminations.  FINDING (exe-confirmed, recorded,
NOT applied): ours declares CUtil::UtilAssert __declspec(noreturn)
(src/CUtil.h:12), so MSVC emits int3 at 0x65C143 right after the
call in ours' compiled FXBltFrom, while the exe falls through
(0x5CE0EB add esp,0x10 -> FXBltToBack tail 0x5CE0EF-0x5CE110) --
the exe's callers were compiled without that knowledge.  Both
bodies still abort at runtime (exe 0x780C6D jmp 0x7E9BB9, the CRT
raise(SIGABRT) pattern; ours ShutDown -> abort()), so this is
caller-codegen-only.  Removing the attribute was tried
(81eee87b8, reverted): it made MSVC error C4716 on ~20
UTIL_ASSERT(FALSE)-only virtual stubs in CMessage.cpp (Deoroot's
lane) and CGameEffect.cpp / IcewindCGameEffects.cpp (Bart's lane),
whose porters relied on the attribute for reachability -- the full
fix is CUtil.h + returns added in those lanes, one coordinated
change, recorded here instead of applied.  Recorded args at
termination: __LINE__ (exe 3163 vs ours' CInfinity.cpp line) and
the __FILE__ pointer are per-image, masked 0; the #cond literal is
compared through arg_cstr (same string both sides -> one 'cstr:'
token); pText NULL compares raw.

Fixture: CInfinity this seeded rViewPort={10,20,800,600},
nCurrentX=7, nCurrentY=3, pVidMode=VM; CHITIN plant 0x1C000000
([CHITIN+0x3C4]=ENGINE; [ENGINE+4]=VM); fade byte at VM+0x49.
Expected FXBltToBack tail (set A): (rFXRect, 10+100-7=103,
20+50-3=67, 11, 22, &rViewPort, 0x84).

Sets: A-normal (nDestSurface=0 == CVIDINF_SURFACE_BACK, no assert,
FXBltToBack fires); C-assert (nDestSurface=3, both sides terminate
at the UtilAssert call -- the machine compares the two matched
terminations incl. the 'cstr:' #cond literal); B-fade-off
(m_nFade=0 -> early TRUE on both sides, assert and FXBltToBack must
NOT fire even though nDestSurface=3 would assert -- pins the fade
gate ordering).
"""

CHITIN = 0x1C000000
ENGINE = CHITIN + 0x100
VM = CHITIN + 0x200

CASE = {
    'name': 'CInfinity::FXBltFrom',
    'short': 'FXBltFrom: m_nFade gate, nDestSurface assert (matched '
             'noreturn termination), FXBltToBack forward',
    'exe': 0x5CE0A0,
    'ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2B0,
    'members': ('pVidMode', 'rViewPort', 'nCurrentX', 'nCurrentY'),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,          # exe g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fxtb_orig': 0x79CC90,             # exe CVidInf::FXBltToBack
        'fxtb_ours': ('map',
                      '?FXBltToBack@CVidInf@@QAEHAAVCRect@@HHHHABV2@I@Z'),
        'assert_orig': 0x780C00,           # exe CUtil::UtilAssert
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gvm_ours': ('map',
                     '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    ds = blk_alloc(4)              # INT nDestSurface
    rc = blk_alloc(16)             # CRect& rFXRect
    xa = blk_alloc(4)              # INT x
    ya = blk_alloc(4)              # INT y
    rx = blk_alloc(4)              # INT nRefPointX
    ry = blk_alloc(4)              # INT nRefPointY
    fl = blk_alloc(4)              # DWORD dwFlags

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nDestSurface', ds, 4, 'val'),
                 ('rFXRect', rc, 16, 'ref'),
                 ('x', xa, 4, 'val'),
                 ('y', ya, 4, 'val'),
                 ('nRefPointX', rx, 4, 'val'),
                 ('nRefPointY', ry, 4, 'val'),
                 ('dwFlags', fl, 4, 'val')])
    m.set_arg('nDestSurface', 0, p('<I', inp['ndest']))
    m.set_arg('rFXRect', 0, p('<4i', 0, 0, 100, 50))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('nRefPointX', 0, p('<i', inp['rx']))
    m.set_arg('nRefPointY', 0, p('<i', inp['ry']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_vp, off_cx, off_cy, off_vm, off_fade = 0x48, 0x90, 0x94, 0x1C, 0x49
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ci = layout.our_offsets(pdb, 'CInfinity')
        off_vp = ci['rViewPort'][0]
        off_cx = ci['nCurrentX'][0]
        off_cy = ci['nCurrentY'][0]
        off_vm = ci['pVidMode'][0]
        cv = layout.our_offsets(pdb, 'CVidMode')
        off_fade = cv['m_nFade'][0]

    m.uc.mem_write(this + off_vp, p('<4i', 10, 20, 800, 600))
    m.uc.mem_write(this + off_cx, p('<i', 7))
    m.uc.mem_write(this + off_cy, p('<i', 3))
    m.uc.mem_write(this + off_vm, p('<I', VM))

    # CHITIN plant: g_pChitin -> CHITIN; pActiveEngine (+0x3C4) -> ENGINE;
    # ENGINE->pVidMode (+4) -> VM; m_nFade byte at VM+<per-side fade offset>
    m.uc.mem_map(CHITIN, 0x3000)
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', CHITIN))
    m.uc.mem_write(CHITIN + 0x3C4, p('<I', ENGINE))
    m.uc.mem_write(ENGINE + 4, p('<I', VM))
    m.uc.mem_write(VM + off_fade, p('<B', inp['fade']))

    m.add_stub({'name': 'CVidInf::FXBltToBack', 'kind': 'code',
                'addr': addrs['fxtb_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1C, 'arg_masks': [None] * 8,
                'default': {'ret': inp['fxtb']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_cstr': [None, None, 1, None],
                'arg_masks': [0, 0, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the chain (0x5CE0A0-0x5CE0B6); ours calls out-of-line.
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'inline_ok': True,
                    'default': {'ret': VM}})
    return m


SETS = {
    'A-normal': dict(ndest=0, x=100, y=50, rx=11, ry=22, flags=0x84,
                     fade=0x2A, fxtb=1),
    'C-assert': dict(ndest=3, x=-40, y=75, rx=-1, ry=9, flags=0x1A,
                     fade=0x2A, fxtb=0),
    'B-fade-off': dict(ndest=3, x=5, y=6, rx=7, ry=8, flags=0x9,
                       fade=0x00, fxtb=1),
}

"""Case 0x795700 CVideo::ChangeBppValue.

exe (iwd2.exe 0x795700, __thiscall, void):
  - 3d check: mov eax,[0x8CF6D8] (g_pChitin); cmp/test [chitin+0x91C] -> early
    return when nonzero (exe keeps the 3d flag on the chitin object).
  - fullscreen byte = [chitin+0xE1]. Windowed arm (0x795722-38): push dirty dx
    = [esi+2] (m_nNextBpp), vcall [eax+0xB0] SaveBitsPerPixel, then
    mov [esi+2],ax (m_nNextBpp = m_nBpp). No other writes.
  - fullscreen arm: byte [chitin+0xF8] = 1 (0x795739); if pActiveEngine
    [chitin+0x3C4] != NULL vcall [edx+0x18] EngineDeactivated (0x795752);
    byte [chitin+0xE0] = 1 m_bReInitializing (0x79575D); save edi =
    [esi+0x15E] m_pCurrentVidMode; call 0x795230 CleanUp (0x79576A);
    switch on word [esi+2]: 0x10/0x18/0x20 -> mov [esi],ax (m_nBpp =
    m_nNextBpp, one write); default -> mov word [esi],0x10 + mov word
    [esi+2],0x10 ([esi] FIRST); null-checked g_pChitin then vcall SaveBitsPerPixel
    (m_nBpp) (0x795795-A5); restore [esi+0x15E],edi (0x7957AB);
    mov dl,[ecx+0xE1] + mov byte [esp+8],dl stores the fullscreen byte over the
    low byte of the saved-this stack slot (dirty upper 24 bits, 0x7957BD);
    call 0x78FDE0 GetWnd (0x7957C1); test eax,eax / je 0x7957CE -- NULL guard
    (0x7957C6-C9); conditional mov eax,[eax+0x1C] (GetSafeHwnd inlined,
    0x7957CB); push saved-slot ecx (dirty) + push eax (hwnd); call 0x7952C0
    Initialize (0x7957D6). Return 0: vcall ShutDown(-1,0,0) via [edx+0x9C]
    (0x7957ED), ret. Return != 0: call 0x790570 Resume (0x7957F6); byte
    [chitin+0xF8] = 0 (0x795800); reload pActiveEngine, test, je skip --
    guarded (0x795813-15); vcall [edx+0x14] EngineActivated (0x795819).

ours (CVideo::ChangeBppValue):
  - same shape. Documented deltas:
    * 3d flag lives on CVideo (m_bIs3dAccelerated, cmp dword [esi+0x132],
      0x825CA3) instead of the chitin (+0x91C). Fixture seeds each side's own
      storage with the same value.
    * ours dereferenced GetWnd() unconditionally (push [eax+0x1C],
      0x825D4B) -- FIXED to the exe's NULL guard (0x7957C6/0x7957C9); set
      full-nownd pins it (pre-fix ours ERRORED on the NULL deref).
    * default-bpp arm writes [esi+2] then [esi] (0x825D13/D19) -- exe writes
      [esi] then [esi+2]. Same final state, sequence-order delta only.
    * ok-path EngineActivated is a tail jmp (pop esi; jmp [eax+0x14],
      0x825D81-82) vs exe's call; stub pop 0 handles both arrivals.
    * compiler traffic: SaveBitsPerPixel arg exe dirty dx / ours movzx-clean
      (mask 0xFFFF); Initialize arg2 exe dirty saved-this slot / ours dirty
      ebx (mask 0xFF).

Stubs: chitin vtable slots (cvt+0xB0 SaveBitsPerPixel, cvt+0x9C ShutDown) and
engine vtable slots (evt+0x14 EngineActivated, evt+0x18 EngineDeactivated) are
self-seeded -- a code hook fires only where execution actually lands, so each
slot must point AT its own stub trampoline. CleanUp / Initialize / GetWnd /
Resume are stubbed at their real entries on both sides.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CVideo::ChangeBppValue',
    'short': 'CVideo::ChangeBppValue',
    'exe': 0x795700,
    'ours': 'CVideo::ChangeBppValue',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_nBpp', 'm_nNextBpp', 'm_bIs3dAccelerated', 'm_pCurrentVidMode'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cleanup': 0x795230,
        'cleanup_ours': ('map', '?CleanUp@CVideo@@QAEXXZ'),
        'initialize': 0x7952C0,
        'initialize_ours': ('map', '?Initialize@CVideo@@QAEHPAUHWND__@@E@Z'),
        'getwnd': 0x78FDE0,
        'getwnd_ours': ('map', '?GetWnd@CChitin@@QAEPAVCWnd@@XZ'),
        'resume': 0x790570,
        'resume_ours': ('map', '?Resume@CChitin@@QAEXXZ'),
    },
}

SETS = {
    'full-ok': dict(vid3d=0, fs=1, eng=1, nextbpp=0x20, bpp=0x20, initok=1,
                    wnd=1, pvm=0x09200000, hwndval=0x0001025A),
    'full-initfail': dict(vid3d=0, fs=1, eng=1, nextbpp=0x20, bpp=0x20, initok=0,
                          wnd=1, pvm=0x09200000, hwndval=0x0001025A),
    'win-nofull': dict(vid3d=0, fs=0, eng=1, nextbpp=0x18, bpp=0x10, initok=1,
                       wnd=1, pvm=0x09200000, hwndval=0x0001025A),
    '3d-earlyout': dict(vid3d=1, fs=1, eng=1, nextbpp=0x20, bpp=0x20, initok=1,
                        wnd=1, pvm=0x09200000, hwndval=0x0001025A),
    'full-badbpp': dict(vid3d=0, fs=1, eng=1, nextbpp=17, bpp=0x20, initok=1,
                        wnd=1, pvm=0x09200000, hwndval=0x0001025A),
    'full-noeng': dict(vid3d=0, fs=1, eng=0, nextbpp=0x20, bpp=0x20, initok=1,
                       wnd=1, pvm=0x09200000, hwndval=0x0001025A),
    'full-nownd': dict(vid3d=0, fs=1, eng=1, nextbpp=0x20, bpp=0x20, initok=1,
                       wnd=0, pvm=0x09200000, hwndval=0x0001025A),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    this = blk_alloc(0x400)
    cvt = blk_alloc(0x100)   # chitin vtable
    gch = blk_alloc(0x1000)  # chitin object (exe: g_pChitin pointee)
    evt = blk_alloc(0x100)   # engine vtable
    eblk = blk_alloc(0x40)   # engine object (pActiveEngine pointee)
    wnd = blk_alloc(0x40)    # CWnd block (GetWnd pointee)

    if side == 'orig':
        o = {
            'bpp': 0x0, 'nextbpp': 0x2, 'pvm': 0x15E,
            'fs': 0xE1, 'reinit': 0xE0, 'f8': 0xF8, 'eng': 0x3C4,
            'hwnd': 0x1C,
        }
    else:
        import layout
        o = {
            'bpp': layout.nested_offset(pdb, 'CVideo', ('m_nBpp',)),
            'nextbpp': layout.nested_offset(pdb, 'CVideo', ('m_nNextBpp',)),
            'vid3d': layout.nested_offset(pdb, 'CVideo', ('m_bIs3dAccelerated',)),
            'pvm': layout.nested_offset(pdb, 'CVideo', ('m_pCurrentVidMode',)),
            'fs': layout.nested_offset(pdb, 'CChitin', ('m_bFullscreen',)),
            'reinit': layout.nested_offset(pdb, 'CChitin', ('m_bReInitializing',)),
            'f8': layout.nested_offset(pdb, 'CChitin', ('field_F8',)),
            'eng': layout.nested_offset(pdb, 'CChitin', ('pActiveEngine',)),
            'hwnd': layout.nested_offset(pdb, 'CWnd', ('m_hWnd',)),
        }

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    w = lambda off, data: m.uc.mem_write(this + off, data)

    w(o['bpp'], pack('<H', inp['bpp']))
    w(o['nextbpp'], pack('<H', inp['nextbpp']))
    w(o['pvm'], pack('<I', inp['pvm']))
    # exe keeps the 3d flag on the chitin (+0x91C); ours keeps it on CVideo
    # (m_bIs3dAccelerated). Same value, different storage site.
    if side == 'orig':
        m.uc.mem_write(gch + 0x91C, pack('<I', inp['vid3d']))
    else:
        m.uc.mem_write(this + o['vid3d'], pack('<I', inp['vid3d']))
    m.uc.mem_write(a('gchitin'), pack('<I', gch))  # g_pChitin -> block
    m.uc.mem_write(gch, pack('<I', cvt))  # chitin vfptr
    # vtable slots must point AT the stub trampolines (a code hook fires only
    # where execution actually lands)
    m.uc.mem_write(cvt + 0xB0, pack('<I', cvt + 0xB0))  # SaveBitsPerPixel
    m.uc.mem_write(cvt + 0x9C, pack('<I', cvt + 0x9C))  # ShutDown
    w(o['fs'], pack('<B', inp['fs']))
    w(o['reinit'], pack('<B', 0))
    w(o['f8'], pack('<B', 0))
    m.uc.mem_write(gch + o['eng'], pack('<I', eblk if inp['eng'] else 0))
    m.uc.mem_write(eblk, pack('<I', evt))  # engine vfptr
    m.uc.mem_write(evt + 0x14, pack('<I', evt + 0x14))  # EngineActivated
    m.uc.mem_write(evt + 0x18, pack('<I', evt + 0x18))  # EngineDeactivated
    m.uc.mem_write(wnd + o['hwnd'], pack('<I', inp['hwndval']))

    m.add_stub({'name': 'CChitin::SaveBitsPerPixel', 'kind': 'code', 'addr': cvt + 0xB0,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'rets': [],
                'arg_masks': [0xFFFF]})
    m.add_stub({'name': 'CBaldurChitin::ShutDown', 'kind': 'code', 'addr': cvt + 0x9C,
                'conv': 'thiscall', 'nargs': 3, 'pop': 12, 'rets': [],
                'arg_masks': [None, None, None]})
    m.add_stub({'name': 'CWarp::EngineDeactivated', 'kind': 'code', 'addr': evt + 0x18,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'rets': []})
    m.add_stub({'name': 'CWarp::EngineActivated', 'kind': 'code', 'addr': evt + 0x14,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'rets': []})
    m.add_stub({'name': 'CVideo::CleanUp', 'kind': 'code', 'addr': a('cleanup'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'rets': []})
    m.add_stub({'name': 'CVideo::Initialize', 'kind': 'code', 'addr': a('initialize'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'rets': [inp['initok']],
                'arg_masks': [None, 0xFF]})
    m.add_stub({'name': 'CChitin::GetWnd', 'kind': 'code', 'addr': a('getwnd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [wnd if inp['wnd'] else 0]})
    m.add_stub({'name': 'CChitin::Resume', 'kind': 'code', 'addr': a('resume'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'rets': []})
    return m

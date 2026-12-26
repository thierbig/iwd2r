"""0x79FFA0 CVidInf::RestoreSurfaces() [thiscall, virtual vtable+0x100].

Lost-surface sweep: restores pSurfaces[0..7] + the VRam list, re-applies
the GBitMask color key to surfaces 2-7, and reloads fog overlays when no
restore failed.  exe 0x79FFA0 vs ours src/CVidInf.cpp (marker 0x79FFA0,
body 0x839b50 in the built iwd2r.exe).

exe shapes covered (addresses cited in the code comments):
  0x79ffc4 / 0x79ffd2  bail on cVideo.m_bIs3dAccelerated [g_pChitin+0x91C]
                       or CChitin::field_1932 [g_pChitin+0x1932] -- zero
                       calls either way.
  0x79ffe0-0x79fff6    pSurfaces[1] (BACK) restored UNCONDITIONALLY first,
                       CheckResults(hr) after every restore.
  0x7a000c             m_bFullscreen [g_pChitin+0xE1] gate: skips the
                       pSurfaces[0] (FRONT) restore only (0x7a0016-0x2b).
  0x7a0030-0x7a0180    pSurfaces[2,3,6,7,4,5]: Restore + on hr==0
                       SetColorKey(8=DDCKEY_SRCBLT, &ddck) [COM vtable
                       +0x74]; ddck = 2x m_dwGBitMask [this+0x1C] filled
                       at 0x7a0001.  ONLY s6 (0x7a00d8) and s7
                       (0x7a0113) clear the bl "all-ok" flag on failure;
                       null surfaces skip the whole block (je past) with
                       no flag effect -- s2/s3/s4/s5 failures do NOT
                       clear it.
  0x7a0183-0x7a01b3    VRam loop: m_pVRamSurfaces [this+0x678], count
                       m_nVRamSurfaces [this+0x67C], break on NULL entry,
                       Restore + CheckResults only (no color key).
  0x7a01b5-0x7a01e3    bl==1 && field_174 [this+0x174]==1 -> CString("")
                       ctor 0x7fcc88 + virtual LoadFogOWarSurfaces
                       [vtable+0xE8] + CString dtor 0x7fcc1a.

Fixture notes:
  - exe surfaces are raw COM IDirectDrawSurface (stdcall, this pushed,
    Restore [vtable+0x6C] / SetColorKey [vtable+0x74]); ours re-wraps
    them in the ddraw-shim's anon-namespace Surface class (thiscall,
    receiver ecx, Restore [vtable+0x40] / SetColorKey [vtable+0x20]).
    Same stub NAME both sides with per-side conv/pop -- a call-sequence
    DIFF here would be the finding, not fixture noise.
  - The exe COM slot targets live in ddraw.dll (not in-image), so the
    fake surface vtable's exe slots are planted with 0x7A020B/0x7A020D:
    nop padding AFTER RestoreSurfaces' final `ret` at 0x7A020A, before
    ParsePixelFormat at 0x7A0210 -- never executed by any real path.
  - &ddck is a stack local on both sides (exe [esp+0x10], ours
    [ebp-0x18]) -- masked, so the m_dwGBitMask VALUE copied into ddck is
    not verified by the stub args (same masking as c79c770's &fx).
  - CString ctor returns are stubbed to a fixed sentinel on both sides
    so the LoadFogOWarSurfaces CString& arg compares equal despite the
    per-image literal addresses.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x79FFA0 CVidInf::RestoreSurfaces',
    'short': 'CVidInf_RestoreSurfaces',
    'exe': 0x79FFA0,
    'ours': 'CVidInf::RestoreSurfaces',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'check': 0x799F40,
        'check_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'fog': 0x79E550,
        'fog_ours': ('map', '?LoadFogOWarSurfaces@CVidInf@@UAEXABVCString@@@Z'),
        'csctor': 0x7FCC88,
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'restore': 0x7A020B,
        'restore_ours': ('map', '?Restore@Surface@?A0x25eda499@@UAEHXZ'),
        'setck': 0x7A020D,
        'setck_ours': ('map', '?SetColorKey@Surface@?A0x25eda499@@UAEHIPAUDDCOLORKEY@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

# per-set inputs: fs = CChitin::m_bFullscreen, m3d = cVideo
# .m_bIs3dAccelerated, f1932 = CChitin::field_1932, f174 = this->field_174,
# nvram = m_nVRamSurfaces, nulls = pSurfaces indices planted NULL, vbreak =
# plant VRam entry 1 NULL (loop break), rets = Surface::Restore ret script
# (call order s1,s0,s2,s3,s6,s7,s4,s5,vram0,vram1).
SET_LIST = [
    # all surfaces present, windowed: 8+2 restores, 6 SetColorKey, fog lane
    ('all-ok', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=2)),
    # m_bFullscreen: s0 (FRONT) restore skipped, everything else same
    ('fullscreen', dict(fs=1, m3d=0, f1932=0, f174=1, nvram=2)),
    # 3d bail: zero calls
    ('bail-3d', dict(fs=0, m3d=1, f1932=0, f174=1, nvram=2)),
    # field_1932 bail: zero calls
    ('bail-f1932', dict(fs=0, m3d=0, f1932=1, f174=1, nvram=2)),
    # pSurfaces[0] null: s0 restore skipped, no flag effect
    ('null-s0', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=2, nulls=(0,))),
    # pSurfaces[6] null: block skipped entirely, bl NOT cleared -> fog runs
    ('null-s6', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=2, nulls=(6,))),
    # s2 restore fails: SetColorKey skipped but bl UNCHANGED -> fog runs
    ('fail-s2', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=2,
                     rets=[0, 0, 1, 0, 0, 0, 0, 0, 0, 0])),
    # s6 restore fails: SetColorKey skipped and bl CLEARED -> fog skipped
    ('fail-s6', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=2,
                     rets=[0, 0, 0, 0, 1, 0, 0, 0, 0, 0])),
    # field_174 != 1: fog lane skipped despite bl==1
    ('f174-0', dict(fs=0, m3d=0, f1932=0, f174=0, nvram=2)),
    # VRam entry 1 NULL with count 3: loop breaks after 1 restore
    ('vram-null-break', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=3, vbreak=1)),
    # vram[0] restore fails: CheckResults(1), loop continues to vram[1]
    ('fail-vram0', dict(fs=0, m3d=0, f1932=0, f174=1, nvram=2,
                        rets=[0, 0, 0, 0, 0, 0, 0, 0, 1, 0])),
]
SETS = dict(SET_LIST)


def build(side, inp, pe, addrs, ctx):
    from layout import our_offsets, nested_offset
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x2000)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    psarr = blk_alloc(0x20)
    vramarr = blk_alloc(0x20)
    psobj = blk_alloc(0x20)
    vmobj = blk_alloc(0x20)
    vtbl = blk_alloc(0x100)
    svtbl = blk_alloc(0x100)

    # ours-side live offsets, asserted against the exe literals the code
    # actually uses (a mismatch here is a layout finding, not fixture noise).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidInf')
        assert om['pSurfaces'][0] == 0xA0
        assert om['m_dwGBitMask'][0] == 0x1C
        assert om['field_174'][0] == 0x174
        assert om['m_pVRamSurfaces'][0] == 0x678
        assert om['m_nVRamSurfaces'][0] == 0x67C
        off_fs = nested_offset(pdb, 'CChitin', ('m_bFullscreen',))
        assert off_fs == 0xE1
        off_m3d = nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
        assert off_m3d == 0x91C
        off_f1932 = nested_offset(pdb, 'CChitin', ('field_1932',))
        assert off_f1932 == 0x1932
    else:
        # exe literals: m_bFullscreen [g_pChitin+0xE1] (0x7a000c),
        # m_bIs3dAccelerated [g_pChitin+0x91C] (0x79ffc4), field_1932
        # [g_pChitin+0x1932] (0x79ffd2)
        off_fs, off_m3d, off_f1932 = 0xE1, 0x91C, 0x1932

    # this vftable: only LoadFogOWarSurfaces [vtable+0xE8] is dispatched;
    # exe 0x85DF88+0xE8 -> 0x79E550, ours map.  Any stray vcall shows as an
    # ours-side jump into a zero slot.
    uc_vtbl = vtbl
    # fake surface vftable: the COM-vs-wrapper slot divergence (exe +0x6C/
    # +0x74 stdcall, ours +0x40/+0x20 thiscall) is per-side, see docstring.
    rst_slot = 0x6C if side == 'orig' else 0x40
    sck_slot = 0x74 if side == 'orig' else 0x20

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', uc_vtbl))
        uc.mem_write(uc_vtbl + 0xE8, struct.pack('<I', a('fog')))
        uc.mem_write(svtbl + rst_slot, struct.pack('<I', a('restore')))
        uc.mem_write(svtbl + sck_slot, struct.pack('<I', a('setck')))
        nulls = inp.get('nulls', ())
        # surfaces are OBJECTS: [+0] = their vftable (svtbl), which both
        # sides load before the virtual call (exe 0x79ffea mov ecx,[eax] /
        # ours 0x839ba9 mov eax,[esi]).
        for i in range(8):
            present = 0 if i in nulls else psobj + 4 * i
            uc.mem_write(psarr + 4 * i, struct.pack('<I', present))
            if present:
                uc.mem_write(psobj + 4 * i, struct.pack('<I', svtbl))
        uc.mem_write(this + 0xA0, struct.pack('<I', psarr))
        uc.mem_write(this + 0x1C, struct.pack('<I', 0x00FF00FF))
        uc.mem_write(this + 0x174, struct.pack('<I', inp['f174']))
        uc.mem_write(this + 0x678, struct.pack('<I', vramarr))
        uc.mem_write(this + 0x67C, struct.pack('<I', inp['nvram']))
        for i in range(8):
            val = 0
            if i < inp['nvram'] and not (i == 1 and inp.get('vbreak')):
                val = vmobj + 4 * i
                uc.mem_write(vmobj + 4 * i, struct.pack('<I', svtbl))
            uc.mem_write(vramarr + 4 * i, struct.pack('<I', val))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        uc.mem_write(chi + off_fs, struct.pack('<B', inp['fs']))
        uc.mem_write(chi + off_m3d, struct.pack('<I', inp['m3d']))
        uc.mem_write(chi + off_f1932, struct.pack('<I', inp['f1932']))

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, [])
    seed(m.uc)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # exe COM Restore: stdcall, the surface is the pushed stack arg; ours'
    # wrapper: thiscall, receiver ecx, no stack args.  ret script (fail
    # sets) is consumed in restore call order.
    if side == 'orig':
        rst = {'name': 'Surface::Restore', 'addr': a('restore'),
               'conv': 'stdcall', 'nargs': 1, 'pop': 4,
               'default': {'ret': 0}, 'arg_masks': [None]}
        sck = {'name': 'Surface::SetColorKey', 'addr': a('setck'),
               'conv': 'stdcall', 'nargs': 3, 'pop': 12,
               'default': {'ret': 0}, 'arg_masks': [None, None, 0]}
    else:
        rst = {'name': 'Surface::Restore', 'addr': a('restore'),
               'conv': 'thiscall', 'nargs': 0, 'pop': 0,
               'default': {'ret': 0}, 'arg_masks': [None]}
        sck = {'name': 'Surface::SetColorKey', 'addr': a('setck'),
               'conv': 'thiscall', 'nargs': 2, 'pop': 8,
               'default': {'ret': 0}, 'arg_masks': [None, None, 0]}
    if 'rets' in inp:
        rst['rets'] = list(inp['rets'])
    m.add_stub(rst)
    m.add_stub(sck)
    # CVidMode::CheckResults (exe 0x799f40 direct; ours ILT 0x40d08a ->
    # 0x83c860): hr drives the retry/flag logic -- fully compared.
    m.add_stub({'name': 'CVidMode::CheckResults', 'addr': a('check'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 1}, 'arg_masks': [None, None]})
    # CString("") ctor (exe 0x7fcc88; ours ILT 0x40c8e7 -> 0x9066d0):
    # receiver is a stack local and the literal address differs per image
    # (exe 0x8c5cf8 / ours 0xc5050b) -- both masked.  Fixed sentinel return
    # on both sides keeps the LoadFogOWarSurfaces CString& arg comparable.
    m.add_stub({'name': 'CString::CString(char const*)', 'addr': a('csctor'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0x12000E00}, 'arg_masks': [0, 0]})
    # CString dtor (exe 0x7fcc1a; ours ILT 0x4204e6 -> 0x906770): receiver
    # stack local -- masked.
    m.add_stub({'name': 'CString::~CString', 'addr': a('csdtor'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'arg_masks': [0]})
    # CVidInf::LoadFogOWarSurfaces (exe vtable+0xE8 -> 0x79E550; ours map):
    # receiver = this, arg = ctor sentinel -- fully compared.
    # arg1 = the stack-local CString& temp.  exe recomputes its address
    # (lea eax,[esp+8] at 0x7a01d4) while ours pushes the ctor's returned
    # eax (push eax at 0x839d76); same logical object, provenance differs.
    m.add_stub({'name': 'CVidInf::LoadFogOWarSurfaces', 'addr': a('fog'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}, 'arg_masks': [None, 0]})
    # ours links /GS: RestoreSurfaces' epilogue calls
    # __security_check_cookie; exe VC6 has no cookie.  ours-only, dropped
    # from the call list.
    m.add_stub({'name': '@__security_check_cookie@4',
                'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'keep_eax': True, 'default': {'ret': 0}})

    return m

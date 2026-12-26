"""0x79C5B0 CVidInf::GetFXSize(CSize&) -- report the FX surface dimensions.

exe (15 instr, ret 4, listing in this docstring):
    mov eax, [0x8CF6D8]        ; g_pChitin
    mov edx, [eax + 0x91C]     ; cVideo.m_bIs3dAccelerated (CChitin+0x7EA
                               ; + CVideo+0x132)
    test edx, edx
    jne 0x79C5D1               ; 3d -> TRUE path
    mov ecx, [ecx + 0xA0]      ; this->pSurfaces (CVidMode base member)
    mov eax, [ecx + 8]         ; pSurfaces[CVIDINF_SURFACE_2]
    test eax, eax
    jne 0x79C5D1               ; surface exists -> TRUE path
    xor eax, eax               ; FALSE, size untouched
    ret 4
0x79C5D1:
    mov eax, [esp + 4]         ; CSize* (stack arg)
    mov [eax], 0x200           ; cx = CVIDINF_FX_WIDTH
    mov [eax + 4], 0x200       ; cy = CVIDINF_FX_HEIGHT
    mov eax, 1                 ; TRUE
    ret 4

Ours (src/CVidInf.cpp, #binary-identical note) reads the same three
places and writes the same 512x512 -- everything here runs REAL on both
sides (no stubs): the only inputs are planted globals.

Fixture mechanics: g_pChitin is planted per side (exe literal 0x8CF6D8 /
ours map symbol ?g_pChitin@@3PAVCChitin@@A) with the 3d flag at the
asserted nested offset 0x91C; the receiver's pSurfaces (CVidMode+0xA0,
asserted) points at a per-side block whose [2] slot holds the set's
surface value; the CSize& out param is a 'ref' arg block preseeded with
a sentinel so fx-none proves the FALSE path leaves the caller's size
untouched.  Heap pointer values normalize to per-machine tokens, so the
per-side block addresses compare equal.  CSize is 8 bytes (pdb probe);
sizeof(CVidInf) = 1856 = 0x740 (pdb probe).
"""
import struct
from pathlib import Path

EXE_GETFX = 0x79C5B0
EXE_CHITIN = 0x8CF6D8        # CChitin* g_pChitin

CASE = {
    'name': 'CVidInf::GetFXSize',
    'short': 'VidInf::GetFXSize',
    'exe': EXE_GETFX,
    'ours': ('map', '?GetFXSize@CVidInf@@UAEHAAVCSize@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x740,       # sizeof(CVidInf) 1856 (pdb probe)
    'members': ('pSurfaces',),
    'field_mapped': False,
    'extra': {
        'chitin': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u8',          # BOOL
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        # ours == exe literals (live offsets, never pinned in src)
        assert layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')) == 0x91C
        assert layout.our_offsets(
            pdb, 'CVidMode')['pSurfaces'][0] == 0xA0
        # CVIDINF_FX_WIDTH/HEIGHT are 512 in src/CVidInf.h == exe 0x200

    this = blk_alloc(CASE['this_size'])
    sizeblk = blk_alloc(8)      # the CSize& out param
    chitin = blk_alloc(0x940)   # fake CChitin: flag dword at 0x91C
    surfarr = blk_alloc(32)     # IDirectDrawSurface* pSurfaces[n]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('size', sizeblk, 8, 'ref')])

    # wire g_pChitin (per-side global slot -> per-side fake CChitin)
    m.uc.mem_write(addrs['chitin' if side == 'orig' else 'chitin_ours'],
                   p('<I', chitin))
    m.uc.mem_write(chitin + 0x91C, p('<I', inp['iso3d']))
    # receiver: pSurfaces -> array with the set's [2] slot
    m.uc.mem_write(this + 0xA0, p('<I', surfarr))
    m.uc.mem_write(surfarr + 8, p('<I', inp['surf2']))
    # sentinel: the FALSE path must leave the caller's CSize untouched
    m.uc.mem_write(sizeblk, p('<II', 0x5A5A5A5A, 0x5A5A5A5A))
    return m


def _s(**kw):
    base = dict(iso3d=0, surf2=0)
    base.update(kw)
    return base


SET_LIST = (
    # 3d accelerated short-circuits before the surface test
    ('fx-3d', _s(iso3d=1)),
    # STUB-RET FLIP in reverse: no 3d, surface[2] non-NULL drives TRUE
    # through the SECOND test
    ('fx-surface', _s(surf2=0x12340000)),
    # ret flip: both tests fail -> FALSE, size stays 0x5A5A5A5A
    ('fx-none', _s()),
)

SETS = dict(SET_LIST)

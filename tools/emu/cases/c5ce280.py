"""0x5CE280 CInfinity::FXRender(CVidCell*, INT, INT, DWORD, INT) -> BOOL
(thiscall). Chitin-global walk + tint round-trip wrapper around
CVidInf::FXRender.

Driven: the m_nFade early-TRUE gate (exe reads [mode+0x49] at 0x5CE297
after the inlined GetCurrentVideoMode safe-deref, returns 1 via ret 0x14
at 0x5CE2A3); the dwFlags & 0x10000 set arm (0x5CE2AB jumps the whole
tint block, no 0x20000 OR, no restore SetTintColor); and the 0x10000
clear arm with both cVideo.m_bIs3dAccelerated values (0x5CE2F2 reads
[g_pChitin+0x91C]; 0 means 0x5CE2FC `or ebx,0x20000` lands in the
CVidInf::FXRender flags arg, 1 keeps the original flags via cmov).
GetTintColor (0x7ACD40), ApplyFadeAmount (0x795FB0), SetTintColor
(0x7ACD60) and CVidInf::FXRender (0x79D100) are stubbed with controlled
returns so the tint round-trip is visible in the recorded SetTintColor /
FXRender arguments; the post-FXRender restore SetTintColor (0x5CE33D)
only fires on the 0x10000-clear arm.

Ours calls the real GetCurrentVideoMode thunk at each of the three
sites where the exe inlined the safe-deref (c54d360 rule, inline_ok).
The function's CInfinity this is never used: the exe overwrites ecx at
0x5CE280 before any [ecx] access, ours moves g_pChitin into ecx in the
prologue. The NULL-vidmode arm ([g_pChitin+0x3C4] == 0) is UB in both
images and is not driven.
"""

import struct

CHITIN = 0x1C000000
ENGINE = CHITIN + 0x1000
MODE = CHITIN + 0x2000
VC = 0x1D000000

CASE = {
    'name': 'CInfinity::FXRender',
    'short': 'infinity FXRender: fade gate, tint round-trip, 0x20000 OR',
    'exe': 0x5CE280,
    'ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'gtint_orig': 0x7ACD40,
        'gtint_ours': ('map', '?GetTintColor@CVidImage@@QAEIXZ'),
        'stint_orig': 0x7ACD60,
        'stint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'afa_orig': 0x795FB0,
        'afa_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'fxr_orig': 0x79D100,
        'fxr_ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidCell@@HHIH@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    cells = {name: blk_alloc(4) for name in
             ('pVidCell', 'nRefPointX', 'nRefPointY', 'dwFlags',
              'nTransValue')}
    args = [(name, cells[name], 4, 'val') for name in cells]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100, args)
    m.set_arg('pVidCell', 0, struct.pack('<I', VC))
    m.set_arg('nRefPointX', 0, struct.pack('<i', inp.get('x', 7)))
    m.set_arg('nRefPointY', 0, struct.pack('<i', inp.get('y', 9)))
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    m.set_arg('nTransValue', 0, struct.pack('<i', inp.get('trans', 200)))
    m.uc.mem_map(CHITIN, 0x3000)
    m.uc.mem_map(VC, 0x1000)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    # CChitin::pActiveEngine at 0x3C4 both images (static_assert'd in ours)
    m.uc.mem_write(CHITIN + 0x3C4, struct.pack('<I', ENGINE))
    # exe inline safe-deref: [engine+4] is the current CVidMode
    m.uc.mem_write(ENGINE + 4, struct.pack('<I', MODE))
    # CVidMode::m_nFade byte at 0x49 both images (exe reads it at 0x5CE297)
    m.uc.mem_write(MODE + 0x49, struct.pack('<B', inp['fade']))
    # CChitin::cVideo (0x7EA, static_assert'd) + CVideo::m_bIs3dAccelerated
    # (0x132) = 0x91C; exe reads the dword at 0x5CE2F2
    m.uc.mem_write(CHITIN + 0x91C,
                   struct.pack('<I', inp.get('acc', 0)))
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['cvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': MODE}, 'inline_ok': True})
    m.add_stub({'name': 'CVidImage::GetTintColor', 'kind': 'code',
                'addr': addrs['gtint_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['tint']}})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': addrs['stint_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'CVidMode::ApplyFadeAmount', 'kind': 'code',
                'addr': addrs['afa_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['faded']}})
    m.add_stub({'name': 'CVidInf::FXRender', 'kind': 'code',
                'addr': addrs['fxr_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'default': {'ret': inp['fxr']}})
    return m


SETS = {
    'fade0-early-true': dict(fade=0, flags=0x10005, acc=1,
                             tint=0x11223344, faded=0x76543210, fxr=1),
    'bitset-no-tint': dict(fade=1, flags=0x10000 | 5, acc=0,
                           tint=0x11223344, faded=0x76543210, fxr=0),
    'bitset-acc1': dict(fade=1, flags=0x10000, acc=1,
                        tint=0x0BADF00D, faded=0xDEADBEEF, fxr=1),
    'clear-acc0-ored': dict(fade=1, flags=5, acc=0,
                            tint=0x1E2F3C4D, faded=0x76543210, fxr=1),
    'clear-acc1-plain': dict(fade=1, flags=5, acc=1,
                             tint=0x1E2F3C4D, faded=0x76543210, fxr=0),
}

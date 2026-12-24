"""0x5CE930 CInfinity::FXUnlock(dwFlags, pFxRect, ptRef)
-- the fx-state forwarder: hand the active video mode's CVidInf::FXUnlock
the caller's flags/rect/reference point and return its BOOL (exe 0x5CE930,
ret 0xc; ours src/CInfinity.cpp:2086).  16 instructions on the exe:

  0x5ce930  mov eax,[0x8cf6d8]     ; g_pChitin
  0x5ce935  mov eax,[eax+0x3c4]    ; CChitin::pActiveEngine
  0x5ce93b  test eax,eax
  0x5ce93d  je  0x5ce944           ; NULL engine -> eax = NULL
  0x5ce93f  mov eax,[eax+4]        ; engine->pVidMode
  0x5ce944  xor eax,eax            ; (join: only reached via the je)
  ...reordered tail, eax = pVidMode or NULL...
  push ptRef / push pFxRect / push dwFlags; mov ecx,eax
  0x5ce95a  call 0x79db10          ; CVidInf::FXUnlock (non-virtual, direct)
  0x5ce95f  ret 0xc

so the je only skips the +4 deref -- the final callee is STILL called
with ecx = NULL on the null-engine path, on both sides (ours' real
CChitin::GetCurrentVideoMode has the identical [ecx+0x3c4]/test/je/
[eax+4]/ret shape at 0x49e0a0 and ours' static_cast<CVidInf*>(NULL)
still reaches the callee).

Both sides resolve the mode through the SAME planted chain, so no
ours-side offset is pinned: exe walks it inline, ours calls its real
GetCurrentVideoMode (ILT 0x406d9d -> 0x49e0a0) over the same blobs --
which live-measures our pActiveEngine (asserted 0x3c4 from the PDB)
and pVidMode (+4, read by ours' real code, never a case literal).
Forwarding shape differs mechanically: exe `call 0x79db10; ret 0xc`,
ours tail-jmp (ILT 0x411f95 -> 0x8383b0) -- invisible to the recorded
stream, which sees one CVidInf::FXUnlock stub hit per side either way.

Stub plan -- one recorded stub, identical NAME per side so the streams
compare: CVidInf::FXUnlock (exe 0x79db10 / ours map
?FXUnlock@CVidInf@@QAEHIPBVCRect@@ABVCPoint@@@Z), thiscall nargs=3
pop=0xc, per-set ret.  Receiver ecx = the planted vidinf blob both
sides (ecx=0 on the null-engine sets); args recorded in source order
(dwFlags, pFxRect, ptRef) with distinct planted values so a wrong push
order DIFFs -- the exe builds the frame as push ptRef/pFxRect/dwFlags
(0x5ce946-0x5ce952) which lands in source order at the callee.  Body
out of scope both sides; the BOOL return is the stub ret.

No CList/CString traffic, no writes outside stack: expected EQUAL on
every set.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_PA_ACTIVE = 0x3C4            # CChitin::pActiveEngine (exe inline load)
EXE_VIDFX = 0x79DB10             # CVidInf::FXUnlock (exe direct call)

CASE = {
    'name': 'CInfinity::FXUnlock',
    'short': "forward dwFlags/pFxRect/ptRef to the active video mode's "
             'CVidInf::FXUnlock and return its BOOL',
    'exe': 0x5CE930,
    'ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,          # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOL: eax = stubbed callee's ret
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'vidfx_orig': EXE_VIDFX,
        'vidfx_ours': ('map',
                       '?FXUnlock@CVidInf@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
    },
}

W = dict(flags=0x1, fxret=1, engine=1)
SETS = {
    'fx-true':           dict(W),
    'fx-false':          dict(W, flags=0x8000, fxret=0),
    'null-engine-true':  dict(W, engine=0),
    'null-engine-false': dict(W, engine=0, fxret=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1000)   # spans the 0x3c4 pActiveEngine load
    engine = blk_alloc(0x10)     # engine stand-in: [+4] = pVidMode
    vidinf = blk_alloc(0x40)     # CVidInf stand-in (stub receiver)
    rect = blk_alloc(0x10)       # CRect, distinct from point
    point = blk_alloc(8)         # CPoint&, distinct from rect
    b_flags = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('dwFlags', b_flags, 4, 'val'),
                 ('pFxRect', rect, 0x10, 'ref'),
                 ('ptRef', point, 8, 'ref')])
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))

    # 0x3c4 is an exe listing literal (0x5ce935); ours reads the same
    # offset via its real GetCurrentVideoMode -- assert it live from the
    # PDB rather than trusting the plant
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0] \
            == EXE_PA_ACTIVE

    # plants: exe walks [g_pChitin]+0x3c4 -> [engine]+4 inline; ours
    # calls its real GetCurrentVideoMode over the SAME blobs (same
    # offsets, see disasm 0x49e0a0) -- one plant per side, no dual-plant
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_PA_ACTIVE,
                   pack('<I', engine if inp['engine'] else 0))
    if inp['engine']:
        m.uc.mem_write(engine + 4, pack('<I', vidinf))
    m.uc.mem_write(rect, pack('<4I', 0x11, 0x22, 0x33, 0x44))
    m.uc.mem_write(point, pack('<2I', 0x55, 0x66))

    # THE forward observable, recorded on both sides under one name:
    # exe call 0x79db10 / ours tail-jmp (ILT 0x411f95 -> 0x8383b0).
    # Per-set ret drives the BOOL so a flipped return DIFFs; ecx and all
    # three args compare unmasked (same planted addresses both sides).
    m.add_stub({'name': 'CVidInf::FXUnlock',
                'addr': addrs['vidfx_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 3, 'pop': 0xc,
                'default': {'ret': inp['fxret']}})
    return m

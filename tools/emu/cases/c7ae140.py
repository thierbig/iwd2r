"""0x7AE140 CVidCell::RestoreBackground(nFrom, nTo, rClip&)
-- copy one frame region from pSurfaces[nFrom] to pSurfaces[nTo] with a
BltFast retry loop (ours src/CVidCell.cpp, evidence
docs/evidence/7AE140.md).  void, ret 0xc.

Shape, verified instruction-by-instruction on both listings (exe
0x7ae140..0x7ae20d, ours 0x822b30..0x822c1f): both sides build
srcRect = {0, 0, rClip.right - rClip.left, rClip.bottom - rClip.top}
ONCE before the loop (exe inline subs 0x7ae155-0x7ae174 into the
esp+0x10 frame; ours [ebp-0x14..-0x8] 0x822b56-0x822b64), then loop at
exe 0x7ae178 / ours 0x822b90:

  vm = pActiveEngine ? pActiveEngine->[+4] : NULL
       (exe inline double null-guarded pick 0x7ae178-0x7ae192 off
       [g_pChitin 0x8cf6d8]+0x3c4; ours CALLS CChitin::GetCurrentVideoMode
       out-of-line 3x -- ILT 0x406cfd -> 0x49d940, call sites
       0x822b9b/0x822bb4/0x822bde -- mechanism divergence, stubbed
       inline_ok returning the planted vidmode)
  BltFast(pSurfaces[nTo], rClip.left, rClip.top, pSurfaces[nFrom],
          &srcRect, DDBLTFAST_WAIT=0x10)
       (exe call 0x7b68b0 with this = chitin+0x7f2 cVideo.cVidBlitter,
       push order 0x7ae1a4-0x7ae1b6 dest..flags; ours ILT 0x42002c ->
       0x81b470, receiver [ebp-0x1c] = g_pChitin+0x7f2 0x822b90-0x822b96)
  CheckResults(hr)  (exe 0x799f40 receiver re-picked vidmode
       0x7ae1c9-0x7ae1dd; ours ILT 0x40cf95 -> 0x839aa0)
  if hr == DDERR_SURFACELOST(0x887601c2) or hr == DDERR_WASSTILLDRAWING
     (0x8876021c): (exe cmps 0x7ae1e2/0x7ae1ea; ours 0x822beb/0x822bf3)
       if [chitin+0x1932] == 0: goto loop  (exe 0x7ae1f8-0x7ae200; ours
       0x822c06-0x822c0d)
  ret 0xc / ret 0xc (exe 0x7ae20d, ours 0x822c1f; ours additionally
  runs the /GS cookie 0x40c590 -- stack-only, VC6 exe has no cookie
  here, run.py drops stack writes).

pSurfaces is a POINTER at vidmode+0xa0 indexed through (exe
0x7ae194/0x7ae19a mov [reg+0xa0] then [arr + n*4]; ours 0x822bab/0x822bb1
-- CVidMode.h `/* 00A0 */ IDirectDrawSurface** pSurfaces` pin).

Stub plan:
  CChitin::GetCurrentVideoMode -- ours-only real call, exe inlines the
  pick: inline_ok (invisible in the call streams), default ret = the
  planted vidmode blob (c435040 mechanical-stub rule).
  CVidBlitter::BltFast -- RECORDED paired, same name both sides,
  thiscall nargs 6 pop 24; 'rets' scripts the per-call HRESULT sequence
  (machine.py exhausts to 0 == DD_OK, which is also the loop's break
  value) so the iteration count and the hr each iteration saw are both
  measured by the recorded stream.  Receiver = the same planted
  chitin+0x7f2 blob address both sides (c424bd0 asserts ours' live
  nested offset == the exe literal); dest/x/y/src/flags lanes compare
  as plain values (surface pointers normalize to the same blk tokens);
  &srcRect is a per-side stack local -- masked (arg_masks 1), and its
  CONTENT is a lane since task 259: arg_dwords {5: [0,4,8,12]} records
  the four dwords behind the pointer at every call (0, 0, right-left,
  bottom-top), so the width/height derivation is compared, not only
  read.  'flips' plants [chitin+0x1932]=1 on the nth call for the
  exit-through-loop-condition set, or (set *-reswap) moves the
  pSurfaces slot nTo onto the next fake surface on the nth call: the
  next round must hand BltFast the new pointer.
  CVidMode::CheckResults -- RECORDED paired, thiscall nargs 1 pop 4:
  the hr lane duplicates what BltFast's recorded ret already pins, but
  the RECEIVER lane proves both sides re-pick the same vidmode per
  iteration.  default ret 0 (void body out of scope both sides).

Per-side chitin offsets: exe listing literals (0x3c4 pActiveEngine,
0x7f2 cVideo.cVidBlitter, 0x1932 field_1932, CVidMode.pSurfaces 0xa0
per CVidMode.h and CChitin.h static_assert); ours resolved LIVE via
layout.our_offsets/nested_offset and asserted equal -- no ours-side
offset literals (task rule).

Expected verdict EQUAL(state) on every set: neither side writes state
outside stack (all callees stubbed, the flips write is blk-lane
recorded on both sides), and the call streams reduce to N x
[BltFast, CheckResults] with N = the scripted retry count.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_BLTFAST = 0x7B68B0           # CVidBlitter::BltFast
EXE_CHECKRES = 0x799F40          # CVidMode::CheckResults
EXE_OFF_ACT = 0x3C4              # CChitin::pActiveEngine
EXE_OFF_PSURF = 0xA0             # CVidMode::pSurfaces (pointer)
EXE_OFF_BLIT = 0x7F2             # CChitin::cVideo.cVidBlitter
EXE_OFF_1932 = 0x1932            # CChitin::field_1932
HR_LOST = 0x887601C2             # DDERR_SURFACELOST
HR_WASSTILL = 0x8876021C         # DDERR_WASSTILLDRAWING

CASE = {
    'name': 'CVidCell::RestoreBackground',
    'short': 'copy rClip from pSurfaces[nFrom] to pSurfaces[nTo] via '
             'cVidBlitter.BltFast, retrying while the hr is '
             'SURFACELOST/WASSTILLDRAWING and field_1932 is clear',
    'exe': 0x7AE140,
    'ours': ('map', '?RestoreBackground@CVidCell@@QAEXHHABVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,          # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin_orig': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bltfast_orig': EXE_BLTFAST,
        'bltfast_ours': ('map',
                         '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface'
                         '@@II0PAURECT@@I@Z'),
        'checkres_orig': EXE_CHECKRES,
        'checkres_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        # ours-only: the exe inlines the pActiveEngine pick; ours calls
        # the accessor out-of-line (ILT 0x406cfd -> 0x49d940)
        'getvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
    },
}

W = dict(nFrom=1, nTo=2, l=5, t=7, r=325, b=247,
         hrs=(0,), flip=False, flip_nth=1)

SETS = {
    'ok-once':        dict(W),                       # break after 1 call
    'wasstill-retry': dict(W, hrs=(HR_WASSTILL, 0)), # 2 iterations
    'lost-retry':     dict(W, hrs=(HR_LOST, HR_LOST, 0)),  # 3 iterations
    # retry arm taken, then the loop CONDITION ends it: the BltFast
    # stub flips [chitin+0x1932]=1 on call flip_nth -> 1 iteration out
    # through the field_1932 test instead of the break
    'wasstill-flip':  dict(W, hrs=(HR_WASSTILL,), flip=True),
    'swap-idx':       dict(W, nFrom=3, nTo=0, l=0, t=0, r=640, b=480),
    'empty-rect':     dict(W, nFrom=0, nTo=0, l=0, t=0, r=0, b=0),
    # task 259, second read: the rectangle handed to BltFast is now a
    # lane (arg_dwords) -- inverted clip (right < left, bottom < top:
    # negative INT size), both retry compares in one run, and round 2
    # after the surface behind nTo moved
    'inv-rect':       dict(W, l=100, t=50, r=40, b=20),
    'lost-then-wasstill': dict(W, hrs=(HR_LOST, HR_WASSTILL, 0)),
    'wasstill-reswap': dict(W, hrs=(HR_WASSTILL, 0), reswap=True),
    'lost-reswap3':   dict(W, hrs=(HR_LOST, HR_LOST, 0), reswap=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack

    if side == 'orig':
        off_act, off_psrf = EXE_OFF_ACT, EXE_OFF_PSURF
        off_blit, off_1932 = EXE_OFF_BLIT, EXE_OFF_1932
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_act = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        off_psrf = layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0]
        off_blit = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'cVidBlitter'))
        off_1932 = layout.our_offsets(pdb, 'CChitin')['field_1932'][0]
        assert off_act == EXE_OFF_ACT and off_psrf == EXE_OFF_PSURF
        assert off_blit == EXE_OFF_BLIT and off_1932 == EXE_OFF_1932

    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)             # spans 0x3c4 / 0x7f2 / 0x1932
    engine = blk_alloc(0x10)               # pActiveEngine: [+4] = vidmode
    vm = blk_alloc(0x100)                  # CVidMode: [+0xa0] = pSurfaces
    sarr = blk_alloc(0x20)                 # surface-pointer array (4 slots)
    surf = [blk_alloc(4) for _ in range(4)]  # fake surfaces, distinct blks
    rect = blk_alloc(0x10)
    a_from = blk_alloc(4)
    a_to = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nFrom', a_from, 4, 'val'),
                 ('nTo', a_to, 4, 'val'),
                 ('rClip', rect, 0x10, 'ref')])
    m.set_arg('nFrom', 0, pack('<I', inp['nFrom']))
    m.set_arg('nTo', 0, pack('<I', inp['nTo']))
    m.set_arg('rClip', 0, pack('<4i', inp['l'], inp['t'], inp['r'], inp['b']))

    # -- plants (chitin/engine/vidmode blobs identical both sides) --------
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off_act, pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vm))
    m.uc.mem_write(vm + off_psrf, pack('<I', sarr))
    for i, s in enumerate(surf):
        m.uc.mem_write(sarr + 4 * i, pack('<I', s))
    m.uc.mem_write(chitin + off_1932, pack('<I', 0))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # exe runs the pick inline (0x7ae178-0x7ae192); ours calls the
        # accessor -- mechanism divergence, inline_ok keeps it out of
        # the call streams, the scripted ret drives both branches from
        # the same planted vidmode blob
        stub('CChitin::GetCurrentVideoMode', addrs['getvm_ours'],
             'thiscall', 0, 0, default={'ret': vm}, inline_ok=True)

    # THE loop observable, recorded: the 'rets' sequence scripts the
    # per-call HRESULT (exhausts to DD_OK = the break value), so the
    # iteration count AND each hr are measured by the stream; the
    # dest/x/y/src/flags lanes pin which pSurfaces slot each side
    # picked (a swapped index DIFFs).  &srcRect is a per-side stack
    # local -> masked to a constant.  'flips' realizes the
    # loop-condition exit set.
    kw = {'rets': list(inp['hrs'])}
    if inp['flip']:
        kw['flips'] = [{'nth': inp['flip_nth'],
                        'addr': chitin + off_1932, 'val': 1}]
    if inp.get('reswap'):
        # the nth call moves the pSurfaces slot nTo onto another fake
        # surface: the NEXT round must pick the new pointer (both sides
        # re-read pSurfaces[nTo] every round, exe 0x7ae194-0x7ae1b2)
        kw['flips'] = kw.get('flips', []) + [
            {'nth': inp['flip_nth'], 'addr': sarr + 4 * inp['nTo'],
             'val': surf[(inp['nTo'] + 1) & 3]}]
    # &srcRect stays masked to its low bit (a per-side stack local),
    # and its FOUR dwords ride along (arg_dwords): the width/height
    # derivation (exe 0x7ae14d-0x7ae174) is compared at every round.
    stub('CVidBlitter::BltFast', addrs['bltfast_' + side], 'thiscall',
         6, 24, arg_masks=[None, None, None, None, None, 1, None],
         arg_dwords={5: [0, 4, 8, 12]}, **kw)
    # recorded: the receiver lane proves the per-iteration vidmode
    # re-pick; the hr arg duplicates BltFast's recorded ret by design
    stub('CVidMode::CheckResults', addrs['checkres_' + side],
         'thiscall', 1, 4)
    return m

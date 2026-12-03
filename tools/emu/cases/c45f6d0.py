"""0x45F6D0 CGameAIBase::MoveCursor(this, CPoint dest, SHORT speed).

Pure view-scroll math toward the mouse: GetViewPosition is called and
DISCARDED (vanilla 0x5cecb0 on [this+0x12]+0x4cc), GetCursorPos fills a
fresh tagPOINT (vanilla IAT ds:0x8474d4; ours routes through the platform
wrapper ?GetCursorPos@@YAHPAUPOINT@@@Z, src window.obj -- stubbed per
side under one name), then the chase arms run on dx = dest.x - mouse.x /
dy = dest.y - mouse.y:

  1. m_curAction.m_specificID == 0: SetViewPosition(dest, 1),
     return ACTION_DONE = -1 (vanilla 0x45f74d je 0x45f8d3).
  2. |dx| <= (SHORT)(4*speed) and |dy| <= (SHORT)(3*speed): return -1
     with NO SetViewPosition (vanilla 0x45f776 jge 0x45f8ed).
  3. |dx| <= 4*speed band, dy > tol: pt.y += 3*speed (0x45f78c);
     dy < -tol: pt.y -= 3*speed (0x45f7b4).
  4. |dx| > 4*speed with -3*speed <= dy <= 6: pt.x += sign(dx)*4*speed
     (0x45f7d5 imul edi=4); else quadrant: pt.x +- 3*speed, pt.y +-
     2*speed (0x45f828/0x45f84e), incl. the dy==0 dead fall-through that
     re-emits the untouched mouse point (evidence Notes).
  Tail: SetViewPosition(pt, 1), return ACTION_INTERRUPTABLE = 1, ret 0xc.

The 16-bit truncations match by construction: the exe reloads the stored
SHORT products with movsx (0x45f75a/0x45f769), ours stores movzx but
sign-extends with cwde on every use (0x4d838b/0x4d83d2) -- set 13 (speed
16384 wraps 3*speed to -16384) and set 14 (negative speed) pin that.

Layout seeding (same logical field, per-side physical offset -- the
c4600b0 shim): m_pArea is exe this+0x12 / ours this+0x14; the exe reads
m_curAction.m_specificID at this+0x476+0xB6 = 0x52c and ours at
this+0x49C+0xC4 = 0x560 (exe CAIAction.h /* 00B6 */ vs PDB 196; our
MoveCursor cmp DWORD PTR [esi+0x560]).  MoveCursor WRITES nothing to
this, so the CAIObjectType 60-vs-64-byte packing never reaches a
write-seq comparison here.  Receiver fixture: ours calls GetArea +
GetInfinity out-of-line where the exe inlines [this+0x12] + 0x4cc; both
are inline_ok stubs on ours and GetInfinity returns area+0x4cc so both
sides hand CInfinity the same receiver -- ours' real GetInfinity would
return area+0x490 (PDB CGameArea::m_cInfinity 0x490 vs exe 0x4cc, a
CGameArea member-base shift outside this row's scroll-math contract).

dest rides as two dword stack slots (CPoint by value, exe ret 0xc = 8+4)
and speed as one dword; the callee returns SHORT in AX (returns 'u16' --
the exe leaves stale upper EAX from SetViewPosition after mov ax,ds:...).
"""

import struct

CASE = {
    'name': 'CGameAIBase::MoveCursor',
    'short': 'AIBase::MoveCursor',
    'exe': 0x45F6D0,
    'ours': 'CGameAIBase::MoveCursor',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('m_pArea', 'm_curAction'),
    'field_mapped': True,
    'extra': {'gvp_orig': 0x5CECB0,
              'gvp_ours': ('map', '?GetViewPosition@CInfinity@@QAEXAAH0@Z'),
              'svp_orig': 0x5D11F0,
              'svp_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
              'gcp_orig': 0x8474D4,
              'gcp_ours': ('map', '?GetCursorPos@@YAHPAUPOINT@@@Z'),
              'getarea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
              'getinf_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ')},
    'returns': 'u16',
}

# exe CGameArea+0x4cc = m_cInfinity (src/CGameArea.h /* 04CC */); the
# receiver both sides are pinned to (see docstring).
INF_DELTA = 0x4CC


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x598)
    area = blk_alloc(0x600)                 # fake CGameArea, never deref'd
    dx = blk_alloc(4)
    dy = blk_alloc(4)
    spd = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x598,
                [('dest.x', dx, 4, 'val'), ('dest.y', dy, 4, 'val'),
                 ('speed', spd, 4, 'val')])
    m.set_arg('dest.x', 0, struct.pack('<i', inp['dest'][0]))
    m.set_arg('dest.y', 0, struct.pack('<i', inp['dest'][1]))
    m.set_arg('speed', 0, struct.pack('<i', inp['speed']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    spec_inner = 0xB6 if side == 'orig' else 0xC4
    m.set_this(off['m_curAction'] + spec_inner,
               struct.pack('<i', inp['specificId']))

    # exe: call discarded, args = refs to dead stack slots ('STACK*').
    m.add_stub({'name': 'CInfinity::GetViewPosition', 'kind': 'code',
                'addr': addrs['gvp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # The observable: (x, y, 1) payload + callee-this (see docstring).
    m.add_stub({'name': 'CInfinity::SetViewPosition', 'kind': 'code',
                'addr': addrs['svp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    # exe stdcall import (pop 4); ours' platform wrapper is cdecl (pop 0).
    m.add_stub({'name': 'GetCursorPos', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gcp_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 1, 'writes': [(0, [inp['mouse'][0],
                                                      inp['mouse'][1]])]}})
    if side == 'ours':
        # exe inlines both; ours calls them.  inline_ok keeps the call list
        # comparable; the return values route the receiver (docstring).
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['getarea_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area}})
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['getinf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area + INF_DELTA}})
    return m


SETS = {
    # 1. snap arm: specificID 0 -> SetViewPosition(dest) even with mouse far away
    's01-snap-specificid-zero': dict(mouse=(500, 400), dest=(120, 90),
                                     speed=2, specificId=0),
    # 2. done window interior: mouse == dest -> -1, no SetViewPosition
    's02-done-window-center': dict(mouse=(300, 200), dest=(300, 200),
                                   speed=2, specificId=7),
    # 3. done window edges: dx == +4*speed and dy == +3*speed exactly
    's03-done-window-edge-pos': dict(mouse=(100, 100), dest=(108, 103),
                                     speed=2, specificId=7),
    # 4. done window negative edges: dx == -4*speed, dy == -3*speed
    's04-done-window-edge-neg': dict(mouse=(100, 100), dest=(92, 97),
                                     speed=2, specificId=7),
    # 5. vertical chase down-band: |dx| in band, dy = 3*speed+1
    's05-vertical-chase-dy-pos': dict(mouse=(100, 100), dest=(104, 108),
                                      speed=2, specificId=7),
    # 6. vertical chase up-band: dy = -3*speed-1
    's06-vertical-chase-dy-neg': dict(mouse=(100, 100), dest=(104, 92),
                                      speed=2, specificId=7),
    # 7. straight x-step boundary dy == 6 (passes the < 7 gate)
    's07-straight-xstep-dy6': dict(mouse=(100, 100), dest=(109, 106),
                                   speed=2, specificId=7),
    # 8. quadrant I: dx > 4*speed, dy == 7 (just outside straight band)
    's08-quadrant-ne-dy7': dict(mouse=(100, 100), dest=(109, 107),
                                speed=2, specificId=7),
    # 9. quadrant II: dx < -4*speed, dy > 6
    's09-quadrant-nw': dict(mouse=(100, 100), dest=(91, 107),
                            speed=2, specificId=7),
    # 10. quadrant III: dx < -4*speed, dy < -3*speed
    's10-quadrant-sw': dict(mouse=(100, 100), dest=(91, 92),
                            speed=2, specificId=7),
    # 11. quadrant IV: dx > 4*speed, dy < -3*speed
    's11-quadrant-se': dict(mouse=(100, 100), dest=(109, 92),
                            speed=2, specificId=7),
    # 12. straight band lower edge: dy == -3*speed exactly (passes >= -tol)
    's12-straight-xstep-dy-neg-tol': dict(mouse=(100, 100), dest=(109, 94),
                                          speed=2, specificId=7),
    # 13. speed 16384: (SHORT)(3*speed) wraps to -16384, (SHORT)(4*speed) = 0;
    # dx=1 > 0 enters the diagonal, dy=0 hits the dead unchanged-point tail
    's13-speed-wrap-16384': dict(mouse=(100, 100), dest=(101, 100),
                                 speed=16384, specificId=7),
    # 14. negative speed: 4*speed = -8, 3*speed = -6 -- exe's movsx vs our
    # cwde truncation must agree through the whole gate ladder
    's14-speed-negative': dict(mouse=(100, 100), dest=(101, 102),
                               speed=-2, specificId=7),
    # 15. speed 0: every step and tolerance is zero; dx=1, dy=0 -> dead tail
    's15-speed-zero': dict(mouse=(100, 100), dest=(101, 100),
                           speed=0, specificId=7),
    # 16. vertical chase with dx == -4*speed (inclusive upper gate, dy out of tol)
    's16-vertical-chase-dx-edge': dict(mouse=(100, 100), dest=(96, 109),
                                       speed=2, specificId=7),
}

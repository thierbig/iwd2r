"""0x79C230 CVidInf::FullScreenFlip(bRenderCursor): saves the area under the
cursor (surface 4 to 5), draws the cursor on the back surface, flips, and puts
the background back -- from surface 5 with the previous frame's rectangle, or
from surface 4 with this frame's when there is no second cursor surface
(m field +0x14).  Lost and still-drawing results retry until the game shuts
down.  The blitter runs for real down to DirectDraw."""
import gfx_model as gm

STUBS = {'Flip3d': (0x7BE4E0, '?WindowedFlip3d@CVidInf@@QAEHH@Z', 'thiscall', 1),
         'RenderPointer': (0x79F950, '?RenderPointer@CVidInf@@UAEHI@Z', 'thiscall', 1),
         'Restore': (0x7AE140, '?RestoreBackground@CVidCell@@QAEXHHABVCRect@@@Z', 'thiscall', 3)}
CASE = gm.case(0x79C230, '?FullScreenFlip@CVidInf@@QAEHH@Z', 'CVidInf::FullScreenFlip', 'u32', STUBS)

LOST, DRAWING = gm.SURFACELOST, 0x8876021C
_B = dict(is3d=0, cursor=1, one=0, drawn=1, old=(5, 6, 30, 31), new=(8, 9, 33, 34), blt=(), flip=(), quit=0)
SETS = {'3d': dict(is3d=1), 'no-cursor': dict(cursor=0), 'cursor': {}, 'one-surface': dict(one=1),
        'not-drawn': dict(drawn=0), 'one-not-drawn': dict(one=1, drawn=0),
        'old-empty-x': dict(old=(5, 5, 5, 9)), 'old-empty-y': dict(old=(5, 9, 9, 9)),
        'new-empty-x': dict(one=1, new=(9, 5, 8, 9)), 'new-empty-y': dict(one=1, new=(5, 9, 9, 8)),
        'retry': dict(blt=(LOST, DRAWING, 0), flip=(DRAWING, LOST, 0)),
        'retry-quit': dict(blt=(LOST, DRAWING, 0), flip=(DRAWING, LOST, 0), quit=1),
        'other-error': dict(blt=(0x80004005,), flip=(0x80004005,))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=inp['is3d'], surfaces=6, stubs=STUBS)
    storage = gm.MODE + g.off('CVidInf', 'm_rPointerStorage')
    updated = gm.CHITIN + g.off('CChitin', 'm_bPointerUpdated')
    cell = g.blob(b'', 0x100)
    g.poke(gm.MODE + g.off('CVidInf', 'field_14'), 'I', inp['one'])
    g.poke(gm.MODE + g.off('CVidInf', 'm_pPointerVidCell'), 'I', cell)
    g.poke(storage, '4i', *inp['old'])
    g.poke(updated, 'I', 1)
    g.poke(gm.CHITIN + g.off('CChitin', 'field_1932'), 'I', inp['quit'])
    g.blt_rc, flips = list(inp['blt']), list(inp['flip'])

    def pointer(this, n):
        seen = [g.rd_rect(storage), g.read(updated, 'I')[0], n]
        g.write(storage, '4i', *inp['new'])
        return inp['drawn'], seen
    g.on('RenderPointer', pointer)
    g.on('Flip3d', lambda this, c: (7, [c]))
    g.on('Restore', lambda this, a, b, r: (0, [this == cell, a, b, g.rd_rect(r)]))
    g._flip = lambda this, o, f: (flips.pop(0) if flips else 0, [g.surf(this), o, f])
    m = g.start([inp['cursor']], this=gm.MODE)
    # The blitter's six routes as its constructor leaves them: DirectDraw's own.
    g.dx_blitter()
    return m

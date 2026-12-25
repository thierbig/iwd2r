"""CVidInf::WindowedFlip3d(BOOL) -- exe 0x7BE4E0.

With a cursor: the stored pointer rectangle (+0xE4) and CChitin's
m_bPointerUpdated are cleared and RenderPointer3d(0) draws the pointer.  Then
SwapBuffers on CVideo::m_hDC through its pointer cell (0xA0E170); always TRUE.
"""
import struct

from vid3d_fixture import Fixture, draw_case

NAMES = ('RenderPointer3d', 'SwapBuffers')
CASE = draw_case(0x7BE4E0, 'CVidInf::WindowedFlip3d', '?WindowedFlip3d@CVidInf@@QAEHH@Z', 'thiscall', NAMES, 'u32')

SETS = {
    'cursor': {'cursor': 1},
    'cursor_nonzero': {'cursor': 0x100},
    'no_cursor': {'cursor': 0},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, NAMES, 'thiscall', this=0x740,
                args=[('bRenderCursor', struct.pack('<I', inp['cursor']), 'val')])
    f.put(f.obj + f.o('CVidMode', 'm_rPointerStorage'), '<4i', 1, 2, 3, 4)
    f.put(f.ch('m_bPointerUpdated'), '<I', 1)
    f.put(f.ch('cVideo.m_hDC'), '<I', 0xDC01)
    # what the pointer drawing sees, to pin the order of the clears
    f.stub('RenderPointer3d', action=lambda _f, a: (0, [
        f.who(a[0]), a[1], f.get(f.obj + f.o('CVidMode', 'm_rPointerStorage'), '<4i'),
        f.get(f.ch('m_bPointerUpdated'))]))
    return f.m

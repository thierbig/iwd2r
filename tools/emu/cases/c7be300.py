"""CVidInf::RenderPointer3d(UINT) -- exe 0x7BE300.

Draws the mouse pointer once per frame.  Nothing when CChitin's
m_bPointerUpdated is set, the pointer is outside the window or disabled, or
there is no pointer cell.  Otherwise the flag is set, the position read under
its lock, and under the pointer lock the cell stores its background rectangle
(vtable +0x10, into +0xE4) and RenderPointerImage draws it clipped to that
rectangle, which the active engine then invalidates (vtable +0xC).

StoreBackground is a stub that changes the stored rectangle, so the clip of the
draw shows that it is read after the call.
"""
import struct

from vid3d_fixture import Fixture, draw_case

NAMES = ('RenderPointerImage',)
CASE = draw_case(0x7BE300, 'CVidInf::RenderPointer3d', '?RenderPointer3d@CVidInf@@QAEHI@Z', 'thiscall',
                 NAMES, 'u32', data=('gchitin', 'scrw', 'scrh'))

SETS = {
    'plain': {},
    'numbered': {'number': 7, 'pt': (-5, 1200), 'surface': 1},
    'negative_number': {'number': -1},
    'updated': {'updated': 1},
    'outside': {'inside': 0},
    'disabled': {'enabled': 0},
    'no_cell': {'cell': False},
    'wide_screen': {'screen': (1920, 1080), 'pt': (1919, 1079)},
}


def build(side, inp, pe, addrs, ctx):
    f = Fixture(side, pe, addrs, (), 'thiscall', this=0x740,
                args=[('nSurface', struct.pack('<I', inp.get('surface', 0)), 'val')])
    vm = {n: f.obj + f.o('CVidMode', n) for n in f.off['CVidMode']}
    cell = f.block('cell', 0x10)

    def store(_f, a):
        rec = [f.who(a[0]), a[1], a[2], f.get(a[3], '<4i'), f.who(a[4]), a[5] & 0xFF]
        f.store(a[4], '<4i', 11, 22, 33, 44)
        return 0, rec

    vt = f.vtable(cell)
    # +0x10 in the exe; MSVC orders our two overloads its own way, and only the
    # one with five arguments fits the call
    for off in (0x10,) if side == 'orig' else (0x10, 0x14):
        f.slot(vt, off, 'StoreBackground', 5, action=store)
    f.slot(f.vtable(f.engine), 0xC, 'InvalidateCursorRect', 1,
           action=lambda _f, a: (0, [f.who(a[0]), f.who(a[1]), f.get(a[1], '<4i')]))
    f.stub('RenderPointerImage')
    f.model_locks(position=f.ch('m_csPointerPosition'), pointer=vm['m_csRenderPointer'])
    f.put(vm['m_nPointerNumber'], '<i', inp.get('number', 0))
    f.put(vm['m_pPointerVidCell'], '<I', cell if inp.get('cell', True) else 0)
    f.put(vm['m_bPointerEnabled'], '<I', inp.get('enabled', 1))
    f.put(vm['m_bPointerInside'], '<I', inp.get('inside', 1))
    f.put(vm['m_rPointerStorage'], '<4i', 1, 2, 3, 4)
    f.put(f.ch('m_bPointerUpdated'), '<I', inp.get('updated', 0))
    f.put(f.ch('m_ptPointer'), '<2i', *inp.get('pt', (320, 240)))
    f.put(f.cell('scrw'), '<H', inp.get('screen', (800, 600))[0])
    f.put(f.cell('scrh'), '<H', inp.get('screen', (800, 600))[1])
    return f.m

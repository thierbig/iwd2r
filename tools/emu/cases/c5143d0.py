"""CMessageChapterDone::Run (exe 0x5143D0) - void thiscall(), a virtual: presses
Done on the chapter screen (0x5D4190), only while that screen is the active one
(0x5143DB).
"""
import lib_model
import msg_model

CASE = msg_model.message(
    0xC, 'CMessageChapterDone::Run', 'CMessageChapterDone::Run', 0x5143D0,
    ('map', '?Run@CMessageChapterDone@@UAEXXZ'),
    {**lib_model.extra('cstring'), **msg_model.extra('chapterdone')})

SETS = {'chapter-screen': dict(active=True), 'other-screen': dict(active=False)}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC, [])
    w = msg_model.World(lib_model.Lib(m, side, addrs), pe, addrs)
    chapter, world = w.block('chapter screen', 0x10), w.block('world', 0x10)
    w.p32(w.chitin + 0x1CA0, chapter)
    w.p32(w.chitin + 0x3C4, chapter if inp['active'] else world)
    w.stub('chapterdone')
    w.snapshot()
    return m

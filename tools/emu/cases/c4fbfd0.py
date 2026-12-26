"""CMessageCutSceneModeStatus::Run (exe 0x4FBFD0) - void thiscall(), a virtual:
turns the cut-scene mode of the game on or off.

  0x4FBFE3  in a dialog (mode 0x502) nothing starts: the cut-scene flag goes off
  0x4FC012  on: a host's visual pause ends first (0x4FC042, an assert when that
            fails), mode 0x142, flag on, the plain cursor with temporary cursor
            4, no scrolling in the shown area, and the world screen is selected
  0x4FC0F3  off: from mode 0x142 the mode becomes -1 and panel 1 of the world
            screen returns; the flag goes off in any mode
"""
import lib_model
import msg_model

CASE = msg_model.message(
    0x10, 'CMessageCutSceneModeStatus::Run', 'CMessageCutSceneModeStatus::Run', 0x4FBFD0,
    ('map', '?Run@CMessageCutSceneModeStatus@@UAEXXZ'),
    {**lib_model.extra('cstring', 'mem_ours'),
     **msg_model.extra('assert', 'togglepause', 'setcursor', 'getpanel', 'panel_active',
                       'panel_invalidate')})

SETS = {
    'on': dict(on=1),
    'on-other-byte': dict(on=0x80),
    'on-paused-host': dict(on=1, paused=1, host=1),
    'on-paused-client': dict(on=1, paused=1, host=0),
    'on-running-host': dict(on=1, paused=0, host=1),
    'on-pause-stays': dict(on=1, paused=1, host=1, toggled=0),
    'on-from-cutscene': dict(on=1, mode=0x142),
    'on-in-dialog': dict(on=1, mode=0x502),
    'off-from-cutscene': dict(on=0, mode=0x142),
    'off-other-mode': dict(on=0, mode=0x182),
    'off-in-dialog': dict(on=0, mode=0x502),
    'off-paused-host': dict(on=0, mode=0x142, paused=1, host=1),
    'second-area': dict(on=1, area=3),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    m.uc.mem_write(this + 0xC, bytes([inp['on'], 0x55]))
    world, active, manager, panel, cursor = (
        w.block(n, s) for n, s in (('world', 0x1200), ('active engine', 0x20), ('manager', 0x40),
                                   ('panel', 0x130), ('cursor', 0x40)))
    area = w.block('area', 0xB20, fill=7)
    w.p32(w.chitin + 0x1C88, world)
    w.p32(w.chitin + 0x3C4, active)
    w.p32(w.chitin + 0x1C50, cursor)
    w.session(host=inp.get('host', 1))
    w.vtable(world, {0xCC: ('GetManager', 0, manager)})
    w.vtable(active, {0x2C: ('SelectEngine', 1, 0)})
    w.p32(world + 0x13E, inp.get('paused', 0))
    w.p32(w.game + 0x43E2, inp.get('mode', 0x182))
    w.p32(w.game + 0x43E6, 0x5A)
    w.p8(w.game + 0x37E0, inp.get('area', 0))
    w.p32(w.game + 0x37E2 + 4 * inp.get('area', 0), area)
    w.stub('togglepause', inp.get('toggled', 1))
    w.stub('getpanel', panel)
    for key in ('setcursor', 'panel_active', 'panel_invalidate'):
        w.stub(key)
    w.snapshot()
    return m

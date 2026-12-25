"""CMessageRemoveItem::Run (exe 0x504250) - void thiscall(), a virtual: takes
the item out of one slot of a creature.

  0x504293  the target is asked for until it is neither shared nor denied;
            0x5042D2 a creature only
  0x5042F1  an item in the slot: Unequip(slot), then the slot is read AGAIN
            (0x50430E) for AddDisposableItem, and cleared; when the slot is the
            selected weapon the best melee weapon is taken (0x50432E)
  0x504341  the equipment is announced with a new CMessageSpriteEquipment, and
            the active screen refreshes the target's items (vtable +0xEC)
  0x5043B2  slots 0x2B..0x32: the quick weapon is emptied and its ability byte
            set to 0; slots 0xF..0x11: the quick item is emptied
  0x50458B  (slot - 0x2B) / 2, rounded towards zero, against the weapon set
            byte: 0x726F20 runs, and the button bar is rebuilt when the creature
            is the selected portrait (0x5045CC, the world screen's vtable +0xD0).
            So slot 0x2A also counts as weapon set 0

The quick slots are filled with a pattern, so the emptied one is compared byte by
byte, and every other byte of the creature must stay.
"""
import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS, TYPE_DOOR, TYPE_SPRITE

CASE = msg_model.message(
    0x10, 'CMessageRemoveItem::Run', 'CMessageRemoveItem::Run', 0x504250,
    ('map', '?Run@CMessageRemoveItem@@UAEXXZ'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), 'm_new_ours': ('map', '??2@YAPAXI@Z'),
     **msg_model.extra('getdeny', 'releasedeny', 'assert', 'unequip', 'dispose', 'melee',
                       'addmessage', 'equipmsg', 'f726F20', 'portraitnum', 'updatebuttons')})

SETS = {
    'pack': dict(slot=0x15),
    'pack-empty': dict(slot=0x15, item=False),
    'unequip-swaps': dict(slot=0x15, swap=True),
    'unequip-takes': dict(slot=0x15, swap=None),
    'quick-weapon-0': dict(slot=0x2B),
    'quick-weapon-1': dict(slot=0x2C, set=0),
    'quick-weapon-3': dict(slot=0x2E, set=0),
    'quick-weapon-7': dict(slot=0x32, set=3),
    'behind-weapons': dict(slot=0x33, item=False),
    'quick-item-0': dict(slot=0xF),
    'quick-item-2': dict(slot=0x11),
    'below-items': dict(slot=0xE),
    'above-items': dict(slot=0x12),
    'before-weapons': dict(slot=0x2A, set=0),
    'selected': dict(slot=0x2D, set=1, selected=0x2D),
    'selected-empty': dict(slot=0x2D, set=1, selected=0x2D, item=False),
    'not-shown': dict(slot=0x2D, set=1, portrait=2),
    'no-portrait': dict(slot=0x2D, set=1, portrait=-1, shown=-1),
    'no-portrait-word': dict(slot=0x2D, set=1, portrait=-1, shown=0xFFFF),
    'waits': dict(slot=0x15, rcs=[SHARED, DENIED, SUCCESS]),
    'gone': dict(slot=0x15, rcs=[BAD]),
    'not-a-creature': dict(slot=0x15, kind=TYPE_DOOR),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    slot = inp['slot']
    w.p32(this + 4, 0x1234)
    w.p16(this + 0xC, slot)
    sprite = w.block('sprite', 0x7300, fill=3)
    item, other, world, active = (w.block(n, s) for n, s in (
        ('item', 0x10), ('other item', 0x10), ('world', 0x1200), ('active engine', 0x20)))
    w.vtable(sprite, {4: ('GetObjectType', 0, inp.get('kind', TYPE_SPRITE))})
    w.vtable(world, {0xD0: ('GetSelectedCharacter', 0, inp.get('shown', 1))})
    w.vtable(active, {0xEC: ('UpdatePersonalItemStatus', 1, 0)})
    w.p32(w.chitin + 0x1C88, world)
    w.p32(w.chitin + 0x3C4, active)
    w.p32(sprite + 0x5C, 0x4321)
    cell = sprite + 0x4AD8 + 4 * slot
    w.p32(cell, item if inp.get('item', True) else 0)
    w.p8(sprite + 0x4BA4, inp.get('selected', 0x2B if slot != 0x2B else 0x2D))
    w.p8(sprite + 0x4C68, inp.get('set', 2))

    def unequip(a):
        if 'swap' in inp:
            w.p32(cell, other if inp['swap'] else 0)
        return 0

    def message(a):
        """The message object; only its first dword, the vtable, is used."""
        msg = w.lib.big_block(4)
        w.p32(a[0], vt)
        w.names[a[0]] = 'message'
        assert msg
        return a[0]

    vt = w.vtable(w.lib.big_block(4), {4: ('GetCommType', 0, 3)})
    w.stub('unequip', unequip)
    w.stub('equipmsg', message, lambda a: [w.name(a[1]), hex(a[2]), hex(a[3])])
    w.stub('portraitnum', inp.get('portrait', 1))
    for key in ('dispose', 'melee', 'addmessage', 'f726F20', 'updatebuttons'):
        w.stub(key)
    w.array({0x1234: (inp.get('rcs', [SUCCESS]), sprite)})
    w.snapshot()
    return m

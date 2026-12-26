"""0x4B8BE0 CGameEffectCreateItem::ApplyEffect(this, CGameSprite*).

The item goes to the first free slot of the pack (a party member's from 18, a
creature's from 15); a limited effect adds a Destroy Item for the time that is
left.  An item without a file ends the effect.  The resref of the Destroy Item is
not compared: the original leaves it unset.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8BE0, 'CGameEffectCreateItem')


def tune(m, inp, addrs):
    """The first slots from 15 on are taken."""
    import struct
    for k in range(min(inp['full'], 36)):
        m.uc.mem_write(m.pobj + 0x4AD8 + 4 * (15 + k), struct.pack('<I', 0x77))


build = t.builder(CASE, tune)

SETS = {
    f'{n}-portrait{p}-type{y:x}-full{k}-file{f}': {
        **s, 'full': k, 'res': b'POTN08', 'ret': {'GetCharacterPortraitNum': p, 'GetObjectType': y, 'FindKey': f}}
    for p, y in ((2, 0x31), (0xFFFF, 0x31), (0xFFFF, 0x11)) for k in (0, 5, 60) for f in (0, 1)
    for n, s in t.grid(amounts=(5, 0x10002), durations=(0, 1, 3), secondary=(1,), state=('clear',), flags=(0,)).items()
}

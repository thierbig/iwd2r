"""0x4BE740 CGameEffectSelectiveDamageBonus::ApplyEffect(this, CGameSprite*).

Flags 2 to 8 name the field of the object type the bonus is for; the bonus is
the second amount.  The bonus object is compared through the list.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BE740, 'CGameEffectSelectiveDamageBonus',
              extra={'anyone_orig': 0x8C7748, 'anyone_ours': ('map', '?ANYONE@CAIObjectType@@2V1@B')})


def tune(m, inp, addrs):
    """The bonus object holds an object type: compare it by content."""
    import struct
    anyone = addrs['anyone_' + m.side]
    m.uc.mem_write(anyone, struct.pack('<I', m.lib.new_chars(b'')) + bytes(6) + b'\xFF' * 4 + bytes(0x2E))

    def bonus(mc, a):
        return [mc.types['aitype'](a), mc.lib.u32(a + 0x3C)]
    for spec in m.stubs.values():
        if spec['name'] == 'AddTail':
            spec['action'] = lambda mc, raw: (0, [mc._norm(raw[0]), bonus(mc, raw[1])])


build = t.builder(CASE, tune)

SETS = {
    n: {**s, 'raw': {0x5C: (4, 3)}}
    for n, s in t.grid(flags=tuple(range(10)), amounts=(5, 0x102), durations=(1,), secondary=(1,), state=('clear',)).items()
}

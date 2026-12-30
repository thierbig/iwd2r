"""Compared stand-ins for the palette and string callees of the BAM
projectile constructors: CVidPalette::SetRange, CVidCell::SetPalette and
CString::operator=(const char*).

The family's cases (c5319a0 is the fixture) marked these three inline_ok
because their arguments are per-side addresses -- the palette sits at
another offset in ours and the master bitmap is reached through a planted
game -- and inline_ok drops the whole call record, the SetRange constants
with it.  These stubs make the writes the old ones made and record what
does compare across the images:

    receiver   'this+<member>' when the address is that member of the
               object under test (by the side's own offset), else the
               address, so a callee on the wrong member shows
    WORD       at its width (x86 leaves the high bits of a sub-dword
               argument loose)
    bitmap&    'master' when it is the pointer the fixture planted, else
               the address
    char*      the bytes

    bam_ctor.stubs(m, side, addrs, ctx, master)   # after the fixture's
                                                  # plants; addrs needs
                                                  # setrange_*, setpalette_*,
                                                  # cstr_assign_*
"""
import struct

T = 'thiscall'


class Kit:
    def __init__(self, m, side, ctx):
        self.m = m
        self.off = ctx['off'][side]

    def member(self, a, name):
        """The address as a member of the object under test."""
        m = self.m
        if a == m.this_addr + self.off[name]:
            return 'this+' + name
        return 'NOT-this+' + name + ':' + m._norm(a)

    def stub(self, name, addr, nargs, action):
        self.m.add_stub({'name': name, 'kind': 'code', 'addr': addr,
                         'conv': T, 'nargs': nargs, 'pop': 4 * nargs,
                         'action': action})

    def setrange(self, addr, member, master):
        """void CVidPalette::SetRange(WORD first, WORD last, CVidBitmap&)."""
        kit = self

        def action(mm, raw):
            return 0, [kit.member(raw[0], member), '%#x' % (raw[1] & 0xFFFF),
                       '%#x' % (raw[2] & 0xFFFF),
                       'master' if raw[3] == master else mm._norm(raw[3])]
        self.stub('CVidPalette::SetRange', addr, 3, action)

    def setpalette(self, addr, member):
        """void CVidCell::SetPalette(const CVidPalette&)."""
        kit = self

        def action(mm, raw):
            return 0, [mm._norm(raw[0]), kit.member(raw[1], member)]
        self.stub('CVidCell::SetPalette', addr, 1, action)

    def cstr_assign(self, addr, member):
        """CString& CString::operator=(const char*): the machine's
        'assign_ecx' primitive with deref off -- the argument IS the char*,
        each side stores its own image's pointer for the empty string."""
        kit = self

        def action(mm, raw):
            ecx = raw[0]
            val = raw[1] & 0xFFFFFFFF
            mm.uc.mem_write(ecx, struct.pack('<I', val))
            mm._rec_write(ecx, 4, val)
            return ecx, [kit.member(ecx, member), mm._cstr_at(raw[1])]
        self.stub('CString::operator=(const char*)', addr, 1, action)


def stubs(m, side, addrs, ctx, master, palette='m_palette',
          string='m_sVisualEffect'):
    """The three stand-ins for one side."""
    k = Kit(m, side, ctx)
    k.setrange(addrs['setrange_' + side], palette, master)
    k.setpalette(addrs['setpalette_' + side], palette)
    if 'cstr_assign_' + side in addrs:
        k.cstr_assign(addrs['cstr_assign_' + side], string)
    return k

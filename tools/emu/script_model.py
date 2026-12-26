"""AI objects by content, and the shared parts of the CAIScriptFile parser cases
(0x415080, 0x41D3C0).

The parsers run on lib_model's strings, so their own string helpers
(ReadToChar, ReadAfterChar, GetParameter, GetConstFile, ParsePoint) run for
real on both sides.  What needs an identifier list from the game data is
stubbed here with an answer computed from the text it was given, so a value
that lands in the wrong field, or was read from the wrong parameter, shows.
"""
import struct
import zlib

# CAIObjectType (exe offsets, src/CAIObjectType.h): name, offset, size
OBJECT = (('m_nEnemyAlly', 0x04, 1), ('m_nGeneral', 0x05, 1), ('m_nRace', 0x06, 1),
          ('m_nSubRace', 0x07, 1), ('m_nClass', 0x08, 1), ('m_nInstance', 0x0A, 4),
          ('m_SpecialCase', 0x0E, 5), ('m_nSpecific', 0x13, 1), ('m_nGender', 0x14, 1),
          ('m_nAlignment', 0x15, 1), ('m_nAvClass', 0x16, 1), ('m_nClassMask', 0x18, 4),
          ('m_nLocationType', 0x1C, 4), ('m_ptCenter', 0x20, 8), ('m_nRadius', 0x28, 4),
          ('m_rect', 0x2C, 16))
OBJECT_SIZE = 0x3C
# CAIAction (src/CAIAction.h)
ACTION = (('m_actionID', 0x00, 2), ('m_specificID', 0xB6, 4), ('m_specificID2', 0xBA, 4),
          ('m_specificID3', 0xBE, 4), ('m_dest', 0xCA, 8), ('m_internalFlags', 0xD2, 4))
ACTION_OBJECTS = (('m_actorID', 0x02), ('m_acteeID', 0x3E), ('m_acteeID2', 0x7A))
ACTION_STRINGS = (('m_string1', 0xC2), ('m_string2', 0xC6))
ACTION_SIZE = 0xD6

EXTRA = {
    'parseint_orig': 0x41D250,
    'parseint_ours': ('map', '?ParseInt@CAIScriptFile@@QAEHVCString@@0@Z'),
    'parseerror_orig': 0x41D310,
    'parseerror_ours': ('map', '?ParseError@CAIScriptFile@@QAEXVCString@@@Z'),
}


class Objects:
    """Plants and reads CAIObjectType and CAIAction objects."""

    def __init__(self, lib, pe):
        self.lib, self.m, self.side = lib, lib.m, lib.side
        self.off = {}
        if self.side == 'ours':
            import layout
            from pathlib import Path
            pdb = Path(pe.path).with_suffix('.pdb')
            for cls in ('CAIObjectType', 'CAIAction'):
                self.off.update({(cls, n): o for n, (o, _s)
                                 in layout.our_offsets(pdb, cls).items()})

    def at(self, cls, name, exe_off):
        return self.off.get((cls, name), exe_off)

    def put_object(self, addr, text):
        """An object whose every field follows from `text`, a rectangle."""
        data = zlib.crc32(text)
        for i, (name, off, size) in enumerate(OBJECT):
            value = b''.join(struct.pack('<I', zlib.crc32(b'%d.%d' % (i, j), data) | 1)
                             for j in range(4))[:size]
            if name == 'm_nLocationType':
                value = struct.pack('<I', 2)
            self.m.uc.mem_write(addr + self.at('CAIObjectType', name, off), value)
        self.lib.put(addr + self.at('CAIObjectType', 'm_sName', 0), b'<' + text + b'>')

    def object(self, addr):
        """An object by content.  The location is a union in effect: the exe's
        operator= (0x40B741) copies the rectangle for type 2, the centre and
        radius for type 1 and neither otherwise, so only that part counts."""
        get = {n: bytes(self.m.uc.mem_read(addr + self.at('CAIObjectType', n, o), s))
               for n, o, s in OBJECT}
        kind = struct.unpack('<I', get['m_nLocationType'])[0]
        if kind != 2:
            del get['m_rect']
        if kind != 1:
            del get['m_ptCenter'], get['m_nRadius']
        out = [f'{n}={v[::-1].hex() if len(v) <= 4 else v.hex()}' for n, v in get.items()]
        return [self.lib.get(addr + self.at('CAIObjectType', 'm_sName', 0))] + out

    def action(self, addr):
        out = []
        for n, o, s in ACTION:
            v = bytes(self.m.uc.mem_read(addr + self.at('CAIAction', n, o), s))
            out.append(f'{n}={v[::-1].hex() if s <= 4 else v.hex()}')
        for n, o in ACTION_STRINGS:
            out.append(f'{n}={self.lib.get(addr + self.at("CAIAction", n, o))}')
        for n, o in ACTION_OBJECTS:
            out.append([n] + self.object(addr + self.at('CAIAction', n, o)))
        return out


class Script(Objects):
    """Objects, plus the parser helpers that need game data."""

    def __init__(self, lib, pe, addrs):
        super().__init__(lib, pe)
        self.addrs = addrs
        self.stub('ParseInt', 'parseint', 2, self.parse_int)
        self.stub('ParseError', 'parseerror', 1, self.parse_error)

    def stub(self, name, key, nargs, action):
        self.m.add_stub({'name': name, 'kind': 'code', 'addr': self.addrs[f'{key}_{self.side}'],
                         'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    # CStrings passed by value: the argument slot is the object, so it holds
    # the character pointer.
    def parse_int(self, m, a):
        text, ids = self.lib.chars(a[1]), self.lib.chars(a[2])
        return zlib.crc32(text + b'|' + ids), [text, ids]

    def parse_error(self, m, a):
        return 0, [self.lib.chars(a[1])]

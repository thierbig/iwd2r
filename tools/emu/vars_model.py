"""The game's variables, for cases that read or write them (0x45EDE0, 0x50A820).

Plants the main object, the game, its areas and their variable lists (the
game's, an area's, a sprite's, and the named creatures of both), and answers the
calls that reach them.  Every lookup and store is recorded by content: which
list, which name, which value.
"""
import struct

from lib_model import _signed

EXTRA = {
    'gbaldur_orig': 0x8CF6DC,
    'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    'vt_hash_ours': ('map', '??_7CVariableHash@@6B@'),
    'vt_named_ours': ('map', '??_7CNamedCreatureVariableHash@@6B@'),
    'vt_object_ours': ('map', '??_7CGameSprite@@6B@'),
    'findkey_ours': ('map', '?FindKey@CVariableHash@@UAEPAVCVariable@@VCString@@@Z'),
    'addkey_ours': ('map', '?AddKey@CVariableHash@@UAEHAAVCVariable@@@Z'),
    'removekey_ours': ('map', '?RemoveKey@CNamedCreatureVariableHash@@UAEHVCString@@HH@Z'),
    'getarea_orig': 0x5B7510,
    'getarea_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
}
TYPE_SPRITE = 0x31                          # CGameObject::TYPE_SPRITE (0x84C507)
VAR_VALUE, VAR_SIZE = 0x28, 0x54            # CVariable is a file record (CAreaVariable)


class Vars:
    """`known` maps (list, NAME) to a value; lists are 'game', 'locals' and
    'area:<name>'.  `areas` names the loaded areas."""

    def __init__(self, lib, pe, addrs, known=None, areas=()):
        self.lib, self.m, self.side, self.addrs = lib, lib.m, lib.side, addrs
        m, side, pack = self.m, self.side, struct.pack
        self.off = {'chitin.game': 0x1C54, 'chitin.msgs': 0x4980, 'game.vars': 0x47FC,
                    'game.named': 0x4808, 'game.objects': 0x372C, 'area.vars': 0xACE,
                    'area.named': 0xADA, 'object.area': 0x12, 'object.id': 0x5C,
                    'object.type': 4, 'sprite.locals': 0x72B2}
        if side == 'ours':
            import layout
            from pathlib import Path
            self.pdb = Path(pe.path).with_suffix('.pdb')
            at = lambda cls, name: layout.our_offsets(self.pdb, cls)[name][0]
            self.off = {'chitin.game': at('CBaldurChitin', 'm_pObjectGame'),
                        'chitin.msgs': at('CBaldurChitin', 'm_cMessageHandler'),
                        'game.vars': at('CInfGame', 'm_variables'),
                        'game.named': at('CInfGame', 'm_namedCreatures'),
                        'game.objects': at('CInfGame', 'm_cObjectArray'),
                        'area.vars': at('CGameArea', 'm_variables'),
                        'area.named': at('CGameArea', 'm_namedCreatures'),
                        'object.area': at('CGameObject', 'm_pArea'),
                        'object.id': at('CGameObject', 'm_id'),
                        'object.type': at('CGameObject', 'm_objectType'),
                        'sprite.locals': at('CGameSprite', 'm_pLocalVariables')}
        off = self.off
        self.chitin = lib.big_block(off['chitin.msgs'] + 4)
        self.game = lib.big_block(off['game.named'] + 0x10)
        self.locals = lib.big_block(0x10)
        m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', self.chitin))
        m.uc.mem_write(self.chitin + off['chitin.game'], pack('<I', self.game))
        self.areas = {n: lib.big_block(off['area.named'] + 0x10) for n in areas}
        self.lists = {self.game + off['game.vars']: 'game', self.locals: 'locals',
                      self.game + off['game.named']: 'named game'}
        for name, area in self.areas.items():
            m.uc.mem_write(area, name.encode() + b'\0')
            self.lists[area + off['area.vars']] = f'area:{name}'
            self.lists[area + off['area.named']] = f'named area:{name}'
        if side == 'orig':
            # AddKey +0, FindKey +4, RemoveKey +0x1C, all through the vtable
            vt = lib.big_block(0x20)
            where = {'addkey': vt, 'findkey': vt + 4, 'removekey': vt + 0x1C}
            for at in self.lists:
                m.uc.mem_write(at, pack('<I', vt))
        else:
            where = {k: addrs[k + '_ours'] for k in ('addkey', 'findkey', 'removekey')}
            for at, name in self.lists.items():
                m.uc.mem_write(at, pack('<I', addrs['vt_named_ours' if name.startswith('named')
                                                    else 'vt_hash_ours']))
        self.vars = {}
        for (where_, name), value in (known or {}).items():
            var = m._bump(VAR_SIZE)
            m.uc.mem_write(var, name.encode())
            m.uc.mem_write(var + VAR_VALUE, pack('<i', value))
            self.vars[where_, name] = var
        for name, key, nargs, action in (('AddKey', 'addkey', 1, self.addkey),
                                         ('FindKey', 'findkey', 1, self.findkey),
                                         ('RemoveKey', 'removekey', 3, self.removekey)):
            m.add_stub({'name': name, 'kind': 'iat' if side == 'orig' else 'code',
                        'addr': where[key], 'conv': 'thiscall', 'nargs': nargs,
                        'pop': 4 * nargs, 'action': action})
        m.add_stub({'name': 'GetArea', 'kind': 'code', 'addr': addrs['getarea_' + side],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'action': self.getarea})
        m.at_end.append(lambda: ['variables', {k: _signed(lib.u32(v + VAR_VALUE))
                                               for k, v in self.vars.items()}])

    def addkey(self, m, a):
        raw = bytes(m.uc.mem_read(a[1], VAR_SIZE))
        # Behind its first NUL a name field is padding.
        return 1, [self.lists[a[0]], raw[:0x20].split(b'\0')[0], raw[0x20:0x34].hex(),
                   raw[0x34:].split(b'\0')[0]]

    def findkey(self, m, a):
        name = self.lib.chars(a[1])
        return self.vars.get((self.lists[a[0]], name.decode()), 0), [self.lists[a[0]], name]

    def removekey(self, m, a):
        return 1, [self.lists[a[0]], self.lib.chars(a[1]), a[2], hex(a[3])]

    def getarea(self, m, a):
        name = self.lib.chars(a[1])
        return self.areas.get(name.decode(), 0), [a[0] == self.game, name]

    def plant_object(self, obj, sprite, obj_id, area=None):
        """A game object: a sprite, or something else with a different type."""
        m, off, pack = self.m, self.off, struct.pack
        if self.side == 'orig':
            vt = self.lib.big_block(0x10)
            m.add_stub({'name': 'GetObjectType', 'kind': 'iat', 'addr': vt + 4,
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': lambda _m, a: (m.uc.mem_read(a[0] + 4, 1)[0], None)})
        else:
            vt = self.addrs['vt_object_ours']
        m.uc.mem_write(obj, pack('<I', vt))
        m.uc.mem_write(obj + off['object.type'], bytes([TYPE_SPRITE if sprite else TYPE_SPRITE - 1]))
        m.uc.mem_write(obj + off['object.id'], pack('<I', obj_id))
        m.uc.mem_write(obj + off['object.area'], pack('<I', self.areas[area] if area else 0))
        if sprite:
            m.uc.mem_write(obj + off['sprite.locals'], pack('<I', self.locals))

"""Shared fixture for the CMultiplayerSettings cases (0x517510..0x519523).

One network, one game and one main object, planted at the exe's offsets, which
are ours too apart from MOVED (offsets() checks), so everything the class
reads runs for real on both sides: the CNetwork lookups (GetPlayerID,
GetPlayerName, FindPlayerLocationByID), CGamePermission and the game's own
getters.  Stubbed are only the functions that leave the class: the
CBaldurMessage senders, the object array, the screens, the string and memory
library (lib_model).  A stub records its receiver by name, its arguments at
their declared width, a CString argument by its text, and a checksum of the
object and of the planted blocks at the time of the call, so a store that
moves across a call shows up.  Every byte the function changes in the network,
the game, the main object or a screen is compared after the run.
"""
import struct
import zlib

import lib_model

T, C = 'thiscall', 'cdecl'

EXTRA = {
    'gchitin_orig': 0x8CF6D8,
    'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'gbaldur_orig': 0x8CF6DC,
    'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    'assert_orig': 0x780C00,
    'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    'sendfull_orig': 0x42B2B0,
    'sendfull_ours': ('map', '?SendFullSettingsToClients@CBaldurMessage@@QAEHABVCString@@@Z'),
    'sendperm_orig': 0x42B490,
    'sendperm_ours': ('map', '?SendPermissionToServer@CBaldurMessage@@QAEHABVCString@@HE@Z'),
    'sendpready_orig': 0x42B700,
    'sendpready_ours': ('map', '?SendPlayerReadyToServer@CBaldurMessage@@QAEEIE@Z'),
    'sendcontrol_orig': 0x42B8B0,
    'sendcontrol_ours': ('map', '?SendCharacterControlToServer@CBaldurMessage@@QAEHAAVCString@@HEE@Z'),
    'sendcready_orig': 0x42BC00,
    'sendcready_ours': ('map', '?SendCharacterReadyToServer@CBaldurMessage@@QAEHHE@Z'),
    'sendgore_orig': 0x42BEB0,
    'sendgore_ours': ('map', '?SendGoreRequirementToServer@CBaldurMessage@@QAEHII@Z'),
    'sendimport_orig': 0x42C0E0,
    'sendimport_ours': ('map', '?SendImportingOptionToServer@CBaldurMessage@@QAEHE@Z'),
    'sendstore_orig': 0x42C390,
    'sendstore_ours': ('map', '?SendRestrictStoreOptionToServer@CBaldurMessage@@QAEHE@Z'),
    'sendjoin_orig': 0x42C640,
    'sendjoin_ours': ('map', '?SendJoinRequestOptionToServer@CBaldurMessage@@QAEHE@Z'),
    'sendstatus_orig': 0x42C8F0,
    'sendstatus_ours': ('map', '?SendCharacterSlotStatusToServer@CBaldurMessage@@QAEEFE@Z'),
    'sendlock_orig': 0x42CCA0,
    'sendlock_ours': ('map', '?SendArbitrationLockStatus@CBaldurMessage@@QAEEEE@Z'),
    'sendinput_orig': 0x42CEF0,
    'sendinput_ours': ('map', '?SendArbitrationLockAllowInput@CBaldurMessage@@QAEEE@Z'),
    'upddemand_orig': 0x42D860,
    'upddemand_ours': ('map', '?UpdateDemandCharacters@CBaldurMessage@@QAEXEHE@Z'),
    'bcastslot_orig': 0x42DCF0,
    'bcastslot_ours': ('map', '?BroadcastUpdateCharacterSlot@CBaldurMessage@@QAEXEHE@Z'),
    'demandslot_orig': 0x42F100,
    'demandslot_ours': ('map', '?DemandCharacterSlot@CBaldurMessage@@QAEEFEF@Z'),
    'suggest_orig': 0x430720,
    'suggest_ours': ('map', '?ObjectControlSuggestion@CBaldurMessage@@QAEHIH@Z'),
    'addmsg_orig': 0x4F7500,
    'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
    'getdeny_orig': 0x599C70,
    'getdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    'getshare_orig': 0x599A50,
    'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
    'reldeny_orig': 0x59A010,
    'reldeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
    'clearslot_orig': 0x5BD530,
    'clearslot_ours': ('map', '?ClearCharacterSlot@CInfGame@@QAEHH@Z'),
    'spr723bf0_orig': 0x723BF0,
    'spr723bf0_ours': ('map', '?sub_723BF0@CGameSprite@@QAEXEE@Z'),
    'joinenabled_orig': 0x7A5800,
    'joinenabled_ours': ('map', '?SetJoinEnabled@CNetwork@@QAEXE@Z'),
    'sessopts_orig': 0x7A66E0,
    'sessopts_ours': ('map', '?SetInSessionOptions@CNetwork@@QAEEXZ'),
    'kick_orig': 0x7A6D10,
    'kick_ours': ('map', '?KickPlayer@CNetwork@@QAEEIE@Z'),
    'dlgcolors_orig': 0x4845C0,
    'dlgcolors_ours': ('map', '?UpdateDialogColors@CGameDialogSprite@@QAEXXZ'),
    'getpanel_orig': 0x4D4000,
    'getpanel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
    'setactive_orig': 0x4D3980,
    'setactive_ours': ('map', '?SetActive@CUIPanel@@QAEXH@Z'),
    'invalidate_orig': 0x4D3810,
    'invalidate_ours': ('map', '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z'),
    'storepanel_orig': 0x673FE0,
    'storepanel_ours': ('map', '?UpdateMainPanel@CScreenStore@@QAEXXZ'),
    'mappanel_orig': 0x69A4B0,
    'mappanel_ours': ('map', '?UpdateMainPanel@CScreenWorldMap@@QAEXXZ'),
    'vt_msg101_orig': 0x84D3D0,
    'vt_msg101_ours': ('map', '??_7CMessage101@@6B@'),
    'vt_world_ours': ('map', '??_7CScreenWorld@@6B@'),
    'getmanager_ours': ('map', '?GetManager@CBaldurEngine@@UAEPAVCUIManager@@XZ'),
    'vt_chitin_ours': ('map', '??_7CBaldurChitin@@6B@'),
    'inifile_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
    'profint_orig': 0x847310,           # IAT cell of GetPrivateProfileIntA
    'profint_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
    'strn_orig': 0x7FA7F5,              # CString(LPCTSTR, int)
    'strn_ours': ('map', '??0CString@@QAE@PBDH@Z'),
    'new_orig': 0x7FC95B,
    'new_ours': ('map', '??2@YAPAXI@Z'),
    'newarr_ours': ('map', '??_U@YAPAXI@Z'),
    **lib_model.extra('cstring', 'mem_ours'),
}

# name: (key, argument decoders, result)
CALLS = {
    'SendFullSettingsToClients': ('sendfull', ['str'], 1),
    'SendPermissionToServer': ('sendperm', ['str', 'i', 'b'], 1),
    'SendPlayerReadyToServer': ('sendpready', ['i', 'b'], 1),
    'SendCharacterControlToServer': ('sendcontrol', ['str', 'i', 'b', 'b'], 1),
    'SendCharacterReadyToServer': ('sendcready', ['i', 'b'], 1),
    'SendGoreRequirementToServer': ('sendgore', ['i', 'i'], 1),
    'SendImportingOptionToServer': ('sendimport', ['b'], 1),
    'SendRestrictStoreOptionToServer': ('sendstore', ['b'], 1),
    'SendJoinRequestOptionToServer': ('sendjoin', ['b'], 1),
    'SendCharacterSlotStatusToServer': ('sendstatus', ['h', 'b'], 1),
    'SendArbitrationLockStatus': ('sendlock', ['b', 'b'], 1),
    'SendArbitrationLockAllowInput': ('sendinput', ['b'], 1),
    'UpdateDemandCharacters': ('upddemand', ['b', 'i', 'b'], 0),
    'BroadcastUpdateCharacterSlot': ('bcastslot', ['b', 'i', 'b'], 0),
    'DemandCharacterSlot': ('demandslot', ['h', 'b', 'h'], 1),
    'ObjectControlSuggestion': ('suggest', ['i', 'i'], 1),
    'AddMessage': ('addmsg', ['msg', 'i'], 1),
    'GetDeny': ('getdeny', ['i', 'b', 'sprite', 'i'], 0),
    'GetShare': ('getshare', ['i', 'b', 'sprite', 'i'], 0),
    'ReleaseDeny': ('reldeny', ['i', 'b', 'i'], 0),
    'ClearCharacterSlot': ('clearslot', ['i'], 1),
    'CGameSprite::sub_723BF0': ('spr723bf0', ['b', 'b'], 0),
    'SetJoinEnabled': ('joinenabled', ['b'], 0),
    'SetInSessionOptions': ('sessopts', [], 1),
    'KickPlayer': ('kick', ['i', 'b'], 1),
    'UpdateDialogColors': ('dlgcolors', [], 0),
    'GetPanel': ('getpanel', ['i'], 'panel'),
    'SetActive': ('setactive', ['i'], 0),
    'InvalidateRect': ('invalidate', ['i'], 0),
    'CScreenStore::UpdateMainPanel': ('storepanel', [], 0),
    'CScreenWorldMap::UpdateMainPanel': ('mappanel', [], 0),
}

THIS_SIZE = 0xC6
AREA_NAME = 0x9A
NET, GAME_OBJECTS = 0x952, 0x372C
# exe offsets, from the listings; ours must agree unless named in MOVED
LAYOUT = {
    'CChitin': {'cNetwork': NET, 'pActiveEngine': 0x3C4},
    'CNetwork': {'m_nServiceProvider': 0x1C, 'm_idLocalPlayer': 0x6FA,
                 'm_bConnectionEstablished': 0x6E0, 'm_bIsHost': 0x6E1,
                 'm_psPlayerName': 0x736, 'm_pPlayerID': 0x74E,
                 'm_pbPlayerVisible': 0x766, 'field_772': 0x772,
                 'm_nLocalPlayer': 0x78A, 'm_nHostPlayer': 0x78E},
    'CBaldurChitin': {'m_pObjectGame': 0x1C54, 'm_pEngineWorld': 0x1C88,
                      'm_pEngineStore': 0x1C8C, 'm_pEngineWorldMap': 0x1C9C,
                      'm_cBaldurMessage': 0x4888, 'm_cMessageHandler': 0x4980},
    'CInfGame': {'m_bGameLoaded': 0x1B7E, 'm_singlePlayerPermissions': 0x1BAA,
                 'm_cObjectArray': GAME_OBJECTS, 'm_characters': 0x3816,
                 'm_characterPortraits': 0x382E, 'm_nCharacters': 0x3846,
                 'm_gameSave': 0x422C, 'm_cOptions': 0x43EA},
    'CScreenWorld': {'m_internalLoadedDialog': 0xEB0, 'm_bInControlOfDialog': 0x10EA,
                     'm_bInControlOfStore': 0x10EB, 'm_idPendingMapWorldController': 0x116A},
    'CScreenWorldMap': {'m_bInControl': 0x104E},
    'CMultiplayerSettings': {
        'm_pcPermissions': 0, 'm_cDefaultPermissions': 0x30, 'm_pnPlayerReady': 0x38,
        'm_pnCharacterControlledByPlayer': 0x50, 'm_pbCharacterReady': 0x68,
        'm_pnCharacterStatus': 0x6E, 'm_pnLoadGameControlledByPlayer': 0x74,
        'm_bRefreshCharacters': 0x8C, 'm_nImportingBitField': 0x8D,
        'm_bRestrictStoreOption': 0x8E, 'm_bJoinRequests': 0x8F,
        'm_bArbitrationLockStatus': 0x90, 'm_bArbitrationLockAllowInput': 0x91,
        'm_ptAreaStart': 0x92, 'm_sAreaName': AREA_NAME, 'm_idHostPermittedDialog': 0x9E,
        'm_nHostPermittedDialogDelay': 0xA2, 'm_bHostPermittedDialog': 0xA6,
        'm_bHostPermittedStore': 0xA7, 'm_idHostPermittedStore': 0xA8, 'field_AC': 0xAC,
        'field_B2': 0xB2, 'm_bFirstConnected': 0xB8, 'm_nDifficultyLevel': 0xBA,
        'm_nDifficultyMultiplier': 0xBE, 'm_nMPDifficultyMultiplier': 0xC2},
    'CMessage': {'m_targetId': 4, 'm_sourceId': 8},
    'CMessage101': {'field_C': 0xC, 'field_D': 0xD},
}
MOVED = {('CBaldurChitin', 'm_cBaldurMessage'), ('CBaldurChitin', 'm_cMessageHandler'),
         ('CScreenWorldMap', 'm_bInControl')}
O = {k: v for part in ('CMultiplayerSettings',) for k, v in LAYOUT[part].items()}
MODE = 0x422C + 0x1B6                   # CInfGame::m_gameSave.m_mode, 0x43E2
IDS = (0x101, 0x202, 0x303, 0x404, 0, 0)

WORLD = {
    'open': 1, 'host': 1, 'ids': IDS, 'visible': (1, 1, 1, 0, 0, 0),
    'names': (b'Ann', b'Bob', b'Cid', b'Dot', b'', b''),
    'local': 0, 'local_id': None, 'hostnum': 0, 'provider': 3, 'kicked': (0,) * 6,
    'loaded': 1, 'fixed': (0x51, 0x52, 0x53, 0x54, 0x55, -1),
    'portraits': (0x55, 0x54, 0x53, 0x52, 0x51, -1), 'count': 5,
    'mode': 0x10, 'active': 'world', 'pending': 0x777,
    'gore': 1, 'goreopt': 0,
    'deny': (0,), 'area': b'AR1000', 'ini': 3,
    'assert_text': True,
}


def fields(**kw):
    """{offset: bytes} of CMultiplayerSettings members given by name.  A tuple
    fills an array from its first element, a dict {index: value} single ones."""
    width = {'m_pnPlayerReady': 4, 'm_pnCharacterControlledByPlayer': 4,
             'm_pnLoadGameControlledByPlayer': 4, 'm_ptAreaStart': 4,
             'm_idHostPermittedDialog': 4, 'm_nHostPermittedDialogDelay': 4,
             'm_idHostPermittedStore': 4, 'm_nDifficultyLevel': 4,
             'm_nDifficultyMultiplier': 4, 'm_nMPDifficultyMultiplier': 4}
    out = {}
    for name, value in kw.items():
        w = width.get(name, 1)
        items = value.items() if isinstance(value, dict) else \
            enumerate(value if isinstance(value, tuple) else (value,))
        for i, v in items:
            out[O[name] + w * i] = (v & ((1 << 8 * w) - 1)).to_bytes(w, 'little')
    return out


def flag(v):
    """A BOOLEAN or BYTE argument with rubbish above its byte."""
    return 0xC5D6E700 | v


def _signed(v, fmt):
    size = struct.calcsize(fmt)
    return struct.unpack('<' + fmt, struct.pack('<I', v)[:size])[0]


def offsets(side, pe):
    """{member: offset} of the MOVED members on this side."""
    if side == 'orig':
        return {name: LAYOUT[cls][name] for cls, name in MOVED}
    from pathlib import Path

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    out = {}
    for cls, members in LAYOUT.items():
        ours = layout.our_offsets(pdb, cls)
        for name, off in members.items():
            if (cls, name) in MOVED:
                out[name] = ours[name][0]
            else:
                assert ours[name][0] == off, f'{cls}::{name}: ours {ours[name][0]:#x}, exe {off:#x}'
    return out


class World:
    def __init__(self, m, side, addrs, inp, off):
        self.m, self.side, self.addrs = m, side, addrs
        self.w = w = {**WORLD, **inp}
        self.deny = list(w['deny'])
        lib = self.lib = lib_model.Lib(m, side, addrs)
        big = lib.big_block
        self.chitin, self.game = big(0x5000), big(0x5000)
        self.world, self.store, self.map = big(0x2000), big(0x2000), big(0x2000)
        self.manager, self.sprite, self.panels = big(0x40), big(0x1000), big(0x1000)
        self.watched = {'chitin': (self.chitin, 0x5000), 'game': (self.game, 0x5000),
                        'world': (self.world, 0x2000), 'store': (self.store, 0x2000),
                        'sprite': (self.sprite, 0x1000)}
        self.in_control = self.map + off['m_bInControl']
        self.labels = {
            m.this_addr: 'this', self.chitin + NET: 'cNetwork',
            self.chitin + off['m_cBaldurMessage']: 'm_cBaldurMessage',
            self.chitin + off['m_cMessageHandler']: 'm_cMessageHandler',
            self.game: 'game', self.game + GAME_OBJECTS: 'm_cObjectArray',
            self.world: 'm_pEngineWorld', self.world + 0xEB0: 'm_internalLoadedDialog',
            self.store: 'm_pEngineStore', self.map: 'm_pEngineWorldMap',
            self.manager: 'manager', self.sprite: 'sprite'}
        self.plant()
        self.stubs()
        self.start = {k: self.read(*v) for k, v in self.watched.items()}
        m.at_end.append(self.changes)

    # -- memory -----------------------------------------------------------
    def read(self, addr, size):
        return bytes(self.m.uc.mem_read(addr, size))

    def put(self, addr, fmt, *values):
        self.m.uc.mem_write(addr, struct.pack('<' + fmt, *values))

    def plant(self):
        w, lib, net, game = self.w, self.lib, self.chitin + NET, self.game
        for g in ('gchitin_', 'gbaldur_'):
            self.put(self.addrs[g + self.side], 'I', self.chitin)
        self.put(net + 0x1C, 'i', w['provider'])
        self.put(net + 0x6E0, '2B', w['open'], w['host'])
        local_id = w['local_id'] if w['local_id'] is not None else w['ids'][w['local']]
        self.put(net + 0x6FA, 'I', local_id)
        self.put(net + 0x74E, '6I', *w['ids'])
        self.put(net + 0x766, '6B', *w['visible'])
        self.put(net + 0x772, '6I', *w['kicked'])
        self.put(net + 0x78A, '2i', w['local'], w['hostnum'])
        for i, name in enumerate(w['names']):
            self.put(net + 0x736 + 4 * i, 'I', lib.new_chars(name))
        engines = {'world': self.world, 'store': self.store, 'map': self.map}
        self.put(self.chitin + 0x3C4, 'I', engines[w['active']])
        self.put(self.chitin + 0x1C54, 'I', game)
        self.put(self.chitin + 0x1C88, '2I', self.world, self.store)
        self.put(self.chitin + 0x1C9C, 'I', self.map)
        self.put(game + 0x1B7E, 'I', w['loaded'])
        self.put(game + 0x3816, '6i', *w['fixed'])
        self.put(game + 0x382E, '6i', *w['portraits'])
        self.put(game + 0x3846, 'h', w['count'])
        self.put(game + MODE, 'I', w['mode'])
        self.put(game + 0x43EA, '2I', w['gore'], w['goreopt'])
        self.put(self.world + 0x116A, 'I', w['pending'])
        m = self.m
        m.uc.mem_write(m.this_addr, bytes(w.get('fill', 0) for _ in range(THIS_SIZE)))
        for off, data in (w.get('this') or {}).items():
            m.uc.mem_write(m.this_addr + off, data)
        self.put(m.this_addr + AREA_NAME, 'I', lib.new_chars(w['area']))
        m.this_init = self.read(m.this_addr, m.this_size)
        if self.side == 'orig':
            vt = lib.big_block(0x200)
            self.put(self.world, 'I', vt)
            self.put(self.chitin, 'I', vt)
            self.vt = vt
        else:
            self.put(self.world, 'I', self.addrs['vt_world_ours'])
            self.put(self.chitin, 'I', self.addrs['vt_chitin_ours'])

    def state(self):
        """Checksum of the object and the planted blocks, the text of the area
        name instead of its pointer and without the two vtable pointers."""
        this = bytearray(self.read(self.m.this_addr, self.m.this_size))
        if len(this) == THIS_SIZE:
            ptr = struct.unpack_from('<I', this, AREA_NAME)[0]
            this[AREA_NAME:AREA_NAME + 4] = b'\0' * 4
            this += self.lib.chars(ptr) if ptr else b''
        crc = zlib.crc32(this)
        for addr, size in self.watched.values():
            crc = zlib.crc32(self.read(addr + 4, size - 4), crc)
        crc = zlib.crc32(self.read(self.in_control, 1), crc)
        return 'state %08x' % crc

    def changes(self):
        out = []
        for name, (addr, size) in self.watched.items():
            old, new = self.start[name], self.read(addr, size)
            out += [f'{name}+{i:#x}={new[i]:02x}' for i in range(size) if old[i] != new[i]]
        out.append('worldmap m_bInControl=%d' % self.read(self.in_control, 1)[0])
        # nothing else of the map screen may change
        assert not any(self.read(self.map, self.in_control - self.map)), 'map screen changed'
        assert not any(self.read(self.in_control + 1, 0x800)), 'map screen changed'
        text = self.lib.get(self.m.this_addr + AREA_NAME) if self.w.get('area_after', True) else b''
        return ['changed bytes', out + [text]]

    # -- calls ------------------------------------------------------------
    def label(self, v):
        if self.panels <= v < self.panels + 0x1000:
            return 'panel %d' % ((v - self.panels) // 16)
        return self.labels.get(v) or self.m._norm(v)

    def decode(self, kind, v):
        if kind == 'str':
            return self.lib.get(v)
        if kind in 'ihb':
            return _signed(v, kind) if kind != 'b' else v & 0xFF
        if kind == 'msg':
            data = self.read(v, 14)
            return ['CMessage101' if struct.unpack_from('<I', data)[0]
                    == self.addrs['vt_msg101_' + self.side] else 'another class',
                    *struct.unpack_from('<iiBB', data, 4)]
        assert kind == 'sprite'
        self.put(v, 'I', self.sprite)
        return 'out'

    def add(self, name, addr, conv, nargs, action, kind='code'):
        self.m.add_stub({'name': name, 'kind': kind, 'addr': addr, 'conv': conv, 'nargs': nargs,
                         'pop': 4 * nargs if conv == T else 0, 'action': action})

    def stubs(self):
        for name, (key, kinds, ret) in CALLS.items():
            def act(_m, a, _kinds=kinds, _ret=ret, _key=key):
                rec = [self.label(a[0]), *(self.decode(k, v) for k, v in zip(_kinds, a[1:])),
                       self.state()]
                if _ret == 'panel':
                    return self.panels + 16 * a[1], rec
                if _key in ('getdeny', 'getshare'):
                    return self.deny.pop(0), rec
                return _ret, rec
            self.add(name, self.addrs[f'{key}_{self.side}'], T, len(kinds), act)
        orig = self.side == 'orig'
        ini = self.lib.new_chars(b'.\\icewind2.ini')

        def manager(_m, a):
            return self.manager, [self.label(a[0])]

        def profile(_m, a):
            text = self.lib.chars
            return self.w['ini'], [text(a[0]), text(a[1]), a[2], text(a[3]), self.state()]

        def strn(_m, a):
            self.lib.put(a[0], self.read(a[1], a[2]))
            return a[0], [self.read(a[1], a[2])]

        def new(mach, a):
            ptr = mach._bump(a[0])
            mach.uc.mem_write(ptr, b'\xCD' * a[0])
            # ours rounds a message object up to 16 bytes, the exe asks for 14
            return ptr, [a[0] + 3 & ~3 if a[0] < 0x20 else a[0]]

        self.add('GetManager', self.vt + 0xCC if orig else self.addrs['getmanager_ours'],
                 T, 0, manager, 'iat' if orig else 'code')
        self.add('GetIniFileName', self.vt + 0xA0 if orig else self.addrs['inifile_ours'],
                 T, 0, lambda _m, a: (ini, [a[0] == self.chitin]), 'iat' if orig else 'code')
        spec = {'name': 'GetPrivateProfileInt', 'addr': self.addrs['profint_' + self.side],
                'nargs': 4, 'action': profile}
        self.m.add_stub(dict(spec, kind='iat', conv='stdcall', pop=16) if orig
                        else dict(spec, kind='code', conv=C, pop=0))
        self.add('CString(LPCTSTR, int)', self.addrs['strn_' + self.side], T, 2, strn)
        self.add('operator new', self.addrs['new_' + self.side], C, 1, new)
        if not orig:
            self.add('operator new', self.addrs['newarr_ours'], C, 1, new)
        # An assertion ends the run.  Line, file and condition are the
        # compiler's text; the message, where there is one, is compared.
        text = self.w['assert_text']
        self.m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                         'addr': self.addrs['assert_' + self.side], 'conv': C, 'nargs': 4,
                         'pop': 0, 'noreturn': True, 'arg_masks': [0, 0, 0, None],
                         'arg_cstr': [False, False, False, bool(text)]})


def build(side, inp, pe, addrs, args, strings=()):
    """A machine for one call.  args: [(name, value)]; a bytes value is a
    CString passed by value or, for a name ending in '&', a block passed by
    address."""
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    blocks = [(n, blk_alloc(max(4, len(v)) if n.endswith('&') else 4),
               max(4, len(v)) if n.endswith('&') else 4, 'ref' if n.endswith('&') else 'val')
              for n, v in args]
    m = Machine(side, pe, addrs[side], T, this, THIS_SIZE, blocks)
    m.world = World(m, side, addrs, inp, offsets(side, pe))
    for name, value in args:
        if name.endswith('&'):
            m.set_arg(name, 0, value)
        elif isinstance(value, bytes):
            m.set_arg(name, 0, struct.pack('<I', m.world.lib.new_chars(value)))
        else:
            m.set_arg(name, 0, struct.pack('<I', value & 0xFFFFFFFF))
    m.block_init = {n: bytes(m.uc.mem_read(a, s)) for n, a, s, _ in m.arg_blocks}
    return m

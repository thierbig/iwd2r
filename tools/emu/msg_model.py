"""The engine around a CMessage, for cases that run its bodies for real.

A message body reaches the main object, the game, the object array and a few
engine objects, and calls virtual functions of some of them.  This plants those
objects as raw blocks and answers the calls.  The class layouts of our x86
build are the exe's (checked with layout.our_offsets), so a block is planted
with the exe's offsets on both sides; the main object is the exception, and the
two members behind its gap are looked up by name.

Every planted block is compared after the run: each run of bytes that changed
is recorded as (block, offset, bytes).  A call is recorded with its arguments
as names: a pointer into a block is 'block+0x12', never an address.

    CASE['extra'] = {**lib_model.extra('cstring', 'mem'), **msg_model.extra('getdeny', ..)}
    w = msg_model.World(lib, pe, addrs)
    sprite = w.block('sprite', 0x7300)
    w.vtable(sprite, {4: ('GetObjectType', 0, 0x31)})
    w.array({0x1234: ([SHARED, SUCCESS], sprite)})
    w.stub('unequip')
"""
import struct

T, S, C = 'thiscall', 'stdcall', 'cdecl'
SUCCESS, SHARED, DENIED, BAD = 0, 4, 5, 3    # CGameObjectArray results
TYPE_SPRITE, TYPE_DOOR = 0x31, 0x21
NONE = 0xFFFFFFFF

# key: (exe address, our symbol, convention, stack arguments, argument masks)
B, W = 0xFF, 0xFFFF
FUNCS = {
    'getdeny': (0x599C70, '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T, 4),
    'getshare': (0x599A50, '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z', T, 4),
    'releasedeny': (0x59A010, '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z', T, 3),
    'releaseshare': (0x599E70, '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z', T, 3),
    'find': (0x59B300, '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z', T, 3),
    'assert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z', C, 4),
    'togglepause': (0x68DFD0, '?TogglePauseGame@CScreenWorld@@QAEHDDH@Z', T, 3, (B, B, None)),
    'setcursor': (0x5972E0, '?SetCursor@CInfCursor@@QAEXHE@Z', T, 2, (None, B)),
    'getpanel': (0x4D4000, '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z', T, 1),
    'panel_active': (0x4D3980, '?SetActive@CUIPanel@@QAEXH@Z', T, 1),
    'panel_invalidate': (0x4D3810, '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z', T, 1),
    'getcontrol': (0x4D2CA0, '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z', T, 1),
    'decode': (0x51EAF0, '?DecodeProjectile@CProjectile@@SAPAV1@GPAVCGameAIBase@@E@Z', C, 3,
               (W, None, B)),
    'unequip': (0x71B7A0, '?Unequip@CGameSprite@@QAEXF@Z', T, 1, (W,)),
    'dispose': (0x5BF4B0, '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z', T, 1),
    'melee': (0x75DFD0, '?EquipMostDamagingMelee@CGameSprite@@QAEFXZ', T, 0),
    'addmessage': (0x4F7530, '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@HF@Z', T, 3,
                   (None, None, W)),
    'equipmsg': (0x50B510, '??0CMessageSpriteEquipment@@QAE@PAVCGameSprite@@HH@Z', T, 3),
    'f726F20': (0x726F20, '?sub_726F20@CGameSprite@@QAEXXZ', T, 0),
    'portraitnum': (0x5AF4E0, '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z', T, 1),
    'updatebuttons': (0x58A340, '?UpdateButtons@CInfButtonArray@@QAEHXZ', T, 0),
    'link_instance': (0x586BD0, '?Instance@Icewind586B70@@SAPAV1@XZ', C, 0),
    'f586F20': (0x586F20, '?sub_586F20@Icewind586B70@@QAEXPAVCGameSprite@@0@Z', T, 2),
    'chapterdone': (0x5D4190, '?OnDoneButtonClick@CScreenChapter@@QAEXXZ', T, 0),
    'dialogtokens': (0x694BD0, '?SetDialogTokens@CScreenWorld@@QAEXPAVCGameSprite@@@Z', T, 1),
    'stoptime': (0x54F9F0, '?StopTime@CTimerWorld@@QAEXXZ', T, 0),
    'f695650': (0x695650, '?sub_695650@CScreenWorld@@QAEXH@Z', T, 1),
    'f695570': (0x695570, '?sub_695570@CScreenWorld@@QAEXHH@Z', T, 2),
    'panel_21_7': (0x692FD0, '?GetPanel_21_7@CScreenWorld@@QAEIXZ', T, 0),
    'panel_22_0': (0x693000, '?GetPanel_22_0@CScreenWorld@@QAEIXZ', T, 0),
    'panel_21_0': (0x693030, '?GetPanel_21_0@CScreenWorld@@QAEIXZ', T, 0),
    'panel_19_0': (0x693060, '?GetPanel_19_0@CScreenWorld@@QAEIXZ', T, 0),
    'copydisplay': (0x4E1F00, '?CopyDisplay@CUIControlTextDisplay@@QAEXPAV1@@Z', T, 1),
    'copychat': (0x694210, '?CopyChatEditBox@CScreenWorld@@QAEXPAVCUIPanel@@0@Z', T, 2),
    'updatelabel': (0x427FE0, '?UpdateLabel@CBaldurEngine@@SAXPAVCUIPanel@@IPBDZZ', C, 5),
    'setenabled': (0x4D57C0, '?SetEnabled@CUIControlButton@@QAEXH@Z', T, 1),
    'setportrait': (0x64F930,
                    '?SetPortrait@CUIControlButtonSinglePlayerPortrait@@QAEXABVCResRef@@@Z', T, 1),
    'setviewsize': (0x692A10, '?SetNewViewSize@CScreenWorld@@QAEXVCRect@@H@Z', T, 5),
    'getviewpos': (0x5CECB0, '?GetViewPosition@CInfinity@@QAEXAAH0@Z', T, 2),
    'displaytext': (0x692290,
                    '?DisplayText@CScreenWorld@@QAEPAU__POSITION@@ABVCString@@0IIHE@Z', T, 6,
                    (None, None, None, None, None, B)),
    'send': (0x7A84F0, '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z', T, 6),
    'peek': (0x7A81C0, '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z', T, 3),
    'fetch': (0x7A8060, '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString@@EEAAI@Z', T, 4),
    'playername': (0x7A7240, '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z', T, 2),
    'blocking': (0x43C4A0, '?HandleBlockingMessages@CBaldurMessage@@QAEXXZ', T, 0),
    'demandreply': (0x42FA60, '?OnDemandCharacterSlotReply@CBaldurMessage@@QAEEHPAEI@Z', T, 3),
    'chaptertext': (0x543C80, '?GetChapterText@CRuleTables@@QBEPAV?$CList@II@@ABVCResRef@@E@Z', T,
                    2, (None, B)),
    'fetchstring': (0x427B60, '?FetchString@CBaldurEngine@@SA?AVCString@@I@Z', C, 2),
    'reputation': (0x5452C0, '?GetReputationDescription@CRuleTables@@QBEIF@Z', T, 1, (W,)),
    'permission': (0x517FE0, '?GetPermission@CMultiplayerSettings@@QAEEHH@Z', T, 2),
    'playerid': (0x7A7220, '?GetPlayerID@CNetwork@@QAEIH@Z', T, 1),
    'newitem': (0x4E7E90, '??0CItem@@QAE@VCResRef@@GGGHI@Z', T, 7),
    'addaction': (0x40DD90, '?Add@CAIResponse@@QAEXABVCAIAction@@@Z', T, 1),
    'ctorlen': (0x7FA7F5, '??0CString@@QAE@PBDH@Z', T, 2),
}

DATA = {
    'gbaldur_orig': 0x8CF6DC,
    'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    'gchitin_orig': 0x8CF6D8,
    'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'emptystring_orig': 0x8C1758,           # the data pointer of a default CString
}
STATIC = {'static_orig': 0x8D8FE4, 'static_ours': ('map', '?STATICBUFFER@@3PAEA')}


def extra(*keys):
    """CASE['extra'] entries for the named functions and the two globals."""
    out = dict(DATA)
    for key in keys:
        out[key + '_orig'] = FUNCS[key][0]
        out[key + '_ours'] = ('map', FUNCS[key][1])
    return out


def signed(v):
    return v - (1 << 32) if v & 0x80000000 else v


class World:
    CHITIN, GAME = 0x4A00, 0x5200

    def __init__(self, lib, pe, addrs):
        self.lib, self.m, self.side, self.addrs = lib, lib.m, lib.side, addrs
        m, uc = self.m, self.m.uc
        self.blocks = []                     # (name, address, size), then snapshots
        self.skip = {}                       # block name -> offsets a case compares itself
        self.names = {}                      # address -> name
        self.chitin = self.block('chitin', self.CHITIN)
        self.game = self.block('game', self.GAME)
        for cell in ('gbaldur_', 'gchitin_'):
            uc.mem_write(addrs[cell + self.side], struct.pack('<I', self.chitin))
        if self.side == 'orig':
            uc.mem_write(addrs['emptystring_orig'], struct.pack('<I', lib.empty))
        self.p32(self.chitin + 0x1C54, self.game)
        where = {'m_cMessageHandler': 0x4980, 'm_cBaldurMessage': 0x4888}
        if self.side == 'ours':
            import layout
            from pathlib import Path
            off = layout.our_offsets(Path(pe.path).with_suffix('.pdb'), 'CBaldurChitin')
            where = {n: off[n][0] for n in where}
        for n, off in where.items():
            self.names[self.chitin + off] = n
        if 'static_' + self.side in addrs:
            self.names[addrs['static_' + self.side]] = 'STATICBUFFER'
        if 'assert_' + self.side in addrs:
            m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': addrs['assert_' + self.side],
                        'conv': C, 'nargs': 4, 'pop': 0, 'noreturn': True,
                        'arg_masks': [0, 0, 0, 0]})
        m.at_end.append(self._changes)

    # -- memory --------------------------------------------------------------
    def block(self, name, size, fill=None):
        """A zeroed engine object, or one filled with a pattern (`fill` = seed)."""
        addr = self.lib.big_block(size)
        if fill is not None:
            self.m.uc.mem_write(addr, pattern(size, fill))
        self.blocks.append((name, addr, size))
        return addr

    def p32(self, addr, v):
        self.m.uc.mem_write(addr, struct.pack('<I', v & 0xFFFFFFFF))

    def p16(self, addr, v):
        self.m.uc.mem_write(addr, struct.pack('<H', v & 0xFFFF))

    def p8(self, addr, v):
        self.m.uc.mem_write(addr, bytes([v & 0xFF]))

    def read(self, addr, n):
        return bytes(self.m.uc.mem_read(addr, n))

    def snapshot(self):
        """Call last in build(): what a block holds now is its initial state."""
        self.before = {n: self.read(a, s) for n, a, s in self.blocks}

    def name(self, v):
        if v in self.names:
            return self.names[v]
        for name, addr, size in self.blocks:
            if addr <= v < addr + size:
                return name + (f'+{v - addr:#x}' if v != addr else '')
        return self.m._norm(v)

    def _changes(self):
        out = []
        for name, addr, size in self.blocks:
            old, new = self.before[name], self.read(addr, size)
            if old == new:
                continue
            skip = self.skip.get(name, ())
            i = 0
            while i < size:
                if old[i] == new[i] or i in skip:
                    i += 1
                    continue
                j = i
                while j < size and old[j] != new[j] and j not in skip:
                    j += 1
                out.append((name, hex(i), new[i:j].hex()))
                i = j
        return ['changed', out]

    # -- calls ---------------------------------------------------------------
    def stub(self, key, ret=0, rec=None):
        """Answer a FUNCS entry.  ret: a value or f(raw arguments, `this`
        first); rec: f(raw) -> the record, for arguments compared by content, or
        False for a pure accessor, whose result is seen where it is used."""
        exe, _sym, conv, nargs = FUNCS[key][:4]
        masks = FUNCS[key][4] if len(FUNCS[key]) > 4 else (None,) * nargs
        off = 1 if conv == T else 0

        def action(_m, a):
            r = None if rec is False else rec(a) if rec else [self.name(v if i < off or masks[i - off] is None
                                              else v & masks[i - off]) for i, v in enumerate(a)]
            return (ret(a) if callable(ret) else ret), r

        self.m.add_stub({'name': key, 'kind': 'code', 'addr': self.addrs[f'{key}_{self.side}'],
                         'conv': conv, 'nargs': nargs, 'pop': 0 if conv == C else 4 * nargs,
                         'action': action})

    def vtable(self, obj, slots, size=0x140):
        """Virtual functions of `obj`: {byte offset: (name, args, ret[, masks])}.
        `masks` False: a pure accessor, not recorded."""
        vt = self.lib.big_block(size)
        self.p32(obj, vt)
        for off, (name, nargs, ret, *masks) in slots.items():
            mask = masks[0] if masks else (None,) * nargs

            def action(_m, a, ret=ret, mask=mask):
                r = None if mask is False else [self.name(a[0])] + [self.name(v if k is None else v & k)
                                         for v, k in zip(a[1:], mask)]
                return (ret(a) if callable(ret) else ret), r

            self.m.add_stub({'name': name, 'kind': 'iat', 'addr': vt + off, 'conv': T,
                             'nargs': nargs, 'pop': 4 * nargs, 'action': action})
        return vt

    def array(self, objects, share=False):
        """The object array: {id: (results, object)}; the last result repeats."""
        array = self.game + 0x372C
        queues = {k: (list(rcs), obj) for k, (rcs, obj) in objects.items()}

        def get(_m, a):
            rcs, obj = queues.get(a[1], ([BAD], 0))
            rc = rcs.pop(0) if len(rcs) > 1 else rcs[0]
            if rc == SUCCESS:
                self.p32(a[3], obj)
            return rc, [a[0] == array, hex(a[1]), a[2] & 0xFF, hex(a[4]), rc]

        def release(_m, a):
            return 0, [a[0] == array, hex(a[1]), a[2] & 0xFF, hex(a[3])]

        keys = ('getshare', 'releaseshare') if share else ('getdeny', 'releasedeny')
        for key, nargs, action in zip(keys, (4, 3), (get, release)):
            self.m.add_stub({'name': key, 'kind': 'code', 'addr': self.addrs[f'{key}_{self.side}'],
                             'conv': T, 'nargs': nargs, 'pop': 4 * nargs, 'action': action})

    def remote(self, ids):
        """The remote object array: {(player, object): local id}."""
        def find(_m, a):
            local = ids.get((a[1], a[2]))
            if local is not None:
                self.p32(a[3], local)
            return int(local is not None), [a[0] == self.game + 0x375A, hex(a[1]), hex(a[2])]

        self.m.add_stub({'name': 'find', 'kind': 'code', 'addr': self.addrs['find_' + self.side],
                         'conv': T, 'nargs': 3, 'pop': 12, 'action': find})

    # -- the network -----------------------------------------------------------
    def session(self, open_=1, host=0, provider=3, local=0x77, hostname=b'HOST'):
        """CNetwork inside the main object; hostname None is 'no host yet'."""
        net = self.chitin
        self.p8(net + 0x1032, open_)
        self.p8(net + 0x1033, host)
        self.p32(net + 0x96E, provider)
        self.p32(net + 0x104C, local)
        for i in range(6):
            self.p32(net + 0x1088 + 4 * i, self.lib.new_chars(b'P%d' % i))
        self.p32(net + 0x10E0, NONE if hostname is None else 2)
        if hostname is not None:
            self.p32(net + 0x1088 + 8, self.lib.new_chars(hostname))

    def send(self):
        """SendSpecificMessage, recorded with the name and the body it sends."""
        self.stub('send', 1, lambda a: [a[0] == self.chitin + 0x952, self.lib.get(a[1]), hex(a[2]),
                                        hex(a[3] & B), hex(a[4] & B),
                                        self.read(a[5], a[6]) if a[6] else self.name(a[5]), a[6]])


def pattern(size, seed):
    """Bytes with no run or period a wrong offset could hide in."""
    out, x = bytearray(), seed & 0x7FFFFFFF or 1
    while len(out) < size:
        x = (x * 48271) % 0x7FFFFFFF
        out += struct.pack('<I', x)
    return bytes(out[:size])


def message(this_size, name, short, exe, ours, extra_, **more):
    """The CASE fields every message body shares."""
    return {'name': name, 'short': short, 'exe': exe, 'ours': ours, 'convention': 'thiscall',
            'this_class': None, 'this_size': this_size, 'members': (), 'strings': [],
            'field_mapped': False, 'returns': 'void', 'extra': extra_, **more}


def ctor_len(world):
    """CString(characters, length), which lib_model does not have."""
    def make(a):
        world.lib.put(a[0], world.read(a[1], a[2]) if a[2] else b'')
        return a[0]
    world.stub('ctorlen', make, False)


# --- CAIAction, 0xD6 bytes, and the CAIObjectType inside it ---
ACTION_SIZE = 0xD6
OBJECT_BYTES = (4, 5, 6, 7, 8, 0x13, 0x14, 0x15, 0x16)      # the nine selector bytes


def plant_action(world, action):
    """A CAIAction from {'id', 'types': 3 x {'name', 'sel', 'mask', 'instance',
    'special'}, 'ids': 3 longs, 'strings': 2, 'dest': 2 longs}."""
    lib, w = world.lib, world
    addr = lib.big_block(ACTION_SIZE)
    w.p16(addr, action['id'])
    for i, t in enumerate(action['types']):
        at = addr + 2 + 0x3C * i
        w.p32(at, lib.new_chars(t['name']))
        for off, v in zip(OBJECT_BYTES, t['sel']):
            w.p8(at + off, v)
        w.p32(at + 0xA, t['instance'])
        w.m.uc.mem_write(at + 0xE, bytes(t['special']))
        w.p32(at + 0x18, t['mask'])
    for i, v in enumerate(action['ids']):
        w.p32(addr + 0xB6 + 4 * i, v)
    for i, text in enumerate(action['strings']):
        w.p32(addr + 0xC2 + 4 * i, lib.new_chars(text))
    for i, v in enumerate(action['dest']):
        w.p32(addr + 0xCA + 4 * i, v)
    return addr


def read_action(world, addr):
    """The same content back, for the record of a call that takes an action."""
    lib, w = world.lib, world
    types = []
    for i in range(3):
        at = addr + 2 + 0x3C * i
        types.append((lib.get(at), w.read(at + 4, 0x15).hex(), hex(lib.u32(at + 0x18))))
    return [w.read(addr, 2).hex(), types, w.read(addr + 0xB6, 12).hex(), lib.get(addr + 0xC2),
            lib.get(addr + 0xC6), w.read(addr + 0xCA, ACTION_SIZE - 0xCA).hex()]


def format_any(world, pushed=17):
    """CString::Format with more arguments than lib_model's reads."""
    lib, m, side = world.lib, world.m, world.side
    m.add_stub({'name': 's_format', 'kind': 'code', 'addr': world.addrs['s_format_' + side],
                'conv': C, 'nargs': pushed, 'pop': 0, 'action': lib.s_format})

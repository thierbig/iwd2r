"""Shared fixture for the CBaldurMessage send / receive pairs (journal,
biography, pause, dialog cancel, multiplayer synch).

What runs for real on both sides: the session guards, GetHostPlayerName (the
exe inlines it), CNetwork::GetPlayerID 0x7A7220, CNetwork::GetPlayerName
0x7A7240, CMultiplayerSettings::GetPermission 0x517FE0 and the accessors of
the main object and the game, all over one planted main object, game and world
screen.  CString, operator new/delete and memcpy are the working models of
lib_model.py, so every string is compared by content.

What is recorded, always by content and never by address:
  SendSpecificMessage 0x7A84F0   receiver, player name, flags, type, subtype,
                                 the payload bytes, the size, and whether the
                                 payload sat in the static buffer or in a block
  new / delete                   size and block (lib_model)
  the engine callee a receiver ends in (CGameJournal::AddEntry 0x4C63B0,
  InsertEntryAfter 0x4C66F0, ChangeEntry 0x4C6E20, CInfGame::ChangeBiography
  0x5C3790, CScreenWorld::TogglePauseGame 0x68DFD0,
  CBaldurMessage::RequestClientSignal 0x4331A0): receiver, every argument, and
  the "I am inside an announcement" flags of `this` (the pause flags of the
  world for TogglePauseGame) as they stand at the call
After the run the case also compares the host's dialog permission, the pause
flags, how often the function destroyed each CString it got by value, and how
many strings it built and left alive.

A block that cannot be allocated is not driven: the exe returns FALSE on a NULL
from operator new, our operator new throws.
"""
import struct

import lib_model

EXTRA = {
    **lib_model.extra('cstring', 'mem', 'mem_ours'),
    'chitin_orig': 0x8CF6D8,
    'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'baldur_orig': 0x8CF6DC,
    'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    'staticbuf_orig': 0x8D8FE4,
    'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
    'ctorlen_orig': 0x7FA7F5,
    'ctorlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
    'ssm_orig': 0x7A84F0,
    'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
    'add_orig': 0x4C63B0,
    'add_ours': ('map', '?AddEntry@CGameJournal@@QAEHIHHG@Z'),
    'insert_orig': 0x4C66F0,
    'insert_ours': ('map', '?InsertEntryAfter@CGameJournal@@QAEHVCString@@IHHEG@Z'),
    'change_orig': 0x4C6E20,
    'change_ours': ('map', '?ChangeEntry@CGameJournal@@QAEXIVCString@@HE@Z'),
    'bio_orig': 0x5C3790,
    'bio_ours': ('map', '?ChangeBiography@CInfGame@@QAEXEVCString@@@Z'),
    'toggle_orig': 0x68DFD0,
    'toggle_ours': ('map', '?TogglePauseGame@CScreenWorld@@QAEHDDH@Z'),
    'signal_orig': 0x4331A0,
    'signal_ours': ('map', '?RequestClientSignal@CBaldurMessage@@QAEEE@Z'),
}

# class: {member: exe offset}; ours come from the PDB of the build
MEMBERS = {
    'CChitin': {'cNetwork': 0x952},
    'CNetwork': {'m_bConnectionEstablished': 0x6E0, 'm_bIsHost': 0x6E1,
                 'm_psPlayerName': 0x736, 'm_pPlayerID': 0x74E,
                 'm_pbPlayerVisible': 0x766, 'm_nHostPlayer': 0x78E},
    'CBaldurChitin': {'m_pObjectGame': 0x1C54, 'm_pEngineWorld': 0x1C88,
                      'm_cBaldurMessage': 0x4888},
    'CInfGame': {'m_multiplayerSettings': 0x1BB2, 'm_gameSave': 0x422C, 'm_cJournal': 0x44C8},
    'CGameSave': {'m_mode': 0x1B6},
    'CMultiplayerSettings': {'m_pcPermissions': 0, 'm_cDefaultPermissions': 0x30,
                             'm_idHostPermittedDialog': 0x9E,
                             'm_nHostPermittedDialogDelay': 0xA2,
                             'm_bHostPermittedDialog': 0xA6},
    'CScreenWorld': {'m_bPaused': 0x13E, 'm_bHardPaused': 0x146},
    'CBaldurMessage': {'m_bInOnJournalAnnounce': 3, 'm_bInOnAnnounceBiography': 5,
                       'm_bDialogRequestPending': 0xD3,
                       'm_bMultiplayerSynchClientPending': 0xE0,
                       'm_bMultiplayerSynchClientFinished': 0xE1,
                       'm_bMultiplayerSynchServerPending': 0xE2,
                       'm_bMultiplayerSynchServerFinished': 0xE3,
                       'm_nMultiplayerSynchClientLocation': 0xE4},
}

COMMON = {
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': tuple(MEMBERS['CBaldurMessage']),
    'field_mapped': False,
    'returns': 'u8',        # BOOLEAN: mov al,1 / xor al,al in the exe
    'extra': EXTRA,
}

PLAYERS = (b'Anna', b'Bob', b'Cy', b'Dee', b'Eve', b'Fay')
IDS = (0x1111, 0x2222, 0x3333, 0x4444, 0x5555, 0x6666)

# A connected client whose host is player 2, and the host itself.
CLIENT = dict(open=1, host=0, host_player=2)
HOST = dict(open=1, host=1, host_player=0)


def message(*parts):
    """A received message: the three header bytes, then the payload."""
    out = b'\xF1\xF2\xF3'
    for p in parts:
        out += p if isinstance(p, bytes) else struct.pack('<I', p & 0xFFFFFFFF)
    return out


def _offsets(side, pe):
    if side == 'orig':
        return MEMBERS
    from pathlib import Path

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    return {c: {n: layout.our_offsets(pdb, c)[n][0] for n in names}
            for c, names in MEMBERS.items()}


class Lib(lib_model.Lib):
    """The CString model, plus a count of what is built and destroyed."""

    def __init__(self, m, side, addrs):
        self.live, self.byval, self.gone = set(), {}, {}
        super().__init__(m, side, addrs)
        self.m.add_stub({'name': 'CString(pch, len)', 'kind': 'code',
                         'addr': addrs['ctorlen_' + side], 'conv': 'thiscall',
                         'nargs': 2, 'pop': 8, 'action': self.s_ctor_len})

    def s_ctor(self, m, a):
        self.live.add(a[0])
        return super().s_ctor(m, a)

    def s_ctor_lit(self, m, a):
        self.live.add(a[0])
        return super().s_ctor_lit(m, a)

    def s_ctor_copy(self, m, a):
        self.live.add(a[0])
        return super().s_ctor_copy(m, a)

    def s_ctor_len(self, m, a):
        self.live.add(a[0])
        self.put(a[0], bytes(m.uc.mem_read(a[1], a[2])) if a[2] else b'')
        return a[0], None

    def s_assign(self, m, a):
        return super().s_ctor_copy(m, a)

    def s_assign_lit(self, m, a):
        return super().s_ctor_lit(m, a)

    def s_dtor(self, m, a):
        self.live.discard(a[0])
        index = (a[0] - m.entry_esp - 4) // 4
        if index in self.byval:
            self.gone[index] = self.gone.get(index, 0) + 1
        return 0, None

    def taken(self, slot_text_at):
        """Text of a by-value CString argument; the callee owns it from here."""
        self.live.discard(slot_text_at)
        return self.get(slot_text_at)


def builder(args, this_size=COMMON['this_size']):
    """build() for a function with `args`: [(input key, kind)], kind one of
    u32, u8 (planted with noise above the byte), str (CString by value) and
    msg (pointer to a received message)."""

    def build(side, inp, pe, addrs, ctx):
        from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        this = blk_alloc(this_size)
        blocks = [(n, blk_alloc(max(4, len(inp[n]))) if k == 'msg' else blk_alloc(4),
                   max(4, len(inp[n])) if k == 'msg' else 4, 'ref' if k == 'msg' else 'val')
                  for n, k in args]
        m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, blocks)
        off = _offsets(side, pe)
        assert off['CBaldurMessage'] == MEMBERS['CBaldurMessage'], off['CBaldurMessage']
        lib = Lib(m, side, addrs)
        wr = m.uc.mem_write

        def u32(addr, v):
            wr(addr, struct.pack('<I', v & 0xFFFFFFFF))

        for i, (n, k) in enumerate(args):
            if k == 'str':
                lib.byval[i] = n
                m.set_arg(n, 0, struct.pack('<I', lib.new_chars(inp[n])))
            elif k == 'msg':
                m.set_arg(n, 0, inp[n])
            else:
                v = inp[n] & 0xFFFFFFFF
                m.set_arg(n, 0, struct.pack('<I', 0xABCDEF00 | v if k == 'u8' else v))

        # one main object: g_pChitin and g_pBaldurChitin are the same pointer
        main, game, world = (lib.big_block(n) for n in (0x8000, 0x8000, 0x1000))
        wr(addrs['chitin_' + side], struct.pack('<I', main))
        wr(addrs['baldur_' + side], struct.pack('<I', main))
        net = main + off['CChitin']['cNetwork']
        cn, ch, cg = off['CNetwork'], off['CBaldurChitin'], off['CInfGame']
        cs, cw = off['CMultiplayerSettings'], off['CScreenWorld']
        wr(net + cn['m_bConnectionEstablished'], bytes([inp['open']]))
        wr(net + cn['m_bIsHost'], bytes([inp['host']]))
        u32(net + cn['m_nHostPlayer'], inp['host_player'])
        for i, name in enumerate(inp.get('players', PLAYERS)):
            u32(net + cn['m_psPlayerName'] + 4 * i, lib.new_chars(name))
            u32(net + cn['m_pPlayerID'] + 4 * i, IDS[i])
            wr(net + cn['m_pbPlayerVisible'] + i, bytes([inp.get('visible', (1,) * 6)[i]]))
        u32(main + ch['m_pObjectGame'], game)
        u32(main + ch['m_pEngineWorld'], world)
        settings = game + cg['m_multiplayerSettings']
        u32(game + cg['m_gameSave'] + off['CGameSave']['m_mode'], inp.get('mode', 0))
        for i in range(6):
            wr(settings + cs['m_pcPermissions'] + 8 * i, bytes(inp.get('perms', b'\0' * 8)))
        wr(settings + cs['m_cDefaultPermissions'], bytes(inp.get('default_perms', b'\0' * 8)))
        u32(settings + cs['m_idHostPermittedDialog'], inp.get('dialog_id', 0))
        u32(settings + cs['m_nHostPermittedDialogDelay'], inp.get('dialog_delay', 0))
        wr(settings + cs['m_bHostPermittedDialog'], bytes([inp.get('dialog', 0)]))
        u32(world + cw['m_bPaused'], inp.get('paused', 0))
        u32(world + cw['m_bHardPaused'], inp.get('hard', 0))
        # `this` starts with every named flag non-zero, so a cleared one shows
        for name, o in off['CBaldurMessage'].items():
            m.set_this(o, bytes([inp.get(name, 0x77)]))
        m.this_init = bytes(m.uc.mem_read(this, this_size))

        places = {net: 'cNetwork', game: 'game', game + cg['m_cJournal']: 'journal',
                  world: 'world', main + ch['m_cBaldurMessage']: 'main message object',
                  this: 'this'}

        def who(addr):
            return places.get(addr, hex(addr))

        def slot(k):            # address of stack argument k of the running callee
            from unicorn.x86_const import UC_X86_REG_ESP
            return m.uc.reg_read(UC_X86_REG_ESP) + 4 + 4 * k

        def flags():
            o = off['CBaldurMessage']
            return ['in announcement', *(m.uc.mem_read(this + o[n], 1)[0] for n in
                                         ('m_bInOnJournalAnnounce', 'm_bInOnAnnounceBiography'))]

        def pause():
            return [lib.u32(world + cw[n]) for n in ('m_bPaused', 'm_bHardPaused')]

        def ssm(_m, a):
            home = ('none' if not a[5] else
                    'static' if a[5] == addrs['staticbuf_' + side] else
                    lib.blocks.get(a[5], hex(a[5])))
            return 1, [who(a[0]), lib.get(a[1]), hex(a[2]), a[3] & 0xFF, a[4] & 0xFF,
                       bytes(m.uc.mem_read(a[5], a[6])) if a[6] else b'', a[6], home]

        def add(_m, a):
            return 1, [who(a[0]), a[1], a[2], a[3], a[4] & 0xFFFF, flags()]

        def insert(_m, a):
            return 1, [who(a[0]), lib.taken(slot(0)), a[2], a[3], a[4], a[5] & 0xFF,
                       a[6] & 0xFFFF, flags()]

        def change(_m, a):
            return 0, [who(a[0]), a[1], lib.taken(slot(1)), a[3], a[4] & 0xFF, flags()]

        def bio(_m, a):
            return 0, [who(a[0]), a[1] & 0xFF, lib.taken(slot(1)), flags()]

        def toggle(_m, a):
            return 1, [who(a[0]), a[1] & 0xFF, a[2] & 0xFF, a[3], pause()]

        def signal(_m, a):
            o = off['CBaldurMessage']
            seen = [m.uc.mem_read(this + v, 1)[0] for n, v in o.items() if 'Synch' in n]
            return 1, [who(a[0]), a[1] & 0xFF, seen]

        for key, name, n, action in (
                ('ssm', 'CNetwork::SendSpecificMessage', 6, ssm),
                ('add', 'CGameJournal::AddEntry', 4, add),
                ('insert', 'CGameJournal::InsertEntryAfter', 6, insert),
                ('change', 'CGameJournal::ChangeEntry', 4, change),
                ('bio', 'CInfGame::ChangeBiography', 2, bio),
                ('toggle', 'CScreenWorld::TogglePauseGame', 3, toggle),
                ('signal', 'CBaldurMessage::RequestClientSignal', 1, signal)):
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                        'conv': 'thiscall', 'nargs': n, 'pop': 4 * n, 'action': action})

        def balance():
            assert m.uc.reg_read(_esp()) == ESP0, 'the callee popped the wrong argument count'
            return ['after the run', [
                ['dialog permission', lib.u32(settings + cs['m_idHostPermittedDialog']),
                 lib.u32(settings + cs['m_nHostPermittedDialogDelay']),
                 m.uc.mem_read(settings + cs['m_bHostPermittedDialog'], 1)[0]],
                ['pause', pause()],
                ['by-value strings destroyed', {lib.byval[i]: c for i, c in lib.gone.items()}],
                ['strings left alive', len(lib.live)]]]

        def _esp():
            from unicorn.x86_const import UC_X86_REG_ESP
            return UC_X86_REG_ESP

        m.at_end.append(balance)
        return m

    return build

"""CBaldurMessage::GetGameSpyQueryPlayers (exe 0x43D120) - BOOLEAN thiscall(
CString& response), ret 4: the player list a server browser asks for.

The response starts empty; for each of the six character slots
  0x43D186  the five strings are cleared
  0x43D1F6  CInfGame::GetGameSpyCharacterInformation(slot, name, race, class,
            level), used when it answers 1 (`cmp al,1`)
  0x43D21B  CMultiplayerSettings::GetCharacterControlledByPlayer(slot)
  0x43D22C  CNetwork::GetPlayerName(player, owner)
  0x43D231  every backslash of name, race, class, level, owner becomes a '/'
  0x43D31D  "\\player_%d\\%s\\team_%d\\%s\\race_%d\\%s\\class_%d\\%s\\level_%d\\%s" with the
            running number before EACH string (name, owner, race, class, level),
            appended to the response; the number counts listed characters, not
            slots
  0x43D350  none listed: "\\player_0\\No Game Loaded"

Ours used to pass the number once for the five %d.  The three callees are
stubbed and compared; strings run on lib_model, the response is recorded at
every store.
"""
import struct

import lib_model

CASE = {
    'name': 'CBaldurMessage::GetGameSpyQueryPlayers',
    'short': 'CBaldurMessage GetGameSpyQueryPlayers',
    'exe': 0x43D120,
    'ours': ('map', '?GetGameSpyQueryPlayers@CBaldurMessage@@QAEEAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC, 'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'info_orig': 0x5C72D0,
        'info_ours': ('map', '?GetGameSpyCharacterInformation@CInfGame@@QAEEHAAVCString@@000@Z'),
        'owner_orig': 0x5186C0,
        'owner_ours': ('map', '?GetCharacterControlledByPlayer@CMultiplayerSettings@@QAEHH@Z'),
        'name_orig': 0x7A7240, 'name_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'append_orig': 0x7FCFE6, 'append_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        **lib_model.extra('cstring', without=('s_append',)),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    net, game_at, settings = 0x952, 0x1C54, 0x1BB2
    if side == 'ours':
        import layout
        net = layout.our_offsets(ctx['pdb'], 'CChitin')['cNetwork'][0]
        game_at = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_pObjectGame'][0]
        settings = layout.our_offsets(ctx['pdb'], 'CInfGame')['m_multiplayerSettings'][0]
    this, arg = blk_alloc(0xF8), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF8, [('sResponse', arg, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    chitin, game = lib.big_block(0x2000), lib.big_block(0x2000)
    m.set_arg('sResponse', 0, struct.pack('<I', lib.new_chars(b'old')))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_at, struct.pack('<I', game))
    chars = inp['chars']

    def info(_m, a):
        rec = [a[0] == game, a[1], [lib.get(c) for c in a[2:]]]
        found, texts = chars.get(a[1], (0, ()))
        for cell, text in zip(a[2:], texts):
            lib.put(cell, text)
        return 0xCC00 | found, rec

    def owner(_m, a):
        return inp['owners'][a[1]], [a[0] == game + settings, a[1]]

    def getname(_m, a):
        rec = [a[0] == chitin + net, lib_model._signed(a[1]), lib.get(a[2])]
        if a[1] in inp['players']:
            lib.put(a[2], inp['players'][a[1]])
        return 0, rec

    for name, key, nargs, action in (('GetGameSpyCharacterInformation', 'info', 5, info),
                                     ('GetCharacterControlledByPlayer', 'owner', 1, owner),
                                     ('GetPlayerName', 'name', 2, getname),
                                     ('CString::operator+=', 'append', 1, lib.s_append)):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action})
    # this, the format, and its ten values
    m.add_stub({'name': 's_format', 'kind': 'code', 'addr': addrs['s_format_' + side],
                'conv': 'cdecl', 'nargs': 12, 'pop': 0, 'action': lib.s_format})
    return m


ANN = (1, (b'Ann', b'Elf', b'Wizard', b'3'))
BOB = (1, (b'Bob', b'Dwarf', b'Fighter', b'12'))
ODD = (1, (b'\\A\\\\n\\', b'\\', b'a\\b', b'1\\2'))
HOSTS = dict(owners=[0, 1, 2, 0, 1, 2], players={0: b'Host', 1: b'Guest', 2: b'b\\s\\'})
SETS = {
    'nobody': dict(HOSTS, chars={}),
    'one': dict(HOSTS, chars={0: ANN}),
    'numbers-skip-empty-slots': dict(HOSTS, chars={1: BOB, 4: ANN}),
    'all-six': dict(HOSTS, chars={0: ANN, 1: BOB, 2: ANN, 3: BOB, 4: ANN, 5: BOB}),
    'backslashes': dict(HOSTS, chars={2: ODD, 5: ODD}),
    'answer-not-one': dict(HOSTS, chars={0: (2, ANN[1]), 1: (0xFF, BOB[1])}),
    'no-player': dict(HOSTS, owners=[-1] * 6, chars={3: ANN}),
    'empty-texts': dict(HOSTS, chars={0: (1, (b'', b'', b'', b''))}),
}

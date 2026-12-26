"""CBaldurMessage::GetGameSpyQueryInfo (exe 0x43C860) - BOOLEAN thiscall(CString&
response): the "info" answer to a game browser.

  0x43C8E1  the session's name, every backslash turned into a slash; port "5123"
  0x43C943  the chapter from the game's CHAPTER variable, not below 0; the first
            text of that chapter in CHAPTERS is the map name (0x43C981, 0x43C9B7),
            slashes again.  A missing list is an assert, an empty one no name
  0x43CA54  the characters of the party with an id, out of 0x84D59D; the players
            with an id, out of 0x84D59C (0x43CAE0, GetPlayerID)
  0x43CB48  new players allowed (exactly 1): "openplaying", else "closedplaying"
  0x43CBBD  the answer, compared as text
"""
import lib_model
import msg_model

CASE = msg_model.message(
    0x10, 'CBaldurMessage::GetGameSpyQueryInfo', 'GetGameSpyQueryInfo', 0x43C860,
    ('map', '?GetGameSpyQueryInfo@CBaldurMessage@@QAEEAAVCString@@@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'),
     **msg_model.extra('assert', 'chaptertext', 'fetchstring', 'playerid'),
     'chapterkey_orig': 0x8E74F4, 'findkey_ours': ('map', '?FindKey@CVariableHash@@UAEPAVCVariable@@VCString@@@Z'),
     'vt_hash_ours': ('map', '??_7CVariableHash@@6B@'),
     'chapterkey_ours': ('map', '?CHAPTER_GLOBAL@CInfGame@@2VCString@@B')}, returns='u8')

SETS = {
    'open': dict(),
    'closed': dict(allow=0),
    'allow-other-byte': dict(allow=2),
    'backslashes': dict(name=b'\\My\\game\\', text=b'a\\b\\'),
    'full-party': dict(party=[1, 2, 3, 4, 5, 6], count=6, players=[1, 2, 3, 4, 5, 6]),
    'gaps': dict(party=[1, -1, 3, -1, 5, 0], count=5, players=[0, 2, 0, 4, 0, 6]),
    'nobody': dict(party=[1, 2], count=0, players=[]),
    'no-chapter-variable': dict(chapter=None),
    'chapter-negative': dict(chapter=-4),
    'chapter-wide': dict(chapter=0x103),
    'empty-list': dict(texts=[]),
    'two-texts': dict(texts=[0x222, 0x333]),
    'no-list': dict(texts=None),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    out = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10,
                [('sResponse', out, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    msg_model.format_any(w)
    w.p32(out, lib.empty)
    w.p32(w.chitin + 0xFCE, lib.new_chars(inp.get('name', b'game')))
    w.p8(w.chitin + 0xFD8, inp.get('allow', 1))
    w.p32(addrs['chapterkey_' + side], lib.new_chars(b'CHAPTER'))
    chapter = inp.get('chapter', 2)
    var = w.block('variable', 0x54)
    w.p32(var + 0x28, chapter or 0)
    hash_ = w.game + 0x47FC
    found = lambda _m, a: (0 if chapter is None else var, [w.name(a[0]), lib.chars(a[1])])
    vt = lib.big_block(8) if side == 'orig' else addrs['vt_hash_ours']
    w.p32(hash_, vt)
    m.add_stub({'name': 'FindKey', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': vt + 4 if side == 'orig' else addrs['findkey_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': found})
    w.p16(w.game + 0x3846, inp.get('count', 3))
    for i, v in enumerate(inp.get('party', [0x101, 0x202, 0x303])):
        w.p32(w.game + 0x382E + 4 * i, v)

    texts = inp.get('texts', [0x222])
    list_ = 0
    if texts is not None:
        list_ = lib.big_block(0x20)
        w.names[list_] = 'texts'
        nodes = [lib.big_block(12) for _ in texts]
        for i, v in enumerate(texts):
            w.p32(nodes[i], nodes[i + 1] if i + 1 < len(nodes) else 0)
            w.p32(nodes[i] + 8, v)
        w.p32(list_ + 4, nodes[0] if nodes else 0)
        w.p32(list_ + 8, nodes[-1] if nodes else 0)
        w.p32(list_ + 0xC, len(nodes))
        vt = lib.big_block(0x20)
        w.p32(list_, vt)
        m.add_stub({'name': 'delete list', 'kind': 'iat', 'addr': vt + 4, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': lambda _m, a: (0, [w.name(a[0]), a[1]])})

    def fetchstring(a):
        lib.put(a[0], inp.get('text', b'Targos') + b' %d' % (a[1] & 0xFFF))
        return a[0]

    players = inp.get('players', [7, 0, 9])
    w.stub('chaptertext', list_, lambda a: [w.name(a[0]), w.read(a[1], 8), a[2] & 0xFF])
    w.stub('fetchstring', fetchstring, lambda a: [hex(a[1])])
    w.stub('playerid', lambda a: players[a[1]] if a[1] < len(players) else 0)
    m.at_end.append(lambda: ['response', [lib.get(out)]])
    w.snapshot()
    return m

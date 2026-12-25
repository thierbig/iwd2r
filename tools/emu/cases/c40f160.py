"""CAIScript::Read (exe 0x40F160) - void thiscall(CResRef cNewResRef, BOOL
playerScript), ret 0xC: replaces a script's blocks with those of a script
resource.

  0x40F185  the old blocks are destroyed and the list emptied
  0x40F23E  a player script is a BS resource (0x3F9); any other is a BCS
            (0x3EF), or a BS when there is no BCS (0x40F33A)
  0x40F48A, 0x40F644  no resource -> the script stays empty
  0x40F34E  the text is copied between Demand and Release
  0x40F70E  the part between two "SC\\n", then one block per pair of "CR\\n"
            (0x40F798); ReadBetween cuts each block off
  0x40F7A7  while a game or an area loads, every 32nd block gives the other
            threads 25 ms; the count (0x8C8004) runs on from script to script
  0x40F824  each block is read into a temporary and a copy goes into the list

Strings run on tools/emu/lib_model.py.  The resource helper (CResHelper), the
CResRef operators, CResText::GetText, CAIUtil::ReadBetween and the list bodies
run for real.  Stubbed and compared: the resource calls, the block's Read, copy
constructor and destructor, new and delete, SleepEx.

Not compared, on purpose: the exe requests the resource twice (SetResRef, then
again at 0x40F637, 0x40F47D, 0x40F33C) and cancels one request, so a script
resource stays requested for the rest of the session.  Ours requests it once
(DEVIATION in the source).  A repeated Request is left out of the comparison.

Not driven: a script with an odd number of "CR\\n" marks.  The exe loops for
ever on it, because ReadBetween leaves the text alone when it finds no end;
ours stops (DEVIATION in the source).
"""
import struct

import lib_model

CASE = {
    'name': 'CAIScript::Read',
    'short': 'CAIScript::Read',
    'exe': 0x40F160,
    'ours': ('map', '?Read@CAIScript@@QAEXVCResRef@@H@Z'),
    'convention': 'thiscall', 'this_class': 'CAIScript', 'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'counter_orig': 0x8C8004,
        'counter_ours': ('map', '?counter@?1??Read@CAIScript@@QAEXVCResRef@@H@Z@4IA'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'releaseres_orig': 0x787CE0,
        'releaseres_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'request_orig': 0x77E610,
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'demand_orig': 0x7808E0,
        'demand_ours': ('map', '?Demand@CResText@@QAEPAXXZ'),
        'release_orig': 0x780A40,
        'release_ours': ('map', '?Release@CResText@@QAEHXZ'),
        'blockread_orig': 0x40EA70,
        'blockread_ours': ('map', '?Read@CAIConditionResponse@@QAEXVCString@@@Z'),
        'blockcopy_orig': 0x40F960,
        'blockcopy_ours': ('map', '??0CAIConditionResponse@@QAE@ABVCAICondition@@ABVCAIResponseSet@@@Z'),
        'blockdtor_orig': 0x40F9E0,
        'blockdtor_ours': ('map', '??1CAIConditionResponse@@QAE@XZ'),
        'setdtor_orig': 0x40E4B0,            # the exe inlines ~CAIConditionResponse
        'condtor_orig': 0x403F10,            # for the temporary: these two calls
        'addtail_orig': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'sleep_orig': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
        **lib_model.extra('cstring', 'cfile', 'mem'),
        'm_new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'void',
}

BS, BCS = 0x3F9, 0x3EF


def script(*blocks):
    return b'SC\n' + b''.join(b'CR\n' + b + b'CR\n' for b in blocks) + b'SC\n'


TWO = script(b'CO\none\nCO\n', b'CO\ntwo\nCO\n')
MANY = script(*(b'%d\n' % i for i in range(40)))
SETS = {
    'npc': dict(res={BCS: TWO}),
    'npc-from-bs': dict(res={BS: TWO}),
    'npc-both': dict(res={BCS: TWO, BS: script(b'wrong')}),
    'npc-none': dict(res={}, old=2),
    'npc-no-name': dict(name=b'\0' * 8, res={BCS: TWO, BS: TWO}),
    'player': dict(res={BS: TWO}, player=1),
    'player-both': dict(res={BCS: script(b'wrong'), BS: TWO}, player=1),
    'player-only-bcs': dict(res={BCS: TWO}, player=1),
    'player-no-name': dict(name=b'\0' * 8, res={BS: TWO}, player=1),
    'player-any-nonzero': dict(res={BCS: script(b'wrong'), BS: TWO}, player=0x100),
    'old-blocks': dict(res={BCS: TWO}, old=3),
    'old-null-block': dict(res={BCS: TWO}, old=3, null=1),
    # text shapes
    'text-empty': dict(res={BCS: b''}),
    'text-no-blocks': dict(res={BCS: b'SC\nSC\n'}),
    'text-no-frame': dict(res={BCS: b'CR\none\nCR\n'}),
    'text-empty-block': dict(res={BCS: script(b'one', b'', b'three')}),
    'text-two-frames': dict(res={BCS: script(b'one') + script(b'two')}),
    # the pause while loading
    'load-game': dict(res={BCS: MANY}, ingame=1),
    'load-area': dict(res={BCS: MANY}, inarea=1),
    'load-both-count': dict(res={BCS: MANY}, ingame=1, inarea=1, count=0xFFFFFFFE),
    'load-other-value': dict(res={BCS: MANY}, ingame=2, inarea=2),
    'load-count-31': dict(res={BCS: script(b'one')}, ingame=1, count=31),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    pack = struct.pack

    game_off, load_off, area_off, dimm_off, text_off = 0x1C54, 0x1B82, 0x1B83, 0x542, 0x58
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        game_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_offs = layout.our_offsets(pdb, 'CInfGame')
        load_off, area_off = game_offs['m_bInLoadGame'][0], game_offs['m_bInLoadArea'][0]
        dimm_off = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        text_off = layout.our_offsets(pdb, 'CResText')['m_string'][0]

    this = blk_alloc(CASE['this_size'])
    ref_lo, ref_hi, player = blk_alloc(4), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('resref_lo', ref_lo, 4, 'val'), ('resref_hi', ref_hi, 4, 'val'),
                 ('playerScript', player, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    name = inp.get('name', b'AR1000\0\0')
    m.uc.mem_write(ref_lo, name[:4])
    m.uc.mem_write(ref_hi, name[4:])
    m.uc.mem_write(player, pack('<I', inp.get('player', 0)))
    chitin, game = blk_alloc(game_off + 4), blk_alloc(area_off + 1)
    m.uc.mem_write(chitin + game_off, pack('<I', game))
    m.uc.mem_write(game + load_off, bytes([inp.get('ingame', 0)]))
    m.uc.mem_write(game + area_off, bytes([inp.get('inarea', 0)]))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['counter_' + side], pack('<I', inp.get('count', 0)))

    # the list object: CPtrList, the same in both builds (CObject vptr, head,
    # tail, count), at CAIScript+0xC (0x40F17D reads its head)
    lst, old = this + 0xC, inp.get('old', 0)
    nodes = [blk_alloc(12) for _ in range(old)]
    for i, node in enumerate(nodes):
        block = 0 if inp.get('null') == i else blk_alloc(0x3C)
        lib.blocks[block] = f'old{i}'
        m.uc.mem_write(node, pack('<III', nodes[i + 1] if i + 1 < old else 0,
                                  nodes[i - 1] if i else 0, block))
    if nodes:
        m.uc.mem_write(lst + 4, pack('<III', nodes[0], nodes[-1], old))

    # Ours frees list nodes one by one, the exe by the block: no effect of Read.
    lib.quiet.update(nodes)

    res = {}
    for kind, text in inp['res'].items():
        res[blk_alloc(0x60)] = kind
        m.uc.mem_write(list(res)[-1] + text_off, pack('<I', lib.new_chars(text)))
    requested = set()
    block_name = lambda p: lib.blocks[p]

    def getres(_m, a):
        kind = a[2] & 0xFFFF
        found = next((p for p, k in res.items() if k == kind), 0)
        return found, [a[0] - chitin == dimm_off, bytes(m.uc.mem_read(a[1], 8)), hex(kind), a[3]]

    def request(_m, a):
        first = a[0] not in requested
        requested.add(a[0])
        return 0, [hex(res[a[0]])] if first else None

    def on_res(_m, a):
        return 0, [hex(res[a[-1]])]

    def stub(name, key, nargs, action, **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action, **kw})

    stub('GetResObject', 'getres', 3, getres)
    stub('ReleaseResObject', 'releaseres', 1, on_res)
    stub('Request', 'request', 0, request)
    stub('CancelRequest', 'cancel', 0, on_res)
    stub('Demand', 'demand', 0, on_res)
    stub('Release', 'release', 0, on_res)
    stub('block Read', 'blockread', 1,
         lambda _m, a: (0, [block_name(a[0]), lib.chars(a[1])]))
    stub('block copy', 'blockcopy', 2,
         lambda _m, a: (a[0], [block_name(a[0]), block_name(a[1]), a[2] - a[1]]))
    stub('block destroy', 'blockdtor', 0, lambda _m, a: (0, [block_name(a[0])]))
    if side == 'orig':
        stub('~CAIResponseSet', 'setdtor', 0, lambda _m, a: (0, None))
        stub('block destroy', 'condtor', 0, lambda _m, a: (0, [block_name(a[0])]))
    stub('AddTail', 'addtail', 1, lambda _m, a: (0, [a[0] == lst, block_name(a[1])]))
    m.add_stub({'name': 'SleepEx', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sleep_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl', 'nargs': 2,
                'pop': 8 if side == 'orig' else 0})
    m.at_end.append(lambda: ['after', [
        lib.u32(addrs['counter_' + side]), [lib.u32(lst + o) for o in (4, 8, 12)],
        bytes(m.uc.mem_read(this, 8))]])
    return m

"""0x45DF70 CGameAIBase::PartyHasItem(const CResRef& resRef) -- party item walk.

Walks the party portrait list: for each member GetShare(THREAD_ASYNCH) the
CGameSprite, CopyToString the CResRef into a stack CString, FindItemPersonal
then FindItemBags; hit -> ReleaseShare + TRUE; miss -> ReleaseShare + next.
FALSE when the party is empty, the share fails, or nobody carries it.

exe shape (0x45DF70..0x45E102): GetNumCharacters/GetCharacterId/GetObjectArray
are INLINED (word [pGame+0x3846], table [pGame+0x382E], lea [pGame+0x372C]);
GetShare 0x599A50 RETRIES while rc in {SHARED=4, DENIED=5} ([0x851870]/
[0x851871]), break->FALSE unless rc==SUCCESS ([0x85186c]); out-of-range
portrait id comes from [0x851878] = -1.  CopyToString 0x78A9F0, FindItemPersonal
0x71D310, FindItemBags 0x722530, ReleaseShare 0x599E70, CString dtor 0x7FCC1A
(sName pch inited from [0x8C1758] -> nil-globals plant on orig).

OURS (src/CGameAIBase.cpp:2985) calls GetObjectArray/GetCharacterId out of
line (inline_ok stubs); its GetShare rc handling originally broke on any
non-SUCCESS rc -- the retry sets pin the exe's SHARED/DENIED retry loop
(finding fixed in src/CGameAIBase.cpp).
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
GAME = 0x1A000000
SPRITE = 0x1F000000

CASE = {
    'name': 'CGameAIBase::PartyHasItem',
    'short': 'PartyHasItem',
    'exe': 0x45DF70,
    'ours': ('map', '?PartyHasItem@CGameAIBase@@QAEHABVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x40,          # `this` is never dereferenced (pGame-only walk)
    'members': (),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gshare_orig': 0x599A50,   # CGameObjectArray::GetShare
        'gshare_ours': ('map',
                        '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rshare_orig': 0x599E70,   # CGameObjectArray::ReleaseShare
        'rshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'cts_orig': 0x78A9F0,      # CResRef::CopyToString(CString&)
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'fip_orig': 0x71D310,      # CGameSprite::FindItemPersonal
        'fip_ours': ('map',
                     '?FindItemPersonal@CGameSprite@@QAEFABVCString@@HH@Z'),
        'fib_orig': 0x722530,      # CGameSprite::FindItemBags
        'fib_ours': ('map', '?FindItemBags@CGameSprite@@QAEFABVCString@@HH@Z'),
        'gcid_ours': ('map', '?GetCharacterId@CInfGame@@QAEHF@Z'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    resref = blk_alloc(8)           # const CResRef& -> 8-byte block, mode 'ref'
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('resRef', resref, 8, 'ref')])
    m.uc.mem_write(resref, b'BOW01' + b'\0' * 3)

    for base, size in ((CHITIN, 0x3000), (GAME, 0x6000), (SPRITE, 0x1000)):
        m.uc.mem_map(base, size)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_game = 0x1C54
        off_count, off_chars = 0x3846, 0x382E
        # nil-globals plant so the sName init [0x8C1758] and dtor 0x7FCC1A
        # see the empty literal (c7882d0 pattern)
        m.uc.mem_write(0x8C1758, struct.pack('<I', 0x8C5CF8))
        m.uc.mem_write(0x8C175C, struct.pack('<I', 0x8C5CEC))
    else:
        import layout
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        off_game = cb['m_pObjectGame'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        off_count = ig['m_nCharacters'][0]
        off_chars = ig['m_characterPortraits'][0]
        off_arr = ig['m_cObjectArray'][0]

    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_game, struct.pack('<I', GAME))

    count = inp.get('count', 1)
    cid = inp.get('char_id', 0x55)
    m.uc.mem_write(GAME + off_count, struct.pack('<h', count))
    for i in range(count):
        m.uc.mem_write(GAME + off_chars + 4 * i, struct.pack('<i', cid))

    rcs = inp.get('rcs') or [0]
    gshare = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
              'addr': addrs['gshare_' + side], 'conv': 'thiscall',
              'nargs': 4, 'pop': 16,
              # mask idx0 = this; thread param is BYTE (ours pushes ecx that
              # still holds the GetObjectArray pointer above it)
              'arg_masks': [0, None, 0xFF, None, None],
              'rets': rcs,
              'rets_writes': [[(2, [SPRITE])] for _ in rcs]}
    m.add_stub(gshare)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::FindItemPersonal', 'kind': 'code',
                'addr': addrs['fip_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': inp.get('fips') or [-1]})
    m.add_stub({'name': 'CGameSprite::FindItemBags', 'kind': 'code',
                'addr': addrs['fib_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp.get('fib', -1)]})

    if side == 'ours':
        # ours calls these out of line; exe inlines both (c5ece70 pattern)
        m.add_stub({'name': 'CInfGame::GetCharacterId', 'kind': 'code',
                    'addr': addrs['gcid_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                    'default': {'ret': cid}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': GAME + off_arr}, 'inline_ok': True})
    return m


SETS = {
    'empty-party': dict(count=0),
    'one-no-item': dict(count=1, fips=[-1], fib=-1),
    'personal-hit': dict(count=1, fips=[3], fib=-1),
    'bags-hit': dict(count=1, fips=[-1], fib=7),
    'two-party-second-hit': dict(count=2, rcs=[0, 0], fips=[-1, 5],
                                 fib=-1),
    'share-fail': dict(count=1, rcs=[1]),
    'share-retry-shared': dict(count=1, rcs=[4, 0], fips=[-1], fib=-1),
    'share-retry-denied': dict(count=1, rcs=[4, 5, 0], fips=[-1], fib=-1),
}

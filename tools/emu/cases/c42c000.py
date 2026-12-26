"""CBaldurMessage::OnSettingsGoreRequirement -- differential emu.

exe 0x42c000 (CBaldurMessage::OnSettingsGoreRequirement,
src/CMessage.cpp:1807) vs ours
?OnSettingsGoreRequirement@CBaldurMessage@@QAEHHPAEI@Z.

Decoded exe path (fresh disasm 0x42c000..0x42c0dc): 7-push SEH
prologue (fs:0 / -1 / handler 0x808728; ebx ebp esi edi), `xor bl,bl`
at 0x42c025 ZERO-INITIALIZES the modified flag (ours fixed to match:
1076ca528 `bModifiedGore = FALSE`).  Guards are inlined byte reads:
[chitin+0x1032] (GetSessionOpen) test -> FALSE 0x42c0c8, then
[chitin+0x1033] (GetSessionHosting) test -> FALSE -- HOSTING IS
REQUIRED (unlike the Send* rows which require NOT hosting).
Payload reads go through the SPEC_MSG_HEADER_LENGTH image slot:
`mov eax,[0x85e670]` (= 3, the static const INT, loaded from the
image -- no plant) then esi = [3+pMessage] (nClientGore, 0x42c047)
and ecx = [3+pMessage+4] (nClientGoreOption, 0x42c04a).  Ours reads
pMessage+3 / pMessage+7 after `nMsgPtr = SPEC_MSG_HEADER_LENGTH` --
same addresses; the `nMsgPtr += sizeof(BOOLEAN)` quirk afterwards has
no reader (exe matches: the cursor is dead after the second read).
Settings chain is inlined GetObjectGame/GetOptions:
[[0x8cf6dc]+0x1c54] = game (self-pointer planted), options =
game+0x43EA (CInfGame::m_cOptions, static_asserted at
src/CInfGame.h:617 / "GetOptions 0x45B630"), m_nGore = options+0x0000
-> [game+0x43EA] read into edi 0x42c061, m_nGoreOption =
options+0x0004 -> [game+0x43EE] read into edx 0x42c059
(src/CGameOptions.h:20-21).  Min applies are unsigned strict-`jb`:
nClientGoreOption < [game+0x43EE] -> store + bl=1 (0x42c067..0x42c06f);
nClientGore < [game+0x43ea] -> store 0x42c075..0x42c081 (jae/jb --
EQUAL does NOT apply, pinned by the equal_boundary set).  bl != 0
gates the resend: temp CString("") ctor 0x7fcc88 ("" 0x8c5cf8 into
the dead pMessage arg slot), SendFullSettingsToClients(&temp)
0x42b2b0 ( CString& taken from the dead nMsgFrom arg slot), dtor
0x7fcc1a -- identical tail to row 10.  `mov eax,1` 0x42c0c1; FALSE
`xor eax,eax` 0x42c0c8; both full-EAX writes -> u32; `ret 0xc`.
dwSize and nMsgFrom are NEVER read (no size gate -- bad_size set
proves it).

ours (src/CMessage.cpp:1808) matches shape: same guard pair, same
payload offsets, GetObjectGame()/GetOptions() as out-of-line calls
(defs src/CBaldurChitin.cpp / src/CInfGame.cpp:12351), same two
unsigned strict-< minimums with the flag set inside each, same
conditional SendFullSettingsToClients(CString("")) tail, TRUE.

Fixture: this = blk_alloc(0xF8) zero-filled (receiver only); chitin =
blk_alloc(0x1100) planted into g_pChitin on BOTH sides (exe literal
0x8CF6D8 / ours map) with [chitin+0x1032] = so, [chitin+0x1033] = sh;
g_pBaldurChitin slot (0x8CF6DC / ours map) planted with `game` and
[game+0x1c54] = game (self-pointer makes exe's inlined GetObjectGame
resolve to `game`); [game+0x43EA] = planted m_nGore G, [game+0x43EE]
= planted m_nGoreOption GO -- ours plants the SAME addresses (ours
offset asserted == 0x43EA via layout.our_offsets(ctx['pdb'],
'CInfGame')['m_cOptions'][0], backing static_assert CInfGame.h:617).
Message blob = 11 bytes: 3-byte SPEC header (0x4d type, 0x72 subtype)
+ pack('<II', cgore, cgopt); all three args pushed by CONTENT ('val' --
'ref' would push &cell and the payload reads [3+pMessage] would land
in the cells).

COMPARED stub: CBaldurMessage::SendFullSettingsToClients (thiscall
1 pop 4; fires ONLY when a gore value decreased -- the flip witness;
the CString& lane is each side's own stack temp -- masked).  ABSORBED
both sides: CString ctor/dtor around the tail call (success path
only).
ours-only absorbed: GetSessionOpen/GetSessionHosting (exe inlines the
guard bytes; per-set rets carry the same bytes), GetObjectGame
(exe inlines the chain, fires 4x, ret `game`), CInfGame::GetOptions
(exe inlines it, fires 4x, ret game+0x43EA = the planted options).

Sets (8) -- guard matrix, the minimum matrix and its boundaries:
closed         so=0 sh=0                 -> FALSE at guard 1
open_not_host  so=1 sh=0                 -> FALSE at guard 2 (hosting
   REQUIRED; the Send*-family polarity flipped)
no_change      so=1 sh=1 cgore=3 cgopt=3 -> both >= planted (G=2,
   GO=2): NO stores, NO SFTC, TRUE -- the bModifiedGore-zero-init
   witness (uninitialized ours would read garbage here)
gore_down      so=1 sh=1 cgore=0 cgopt=2 -> m_nGore = 0, SFTC, TRUE
goreopt_down   so=1 sh=1 cgore=2 cgopt=1 -> m_nGoreOption = 1, SFTC,
   TRUE
both_down      so=1 sh=1 cgore=0 cgopt=1 -> both stores, ONE SFTC,
   TRUE
equal_boundary so=1 sh=1 cgore=2 cgopt=2 -> jae skips both (strict
   <): NO stores, NO SFTC, TRUE -- pins jb-vs-ja semantics
bad_size       so=1 sh=1 d=15 cgore=0 cgopt=1 -> dwSize is never
   read: full apply + SFTC anyway, TRUE

Expected verdict EQUAL per set: compared lanes are the target return
and the compared call stream (both_down vs no_change flips SFTC
firing; gore_down vs goreopt_down flips WHICH planted field the
final state moves; equal_boundary vs gore_down flips whether the
store happens at equal values).
"""
import struct

EXE_OFF = dict(sess_open=0x1032, sess_host=0x1033,
               object_game=0x1C54, cOptions=0x43EA)
G = 2    # planted CGameOptions::m_nGore
GO = 2   # planted CGameOptions::m_nGoreOption
NMSG_FROM = 6   # arg, never read by either side
SPEC_HDR = 3    # exe image [0x85e670]; ours CNetwork::SPEC_MSG_HEADER_LENGTH

CASE = {
    'name': 'CBaldurMessage::OnSettingsGoreRequirement',
    'short': 'CBaldurMessage OnSettingsGoreRequirement',
    'exe': 0x42C000,
    'ours': ('map', '?OnSettingsGoreRequirement@CBaldurMessage'
                    '@@QAEHHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gsessopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsesshost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gobjgame_ours': ('map', '?GetObjectGame@CBaldurChitin'
                                 '@@QAEPAVCInfGame@@XZ'),
        'gopts_ours': ('map', '?GetOptions@CInfGame'
                              '@@QAEPAVCGameOptions@@XZ'),
        'ssmfull_orig': 0x42B2B0,
        'ssmfull_ours': ('map', '?SendFullSettingsToClients'
                                '@CBaldurMessage@@QAEHABVCString@@@Z'),
        'csctor_orig': 0x7FCC88,
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    # exe mangle ret H (int): TRUE `mov eax,1` / FALSE `xor eax,eax`
    # are full-EAX writes, so u32 is safe (unlike BOOLEAN `xor al,al`
    # rows with dead high bits).
    'returns': 'u32',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    exe = side == 'orig'

    ours_copt = EXE_OFF['cOptions']
    if not exe:
        # LIVE OURS OFFSET: assert ours' embedded options base equals
        # the exe offset the decode measured (CInfGame.h:617 pins both
        # to 0x43EA).
        import layout
        co = layout.our_offsets(ctx['pdb'], 'CInfGame')
        assert co['m_cOptions'][0] == EXE_OFF['cOptions']
        ours_copt = co['m_cOptions'][0]

    # allocate ALL plants before the Machine so both sides get identical
    # addresses (BLK_PTR reset above); the writes land after __init__.
    chitin = blk_alloc(0x1100)
    game = blk_alloc(0x2000)
    this = blk_alloc(CASE['this_size'])
    blob = blk_alloc(0x20)
    ncell = blk_alloc(4)
    pcell = blk_alloc(4)
    dcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('nMsgFrom', ncell, 4, 'val'),
                 ('pMessage', pcell, 4, 'val'),  # 'val': cell CONTENT is
                 # the blob pointer; 'ref' would push &cell and the
                 # payload reads [3+pMessage] would land in the cells.
                 ('dwSize', dcell, 4, 'val')])

    cgore = inp.get('cgore', 3)
    cgopt = inp.get('cgopt', 3)
    payload = struct.pack('<II', cgore, cgopt)
    assert SPEC_HDR + len(payload) == 11

    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.uc.mem_write(blob, struct.pack('<3B', 0x4D, 0x72, 0) + payload)
    m.uc.mem_write(ncell, struct.pack('<I', inp.get('nfrom', NMSG_FROM)))
    m.uc.mem_write(pcell, struct.pack('<I', blob))
    m.uc.mem_write(dcell, struct.pack('<I', inp.get('d', 8)))
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', chitin))
    # g_pBaldurChitin -> game with a game+0x1c54 self-pointer: exe's
    # inlined GetObjectGame ([[0x8cf6dc]+0x1c54]) resolves to `game`
    # (c42bd50 pattern); ours resolves it via the gobjgame stub ret.
    m.uc.mem_write(addrs['gpbc_' + side], struct.pack('<I', game))
    m.uc.mem_write(game + EXE_OFF['object_game'], struct.pack('<I', game))
    # planted CGameOptions: m_nGore at +0x0000, m_nGoreOption at +0x0004
    # (src/CGameOptions.h:20-21); exe reads them inlined at
    # game+0x43EA/0x43EE, ours at game+ours_copt (asserted equal).
    m.uc.mem_write(game + ours_copt, struct.pack('<I', inp.get('g', G)))
    m.uc.mem_write(game + ours_copt + 4, struct.pack('<I', inp.get('go', GO)))
    m.uc.mem_write(chitin + EXE_OFF['sess_open'], bytes([inp.get('so', 0)]))
    m.uc.mem_write(chitin + EXE_OFF['sess_host'], bytes([inp.get('sh', 0)]))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def stub(name, key, conv, nargs, pop, compared=False, ret=0,
             masks=None):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                    'conv': conv, 'nargs': nargs, 'pop': pop,
                    'inline_ok': not compared, 'default': {'ret': ret},
                    **({'arg_masks': masks} if masks else {})})

    # COMPARED full-path callee: SendFullSettingsToClients(&temp)
    # fires ONLY when a gore minimum applied.  The CString& lane is
    # each side's own stack temp (exe reuses the dead nMsgFrom arg
    # slot, ours uses its own frame temp) -- mask it; the firing +
    # receiver lane stay compared.
    stub('CBaldurMessage::SendFullSettingsToClients', 'ssmfull_' + side,
         'thiscall', 1, 4, compared=True, ret=1, masks=[None, 0])
    # ABSORBED: both sides construct the tail-call temp CString("")
    # and destroy it on the success path only.
    stub('CString::CString(LPCTSTR)', 'csctor_' + side, 'thiscall', 1, 4)
    stub('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    if not exe:
        # exe INLINES the guards as byte reads [chitin+0x1032/0x1033];
        # ours calls them -- per-set rets carry the same guard bytes
        # (c42b2b0 pattern).  NOTE the polarity vs the Send* rows:
        # hosting is REQUIRED here.
        stub('CNetwork::GetSessionOpen', 'gsessopen_ours', 'thiscall',
             0, 0, ret=inp.get('so', 0))
        stub('CNetwork::GetSessionHosting', 'gsesshost_ours', 'thiscall',
             0, 0, ret=inp.get('sh', 0))
        # exe INLINES GetObjectGame/GetOptions (fires 4x each); ours
        # calls both -- rets make the settings reads land on the
        # planted game+0x43EA block on ours too.
        stub('CBaldurChitin::GetObjectGame', 'gobjgame_ours',
             'thiscall', 0, 0, ret=game)
        stub('CInfGame::GetOptions', 'gopts_ours', 'thiscall',
             0, 0, ret=game + ours_copt)
    return m


SETS = {
    'closed':         dict(so=0, sh=0),
    'open_not_host':  dict(so=1, sh=0),
    'no_change':      dict(so=1, sh=1, cgore=3, cgopt=3),
    'gore_down':      dict(so=1, sh=1, cgore=0, cgopt=2),
    'goreopt_down':   dict(so=1, sh=1, cgore=2, cgopt=1),
    'both_down':      dict(so=1, sh=1, cgore=0, cgopt=1),
    'equal_boundary': dict(so=1, sh=1, cgore=2, cgopt=2),
    'bad_size':       dict(so=1, sh=1, d=15, cgore=0, cgopt=1),
}

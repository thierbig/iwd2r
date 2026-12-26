"""0x586FC0 Icewind586B70::sub_586FC0 -- re-home a summoned creature (join party)

    void Icewind586B70::sub_586FC0(CGameSprite* sprite)
    if (sprite->GetBaseStats()->field_2E9) {          // the summon slot, 1..6
        <entry>.field_0 = sprite->GetId();
        <entry>.field_8 = field_2F7 != 0;
        field_2E9 = 0; field_2F7 = 0;
        typeAI      = sprite->GetAIType();            // vtable slot 0x10
        liveTypeAI  = sprite->GetLiveAIType();        // inlined +0x3DFA read
        startTypeAI = sprite->GetLiveAIType();
        g_pBaldurChitin->GetObjectGame()->AddCharacterToAllies(GetId());
        if (<gate>) { startTypeAI.SetEnemyAlly(...); m_startTypeAI.Set(...); }
        typeAI.SetEnemyAlly(EA_ALLY);  sprite->SetAIType(typeAI, F, F);  // slot 0xBC
        liveTypeAI.SetEnemyAlly(EA_ALLY); m_liveTypeAI.Set(liveTypeAI);
    }
    for k in 0..5: if field_2EA[k] { entry(k).field_4 = GetId(); field_2EA[k] = 0; }

Exe (listing 0x586FC0..0x587173): fast path indexes entry (field_2E9 - 1)
over the 10-byte packed table at [this+4] -- `mov al,[esi+0x88d]` /
`imul eax,eax,0xa` / `mov [eax+edx-0xa],ecx` (0x587003, field_0 = id) and
`mov [eax+ecx-2],bl` (0x587015, field_8 = flag), then clears
[esi+0x88d]/[esi+0x89b] (0x587019..0x58701a).  The startType gate at
0x5870b8 tests the SAVED flag `test bl,bl` (bl = old field_2F7 != 0 from
0x587007), bl==0 runs the arm.  All three enemy-ally stores load the SAME
byte [0x847c37] = CAIObjectType::EA_ALLY (0x5870bc/0x5870d6/0x5870f9;
src/CAIObjectType.cpp pins EA_ALLY at 0x847C37 = 4).  GetLiveAIType is
inlined twice as `lea edi,[esi+0x3dfa]` (0x587052); AddCharacterToAllies is
`mov ecx,[0x8cf6dc] / mov ecx,[ecx+0x1c54] / push eax / call 0x5bd9d0`
(0x58709b..0x5870b3).  Tail loop: `mov [edi+ecx+4],ebx` (0x58715f,
entry(k).field_4 = id), `mov byte [eax],0` per set field_2EA[k], k < 6.

Findings this case CONFIRMS against ours (pre-fix DIFFs), then the fix in
src/Icewind586B70.cpp turns EQUAL:
  1. OFF-BY-ONE: ours indexes mEntries[field_2E9] (line 187) where the exe
     writes entry (field_2E9 - 1) -- with slot 6 ours stores past the
     6-element vector (entry(6) at T+0x48, unmapped).
  2. STALE GATE: ours re-reads GetBaseStats()->field_2E9 at line 198 AFTER
     clearing it (always entry(0).field_8), the exe tests the saved flag
     (0x5870b8).  set3 plants mEntries[0].field_8 = 1 with field_2F7 = 0:
     the exe runs the startType arm, ours skips it.
  3. WRONG EA: ours line 199 uses EA_ALL (0) for the startType arm; the exe
     loads [0x847c37] = EA_ALLY (4) in all three arms.  Visible as the
     m_startTypeAI+4 byte after Set copies it in.
(2) and (1) share the fix: hoist `const int slot` before the clears and
index/gate on mEntries[slot - 1].

Fixture history (why gait_orig moved): the first pick 0x452F30 is a
DIFFERENT `mov eax,[ecx+0x20]; ret` dword-getter -- it returned
[spr+0x20] (the plant's first dword, the "AI" CStringData ptr) as the
OBJECT pointer, so exe Set#1 copied the 4-byte name string as the whole
CAIObjectType blob and the m_typeAI lane looked like an exe bug (probe:
`SET dst=0x100fefb0 src=0x12006260`).  The real CGameObject::GetAIType
is 0x44CB60: the body 8D 41 20 C3 (lea eax,[ecx+0x20]; ret) is unique in
the image, and the real CGameSprite vtable 0x85BDD4 -- found by scanning
for the SetAIType pointer 0x6F2B90, which sits at 0x85be90 = vtable+0xBC,
the documented slot -- holds 0x44CB60 at slot +0x10.  Both sides embed
CAIObjectType at +0x20, so no per-side planting is needed once gait
points at the real getter.

Stub contracts:
  * CAIObjectType locals + copies run REAL on both sides: ours' copy ctor
    is { Set(type); } (src/CAIObjectType.cpp:444) exactly like the exe's
    local_A.Set(eax) call 0x40b6e0, ours' Set ends m_sName = type.m_sName
    (src/CAIObjectType.cpp:931) like the exe's 0x7fcd07 tail, and the
    dtor is empty.  The name-assign is stubbed on both sides as the
    assign_ecx CString operator= (c409090 pattern): [dst] = [src] name
    dword, inline_ok (exe fires 6x, ours 6x, stack-local hits dropped).
    Set runs REAL both sides (exe 0x40B6E0 / ours named) -- c409090 proved
    field-for-field store parity for m_nClassMask = 0, m_nClass 1..11,
    m_nLocationType 0 (the jump-table arm writes the class-derived
    location-type constant at +0x18 on both sides).
  * GetAIType (fake vtable slot 0x10, real both sides: exe 0x44CB60
    `lea eax,[ecx+0x20]; ret` / ours CGameObject.cpp:173) and SetAIType
    (slot 0xBC, real both sides: exe 0x6F2B90 Sets m_typeAI then gates
    the +0x3dfa/+0x3e36 Sets on the updateLive/updateStart args, ret 0xc /
    ours CGameSprite.cpp:1194 -- updateLive/updateStart are FALSE in this
    call, so only the m_typeAI Set fires on both sides).  The fixture
    plants a 0x100 blk as the sprite vtable with only the two slots
    written.
  * CInfGame::AddCharacterToAllies: stubbed both sides (thiscall, one
    stack arg, pop 4, ret 0), NOT inline_ok -- the call lane compares the
    single hit with identical ecx (game blk) and arg (id).
  * CGameObject::GetId (ours only): the exe hoists [esi+0x5c]; ours calls
    the accessor up to seven times; inline_ok with a per-set default ret.
  * GetLiveAIType (ours) is a real intra-image call; GetBaseStats and
    CBaldurChitin::GetObjectGame (ours) are real trivial getters.

Layout reconciliation (CASE['field_map'], raw lane wired in run.py for
class-less fixtures): the exe table lives at this+4 into 6 x 10-byte
packed entries at this+0x10; ours keeps std::vector<Entry> mEntries at
this+0 (header 0/4/8, _Myfirst = this+0x10) with 12-byte Entry
{LONG field_0; LONG field_4; bool field_8}.  The run WRITES the table
(unlike c586cf0's read-only scan), so the 18-entry map
{0x10 + i*10 + {0,4,8} -> 0x10 + i*12 + {0,4,8}} reconciles the three
compared stores per entry; sprite-region writes (stats 0x88d/0x89b/0x88e+k,
the three CAIObjectType members 0x20/0x3DFA/0x3E36) sit at identical
offsets both sides and compare raw.

Fixture: the sprite's m_typeAI (+0x20) and m_liveTypeAI (+0x3DFA) carry
planted CAIObjectType blobs (name CStringData blobs at equal per-side blk
addresses -- BLK_PTR resets per side, so every planted pointer value is
identical across sides and the name-dword writes compare raw);
m_startTypeAI (+0x3E36) is a 0xA5 sentinel the arms overwrite.  Chitin
chain: g_pBaldurChitin -> chitin blk, game ptr at chitin+0x1C54 (the same
offset both sides; ours' PDB agrees, no pad).

Sets: set1 drives the early-out (field_2E9 = 0, no tail flags -- no writes
at all, EQUAL pre- and post-fix); set2/set6 drive the fast path with the
startType arm live on both sides (pre-fix: table index + EA byte diffs);
set3 is the stale-gate trap (planted entry(0).field_8 = 1, field_2F7 = 0:
exe runs the arm, ours skips it); set4 drives slot 6 (ours stores OOB
entry(6)) with flag set so the exe arm is OFF; set5 is tail-loop-only
(two field_2EA flags -- the loop is correct in ours, EQUAL pre-fix).

Precedents: c586cf0 (family fixture: singleton layout, GetId stub),
c409090 (real CAIObjectType::Set both sides + assign_ecx name-assign
stubs + CStringData blob planting + the verified-path constraints),
c51c3d0 (fake vtable blk, g_pBaldurChitin planting).

Expected verdict: pre-fix DIFF on set2/3/4/6 (finding confirmation), EQUAL
on set1/set5; after the src fix EQUAL on all six ('returns': 'void', so
EAX is not part of the contract; call lanes are one AddCharacterToAllies
per fast-path set).
"""

CASE = {
    'name': 'Icewind586B70::sub_586FC0',
    'short': 'Icewind586B70::sub_586FC0',
    'exe': 0x586FC0, 'ours': 'Icewind586B70::sub_586FC0',
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x60,
    'members': (), 'field_mapped': False,
    'field_map': {0x10 + i * 10 + d: 0x10 + i * 12 + d
                  for i in range(6) for d in (0, 4, 8)},
    'extra': {
        'gait_orig': 0x44CB60,   # exe: lea eax,[ecx+0x20]; ret (unique body)
        'gait_ours': ('map', '?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ'),
        'sait_orig': 0x6F2B90,   # exe: Set m_typeAI, then +0x3dfa/+0x3e36
        'sait_ours': ('map', '?SetAIType@CGameSprite@@UAEXABVCAIObjectType@@HH@Z'),
        'addall_orig': 0x5BD9D0,
        'addall_ours': ('map', '?AddCharacterToAllies@CInfGame@@QAEHH@Z'),
        'opass_orig': 0x7FCD07,
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'cdest_orig': 0x7FCC1A,  # exe CString shared-empty-guard destruct
        'cdest_ours': ('map', '??1CString@@QAE@XZ'),
        'getid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
    },
    'returns': 'void',
}

STORAGE = 0x10          # ours' mEntries data; the exe's table base
SPR_SIZE = 0x4000       # spans vptr, m_typeAI +0x20, stats +0x88d, +0x3E72


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    spr = blk_alloc(SPR_SIZE)
    vt = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x100)
    nm_a = blk_alloc(25)
    nm_b = blk_alloc(25)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sprite', spr, SPR_SIZE, 'ref')])
    ident = inp.get('id', 0x1234)

    # fake sprite vtable: slot 0x10 GetAIType, slot 0xBC SetAIType, real
    m.uc.mem_write(vt + 0x10, struct.pack('<I', addrs['gait_' + side]))
    m.uc.mem_write(vt + 0xBC, struct.pack('<I', addrs['sait_' + side]))
    m.set_arg('sprite', 0, struct.pack('<I', vt))
    m.set_arg('sprite', 0x5c, struct.pack('<I', ident))       # m_id

    # chitin chain: g_pBaldurChitin -> chitin, m_pObjectGame at +0x1C54
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))

    def plant(ptr, data):
        # CStringData {nRefs=1, nLen, nAlloc} + bytes + NUL + zero pad
        m.uc.mem_write(ptr - 12, struct.pack('<iii', 1, len(data), 0x40)
                       + data + b'\0')
        m.uc.mem_write(ptr + len(data) + 1, bytes(0x100))
    plant(nm_a, b'AI')
    plant(nm_b, b'AI')

    def caio(ea, cls, nm):
        # verified exe/ours Set paths only: m_nClassMask 0 (+0x18),
        # m_nClass 1..11 (+0x08, jump-table range), m_nLocationType 0
        # (+0x1C, no point/rect copy), m_nSubRace 0 (+0x07, no 0xFF fixup)
        b = bytearray(0x3C)
        struct.pack_into('<I', b, 0x00, nm)
        b[0x04] = ea
        b[0x08] = cls
        return b
    m.set_arg('sprite', 0x20, bytes(caio(1, 1, nm_a)))        # m_typeAI
    m.set_arg('sprite', 0x3DFA, bytes(caio(2, 3, nm_b)))      # m_liveTypeAI
    m.set_arg('sprite', 0x3E36, bytes([0xA5]) * 0x3C)         # m_startTypeAI

    # stats: field_2E9 (+0x88d), field_2F7 (+0x89b), field_2EA[k] (+0x88e+k)
    m.set_arg('sprite', 0x88D, bytes([inp['slot']]))
    m.set_arg('sprite', 0x89B, bytes([inp.get('f2f7', 0)]))
    for k in inp.get('f2ea', ()):
        m.set_arg('sprite', 0x88E + k, bytes([1]))

    # the table: exe pointer at this+4; ours vector header at this+0
    if side == 'orig':
        m.set_this(4, struct.pack('<I', this + STORAGE))
    else:
        m.set_this(0, struct.pack('<I', this + STORAGE))
        m.set_this(4, struct.pack('<I', this + STORAGE + 12 * 6))
        m.set_this(8, struct.pack('<I', this + STORAGE + 12 * 6))
    # planted mEntries[0].field_8 -- set3's stale-gate trap; only ours'
    # buggy pre-fix gate reads it without first writing entry(0).field_8
    m.set_this(STORAGE + (10 if side == 'orig' else 12) + 8,
               bytes([inp.get('e0f8', 0)]))

    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'action': 'assign_ecx', 'deref': True, 'inline_ok': True,
                'nargs': 1, 'pop': 4})
    # The three CAIObjectType locals die at the end: the exe inlines their
    # empty dtors into three direct calls to the CString destruct tail
    # 0x7fcc1a, whose InterlockedDecrement runs through IAT [0x847140] --
    # unbound (0) in the emu mapping, so it must be stubbed out; ours
    # destroys the same locals through its CString dtor.  Both sides drop
    # the destruct (inline_ok, no writes on either side); the name lane's
    # compared writes all happen inside Set/operator=, never in the dtor.
    m.add_stub({'name': 'CString::~CString (destruct tail)', 'kind': 'code',
                'addr': addrs['cdest_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::AddCharacterToAllies', 'kind': 'code',
                'addr': addrs['addall_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['getid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': ident}})
    return m


SETS = {
    'set1-zero-slot-early-out': dict(slot=0),
    'set2-slot3-flag0-tail1': dict(slot=3, f2f7=0, f2ea=(1,)),
    'set3-slot1-flag0-e0f8-trap': dict(slot=1, f2f7=0, e0f8=1),
    'set4-slot6-flag1-tail5': dict(slot=6, f2f7=1, f2ea=(5,)),
    'set5-tail-only-two-flags': dict(slot=0, f2ea=(0, 4)),
    'set6-slot2-flag0-tail2': dict(slot=2, f2f7=0, f2ea=(2,)),
}

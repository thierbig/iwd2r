"""0x54D5A0 CSwitchCDStatus::Update spine (task-166 row 9).

Drives the four cheap control paths to EQUAL; the big arms behind the
outer if (a1!=0 && a2!=TRUE -> resource load; a1==0 -> unload; field_4!=0
-> reload; ~30 call sites: 10x CString::Format 0x7faee8, TLK fetch
0x79e340, BKTextOut 0x792d40, mosaic renders, DrawTextBlock 0x54e220 =
task-166 row 10) are UNDRIVEN here -- same precedent as c54ad30's
Demand-arm note.

exe spine (pins):
  EH frame push -1/0x81e22e/fs:0, sub 0xB8; this->esi; ret@esp+0xD4,
  args a1@0xD8 a2@0xDC a3@0xE0 a4&@0xE4 a5@0xE8 a6@0xEC a7@0xF0; ret 0x1C.
  0x54d5d9 CSound ctor 0x7A8BB0 on esp+0x64 (object never used after).
  CSingleLock ctor 0x7E6CBB(&this->field_EF8 critsec, FALSE), Lock
  0x7E6CE2(INFINITE) -- stubbed both sides, field_EF8 stays untouched.
  gate 1 @0x54d605: byte [g_pChitin+0x7D6] (cDimm.m_bCDSwitchActivated ==
  CChitin+0x542 + CDimm+0x294) == 0 && a2==TRUE -> early exit.
  gate 2 @0x54d676: pEngine=[g_pBaldurChitin+0x3C4] (pActiveEngine, the
  inlined GetActiveEngine); NULL -> exit.  gate 3: pVidMode=[pEngine+0x4]
  (CWarp::pVidMode); NULL -> exit.
  outer if @0x54d6c5: a1==0 -> field_4 gate; a1!=0 -> a2==TRUE branch,
  then field_4 gate; field_4!=0 or a2!=TRUE -> the UNDRIVEN arms.
  Every spine exit: 2x ~CString thunk 0x7E6CF7 + CString_Destruct
  0x7FCC1A (slots seeded from the afxEmptyString global 0x8C1758), then
  CSound dtor 0x7A8E20 at 0x54d717, jmp 0x54e1f9.  The exe inlines
  CSingleLock::Unlock (m_bAcquired==0 no-op) on these paths -- no Unlock
  call; ours calls ?Unlock@CSingleLock@@QAEHXZ, stubbed ours-side only.

No stub return drives control flow on these paths (every branch input is
planted memory), so reach is proven by --verbose: the five sets take five
distinct branch orderings and show distinct instruction counts (cd-off
shortest, no gates; engine-null/vidmode-null exit at gate 2/3; noop
passes gate 3 and reads field_4; gate-a2 adds the a2==TRUE branch).

this_class None: planted by hand, ours offsets asserted live from the
build PDB (LIVE OURS OFFSETS).  Spine arms write no `this` members, so
CASE['members'] is empty and per-set state lives in the planted chitin/
bbc/engine blocks, which the state compare sees as bump blocks.
"""

import struct

CASE = {
    'name': 'CSwitchCDStatus::Update',
    'short': 'CSwitchCDStatus::Update',
    'exe': 0x54D5A0,
    'ours': 'CSwitchCDStatus::Update',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF40,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'sndctor_orig': 0x7A8BB0,
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'snddtor_orig': 0x7A8E20,
        'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'slctor_orig': 0x7E6CBB,
        'slctor_ours': ('map', '??0CSingleLock@@QAE@PAVCSyncObject@@H@Z'),
        'sllock_orig': 0x7E6CE2,
        'sllock_ours': ('map', '?Lock@CSingleLock@@QAEHI@Z'),
        'slunlock_ours': ('map', '?Unlock@CSingleLock@@QAEHXZ'),
        'cstrdt_orig': 0x7E6CF7,
        'cstrdes_orig': 0x7FCC1A,
        'cstrdt_ours': ('map', '??1CString@@QAE@XZ'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bbc_orig': 0x8CF6DC,
        'bbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        so = layout.our_offsets(ctx['pdb'], 'CSwitchCDStatus')
        co = layout.our_offsets(ctx['pdb'], 'CChitin')
        do = layout.our_offsets(ctx['pdb'], 'CDimm')
        bo = layout.our_offsets(ctx['pdb'], 'CBaldurChitin')
        wo = layout.our_offsets(ctx['pdb'], 'CWarp')
        assert so['field_0'] == (0x0, 4) and so['field_4'] == (0x4, 4)
        assert co['cDimm'][0] == 0x542
        assert do['m_bCDSwitchActivated'][0] == 0x294  # -> chitin+0x7D6
        assert bo['pActiveEngine'][0] == 0x3C4
        assert wo['pVidMode'] == (0x4, 4)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xF40)
    chitin = blk_alloc(0x800)
    bbc = blk_alloc(0x500)
    engine = blk_alloc(0x40)
    vidm = blk_alloc(0x20)
    # 'val' mode pushes the dword READ from the block (machine.py:279), so
    # every scalar arg needs its own allocated cell; values go in after
    # Machine() zeroes the blocks.
    cells = {nm: blk_alloc(4) for nm in ('a1', 'a2', 'a3', 'a4', 'a5', 'a6', 'a7')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xF40, [
        ('a1', cells['a1'], 4, 'val'),
        ('a2', cells['a2'], 4, 'val'),
        ('a3', cells['a3'], 4, 'val'),
        ('a4', cells['a4'], 4, 'ref'),
        ('a5', cells['a5'], 4, 'val'),
        ('a6', cells['a6'], 4, 'val'),
        ('a7', cells['a7'], 4, 'val'),
    ])
    for nm in ('a1', 'a2', 'a3', 'a5', 'a6', 'a7'):
        m.uc.mem_write(cells[nm], struct.pack('<I', inp[nm]))
    m.uc.mem_write(cells['a4'], b'\0' * 4)
    m.set_this(0x0, struct.pack('<I', inp['f0']))
    m.set_this(0x4, struct.pack('<I', inp['f4']))
    m.uc.mem_write(chitin + 0x7D6, struct.pack('<B', inp['bact']))
    m.uc.mem_write(bbc + 0x3C4, struct.pack('<I', engine if inp['eng'] else 0))
    m.uc.mem_write(engine + 0x4, struct.pack('<I', vidm if inp['vm'] else 0))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['bbc_' + side], struct.pack('<I', bbc))
    # field_EF8 CCriticalSection: ours inlines CSingleLock::Lock, which
    # vcalls CSyncObject::Lock(-1) on the member (0x7e2e26: call *0x4(%eax));
    # exe calls the out-of-line ?Lock@CSingleLock (absorbed by the sllock
    # stub) and never reads the vptr.  Plant a vtable on both sides anyway;
    # slot+4 = Lock, slot+8 = Unlock (no stack args, ret BOOL acquired).
    csect = blk_alloc(8)
    vtbl = blk_alloc(16)
    m.uc.mem_write(this + 0xEF8, struct.pack('<I', vtbl))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['sllock_' + side]))
    m.uc.mem_write(vtbl + 8, struct.pack(
        '<I', addrs.get('slunlock_' + side, addrs['sllock_' + side])))

    for spec in (
        # void CSound::CSound() / virtual ~CSound(): Task 164 showed real
        # CSound bodies wander into unplanted COM/heap on both sides.
        {'name': 'CSound::CSound', 'key': 'sndctor', 'nargs': 0, 'pop': 0,
         'ret': 0},
        {'name': 'CSound::~CSound', 'key': 'snddtor', 'nargs': 0, 'pop': 0,
         'ret': 0},
        {'name': 'CSingleLock::CSingleLock', 'key': 'slctor', 'nargs': 2,
         'pop': 8, 'ret': 0},
        {'name': 'CSingleLock::Lock', 'key': 'sllock', 'nargs': 1, 'pop': 4,
         'ret': 1},
    ):
        m.add_stub({'name': spec['name'], 'kind': 'code',
                    'addr': addrs[spec['key'] + '_' + side],
                    'conv': 'thiscall', 'nargs': spec['nargs'],
                    'pop': spec['pop'], 'default': {'ret': spec['ret']},
                    'inline_ok': True})

    if side != 'ours':
        # exe spine exits run the ~CString thunk + CString_Destruct on
        # frame slots / the afxEmptyString global -- stub to keep the
        # heap out.
        for nm, key in (('CString::~CString', 'cstrdt'),
                        ('CString_Destruct', 'cstrdes')):
            m.add_stub({'name': nm, 'kind': 'code',
                        'addr': addrs[key + '_orig'], 'conv': 'thiscall',
                        'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True})
    else:
        # ours calls its real CString ctor/dtor (exe ctors are inlined);
        # stub both for symmetric no-ops on the frame slots.
        for nm, key in (('CString::CString', 'cstrctor_ours'),
                        ('CString::~CString', 'cstrdt_ours')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                    'addr': addrs['slunlock_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 1},
                    'inline_ok': True})
    return m


SETS = {
    # gate 1: cDimm.m_bCDSwitchActivated==0 && a2==TRUE -> early exit
    'cd-off': dict(a1=0, a2=1, a3=0, a5=0, a6=0, a7=0, f0=0x11, f4=0,
                   bact=0, eng=0, vm=0),
    # gate 2: pActiveEngine NULL
    'engine-null': dict(a1=0, a2=1, a3=0, a5=0, a6=0, a7=0, f0=0x11, f4=0,
                        bact=1, eng=0, vm=0),
    # gate 3: pVidMode NULL
    'vidmode-null': dict(a1=0, a2=1, a3=0, a5=0, a6=0, a7=0, f0=0x11, f4=0,
                         bact=1, eng=1, vm=0),
    # healthy fetch, a1==0 -> outer-if falls through via the field_4 read
    'noop': dict(a1=0, a2=1, a3=0, a5=0, a6=0, a7=0, f0=0x11, f4=0,
                 bact=1, eng=1, vm=1),
    # healthy fetch, a1!=0 && a2==TRUE -> cmpb/je path, then field_4 gate
    'gate-a2': dict(a1=1, a2=1, a3=0, a5=0, a6=0, a7=0, f0=0x11, f4=0,
                    bact=1, eng=1, vm=1),
}

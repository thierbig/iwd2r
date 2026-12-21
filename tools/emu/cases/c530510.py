"""Case 0x530510 CProjectile84DFA4::PlayAt (row 13, task 163).

exe 0x530510 thiscall (CGameArea* pArea, CPoint pos -- CPoint by value,
ret 0xC):
  m_pos(6) = pos; m_pArea(EA) = pArea;
  rc = g_pBaldurChitin(0x8CF6DC)->[1C54] CInfGame -> embedded array +372C
       .Add(&m_id(5C), this, -1)  (0x59A0F0);
  rc != byte [0x85186C] (SUCCESS=0) -> this->dtor via vtable slot 0 (1);
       ret C.
  CGameObject::AddToArea(pArea, &m_pos(6), 0, [0x84C50C]=0 LIST_FRONT)
       (0x4C7BE0);
  inlined CSound::PlaySound over m_sound(EE):
    Stop() (0x7AA910);
    if (stack copy of m_fireSoundRef(152) != "")   # real ??9 PBD 0x78AB40
      inline CResHelper<CResWave,4>::SetResRef grammar (helper this+0xF2:
      bLoading F2, pRes F6, cResRef FA):
        same-ref gate: inline dword compares vs the FA embed -> tail;
        if (pRes F6 && FA != "" && bLoading F2) pRes->CancelRequest
        (0x77E370, receiver pRes);
        if (new ref != "")  # real operator==(PBD) 0x78ABB0
          pRes = cDimm([0x8CF6D8 g_pChitin]+542).GetResObject(&new, 4, 1)
          (0x786DF0);
          hit: pRes->Request (0x77E610); ??4 ABV 0x78AC30 (FA = new);
          miss: pRes = 0; ??4 PBD 0x78AD40 (FA = "");
        else: pRes = 0; ??4 PBD (FA = "");
    if (m_loopFireSound(15A)) m_sound.SetLoopingFlag(1) (0x7AA690);
    m_sound.SetChannel(0xF, m_pArea) (0x7AA4B0);
    m_sound.Play(m_pos.x, m_pos.y, 0, 0) (0x7A9DB0);
  epilogue ret C.

ours ?PlayAt@CProjectile84DFA4@@UAEXPAVCGameArea@@VCPoint@@@Z (0x6D1B50)
calls real GetObjectGame@CBaldurChitin / GetObjectArray@CInfGame /
Add@CGameObjectArray / AddToArea@CGameObject, then its real out-of-line
?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z (0x6CEB40):
  Stop (7D6530); if (r != "") real ??9 PBD (6F0FC0);
  real SetResRef@CResHelper<CResWave,4> (4D9860) with the identical
  grammar: ??9 ABV (6F0F60) same-ref gate; cancel guard -> real
  CRes::CancelRequest (6E9E40) receiver pRes; real
  GetResObject@CDimm (4B84F0) receiver [g_pChitin ECC280]+542;
  hit: real CRes::Request (6EA1D0) receiver pRes + ??4 ABV (6F0D20);
  miss: ??4 PBD (6F0E10);
  if (arg2) SetLoopingFlag (7D6350); SetFireForget (7D6300) guarded by
  arg3 -- exe's inline grammar has no such call, but PlayAt passes 0 so
  the branch is dead on both sides; SetChannel (7D6160); Play (7D5AF0).

Stubbed on both sides at per-side addresses: Add, AddToArea, deleting
dtor (vtable slot 0), Stop, SetLoopingFlag, SetChannel, Play,
CRes::CancelRequest, CRes::Request, CDimm::GetResObject.  Every stub
compares args: receivers and pointer args are identical absolutes
(m_sound EE, helper F2/F6/FA, m_id 5C, m_pos 6, g_pChitin->cDimm +542,
embedded array game+372C).  GetResObject is inline_ok: arg0 is &ref copy
at a per-side stack address; nType/bWarning are (4, 1) both sides and
the compared ret drives the hit/miss arms.  The CResRef ops (??9 PBD,
operator==, ??4 ABV/PBD) run REAL unstubbed on both sides and record
nothing: exe's same-ref gate is inline dwords, ours' is real ??9 ABV --
both silent, both data-driven off the same preseeded bytes.
Planted chain: [g_pBaldurChitin] = [g_pChitin] = chitin blob;
[chitin+m_pObjectGame(exe 1C54)] = game blob.  ours' real
GetObjectArray returns &game->m_ObjectArray (exe lea +372C).
Flip set 'addfail-deleted': Add stub ret 2 (DELETED) vs 0 elsewhere ->
fail arm: dtor via slot 0 and NO AddToArea/CSound calls.
"""

THIS_SIZE = 0x1C0                      # sizeof(CProjectile84DFA4), both sides

CASE = {
    'name': 'CProjectile84DFA4::PlayAt',
    'short': '84DFA4::PlayAt',
    'exe': 0x530510,
    'ours': 'CProjectile84DFA4::PlayAt',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DFA4',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_pos', 'm_pArea', 'm_fireSoundRef',
                'm_loopFireSound'),
    'field_mapped': True,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map',
                     '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map',
                     '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@'
                     'HE@Z'),
        # vtable slot 0: per-class scalar deleting dtor, flag 1
        'dtor_orig': 0x5303D0,
        'dtor_ours': ('map', '??_ECProjectile84DFA4@@UAEPAXI@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'loop_orig': 0x7AA690,
        'loop_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map',
                        '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

W = dict(addret=0, px=300, py=400, idgarb=0x1234,
         old0=0x4D414843, old1=0x21474E41,
         new0=0x53414D46, new1=0x30524946,
         bload=1, loop=1, reshit=1)

SETS = {
    # differ + bLoading + pRes + hit: full CancelRequest/GetResObject/
    # Request/??4ABV grammar, then SetLoopingFlag/SetChannel/Play
    'full-differ-hit': dict(W),
    # new ref == embed ref: no cancel/getres/request, loop=0: no
    # SetLoopingFlag (flips the loop gate), still SetChannel + Play
    'sameref-loop0': dict(W, new0=0x4D414843, new1=0x21474E41, loop=0),
    # Add returns DELETED(2): virtual deleting dtor (slot 0), no
    # AddToArea, no CSound traffic
    'addfail-deleted': dict(W, addret=2),
    # new ref empty: skip-all gate -> Stop only (no loop/chan/play)
    'emptynew': dict(W, new0=0, new1=0, bload=0),
    # GetResObject miss: CancelRequest fires, Request does not,
    # ??4 PBD clears the embed ref
    'getres-miss': dict(W, reshit=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import struct
    import layout
    from pathlib import Path

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x20)
    resobj = blk_alloc(0x20)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)

    # args: PlayAt(pArea, CPoint{x, y}) -- CPoint by value = 2 dword slots
    xblk, yblk = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', area, 4, 'val'), ('posx', xblk, 4, 'val'),
                 ('posy', yblk, 4, 'val')])
    m.set_arg('pArea', 0, p('<I', area))
    m.set_arg('posx', 0, p('<I', inp['px']))
    m.set_arg('posy', 0, p('<I', inp['py']))

    off = ctx['off'][side]
    pdb = Path(pe.path).with_suffix('.pdb')

    # fake vtable; slot 0 = deleting dtor (fail arm `call [eax]`)
    vtbl = blk_alloc(0x100)
    slots = {0: addrs['dtor_' + side]}
    m.set_this(0, p('<I', vtbl))
    m.uc.mem_write(vtbl, b''.join(
        p('<I', slots.get(s, 0xDEADBEEF)) for s in range(0, 0x100, 4)))

    m.set_this(off['m_id'], p('<I', inp['idgarb']))
    m.set_this(off['m_pos'], p('<II', 0x1111111, 0x2222222))
    m.set_this(off['m_pArea'], p('<I', 0))
    m.set_this(off['m_fireSoundRef'], p('<II', inp['new0'], inp['new1']))
    m.set_this(off['m_loopFireSound'], p('<I', inp['loop']))

    # m_sound embed old state: (bLoading, pRes, cResRef)
    if side == 'orig':
        m.uc.mem_write(this + 0xF2, p('<II', inp['bload'], resobj))
        m.uc.mem_write(this + 0xFA, p('<II', inp['old0'], inp['old1']))
    else:
        snd = layout.nested_offset(pdb, 'CProjectile84DFA4', ('m_sound',))
        cs = layout.our_offsets(pdb, 'CSound')
        m.uc.mem_write(this + snd + cs['bLoading'][0],
                       p('<II', inp['bload'], resobj))
        m.uc.mem_write(this + snd + cs['cResRef'][0],
                       p('<II', inp['old0'], inp['old1']))

    # globals: g_pBaldurChitin / g_pChitin -> chitin blob
    m.uc.mem_write(addrs['chitin_' + side], p('<I', chitin))
    m.uc.mem_write(addrs['gpchitin_' + side], p('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + 0x1C54, p('<I', game))
    else:
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        m.uc.mem_write(chitin + bc['m_pObjectGame'][0], p('<I', game))

    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': inp['addret']}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile84DFA4::scalar deleting dtor',
                'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetLoopingFlag', 'kind': 'code',
                'addr': addrs['loop_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['chan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 1}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    # arg0 = &ref copy at per-side stack addr; ret drives the hit/miss arms
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'default': {'ret': resobj if inp['reshit'] else 0}})
    return m

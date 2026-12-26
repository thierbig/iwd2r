"""Emulate CRes::Demand (exe 0x77E390) against ours.

exe shape (iwd2.exe):
  0x77E39E  eax = [0x8CF6D8] (g_pChitin); 0x77E3B7 call 0x783D00
            cDimm.Demand(this) -> eax = pData
  0x77E3BC-C6  if m_nResSizeActual (+0x1C) == 0 -> = nSize (+0x14)
  0x77E3C9-CE  if field_18 == 0 -> 0x77E50A exit (eax = pData)
  0x77E3D4-D6  if pData == 0 -> exit
  0x77E3E7  CSingleLock ctor 0x7E6CBB (&crit = this+0x20, FALSE)
  0x77E3FA  Lock(-1) 0x7E6CE2; 0x77E3FF esi = m_pData (+8)
  0x77E402  cmp byte [esi+3], 0x43 ('C'); jne 0x77E4ED (skip)
  'C' arm: 0x77E40E-11 ebp = [esi+8] + 1 (nSizeNew)
    0x77E413  operator new 0x7FC95B (nSizeNew) -> ebx
    0x77E41F-36  !ebx || nSizeNew==0 -> UtilAssert(0xFB) 0x780C00
    0x77E43E-53  Uncompress 0x780B60 (ebx, &outSize [esp+0x14],
                 pBytes+0xC, [edi+0x14]-0xC = nSize-12)
    0x77E45D  operator delete 0x7FC984 (m_pData)
    ret==0 -> success 0x77E4BA: assert nSizeNew-1 == outSize
    (UtilAssert 0x107 @0x77E4D7 on mismatch); 0x77E4E5-EB
    m_pData = ebx, m_nResSizeActual = outSize; esi = ebx
  skip (0x77E4ED): Unlock 0x7E6CF7 @0x77E4F1, Unlock @0x77E502,
    eax = esi
  exit (0x77E50A): eax stays = pData; bare ret (0 stack args)

ours (src/CRes.cpp CRes::Demand) is the same shape with malloc/free
instead of operator new/delete, CSingleLock inlined (Lock/Unlock
dispatch through the crit vtable slots +4/+8, c77ff50 pattern), and
the Uncompress-error arm gated on err != 0 (exe: ret != 0) -- not
driven here (stub returns 0).

Stub pairings: the allocator/deallocator calls are named 'malloc' /
'free' on BOTH sides (exe operator new 0x7FC95B / delete 0x7FC984 as
'code' stubs with bump_new/free actions; ours IAT malloc/free
imports) so the compared call names match; bump allocations are
symmetric (same nSizeNew seed) so the new block pointer is identical.
Uncompress is stubbed cdecl on both sides ret 0 (success) with
rets_writes planting outSize = nSizeNew-1 through arg slot 1, so
neither assert fires.  CDimm::Demand is a this-side stub on both with
per-set ret (pd or 0); the fixture seeds m_pData = pd, modeling the
callee's real invariant -- every non-NULL CDimm::InternalDemand arm
returns pRes->m_pData (src/CDimm.cpp:516/549/569/596) -- so the exe's
return of m_pData (esi, 0x77E4E3/0x77E507) and ours' return of pData
agree.  Fake crit vtable seeded at this+0x20 both sides (ours
dispatches; exe never derefs its crit).  vptr_norm False: nothing
stores a vtable into this.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CRes::Demand',
    'short': "cDimm.Demand; rsa repair; lock; 'C' payload -> new/"
             'Uncompress/delete; return',
    'exe': 0x77E390,
    'ours': 'CRes::Demand',
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdim_off': 0x542,
        'demand_orig': 0x783D00,
        'demand_ours': ('map', '?Demand@CDimm@@QAEPAXPAVCRes@@@Z'),
        'cslock_orig': 0x7E6CBB,
        'lock_orig': 0x7E6CE2,
        'unlock_orig': 0x7E6CF7,
        'lock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'unlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'uncomp_orig': 0x780B60,
        'uncomp_ours': ('map', '?Uncompress@CUtil@@SAHPAEPAIPBEI@Z'),
        'new_orig': 0x7FC95B,
        'del_orig': 0x7FC984,
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
    },
    'returns': 'ptr',
}

# fixture keys: demanded (field_18), rsa (m_nResSizeActual init),
# pd (1 = cDimm.Demand returns a block, 0 = NULL), magic (mdata[3]).
N_SIZE = 0x1234   # CRes::nSize (+0x14), repair target + Uncompress len
D_SIZE = 0x40     # dword at mdata+8 -> nSizeNew = 0x41, outSize = 0x40

SETS = {
    's1_noexec':       dict(demanded=0, rsa=0x11, pd=1, magic=0x58),
    's2_rsa0_noexec':  dict(demanded=0, rsa=0, pd=1, magic=0x58),
    's3_nopdata':      dict(demanded=1, rsa=0x22, pd=0, magic=0x58),
    's4_miss_C':       dict(demanded=1, rsa=0x33, pd=1, magic=0x58),
    's5_miss_C_rsa0':  dict(demanded=1, rsa=0, pd=1, magic=0x58),
    's6_compress':     dict(demanded=1, rsa=0x44, pd=1, magic=0x43),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cres = layout.our_offsets(pdb, 'CRes')
        chitin = layout.our_offsets(pdb, 'CChitin')
        offs = {
            'pdata': cres['m_pData'][0],
            'nsize': cres['nSize'][0],
            'rsa': cres['m_nResSizeActual'][0],
            'f18': cres['field_18'][0],
            'cdim': chitin['cDimm'][0],
        }
    else:
        offs = {
            'pdata': 0x8, 'nsize': 0x14, 'rsa': 0x1C, 'f18': 0x18,
            'cdim': CASE['extra']['cdim_off'],
        }

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    pd = blk_alloc(0x40)
    chit = blk_alloc(0x2000)
    cdimm = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    # CRes fields: m_pData (= pd, the Demand stub's return: the callee's
    # real invariant), nSize, field_18, m_nResSizeActual
    m.uc.mem_write(vm + offs['pdata'], pack('<I', pd))
    m.uc.mem_write(vm + offs['nsize'], pack('<I', N_SIZE))
    m.uc.mem_write(vm + offs['f18'], pack('<I', inp['demanded']))
    m.uc.mem_write(vm + offs['rsa'], pack('<I', inp['rsa']))

    # payload block: magic byte at +3, size dword at +8, bytes from +12
    data = bytearray(0x40)
    data[3] = inp['magic']
    data[8:12] = pack('<I', D_SIZE)
    data[0xC:0x1C] = b'ZCOMPRESSEDPAYLOAD'
    m.uc.mem_write(pd, bytes(data))

    # chitin -> cDimm, identical pointer both sides
    m.uc.mem_write(chit + offs['cdim'], pack('<I', cdimm))
    m.uc.mem_write(addrs['gpc_' + side], pack('<I', chit))

    # fake crit vtable at this+0x20 (ours dispatches slot +4 Lock,
    # +8 Unlock; exe's CSingleLock methods are stubbed)
    cvt = blk_alloc(0x20)
    if side == 'orig':
        m.uc.mem_write(cvt + 4, pack('<I', addrs['lock_orig']))
        m.uc.mem_write(cvt + 8, pack('<I', addrs['unlock_orig']))
        m.set_this(0x20, pack('<I', cvt))
        m.add_stub({'name': 'CDimm::Demand', 'kind': 'code',
                    'addr': addrs['demand_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': pd if inp['pd'] else 0}})
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['cslock_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True})
        m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                    'addr': addrs['lock_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 1],
                    'rets': [1]})
        m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                    'addr': addrs['unlock_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
        m.add_stub({'name': 'Uncompress', 'kind': 'code',
                    'addr': addrs['uncomp_orig'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0,
                    'arg_masks': [None, None, None, None],
                    'default': {'ret': 0},
                    'rets_writes': [[(1, [(D_SIZE, 4)])]]})
        m.add_stub({'name': 'malloc', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'action': 'bump_new'})
        m.add_stub({'name': 'free', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'action': 'free'})
    else:
        m.uc.mem_write(cvt + 4, pack('<I', addrs['lock_ours']))
        m.uc.mem_write(cvt + 8, pack('<I', addrs['unlock_ours']))
        m.set_this(0x20, pack('<I', cvt))
        m.add_stub({'name': 'CDimm::Demand', 'kind': 'code',
                    'addr': addrs['demand_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': pd if inp['pd'] else 0}})
        m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                    'addr': addrs['lock_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 1],
                    'rets': [1]})
        m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                    'addr': addrs['unlock_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
        m.add_stub({'name': 'Uncompress', 'kind': 'code',
                    'addr': addrs['uncomp_ours'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0,
                    'arg_masks': [None, None, None, None],
                    'default': {'ret': 0},
                    'rets_writes': [[(1, [(D_SIZE, 4)])]]})
        m.add_stub({'name': 'malloc', 'addr': addrs['malloc_ours'],
                    'kind': 'iat', 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None], 'action': 'bump_new'})
        m.add_stub({'name': 'free', 'addr': addrs['free_ours'],
                    'kind': 'iat', 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None], 'action': 'free'})
    return m

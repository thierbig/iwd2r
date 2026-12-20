"""Emulate CResCellHeader::~CResCellHeader (exe 0x77FCD0) against ours.

exe shape (iwd2.exe):
  0x77FCED  mov [esi], 0x85DB24            ; CResCellHeader destroying-dtor vtable
  0x77FCFB  call 0x77FE70                  ; ResRefChange()
  0x77FD00  mov [esi], 0x85DA70            ; inlined ~CRes: CRes vtable
  0x77FD06  mov [esi+0x1C], 0              ; m_nResSizeActual = 0
  0x77FD0D  mov eax, [0x8CF6D8]            ; g_pChitin
  0x77FD17  lea ecx, [eax+0x542]           ; CChitin::cDimm
  0x77FD25  call 0x785C10                  ; cDimm.Dump(this, 1, 0)
  0x77FD2A  add esi, 0x20                  ; field_20 CCriticalSection
  0x77FD35  mov [esi], 0x848218            ; crit vtable
  0x77FD3C  call [0x8472D0]                ; DeleteCriticalSection(&crit+8)
  0x77FD44  call 0x7E6C89                  ; CSyncObject::~CSyncObject(crit)
  ret (void, no stack args)

ours: src/CResCellHeader.cpp ~CResCellHeader() { ResRefChange(); } +
compiler-generated ~CRes teardown (verified EQUAL in c77f450: same
shape -- m_nResSizeActual = 0, g_pChitin->cDimm.Dump(this, 1, 0),
CCriticalSection shim teardown).

Treatments (disclosed, per c77f450 precedent):
  - CResCellHeader::ResRefChange stubbed both sides (void, no action) --
    its body (CSingleLock + delete family) is c77f860's target; here it
    must not run so the dtor's own stores stay comparable.
  - CDimm::Dump stubbed both sides (thiscall 3 args, no action) -- walks
    CDimm demand lists we do not model.
  - exe crit teardown: DeleteCriticalSection IAT stub + CSyncObject dtor
    stub, orig-side only, inline_ok; ours: CRT free import stub
    inline_ok (ours' CCriticalSection shim frees its own mutex heap
    block through it).
  - vptr_norm True: the CResCellHeader / CRes / CCriticalSection vtable
    stores are per-image normalized.
  - g_pChitin seeded on each side (exe literal 0x8CF6D8 / ours map
    symbol) so [g_pChitin]+cDimmOff lands on the same bump-allocated
    chitin block on both sides; ours' cDimm offset read live via
    layout.our_offsets (exe 0x542).
  - Seeds only at EQUAL offsets (exe and ours agree member-for-member
    through m_nFrameListSize 0x68); the drifted members
    m_doubleSizeFrameEntry (exe 0x6A / ours 0x6C) and m_bParsing
    (exe 0x76 / ours 0x78) are left zero -- the dtor stores nothing
    there, so the compare stays meaningful without field mapping.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CResCellHeader::~CResCellHeader',
    'short': 'dtor: ResRefChange(), ~CRes inline (rsa=0, cDimm.Dump, CS teardown)',
    'exe': 0x77FCD0,
    'ours': ('map', '??1CResCellHeader@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x90,           # covers exe (m_bParsing ends 0x77)
                                 # and ours (0x7C) with slack
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rrc_orig': 0x77FE70,          # exe CResCellHeader::ResRefChange (call @0x77FCFB)
        'rrc_ours': ('map', '?ResRefChange@CResCellHeader@@QAEXXZ'),
        'gpc_orig': 0x8CF6D8,          # exe g_pChitin
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cdim_off': 0x542,             # exe CChitin::cDimm (ours via layout)
        'dump_orig': 0x785C10,         # exe CDimm::Dump (call @0x77FD25)
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'delcs_orig': 0x8472D0,        # exe IAT DeleteCriticalSection
        'csobjdtor_orig': 0x7E6C89,    # exe CSyncObject::~CSyncObject
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

# fixture keys: rsa (m_nResSizeActual @exe +0x1C), bparsed (m_bParsed
# @exe +0x50), pcopy (m_pBamHeaderCopy @exe +0x58), pframes (+0x5C),
# pseqs (+0x60), pflist (+0x64), fls (m_nFrameListSize @exe +0x68, WORD)
# -- the dtor itself zeroes only rsa; the rest confirm no stray stores
# (ResRefChange is stubbed).
SETS = {
    's1_base':   dict(rsa=0, bparsed=0, pcopy=0, pframes=0,
                      pseqs=0, pflist=0, fls=0),
    's2_rsa':    dict(rsa=0x1234, bparsed=0, pcopy=0, pframes=0,
                      pseqs=0, pflist=0, fls=0),
    's3_stray':  dict(rsa=0x55, bparsed=1, pcopy=0x22001100,
                      pframes=0x22001110, pseqs=0x22001120,
                      pflist=0x22001130, fls=0xBEEF),
}

_EXE_OFFS = {'rsa': 0x1C, 'bparsed': 0x50, 'pcopy': 0x58,
             'pframes': 0x5C, 'pseqs': 0x60, 'pflist': 0x64,
             'fls': 0x68}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cdim_off = layout.our_offsets(pdb, 'CChitin')['cDimm'][0]
        cres = layout.our_offsets(pdb, 'CRes')
        offs = dict(rsa=cres['m_nResSizeActual'][0])
        ch = layout.our_offsets(pdb, 'CResCellHeader')
        for key, name in (('bparsed', 'm_bParsed'),
                          ('pcopy', 'm_pBamHeaderCopy'),
                          ('pframes', 'm_pFrames'),
                          ('pseqs', 'm_pSequences'),
                          ('pflist', 'm_pFrameList'),
                          ('fls', 'm_nFrameListSize')):
            offs[key] = ch[name][0]
    else:
        cdim_off = CASE['extra']['cdim_off']
        offs = dict(_EXE_OFFS)

    # fresh zeroed this block (ours' CResCellHeader is larger; snapshot
    # stays at CASE['this_size'] 0x90 which covers both extents).
    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    # seed the preset fields (same bump sequence on both sides keeps the
    # this-block address identical).
    m.uc.mem_write(vm + offs['rsa'], pack('<I', inp['rsa']))
    m.uc.mem_write(vm + offs['bparsed'], pack('<B', inp['bparsed']))
    m.uc.mem_write(vm + offs['pcopy'], pack('<I', inp['pcopy']))
    m.uc.mem_write(vm + offs['pframes'], pack('<I', inp['pframes']))
    m.uc.mem_write(vm + offs['pseqs'], pack('<I', inp['pseqs']))
    m.uc.mem_write(vm + offs['pflist'], pack('<I', inp['pflist']))
    m.uc.mem_write(vm + offs['fls'], pack('<H', inp['fls']))

    # g_pChitin -> chitin block so [g_pChitin]+cdim_off is the cDimm the
    # Dump stub receives (identical value on both sides).
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(addrs['gpc_' + side], pack('<I', chitin & 0xFFFFFFFF))

    m.add_stub({'name': 'CResCellHeader::ResRefChange', 'kind': 'code',
                'addr': addrs['rrc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::Dump', 'kind': 'code',
                'addr': addrs['dump_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})

    if side == 'orig':
        # exe inlines the CS teardown: DeleteCriticalSection on &crit+8
        # (@0x77FD3C), then CSyncObject::~CSyncObject (@0x77FD44).
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcs_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
        m.add_stub({'name': 'CSyncObject::~CSyncObject', 'kind': 'code',
                    'addr': addrs['csobjdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    else:
        # ours' CCriticalSection shim frees its own mutex heap block
        # through the CRT import.
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m

"""CMemINI::Load (exe 0x6A0F70) - int thiscall(const CString& source), ret 4:
reads an INI resource into sections of name=value pairs and answers how many
values it read.

  0x6A0F8D  the old sections are deleted (ClearINI, 0x6A0C80)
  0x6A1001  the resource is asked for with the missing-file warning unless the
            name starts with "AR", with case
  0x6A1102  no resource -> 0; 0x6A112A  no data -> 0, and no Release for the
            Demand that failed
  0x6A1114  length from the resource between Demand and Release, then a second
            Demand that lasts for the read and is released at 0x6A1395
  0x6A114E  no section yet: a value above the first [section] is not kept and
            not counted
  0x6A1181  lines of more than 2 characters after trimming; '[' up to ']'
            opens a section, an old one again if the name is known (0x6A11F7,
            without case); ';' and '/' are comments; else name=value, the '='
            neither first nor last, the last value of a name wins
  0x6A137F  GetFast starts at the first section (+0x20), if there is one

Strings run on tools/emu/lib_model.py; GetLine, the lists, GetSection and the
section and value objects run for real.  What is compared is the list by
content, the section GetFast starts at, the return value and the resource calls
in order.  Old sections (ClearINI) are c6a0c80's.
"""
import struct

import lib_model

CASE = {
    'name': 'CMemINI::Load',
    'short': 'CMemINI::Load',
    'exe': 0x6A0F70,
    'ours': ('map', '?Load@CMemINI@@QAEHABVCString@@@Z'),
    'convention': 'thiscall', 'this_class': 'CMemINI', 'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'releaseres_orig': 0x787CE0,
        'releaseres_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'request_orig': 0x77E610,
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'demand_orig': 0x4029B0,
        'demand_ours': ('map', '?Demand@CResINI@@QAEPAXXZ'),
        'release_orig': 0x4022B0,
        'release_ours': ('map', '?Release@CRes@@QAEHXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'text_orig': 0x7FA7F5,
        'text_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'mid1_orig': 0x7FA93D,
        'mid1_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        'mid2_orig': 0x7FA960,
        'mid2_ours': ('map', '?Mid@CString@@QBE?AV1@HH@Z'),
        **lib_model.extra('cstring', 'crt', 'mem_ours'),
    },
    'returns': 'u32',
}

USUAL = (b'[locals]\r\nAR1000_a=1\r\n\r\n[spawn_main]\r\nenter = one,two \r\n'
         b'events=three\r\n')
SETS = {
    'usual': dict(data=USUAL),
    'no-resource': dict(data=None),
    'no-data': dict(data=USUAL, fail=1),
    'empty': dict(data=b''),
    'blank-lines': dict(data=b'\r\n\r\n'),
    # the warning flag
    'name-other': dict(data=USUAL, name=b'QUESTS'),
    'name-lower': dict(data=USUAL, name=b'ar1000'),
    'name-short': dict(data=USUAL, name=b'A'),
    'name-empty': dict(data=USUAL, name=b''),
    # sections
    'value-before-section': dict(data=b'a=1\nb=2\n[s]\nc=3\n'),
    'only-values': dict(data=b'a=1\nb=2\n'),
    'section-again': dict(data=b'[one]\na=1\n[two]\nb=2\n[ONE]\nc=3\n'),
    'section-spaces': dict(data=b'  [ one ]  \na=1\n'),
    'section-open': dict(data=b'[one\na=1\n[two]\nb=2\n[thr\nc=3\n'),
    'section-empty': dict(data=b'[] \na=1\n[ ]\nb=2\n'),
    'section-tail': dict(data=b'[one]x=1\na=1'),
    # values
    'same-name': dict(data=b'[s]\nkey=1\nKEY=2\nkey2=3\n'),
    'comments': dict(data=b'[s]\n;a=1\n/b=2\n#c=3\n //d=4\n'),
    'equals': dict(data=b'[s]\n=ab\nab=\na=b=c\nab\nabc\na=\n=\na=b\n'),
    'spaces': dict(data=b'[s]\n\t a b \t=\t c d \t\n'),
    'no-newline': dict(data=b'[s]\na=1'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    pack = struct.pack

    dimm_off, size_off = 0x542, 0x1C
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = lambda name: layout.our_offsets(pdb, name)
        dimm_off = offs('CChitin')['cDimm'][0]
        size_off = offs('CRes')['m_nResSizeActual'][0]
        assert offs('CMemINI')['mpLastSection'][0] == 0x20
        assert offs('CMemINISection')['mSectionName'][0] == 0x1C
        assert offs('CMemINIValue')['mName'][0] == 4
        assert offs('CMemINIValue')['mValue'][0] == 8

    # The list holds pointers to blocks the two builds allocate differently, so
    # it lies below the frame, where writes are not compared, and is decoded.
    this = lib_model.FRAME_BLOCKS
    source = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('source', source, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    m.uc.mem_write(this, pack('<9I', 0, 0, 0, 0, 0, 0, 10, 0, 0x5A5A5A5A))
    m.uc.mem_write(source, pack('<I', lib.new_chars(inp.get('name', b'AR1000'))))
    chitin, res = blk_alloc(0x10), blk_alloc(0x60)
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    data = inp['data']
    if data is not None:
        m.uc.mem_write(res + size_off, pack('<I', len(data)))
        text = lib.new_chars(data)

    def getres(_m, a):
        return res if data is not None else 0, [
            a[0] - chitin == dimm_off, bytes(m.uc.mem_read(a[1], 8)), hex(a[2] & 0xFFFF), a[3]]

    def on_res(ret):
        return lambda _m, a: (ret, [a[-1] == res])

    def stub(name, key, nargs, action, **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[f'{key}_{side}'],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs, 'action': action, **kw})

    def text_ctor(_m, a):
        lib.put(a[0], bytes(m.uc.mem_read(a[1], a[2])) if a[2] else b'')
        return a[0], None

    def mid(_m, a):
        whole = lib.get(a[0])[a[2]:]
        lib.put(a[1], whole[:a[3]] if len(a) > 3 else whole)
        return a[1], None

    stub('GetResObject', 'getres', 3, getres)
    stub('ReleaseResObject', 'releaseres', 1, on_res(0))
    stub('Request', 'request', 0, on_res(1))
    stub('CancelRequest', 'cancel', 0, on_res(1))
    stub('Demand', 'demand', 0,
         on_res(0 if data is None or inp.get('fail') else text))
    stub('Release', 'release', 0, on_res(0))
    stub('CString(text, n)', 'text', 2, text_ctor)
    stub('Mid', 'mid1', 2, mid)
    stub('Mid', 'mid2', 3, mid)
    stub('new', 'new', 1, lambda _m, a: (lib.big_block(a[-1]), None), conv='cdecl', pop=0)

    def items(lst):
        out, node = [], lib.u32(lst + 4)
        while node:
            out.append(lib.u32(node + 8))
            node = lib.u32(node)
        assert len(out) == lib.u32(lst + 0xC)
        return out

    def decode():
        sections = items(this)
        last = lib.u32(this + 0x20)
        return ['after', [
            [[lib.get(s + 0x1C), [[lib.get(v + 4), lib.get(v + 8)] for v in items(s)]]
             for s in sections],
            sections.index(last) if last in sections else hex(last)]]

    m.at_end.append(decode)
    return m

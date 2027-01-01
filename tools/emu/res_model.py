"""The resource store around a CResFile or CResCache function: a CChitin with
its key table and cache, and the engine calls the store makes.  Files, strings
and memory are lib_model's working models; the objects are planted through
gfx_model.  Every call is recorded by content."""
import struct

import gfx_model as gm
import lib_model

SC = ('stdcall', 'cdecl')            # an import in the exe, a platform function in ours
STUBS = {
    'GetResFileName': (0x786520, '?GetResFileName@CDimm@@QAEHIAAVCString@@AAGE@Z', 'thiscall', 4),
    'WriteSetUp': (0x789480, '?WriteSetUp@CDimm@@QAEHABVCString@@AAV2@@Z', 'thiscall', 2),
    'CopyFile': (0x78C4F0, '?CopyFile@CResCache@@QAEHIABVCString@@00@Z', 'thiscall', 4),
    'CloseFile': (0x78A080, '?CloseFile@CResFile@@QAEHXZ', 'thiscall', 0),
    'AddCacheCount': (0x789950, '?AddCacheCount@CResFile@@QAEHXZ', 'thiscall', 0),
    'AccessFileInCache': (0x78C130, '?AccessFileInCache@CResCache@@QAEXI@Z', 'thiscall', 1),
    'GetUnusedSize': (0x78CF60, '?GetUnusedSize@CResCache@@QAEHXZ', 'thiscall', 0),
    'FlushCache': (0x78CD90, '?FlushCache@CResCache@@QAEXH@Z', 'thiscall', 1),
    'AddFileToCache': (0x78C350, '?AddFileToCache@CResCache@@QAEXIABVCTime@@I@Z', 'thiscall', 3),
    # VC6 pops the CTime result pointer (ret 4), leaving the size already
    # pushed for AddFileToCache at 0x78CA0B. In ours hook the clock itself,
    # as in c78c130, so inlining GetTickCount does not bypass the stub.
    'Now': (0x7FB1A6, '?iwd2r_time@@YA_JPA_J@Z', SC, 1),
    'getcwd': (0x7E9BF7, ('import', '_getcwd'), 'cdecl', 2),
    'chdir': (0x7E9D2A, ('import', '_chdir'), 'cdecl', 1),
    'Enter': (None, '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 'cdecl', 1),
    'Leave': (None, '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 'cdecl', 1),
    'Tick': (('iat', 0x847300), '?GetTickCount@@YAIXZ', SC, 0),
    'SleepEx': (('iat', 0x84733C), '?SleepEx@@YAIIH@Z', SC, 2),
    'Broadcast': (None, '?BroadcastMultiplayerProgressBarInfo@CBaldurChitin@@UAEXXZ', 'thiscall', 0),
}
DATA = {'vt_chitin': (None, '??_7CBaldurChitin@@6B@')}
TABLE = [b'data\\one.bif', b'cd2\\Data\\two.bif', b'three.cbf', b'a.b']


def case(exe, sym, name, returns, without):
    """CASE for one function; `without` names the stub that is under test."""
    stubs = {k: v for k, v in STUBS.items() if k != without}
    c = gm.case(exe, sym, name, returns, stubs, DATA)
    c['extra'].update(lib_model.extra('cstring', 'crt', 'cfile', 'cfile_static', 'mem', 'uncompress', 'alias'))
    c['stubs_'] = stubs
    return c


class World:
    """inp: files, alias, resname (None: fails), drive, ready, index, cwd, ..."""

    def __init__(self, side, pe, addrs, ctx, inp, stubs):
        g = self.g = gm.Gfx(side, pe, addrs, ctx, stubs=stubs, crt=False)
        self.inp, self.side = inp, side
        self.dimm = gm.CHITIN + g.off('CChitin', 'cDimm')
        self.cache = self.dimm + g.off('CDimm', 'cResCache')
        self.lock = gm.CHITIN + g.off('CChitin', 'field_35C')
        key = self.dimm + g.off('CDimm', 'm_cKeyTable')
        names, head = b'', b''
        for n in TABLE:
            head += struct.pack('<IIHH', 0, 12 * len(TABLE) + len(names), 0, 0)
            names += n + b'\0'
        g.poke(key + g.off('CDimmKeyTable', 'm_bInitialized'), 'I', inp.get('ready', 1))
        g.poke(key + g.off('CDimmKeyTable', 'm_pResFileNameEntries'), 'I', g.blob(head + names))
        g.poke(key + g.off('CDimmKeyTable', 'm_nResFiles'), 'I', len(TABLE))
        for n, v in dict(dict(m_bInitialized=1), **inp.get('cache', {})).items():
            g.poke(self.cache + g.off('CResCache', n), 'I', v)
        self.clock = 1000
        who = lambda p: 'dimm' if p == self.dimm else 'cache' if p == self.cache else 'other'

        def resname(this, i, out, drive, flag):
            if inp.get('resname', b'hd0\\two.bif') is None:
                return 0, [who(this), i, flag & 0xFF]
            self.lib.put(out, inp.get('resname', b'hd0\\two.bif'))
            g.write(drive, 'H', inp.get('drive', 2))
            return 1, [who(this), i, flag & 0xFF]

        def setup(this, name, out):
            text = self.lib.get(name)
            if inp.get('setup', 1):
                self.lib.put(out, b'C:\\' + text)
            return inp.get('setup', 1), [who(this), text]

        def copy(this, i, name, src, dst):
            r = [who(this), i] + [self.lib.get(p) for p in (name, src, dst)]
            if inp.get('copied') is not None:
                self.lib.files[self.lib.get(dst).decode()] = inp['copied']
            return inp.get('copy', 1), r

        def tick():
            self.clock += inp.get('step', 30)
            return self.clock, None

        def now(out):
            stamp = 0x5555
            if side == 'orig':
                g.write(out, 'I', stamp)
                return out, None
            # iwd2r_time returns a 64-bit time_t in EDX:EAX.
            from unicorn.x86_const import UC_X86_REG_EDX
            if out:
                g.write(out, 'Q', stamp)
            g.m.uc.reg_write(UC_X86_REG_EDX, 0)
            return stamp, None

        def sleep(ms, alert):
            for n in ('m_bInSynchronousUpdate', 'm_bDisplayStale'):
                g.write(gm.CHITIN + g.off('CChitin', n), 'I', 0)
            return 0, [ms, alert]
        unused = list(inp.get('unused', [1 << 20]))
        lock = lambda p: (0, [p == self.lock])
        for k, fn in dict(
                GetResFileName=resname, WriteSetUp=setup, CopyFile=copy, Tick=tick, Now=now, SleepEx=sleep,
                CloseFile=lambda this: (1, ['closes']), AddCacheCount=lambda this: (inp.get('count', 1), ['counts']),
                AccessFileInCache=lambda this, i: (0, [who(this), i]),
                GetUnusedSize=lambda this: (unused.pop(0) if len(unused) > 1 else unused[0], [who(this)]),
                FlushCache=lambda this, n: (0, [who(this), n]),
                AddFileToCache=lambda this, i, t, n: (0, [who(this), i, g.read(t, 'I')[0], n]),
                getcwd=lambda p, n: (p if inp.get('cwd', 1) else 0, [n]), chdir=lambda p: (0, ['back']),
                Broadcast=lambda this: (0, ['told'])).items():
            g.on(k, fn)
        g.on_Enter = lambda p: (0, ['enter', p == self.lock])
        g.on_Leave = lambda p: (0, ['leave', p == self.lock])

    def file(self, **fields):
        """A CResFile."""
        g = self.g
        self.res = g.blob(b'', 0x80)
        for n, v in fields.items():
            g.poke(self.res + g.off('CResFile', n), 'I', v)
        return self.res

    def start(self, args, this):
        g, side = self.g, self.side
        m = g.start(args, this=this)
        self.lib = lib_model.Lib(m, side, g.addrs, files=self.inp.get('files'), alias=self.inp.get('alias'),
                                 deny=self.inp.get('deny', ()), uncompress=self.inp.get('unc', ()))
        g.write(self.cache + g.off('CResCache', 'm_sDirName'), 'I', self.lib.new_chars(b'hd0:Cache\\'))
        if side == 'orig':
            vt = g.blob(b'')
            g.write(vt + 0x64, 'I', g._model('Broadcast', 'thiscall', 0, g.on_Broadcast))
            for n, cell in (('Enter', 0x8472CC), ('Leave', 0x8472C8)):
                g.write(cell, 'I', g._model(n, 'stdcall', 1, getattr(g, 'on_' + n)))
        else:
            vt = g.a('vt_chitin')
        g.write(gm.CHITIN, 'I', vt)
        if getattr(self, 'res', 0):
            f = self.res + g.off('CResFile', 'm_cFile')
            m.uc.mem_write(f, struct.pack('<IiII', lib_model.EXE_CFILE_VTBL if side == 'orig' else 0, -1, 0,
                                          self.lib.empty))
        return m

    def show(self, label, base, cls, fields):
        """Report members of an object at the end, pointers as set or clear."""
        g = self.g

        def rec():
            out = {}
            for n in fields:
                v = g.read(base + g.off(cls, n), 'I')[0]
                out[n] = ('block %s' % self.lib.blocks[v]) if v in self.lib.blocks else v
            return [label, out]
        g.m.at_end.append(rec)

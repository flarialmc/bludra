// Gives the original decompiler a Windows program.
#include "sleigh_arch.hh"
#include "sleigh.hh"
#include "loadimage.hh"
#include "printc.hh"
#include <algorithm>
#include <chrono>
#include <cstring>
#include <fstream>
#include <iostream>
#include <iterator>
#include <sstream>
#include <unordered_map>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
using namespace std;
using namespace ghidra;

#include "flat.hh"
static string pe_language = "x86:LE:64:default:windows";      // another one if the file says so: flat.hh
struct Pe {
  const uint1 *file = nullptr; size_t size = 0; uintb base = 0;
  struct Sect { uint4 rva, vsize, raw, rawsize, flags; }; vector<Sect> sects;
  struct Func { uint4 begin, end, unwind; }; vector<Func> funcs;       // from .pdata, without the chained parts of other functions
  uint4 iat = 0, iatsize = 0;
  template <typename T> T rd(size_t at) const { T v; if (at + sizeof(T) > size) throw LowlevelError("short file"); memcpy(&v, file + at, sizeof v); return v; }
  size_t at(uint4 rva) const { for (const Sect &s : sects) if (rva >= s.rva && rva - s.rva < s.rawsize) return s.raw + (rva - s.rva); return size; }
  int unwind_flags(const Func &f) const { return !f.unwind ? 0 : rd<uint1>(at(f.unwind & ~1u)) >> 3; }
  void open(const char *path) {
    int fd = ::open(path, O_RDONLY); struct stat st;
    if (fd < 0 || fstat(fd, &st)) throw LowlevelError(string("cannot open ") + path);
    size = st.st_size; file = (const uint1 *)mmap(nullptr, size, PROT_READ, MAP_SHARED, fd, 0); close(fd);
    if (open_flat(*this, pe_language)) return;
    uint4 pe = rd<uint4>(60); int4 n = rd<uint2>(pe + 6); size_t tab = pe + 24 + rd<uint2>(pe + 20);
    base = rd<uint8>(pe + 48);
    for (int4 i = 0; i < n; ++i) sects.push_back({rd<uint4>(tab + 40 * i + 12), rd<uint4>(tab + 40 * i + 8), rd<uint4>(tab + 40 * i + 20), rd<uint4>(tab + 40 * i + 16), rd<uint4>(tab + 40 * i + 36)});
    auto dir = [&](int k) { return pe + 24 + 112 + 8 * k; };
    size_t pd = at(rd<uint4>(dir(3))); uint4 count = rd<uint4>(dir(3) + 4) / 12;
    iat = rd<uint4>(dir(12)); iatsize = rd<uint4>(dir(12) + 4);
    for (uint4 i = 0; i < count; ++i) {
      Func f = {rd<uint4>(pd + 12 * i), rd<uint4>(pd + 12 * i + 4), rd<uint4>(pd + 12 * i + 8)};
      if (f.begin && !(unwind_flags(f) & 4)) funcs.push_back(f);
    }
  }
};
static Pe pe;


struct PeImage : public LoadImage {
  PeImage() : LoadImage("pe") {}
  void loadFill(uint1 *p, int4 size, const Address &a) override {
    bool any = false;
    for (int4 i = 0; i < size; ++i) {
      uintb rva = a.getOffset() + i - pe.base; p[i] = 0;
      for (const Pe::Sect &s : pe.sects)
        if (rva >= s.rva && rva - s.rva < max(s.vsize, s.rawsize)) { any |= i == 0; if (rva - s.rva < s.rawsize) p[i] = pe.file[s.raw + (rva - s.rva)]; break; }
    }
    if (!any && size > 0) { ostringstream s; s << "Unable to load " << dec << size << " bytes at " << a.getShortcut(); a.printRaw(s); throw DataUnavailError(s.str()); }
    
  }
  AddrSpace *ram = nullptr;
  // Everything not writable, except the import table, whose values only exist once Windows has loaded the program.
  void getReadonly(RangeList &l) const override {
    for (const Pe::Sect &s : pe.sects) if (!(s.flags & 0x80000000u) && s.vsize) l.insertRange(ram, pe.base + s.rva, pe.base + s.rva + s.vsize - 1);
    if (pe.iatsize) l.removeRange(ram, pe.base + pe.iat, pe.base + pe.iat + pe.iatsize - 1);
  }
  string getArchType(void) const override { return pe_language; }
  void adjustVma(long) override {}
};
struct PeArch : public SleighArchitecture {
  PeArch(ostream *e) : SleighArchitecture("pe", pe_language, e) {}
  void buildLoader(DocumentStorage &) override { collectSpecFiles(*errorstream); loader = new PeImage(); }
  void postSpecFile(void) override { Architecture::postSpecFile(); ((PeImage *)loader)->ram = getDefaultCodeSpace(); }
};

// Give parameter entries ascending addresses: the original compares those addresses, so
// without this its output for about 1 function in 1,000 depends on what malloc returned.
static void settle(Architecture *g) {
  for (auto &m : g->protoModels) for (ParamList *l : {m.second->input, m.second->output}) {
    ParamListStandard *s = dynamic_cast<ParamListStandard *>(l); if (!s) continue;
    vector<ParamEntry> value(s->entry.begin(), s->entry.end()); vector<ParamEntry *> at; for (ParamEntry &e : s->entry) at.push_back(&e);
    vector<ParamEntry *> sorted = at; sort(sorted.begin(), sorted.end()); if (sorted == at) continue;
    list<ParamEntry> done;
    for (ParamEntry *want : sorted) for (auto it = s->entry.begin(); it != s->entry.end(); ++it) if (&*it == want) { done.splice(done.end(), s->entry, it); break; }
    s->entry.swap(done); size_t i = 0; for (ParamEntry &e : s->entry) e = value[i++];
    for (ParamEntryResolver *r : s->resolverMap) delete r;
    s->resolverMap.clear(); s->populateResolver();
    // Rules keep iterators into the list. Rebuild them the way the original does when it copies one.
    list<ModelRule> rules; for (const ModelRule &r : s->modelRules) rules.emplace_back(r, s);
    s->modelRules.swap(rules);
  }
}

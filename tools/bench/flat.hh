// A program of any format and processor for the original decompiler, as `elf flat` writes it (apps/elf): text up to a line `end`, which
// says where things are, then bytes. Both sides read the same file, so a difference in the C is never one in the loader.
//   gbflat1 | lang ID | base HEX | zone RVA SIZE AT STORED FLAGS | func RVA END
// The functions come last: there are hundreds of thousands, and this is read by every process.
#pragma once
template <class P> static bool open_flat(P &p, std::string &lang) {
  if (p.size < 8 || memcmp(p.file, "gbflat1\n", 8)) return false;
  const char *c = (const char *)p.file + 8, *stop = (const char *)p.file + p.size;
  auto hex = [&]() { uint64_t v = 0; while (c < stop && *c == ' ') ++c; for (; c < stop && *c > ' '; ++c) v = v << 4 | (*c <= '9' ? *c - '0' : *c - 'a' + 10); return v; };
  auto is = [&](const char *w) { size_t n = strlen(w); if ((size_t)(stop - c) < n || memcmp(c, w, n)) return false; c += n; return true; };
  while (c < stop) {
    if (is("func ")) { uint4 b = hex(), e = hex(); p.funcs.push_back({b, e, 0}); }
    else if (is("zone ")) { uint4 rva = hex(), size = hex(), raw = hex(), stored = hex(), flags = hex(); p.sects.push_back({rva, size, raw, stored, flags}); }
    else if (is("lang ")) { const char *b = c; while (c < stop && *c != '\n') ++c; lang.assign(b, c); }
    else if (is("base ")) p.base = hex();
    else if (is("end\n")) return true;
    else break;
    if (c >= stop || *c++ != '\n') break;
  }
  throw LowlevelError("a damaged flat file");
}

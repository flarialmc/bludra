// Times the original decompiler, stage by stage, on functions spread evenly through a program.
// The original's C for a function can depend on the functions decompiled before it in the same process (1.8% of our sample),
// so its output may only be compared in the modes `fresh` and `text`, where every function gets its own child process.
// Time in the default mode: a child starts with cold pages, which would make the original look slower than it is.
// Usage: original GHIDRA EXE COUNT|@LIST [FIRST] [fresh|text] (LIST has one rva in hex per line; LIMIT=SECONDS in the environment: no longer for one function in these two modes) ; one line per function on stdout: rva bytes us_decompile us_print c_bytes c_hash; `text` adds the C
#include "pe.hh"
#include "libdecomp.hh"
#include <csignal>
#include <sys/prctl.h>
#include <sys/wait.h>
static double now() { return chrono::duration<double, micro>(chrono::steady_clock::now().time_since_epoch()).count(); }
int main(int argc, char **argv) {
  bool text = argc > 4 && !strcmp(argv[argc - 1], "text"), fresh = text || (argc > 4 && !strcmp(argv[argc - 1], "fresh")); argc -= fresh;
  if (argc < 4) return 2;
  try {
    double t0 = now();
    startDecompilerLibrary(argv[1]);
    pe.open(argv[2]); bool listed = argv[3][0] == '@'; vector<size_t> todo;
    if (listed) {
      ifstream in(argv[3] + 1); string line;
      while (getline(in, line)) { uint4 r = stoul(line, nullptr, 16); auto it = lower_bound(pe.funcs.begin(), pe.funcs.end(), r, [](const Pe::Func &x, uint4 v) { return x.begin < v; }); if (it != pe.funcs.end()) todo.push_back(it - pe.funcs.begin()); }
    } else {
      size_t count = stoull(argv[3]), step = max<size_t>(1, pe.funcs.size() / count);
      for (size_t i = argc > 4 ? stoull(argv[4]) : 0; i < pe.funcs.size(); i += step) todo.push_back(i);
    }
    ostringstream junk; PeArch arch(&junk); DocumentStorage store; arch.init(store); settle(&arch); arch.readonlypropagate = true;
    double t1 = now(), dec = 0, prt = 0; size_t failed = 0, done = 0, bytes = 0, code = 0;
    for (size_t i : todo) {
      if (fresh) {
        fflush(stdout); pid_t p = fork(); if (p < 0) { perror("fork"); return 1; }
        if (!p) { prctl(PR_SET_PDEATHSIG, SIGKILL); if (const char *l = getenv("LIMIT")) alarm(atoi(l)); }      // else a function that never ends goes on when this process is stopped
        if (p) { int st; waitpid(p, &st, 0); done += 1; if (st) { failed += 1; printf("%x died %d\n", pe.funcs[i].begin, st); } continue; }
      }
      const Pe::Func &f = pe.funcs[i]; ostringstream name, s; name << hex << "FUN_" << pe.base + f.begin;
      Scope *scope = arch.symboltab->getGlobalScope(); double a = now(), b = a, c = a;
      FunctionSymbol *sym = scope->addFunction(Address(arch.getDefaultCodeSpace(), pe.base + f.begin), name.str());
      try {
        Funcdata *fd = sym->getFunction();
        arch.allacts.getCurrent()->reset(*fd); arch.allacts.getCurrent()->perform(*fd); b = now();
        arch.print->setOutputStream(&s); arch.print->docFunction(fd); c = now();
      } catch (LowlevelError &) { failed += 1; if (b == a) b = now(); c = now(); }
      scope->removeSymbol(sym);
      size_t n = s.str().size(); dec += b - a; prt += c - b; done += 1; bytes += n; code += f.end - f.begin;
      uint8 h = 0xcbf29ce484222325ull; for (char x : s.str()) h = (h ^ (uint1)x) * 0x100000001b3ull;
      printf("%x %u %.0f %.0f %zu %llx\n", f.begin, f.end - f.begin, b - a, c - b, n, (unsigned long long)h);
      if (text) fputs(s.str().c_str(), stdout);
      if (fresh) { fflush(stdout); _exit(0); }
    }
    fprintf(stderr, "functions %zu failed %zu code_bytes %zu c_bytes %zu start_ms %.0f decompile_ms %.0f print_ms %.0f\n", done, failed, code, bytes, (t1 - t0) / 1000, dec / 1000, prt / 1000);
  } catch (LowlevelError &e) { cerr << e.explain << '\n'; return 1; }
}

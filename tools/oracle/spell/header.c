// Do the names in docs/better-c.h mean what Ghidra and pkg/print/spell_run.blood take them for? header.sh compiles and runs this.
#include <stdio.h>
#define IS(a, b) do { if ((u64)(a) != (u64)(b)) { printf("line %d: %llx, not %llx\n", __LINE__, (u64)(a), (u64)(b)); bad = 1; } } while (0)
// Made up, in the style of the text.
i64 FUN_140001000(i64 a1, raw32 a2, float a3) {
  raw64 s28[2];
  s28[0] = CONCAT44(a2, 0x24);
  u64 v9 = exact_div(*(i64 *)(a1 + 8) - *(i64 *)a1, 24);
  if (!v9 || a3 < 1.5) return -1;
  i64 v14 = 0;
  for (u64 i = 0; i < v9; i++) v14 += *(int *)(*(i64 *)a1 + i * 24);
  *(uint *)&s28[1] = umax(v9, 2);
  return v14 + (s28[0] >> 0x20) + *(uint *)&s28[1];
}
int main(void) {
  int bad = 0, c0 = 0;
  volatile u64 x = 0x1122334455667788;
  IS(CONCAT44(0xaaaaaaaa, 0xbbbbbbbb), 0xaaaaaaaabbbbbbbb); IS(CONCAT71(x >> 8, 1), 0x1122334455667701); IS(CONCAT31(0x112233, 0x144), 0x11223344);
  IS(SUB84(x, 4), 0x11223344); IS(SUB81(x, 1), 0x77); IS(SUB168(CONCAT88(5, 6), 8), 5); IS(ZEXT48(-1), 0xffffffff); IS(SEXT48(0x80000000), 0xffffffff80000000);
  IS(CARRY4(0xffffffff, 1), 1); IS(CARRY4(0xfffffffe, 1), 0); IS(SCARRY4(0x7fffffff, 1), 1); IS(SBORROW4(0x80000000, 1), 1); IS(SBORROW8(3, 5), 0); IS(CARRY1(0xff, 1), 1);
  u64 y = x; IS(PART(y, 4, 4), 0x11223344); PART(y, 0, 1) = 1; IS(y, 0x1122334455667701);
  for (i64 n = 3; n < 400; n += 7) for (i64 k = -50; k < 50; k++) IS(exact_div(k * n, n), k);
  IS(exact_div(25, 24), (u64)(25 >> 3) * 0xaaaaaaaaaaaaaaab);
  IS(umax(-1, 1), -1); IS(smax(-1, 1), 1); IS(umin(-1, 1), 1); IS(smin(-1, 1), -1);
  IS(asint(1.0f), 0x3f800000); IS(asuint64(-2.0), 0xc000000000000000); IS(asfloat(0x40200000) == 2.5, 1); IS(asdouble(0x3ff0000000000000) == 1, 1); IS(asint(asfloat(-5)), -5);
  float g = 1; IS(CONCAT44(5, g * 1.5), 0x53fc00000); IS(CONCAT44(g, &c0 == &c0), 0x3f80000000000001);
  int c = 5; IS(atomic_fetch_add(&c, -1), 5); IS(c, 4);
  int e[12] = {7, 0, 0, 0, 0, 0, 8}; i64 v[2] = {(i64)e, (i64)(e + 12)};
  IS(FUN_140001000((i64)v, 3, 2.0f), 20); IS(FUN_140001000((i64)v, 3, 1.0f), -1);
  puts(bad ? "wrong" : "ok");
  return bad;
}

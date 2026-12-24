// Small CPU path tracer for the site elevations. No dependencies: gcc -O3 -march=native -ffast-math -fopenmp pt.c -o pt -lm
//   pt scene.bin camera.txt out.bin width height spp [x0 y0 x1 y1]     (the last four trace only that part of the picture)
// Units are feet, X east, Y north, Z up from the first-floor finished floor. Sun sampled directly, sky by escaping rays,
// 4 bounces, then an edge-aware a-trous denoise of the light (surface colour is divided out first, so texture stays sharp).
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef struct { float x, y, z; } V;
static inline V v3(float a, float b, float c) { V r = {a, b, c}; return r; }
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline V had(V a, V b) { return v3(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return v3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline V norm(V a) { return mul(a, 1.0f / sqrtf(dot(a, a) + 1e-20f)); }

typedef struct { V a, e1, e2; float uv[6]; int m; } Tri;
typedef struct { float r, g, b; int kind; float p1, p2; int tex, bump; } Mat;   // kind 0 matt 1 glass 2 light 3 satin 4 picture 5 leaf 6 metal
typedef struct { int w, h; unsigned char *d; } Tex;
typedef struct { float lo[3], hi[3]; int left, n; } Node;
static Tri *T; static Mat *M; static Tex *X; static Node *N; static int nt, nm, nx, nn;
typedef struct { V c, h, e; } Light;                                  // box centre, half size, strength
static Light *Q; static int nq;
static V SUN; static const V SUNC = {3.7f, 3.3f, 2.75f};

static void bounds(int s, int n, float *lo, float *hi) {
  for (int k = 0; k < 3; k++) { lo[k] = 1e30f; hi[k] = -1e30f; }
  for (int i = s; i < s + n; i++) { V p[3] = {T[i].a, add(T[i].a, T[i].e1), add(T[i].a, T[i].e2)};
    for (int j = 0; j < 3; j++) { float *q = &p[j].x; for (int k = 0; k < 3; k++) { if (q[k] < lo[k]) lo[k] = q[k]; if (q[k] > hi[k]) hi[k] = q[k]; } } }
}
static inline float cen(int i, int k) { float *a = &T[i].a.x, *b = &T[i].e1.x, *c = &T[i].e2.x; return a[k] + (b[k] + c[k]) / 3; }
static void build(int id, int s, int n) {
  bounds(s, n, N[id].lo, N[id].hi); N[id].left = s; N[id].n = n;
  if (n <= 4) return;
  float cl[3] = {1e30f, 1e30f, 1e30f}, ch[3] = {-1e30f, -1e30f, -1e30f};
  for (int i = s; i < s + n; i++) for (int k = 0; k < 3; k++) { float c = cen(i, k); if (c < cl[k]) cl[k] = c; if (c > ch[k]) ch[k] = c; }
  float best = 1e30f; int bk = -1, bb = 0;
  for (int k = 0; k < 3; k++) {
    float ext = ch[k] - cl[k]; if (ext < 1e-5f) continue;
    float lo[16][3], hi[16][3]; int cnt[16] = {0};
    for (int b = 0; b < 16; b++) for (int j = 0; j < 3; j++) { lo[b][j] = 1e30f; hi[b][j] = -1e30f; }
    for (int i = s; i < s + n; i++) { int b = (int)((cen(i, k) - cl[k]) / ext * 15.999f); cnt[b]++;
      V p[3] = {T[i].a, add(T[i].a, T[i].e1), add(T[i].a, T[i].e2)};
      for (int q = 0; q < 3; q++) for (int j = 0; j < 3; j++) { float f = (&p[q].x)[j]; if (f < lo[b][j]) lo[b][j] = f; if (f > hi[b][j]) hi[b][j] = f; } }
    for (int c = 1; c < 16; c++) { float L[2][3], H[2][3]; int m[2] = {0, 0};
      for (int q = 0; q < 2; q++) for (int j = 0; j < 3; j++) { L[q][j] = 1e30f; H[q][j] = -1e30f; }
      for (int b = 0; b < 16; b++) { int q = b >= c; m[q] += cnt[b]; for (int j = 0; j < 3; j++) { if (lo[b][j] < L[q][j]) L[q][j] = lo[b][j]; if (hi[b][j] > H[q][j]) H[q][j] = hi[b][j]; } }
      if (!m[0] || !m[1]) continue;
      float cost = 0; for (int q = 0; q < 2; q++) { float a = H[q][0] - L[q][0], b2 = H[q][1] - L[q][1], c2 = H[q][2] - L[q][2]; cost += (a * b2 + b2 * c2 + a * c2) * m[q]; }
      if (cost < best) { best = cost; bk = k; bb = c; } } }
  if (bk < 0) return;
  float ext = ch[bk] - cl[bk]; int i = s, j = s + n - 1;
  while (i <= j) { int b = (int)((cen(i, bk) - cl[bk]) / ext * 15.999f); if (b < bb) i++; else { Tri t = T[i]; T[i] = T[j]; T[j] = t; j--; } }
  int m = i - s; if (m == 0 || m == n) return;
  int l = nn; nn += 2; N[id].left = l; N[id].n = 0; build(l, s, m); build(l + 1, s + m, n - m);
}
typedef struct { float t, u, v; int i; } Hit;
static int trace(V o, V d, float tmax, Hit *h, int shadow, float *vis) {
  V inv = v3(1 / d.x, 1 / d.y, 1 / d.z); int st[64], sp = 0; st[sp++] = 0; h->t = tmax; h->i = -1;
  while (sp) { Node *n = &N[st[--sp]];
    float x0 = (n->lo[0] - o.x) * inv.x, x1 = (n->hi[0] - o.x) * inv.x, y0 = (n->lo[1] - o.y) * inv.y, y1 = (n->hi[1] - o.y) * inv.y, z0 = (n->lo[2] - o.z) * inv.z, z1 = (n->hi[2] - o.z) * inv.z;
    float a = fmaxf(fmaxf(fminf(x0, x1), fminf(y0, y1)), fmaxf(fminf(z0, z1), 0)), b = fminf(fminf(fmaxf(x0, x1), fmaxf(y0, y1)), fminf(fmaxf(z0, z1), h->t));
    if (a > b * 1.00001f) continue;
    if (!n->n) { int k = 0; float w = 0; for (int j = 0; j < 3; j++) { float e = N[n->left + 1].lo[j] + N[n->left + 1].hi[j] - N[n->left].lo[j] - N[n->left].hi[j]; if (fabsf(e) > w) { w = fabsf(e); k = j; } }
      float s = (&d.x)[k] * (N[n->left + 1].lo[k] + N[n->left + 1].hi[k] - N[n->left].lo[k] - N[n->left].hi[k]);
      if (s > 0) { st[sp++] = n->left + 1; st[sp++] = n->left; } else { st[sp++] = n->left; st[sp++] = n->left + 1; } continue; }
    for (int i = n->left; i < n->left + n->n; i++) { V p = cross(d, T[i].e2); float det = dot(T[i].e1, p); if (fabsf(det) < 1e-12f) continue;
      float f = 1 / det; V s = sub(o, T[i].a); float u = dot(s, p) * f; if (u < 0 || u > 1) continue; V q = cross(s, T[i].e1); float v = dot(d, q) * f; if (v < 0 || u + v > 1) continue;
      float t = dot(T[i].e2, q) * f; if (t < 1e-4f || t >= h->t) continue;
      if (shadow) { int k = M[T[i].m].kind; if (k == 1) { *vis *= 0.8f; continue; } if (k == 2) continue; return 1; }
      h->t = t; h->u = u; h->v = v; h->i = i; } }
  return h->i >= 0;
}
static inline uint32_t hsh(int x, int y, int z) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
static float noise(V p) { int x = (int)floorf(p.x), y = (int)floorf(p.y), z = (int)floorf(p.z); float a = p.x - x, b = p.y - y, c = p.z - z; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b); c = c * c * (3 - 2 * c); float r = 0;
  for (int i = 0; i < 8; i++) { int dx = i & 1, dy = (i >> 1) & 1, dz = i >> 2; r += (hsh(x + dx, y + dy, z + dz) & 0xffff) / 65535.0f * (dx ? a : 1 - a) * (dy ? b : 1 - b) * (dz ? c : 1 - c); } return r; }
static float fbm(V p) { return 0.5f * noise(p) + 0.27f * noise(mul(p, 2.13f)) + 0.15f * noise(mul(p, 4.41f)) + 0.08f * noise(mul(p, 9.1f)); }
static float height(V p, int b) {
  if (b == 1) return 0.0035f * noise(mul(p, 34)) + 0.02f * fbm(mul(p, 1.6f));                         // plaster
  if (b == 3) return 0.10f * fbm(mul(p, 1.3f)) + 0.018f * noise(mul(p, 11)) + 0.008f * noise(mul(p, 37));  // earth
  if (b == 4) return 0.012f * noise(v3(p.x * 9, p.y * 9, p.z * 1.2f));                                  // bark, timber
  if (b == 5) { float a = p.x - floorf(p.x), c = p.y - floorf(p.y); return (a < .012f || c < .012f) ? -0.02f : 0.002f * noise(mul(p, 9)); }  // paving
  return 0;
}
static V sky(V d) { float z = fmaxf(d.z, 0); float k = powf(1 - z, 3.2f); V c = add(mul(v3(0.17f, 0.34f, 0.74f), 1 - k), mul(v3(0.66f, 0.78f, 0.92f), k)); float s = fmaxf(dot(d, SUN), 0);
  c = add(c, mul(v3(1.0f, 0.82f, 0.55f), 0.30f * powf(s, 14))); if (d.z < 0) c = mul(v3(0.40f, 0.35f, 0.28f), 0.7f); return c; }
static inline float rnd(uint32_t *s) { uint32_t x = *s; *s = x * 747796405u + 2891336453u; uint32_t w = ((x >> ((x >> 28) + 4)) ^ x) * 277803737u; return ((w >> 22) ^ w) * 2.3283064e-10f; }
static V cosdir(V n, uint32_t *s) { float a = 6.2831853f * rnd(s), z = 2 * rnd(s) - 1, r = sqrtf(fmaxf(0, 1 - z * z)); return norm(add(n, v3(r * cosf(a) * .999f, r * sinf(a) * .999f, z * .999f))); }
static V colour(int i, Hit *h, V p, V n) {
  Mat *m = &M[T[i].m]; V c = v3(m->r, m->g, m->b);
  if (m->kind == 4) { Tex *t = &X[m->tex]; float w = 1 - h->u - h->v, *q = T[i].uv, u = w * q[0] + h->u * q[2] + h->v * q[4], v = w * q[1] + h->u * q[3] + h->v * q[5];
    float x = fminf(fmaxf(u, 0), .9999f) * t->w - .5f, y = fminf(fmaxf(v, 0), .9999f) * t->h - .5f; int a = (int)floorf(x), b = (int)floorf(y); x -= a; y -= b; float o[3] = {0, 0, 0};
    for (int k = 0; k < 4; k++) { int cx = a + (k & 1), cy = b + (k >> 1); cx = cx < 0 ? 0 : cx >= t->w ? t->w - 1 : cx; cy = cy < 0 ? 0 : cy >= t->h ? t->h - 1 : cy; float f = ((k & 1) ? x : 1 - x) * ((k >> 1) ? y : 1 - y); for (int j = 0; j < 3; j++) o[j] += f * powf(t->d[(cy * t->w + cx) * 3 + j] / 255.0f, 2.2f); }
    return v3(o[0], o[1], o[2]); }
  float f = 1;
  if (m->bump == 1) { f = 0.955f + 0.09f * (fbm(mul(p, .55f)) - .5f) + 0.03f * (noise(mul(p, 26)) - .5f);
    if (fabsf(n.z) < .5f) { float st = noise(v3(p.x * 2.2f, p.y * 2.2f, p.z * .16f)); f *= 1 - m->p2 * powf(st, 3); float g = p.z + 10.5f; if (g < 1.4f && g > -1) f *= 0.80f + 0.20f * fminf(1, g / (0.5f + .9f * noise(mul(p, 1.7f)))); } }
  else if (m->bump == 3) { float a = fbm(mul(p, .22f)), b = noise(mul(p, 7)), g = noise(mul(p, 21)), d = fbm(mul(p, .9f)); f = 0.62f + 0.42f * a + 0.22f * d + 0.16f * (b - .5f) + (g > .80f ? .22f * (noise(mul(p, 5)) - .3f) : 0); }
  else if (m->bump == 4) f = 0.78f + 0.44f * noise(v3(p.x * 14, p.y * 14, p.z * .9f));
  else if (m->bump == 5) { float a = p.x - floorf(p.x), b = p.y - floorf(p.y); f = (a < .012f || b < .012f) ? .55f : .86f + .26f * ((hsh((int)floorf(p.x), (int)floorf(p.y), 3) & 255) / 255.0f - .5f) + .12f * (fbm(p) - .5f); }
  else if (m->bump == 6) f = 0.80f + 0.35f * fbm(mul(p, 1.1f));
  return mul(c, f);
}
static V lamps(V p, V g, V n, uint32_t *s) {
  float w[64], sum = 0;
  for (int i = 0; i < nq; i++) { V d = sub(Q[i].c, p); float r = dot(d, d) + .05f, c = dot(n, d) / sqrtf(r); w[i] = c > 0 ? Q[i].e.y * c / r : 0; sum += w[i]; }
  if (sum < 1e-5f) return v3(0, 0, 0);
  float u = rnd(s) * sum; int i = 0; while (i < nq - 1 && (u -= w[i]) > 0) i++;
  if (w[i] <= 0) return v3(0, 0, 0);
  V q = add(Q[i].c, v3(Q[i].h.x * (2 * rnd(s) - 1), Q[i].h.y * (2 * rnd(s) - 1), Q[i].h.z * (2 * rnd(s) - 1))), d = sub(q, p); float l = sqrtf(dot(d, d)); Hit h; float vis = 1;
  if (trace(add(p, mul(g, 2e-3f)), mul(d, 1 / l), l, &h, 1, &vis)) return v3(0, 0, 0);
  return mul(Q[i].e, vis * sum / Q[i].e.y);
}
static V shade(V o, V d, uint32_t *s, V *alb, V *nrm, float *dep, int *mid, int *miss) {
  V L = {0, 0, 0}, W = {1, 1, 1}; int seen = 0, sharp = 1; float dist = 0; *miss = 0; *mid = -1; *alb = v3(1, 1, 1); *nrm = v3(0, 0, 0); *dep = 1e6f;
  for (int b = 0; b < 6; b++) { Hit h; float dummy = 1;
    if (!trace(o, d, 1e6f, &h, 0, &dummy)) { if (!seen) *miss = 1; L = add(L, had(W, sky(d))); break; }
    Tri *t = &T[h.i]; Mat *m = &M[t->m]; V p = add(o, mul(d, h.t)), g = norm(cross(t->e1, t->e2)); if (dot(g, d) > 0) g = mul(g, -1); dist += h.t; V n = g;
    if (m->bump && m->bump != 6) { float e = .012f; V a = norm(fabsf(g.z) < .9f ? cross(g, v3(0, 0, 1)) : cross(g, v3(1, 0, 0))), c = cross(g, a); float h0 = height(p, m->bump); n = norm(sub(g, add(mul(a, (height(add(p, mul(a, e)), m->bump) - h0) / e), mul(c, (height(add(p, mul(c, e)), m->bump) - h0) / e)))); if (dot(n, d) > -0.02f) n = g; }
    V c = colour(h.i, &h, p, g); float co = fmaxf(0, -dot(n, d));
    if (!seen && m->kind != 1) { seen = 1; *alb = m->kind == 2 ? v3(1, 1, 1) : c; *nrm = n; *dep = dist; if (*mid < 0) *mid = t->m; }
    if (m->kind == 2) { if (sharp) L = add(L, had(W, mul(c, m->p1))); break; }
    if (m->kind == 1) { float F = .04f + .96f * powf(1 - co, 5); F = fminf(1, F * 2.0f + .05f); if (!seen && *mid < 0) *mid = t->m;
      if (rnd(s) < F) { if (!seen) { seen = 1; *alb = v3(1, 1, 1); *nrm = g; *dep = dist; } d = norm(sub(d, mul(g, 2 * dot(g, d)))); o = add(p, mul(g, 2e-3f)); } else { W = had(W, c); o = add(p, mul(d, 2e-3f)); } continue; }
    if (m->kind == 6 || m->kind == 3) { float F = m->kind == 6 ? .75f : .035f + .5f * powf(1 - co, 5); if (rnd(s) < F) { V r = sub(d, mul(n, 2 * dot(n, d))); r = norm(add(r, mul(cosdir(r, s), m->p1))); if (dot(r, g) <= 0) r = sub(r, mul(g, 2 * dot(r, g)));
        if (m->kind == 6) W = had(W, c); d = r; o = add(p, mul(g, 2e-3f)); Hit q; float vs = 1; float sp = dot(r, SUN); if (sp > .985f && !trace(o, SUN, 1e6f, &q, 1, &vs)) L = add(L, had(W, mul(SUNC, .5f * vs))); continue; } }
    int leaf = m->kind == 5; W = had(W, c); sharp = 0; if (nq) L = add(L, had(W, lamps(p, g, n, s)));
    V sd = norm(add(SUN, mul(cosdir(SUN, s), .012f))); float ns = dot(n, sd), gs = dot(g, sd);
    if (leaf ? 1 : (ns > 0 && gs > 0)) { Hit q; float vs = 1; V so = add(p, mul(g, gs > 0 ? 2e-3f : -2e-3f)); if (!trace(so, sd, 1e6f, &q, 1, &vs)) L = add(L, had(W, mul(SUNC, vs * (leaf ? (ns > 0 ? .75f * ns : .62f * -ns) : ns)))); }
    if (b > 1) { float q = fmaxf(W.x, fmaxf(W.y, W.z)); if (rnd(s) > q) break; W = mul(W, 1 / q); }
    V nn2 = leaf && rnd(s) < .4f ? mul(n, -1) : n; d = cosdir(nn2, s); if (!leaf && dot(d, g) < 0) d = sub(d, mul(g, 2 * dot(d, g))); o = add(p, mul(g, dot(d, g) > 0 ? 2e-3f : -2e-3f)); }
  float mx = fmaxf(L.x, fmaxf(L.y, L.z)); if (mx > 14) L = mul(L, 14 / mx); return L;
}
int main(int ac, char **av) {
  FILE *f = fopen(av[1], "rb"); int h[3]; if (fread(h, 4, 3, f) != 3) return 1; nt = h[0]; nm = h[1]; nx = h[2];
  float *b = malloc(nt * 64L); if (fread(b, 64, nt, f) != (size_t)nt) return 1; T = malloc(nt * sizeof(Tri));
  for (int i = 0; i < nt; i++) { float *q = b + i * 16L; V p = v3(q[0], q[1], q[2]); T[i].a = p; T[i].e1 = sub(v3(q[3], q[4], q[5]), p); T[i].e2 = sub(v3(q[6], q[7], q[8]), p); memcpy(T[i].uv, q + 9, 24); T[i].m = (int)q[15]; }
  M = malloc(nm * sizeof(Mat)); if (fread(M, sizeof(Mat), nm, f) != (size_t)nm) return 1; X = calloc(nx + 1, sizeof(Tex));
  for (int i = 0; i < nx; i++) { if (fread(&X[i].w, 4, 2, f) != 2) return 1; X[i].d = malloc(X[i].w * X[i].h * 3L); if (!fread(X[i].d, 1, X[i].w * X[i].h * 3L, f)) return 1; } if (fread(&nq, 4, 1, f) != 1) nq = 0; if (nq > 64) nq = 64; Q = malloc(sizeof(Light) * (nq + 1)); if (nq && !fread(Q, sizeof(Light), nq, f)) return 1; fclose(f);
  N = malloc(sizeof(Node) * 2L * nt); nn = 1; build(0, 0, nt);
  // camera: persp(0/1) eye fwd right up scale(ft half-width | tan half-angle) shift_y ; sun
  f = fopen(av[2], "r"); float q[18]; for (int i = 0; i < 18; i++) if (fscanf(f, "%f", q + i) != 1) return 1; fclose(f);
  int persp = (int)q[0]; V eye = v3(q[1], q[2], q[3]), fw = v3(q[4], q[5], q[6]), rt = v3(q[7], q[8], q[9]), up = v3(q[10], q[11], q[12]); float sc = q[13], shy = q[14]; SUN = norm(v3(q[15], q[16], q[17]));
  int w = atoi(av[4]), H = atoi(av[5]), spp = atoi(av[6]), cx0 = 0, cy0 = 0, cx1 = w, cy1 = H; if (ac > 10) { cx0 = atoi(av[7]); cy0 = atoi(av[8]); cx1 = atoi(av[9]); cy1 = atoi(av[10]); } long np = (long)w * H; float *col = calloc(np * 3, 4), *al = calloc(np * 3, 4), *no = calloc(np * 3, 4), *de = calloc(np, 4), *ap = calloc(np, 4), *id = calloc(np, 4), *mx = calloc(np, 4), *var = calloc(np, 4);
  double t0 = omp_get_wtime();
#pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < H; y++) for (int x = 0; x < w; x++) { if (x < cx0 || y < cy0 || x >= cx1 || y >= cy1) { de[(long)y * w + x] = 1e6f; id[(long)y * w + x] = -1; continue; } uint32_t s = hsh(x, y, 77) | 1; V C = {0, 0, 0}, A = {0, 0, 0}, Nn = {0, 0, 0}; float D = 0, al2 = 0, l1 = 0, l2 = 0; int hit = 0, fid = -1, first = -1, mix = 0; int g = (int)sqrtf(spp); if (g < 1) g = 1; int tot = g * g;
    for (int k = 0; k < tot; k++) { float jx = ((k % g) + rnd(&s)) / g, jy = ((k / g) + rnd(&s)) / g, a = ((x + jx) / w * 2 - 1) * sc, c = (1 - (y + jy) / H * 2) * sc * H / w + shy; V o, d;
      if (persp) { o = eye; d = norm(add(fw, add(mul(rt, a), mul(up, c)))); } else { o = add(eye, add(mul(rt, a), mul(up, c))); d = fw; }
      V aa, nn1; float dd; int mi, ms; V l = shade(o, d, &s, &aa, &nn1, &dd, &mi, &ms); if (ms) continue; hit++; C = add(C, l); A = add(A, aa); Nn = add(Nn, nn1); D += dd; if (first < 0) first = mi; else if (first != mi) mix = 1; if (fid < 0 || k == (g / 2) * g + g / 2) fid = mi; float lu = (l.x + l.y + l.z) / (aa.x + aa.y + aa.z + .03f); l1 += lu; l2 += lu * lu; }
    long i = (long)y * w + x; al2 = (float)hit / tot; ap[i] = al2; id[i] = fid; mx[i] = mix || (hit && hit < tot); if (hit) { float r = 1.0f / hit; C = mul(C, r); A = mul(A, r); Nn = mul(Nn, r); memcpy(col + i * 3, &C, 12); memcpy(al + i * 3, &A, 12); memcpy(no + i * 3, &Nn, 12); de[i] = D * r; l1 *= r; l2 *= r; var[i] = fmaxf(0, l2 - l1 * l1) / hit; } else de[i] = 1e6f; }
  fprintf(stderr, "traced %d tris %dx%d in %.0fs\n", nt, w, H, omp_get_wtime() - t0);
  float *I = malloc(np * 12), *J = malloc(np * 12); for (long i = 0; i < np * 3; i++) I[i] = col[i] / (al[i] + .03f);
  static const float K[3] = {.375f, .25f, .0625f};
  float *G = malloc(np * 4), *S = malloc(np * 4);
#pragma omp parallel for
  for (int y = 0; y < H; y++) for (int x = 0; x < w; x++) { long i = (long)y * w + x; float a = 0, b = 0; for (int dy = -2; dy <= 2; dy++) for (int dx = -2; dx <= 2; dx++) { int X2 = x + dx, Y2 = y + dy; if (X2 < 0 || Y2 < 0 || X2 >= w || Y2 >= H) continue; long j = (long)Y2 * w + X2; if (id[j] != id[i] || mx[j] > 0) continue; a += var[j]; b += 1; } S[i] = b ? a / b : 0; }
  for (int it = 0; it < 4; it++) { int st = 1 << it;
#pragma omp parallel for
    for (int y = 0; y < H; y++) for (int x = 0; x < w; x++) { long i = (long)y * w + x; float a = 0, b = 0; for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) { int X2 = x + dx, Y2 = y + dy; if (X2 < 0 || Y2 < 0 || X2 >= w || Y2 >= H) continue; long j = (long)Y2 * w + X2; if (id[j] != id[i] || mx[j] > 0) continue; a += I[j * 3] + I[j * 3 + 1] + I[j * 3 + 2]; b += 1; } G[i] = b ? a / b : 0; }
#pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < H; y++) for (int x = 0; x < w; x++) { long i = (long)y * w + x; float r[3] = {0, 0, 0}, ws = 0; float li = G[i], sg = 2.2f * sqrtf(S[i]) + .02f * li + 1e-3f; int mk = id[i] >= 0 ? M[(int)id[i]].kind : -1; if (ap[i] < .02f || mk == 5 || mx[i] > 0) { memcpy(J + i * 3, I + i * 3, 12); continue; }
      for (int dy = -2; dy <= 2; dy++) for (int dx = -2; dx <= 2; dx++) { int X2 = x + dx * st, Y2 = y + dy * st; if (X2 < 0 || Y2 < 0 || X2 >= w || Y2 >= H) continue; long j = (long)Y2 * w + X2; if (ap[j] < .02f || id[j] != id[i] || mx[j] > 0) continue;
          float dn = no[i * 3] * no[j * 3] + no[i * 3 + 1] * no[j * 3 + 1] + no[i * 3 + 2] * no[j * 3 + 2]; if (dn < .5f) continue; float lj = G[j], wt = K[abs(dx)] * K[abs(dy)] * powf(fminf(dn, 1), 24) * expf(-fabsf(li - lj) / sg) * expf(-fabsf(de[i] - de[j]) / (.05f * st + .004f * de[i] * persp + .02f)); ws += wt; for (int c = 0; c < 3; c++) r[c] += wt * I[j * 3 + c]; }
      for (int c = 0; c < 3; c++) J[i * 3 + c] = ws > 1e-6f ? r[c] / ws : I[i * 3 + c]; }
    float *t = I; I = J; J = t; }
  for (long i = 0; i < np * 3; i++) col[i] = I[i] * (al[i] + .03f);
  f = fopen(av[3], "wb"); fwrite(col, 4, np * 3, f); fwrite(ap, 4, np, f); fwrite(no, 4, np * 3, f); fwrite(de, 4, np, f); fwrite(id, 4, np, f); fclose(f); return 0;
}

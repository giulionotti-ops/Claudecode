// blk.h - Neesmo C++ blockout engine (grey-box, no GPU, no dependencies; one header).
// Software rasterizer: z-buffer, 2x2 supersampling, hemisphere + key light like the three.js blockouts,
// linear fog, alpha haze, billboards, viewports/scissors for split screens. Frames are rendered on every
// CPU core (one contiguous chunk per thread, each piped to its own ffmpeg) and joined without re-encoding.
// A scene is one .cpp that includes this file, defines shots with def(...) and calls blk_main(argc, argv).
// The API mirrors the neesmo-3d three.js blockout helpers (B S C P I T, person, CAM, mossOn), so a scene.html
// ports almost line by line. Time is the only input: same t -> same pixels.
#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <fstream>
#include <functional>
#include <map>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

namespace blk {
constexpr float PI = 3.14159265358979f;

// ---------- math ----------
struct V3 { float x = 0, y = 0, z = 0; };
inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V3 operator*(V3 a, float k) { return {a.x * k, a.y * k, a.z * k}; }
inline V3 mul(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline V3 norm(V3 a) { float l = std::sqrt(dot(a, a)); return l > 1e-12f ? a * (1 / l) : V3{0, 1, 0}; }
using A3 = std::array<float, 3>;
inline V3 v(A3 a) { return {a[0], a[1], a[2]}; }

struct M4 {  // row-major, column vectors: p' = M * p
  float m[16] = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1};
  float& at(int r, int c) { return m[r * 4 + c]; }
  float at(int r, int c) const { return m[r * 4 + c]; }
};
inline M4 operator*(const M4& a, const M4& b) {
  M4 o;
  for (int r = 0; r < 4; r++)
    for (int c = 0; c < 4; c++) {
      float s = 0;
      for (int k = 0; k < 4; k++) s += a.at(r, k) * b.at(k, c);
      o.at(r, c) = s;
    }
  return o;
}
inline V3 xf(const M4& M, V3 p) {
  return {M.at(0, 0) * p.x + M.at(0, 1) * p.y + M.at(0, 2) * p.z + M.at(0, 3),
          M.at(1, 0) * p.x + M.at(1, 1) * p.y + M.at(1, 2) * p.z + M.at(1, 3),
          M.at(2, 0) * p.x + M.at(2, 1) * p.y + M.at(2, 2) * p.z + M.at(2, 3)};
}
struct NM { V3 r0, r1, r2; };
inline NM nmat(const M4& M) {  // normal matrix: cofactor of the 3x3 (inverse-transpose up to scale)
  const float a = M.at(0, 0), b = M.at(0, 1), c = M.at(0, 2), d = M.at(1, 0), e = M.at(1, 1), f = M.at(1, 2),
              g = M.at(2, 0), h = M.at(2, 1), i = M.at(2, 2);
  return {{e * i - f * h, f * g - d * i, d * h - e * g}, {c * h - b * i, a * i - c * g, b * g - a * h},
          {b * f - c * e, c * d - a * f, a * e - b * d}};
}
inline V3 xn(const NM& N, V3 n) { return norm({dot(N.r0, n), dot(N.r1, n), dot(N.r2, n)}); }
inline V3 xn(const M4& M, V3 n) {  // normal: inverse-transpose of the 3x3 (cofactor matrix, scale-safe)
  const float a = M.at(0, 0), b = M.at(0, 1), c = M.at(0, 2), d = M.at(1, 0), e = M.at(1, 1), f = M.at(1, 2),
              g = M.at(2, 0), h = M.at(2, 1), i = M.at(2, 2);
  V3 r0{e * i - f * h, f * g - d * i, d * h - e * g}, r1{c * h - b * i, a * i - c * g, b * g - a * h},
      r2{b * f - c * e, c * d - a * f, a * e - b * d};
  return norm({dot(r0, n), dot(r1, n), dot(r2, n)});
}
// three.js Euler order XYZ: R = Rx * Ry * Rz
inline M4 euler(V3 r) {
  float a = std::cos(r.x), b = std::sin(r.x), c = std::cos(r.y), d = std::sin(r.y), e = std::cos(r.z), f = std::sin(r.z);
  M4 o;
  float ae = a * e, af = a * f, be = b * e, bf = b * f;
  o.at(0, 0) = c * e; o.at(0, 1) = -c * f; o.at(0, 2) = d;
  o.at(1, 0) = af + be * d; o.at(1, 1) = ae - bf * d; o.at(1, 2) = -b * c;
  o.at(2, 0) = bf - ae * d; o.at(2, 1) = be + af * d; o.at(2, 2) = a * c;
  return o;
}

// ---------- colour ----------
inline float clamp01(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
inline float lin(float c) { return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f); }
inline V3 hex(const char* s) {  // "#rrggbb" or "#rgb" (sRGB) -> linear
  if (!s || !*s) return {0, 0, 0};
  if (*s == '#') s++;
  unsigned r, g, b;
  if (std::strlen(s) == 3) {
    unsigned x = std::strtoul(s, nullptr, 16);
    r = ((x >> 8) & 15) * 17; g = ((x >> 4) & 15) * 17; b = (x & 15) * 17;
  } else {
    unsigned x = std::strtoul(s, nullptr, 16);
    r = (x >> 16) & 255; g = (x >> 8) & 255; b = x & 255;
  }
  return {lin(r / 255.f), lin(g / 255.f), lin(b / 255.f)};
}
inline float encf(float c) {  // linear -> sRGB 0..1
  c = c <= 0 ? 0 : c >= 1 ? 1 : c;
  return c <= 0.0031308f ? c * 12.92f : 1.055f * std::pow(c, 1 / 2.4f) - 0.055f;
}
struct EncLUT { float t[4097]; EncLUT() { for (int i = 0; i <= 4096; i++) t[i] = encf(i / 4096.f); } };
inline float encq(float c) {  // fast sRGB encode (table, linear between entries)
  static const EncLUT L;
  c = clamp01(c) * 4096; int i = (int)c; if (i >= 4096) return L.t[4096];
  float f = c - i; return L.t[i] + (L.t[i + 1] - L.t[i]) * f;
}
inline V3 enc3(V3 c) { return {encq(c.x), encq(c.y), encq(c.z)}; }
inline uint8_t byte(float s) { return (uint8_t)std::lround(clamp01(s) * 255); }

// ---------- geometry ----------
struct Tri { V3 p[3], n[3]; };
using Geo = std::vector<Tri>;
inline void fixwind(Geo& g) {  // CCW seen from the outside (vertex normals say where outside is)
  for (auto& t : g) {
    V3 fn = cross(t.p[1] - t.p[0], t.p[2] - t.p[0]);
    if (dot(fn, t.n[0] + t.n[1] + t.n[2]) < 0) { std::swap(t.p[1], t.p[2]); std::swap(t.n[1], t.n[2]); }
  }
}
inline void quad(Geo& g, V3 a, V3 b, V3 c, V3 d, V3 na, V3 nb, V3 nc, V3 nd) {
  g.push_back({{a, b, c}, {na, nb, nc}});
  g.push_back({{a, c, d}, {na, nc, nd}});
}
inline Geo box(float w, float h, float d) {
  Geo g;
  float x = w / 2, y = h / 2, z = d / 2;
  V3 P[8] = {{-x, -y, -z}, {x, -y, -z}, {x, y, -z}, {-x, y, -z}, {-x, -y, z}, {x, -y, z}, {x, y, z}, {-x, y, z}};
  auto F = [&](int a, int b, int c, int d, V3 n) { quad(g, P[a], P[b], P[c], P[d], n, n, n, n); };
  F(4, 5, 6, 7, {0, 0, 1}); F(1, 0, 3, 2, {0, 0, -1}); F(5, 1, 2, 6, {1, 0, 0});
  F(0, 4, 7, 3, {-1, 0, 0}); F(7, 6, 2, 3, {0, 1, 0}); F(0, 1, 5, 4, {0, -1, 0});
  fixwind(g);
  return g;
}
inline Geo sphere(float r, int ws = 14, int hs = 10) {
  Geo g;
  auto P = [&](int ix, int iy) {
    float u = (float)ix / ws, vv = (float)iy / hs, ph = u * 2 * PI, th = vv * PI;
    return V3{-r * std::cos(ph) * std::sin(th), r * std::cos(th), r * std::sin(ph) * std::sin(th)};
  };
  for (int iy = 0; iy < hs; iy++)
    for (int ix = 0; ix < ws; ix++) {
      V3 a = P(ix + 1, iy), b = P(ix, iy), c = P(ix, iy + 1), d = P(ix + 1, iy + 1);
      if (iy != 0) g.push_back({{a, b, d}, {norm(a), norm(b), norm(d)}});
      if (iy != hs - 1) g.push_back({{b, c, d}, {norm(b), norm(c), norm(d)}});
    }
  fixwind(g);
  return g;
}
inline Geo cylinder(float rt, float rb, float h, int rs = 10) {
  Geo g;
  float slope = (rb - rt) / h;
  for (int x = 0; x < rs; x++) {
    float t0 = (float)x / rs * 2 * PI, t1 = (float)(x + 1) / rs * 2 * PI;
    V3 n0 = norm({std::sin(t0), slope, std::cos(t0)}), n1 = norm({std::sin(t1), slope, std::cos(t1)});
    V3 a{rt * std::sin(t0), h / 2, rt * std::cos(t0)}, b{rb * std::sin(t0), -h / 2, rb * std::cos(t0)},
        c{rb * std::sin(t1), -h / 2, rb * std::cos(t1)}, d{rt * std::sin(t1), h / 2, rt * std::cos(t1)};
    quad(g, a, b, c, d, n0, n0, n1, n1);
    if (rt > 0) g.push_back({{{0, h / 2, 0}, a, d}, {{0, 1, 0}, {0, 1, 0}, {0, 1, 0}}});
    if (rb > 0) g.push_back({{{0, -h / 2, 0}, c, b}, {{0, -1, 0}, {0, -1, 0}, {0, -1, 0}}});
  }
  fixwind(g);
  return g;
}
inline Geo ico(float r) {  // detail 0, flat faces (like three's non-indexed polyhedron)
  float t = (1 + std::sqrt(5.f)) / 2;
  V3 P[12] = {{-1, t, 0}, {1, t, 0}, {-1, -t, 0}, {1, -t, 0}, {0, -1, t}, {0, 1, t},
              {0, -1, -t}, {0, 1, -t}, {t, 0, -1}, {t, 0, 1}, {-t, 0, -1}, {-t, 0, 1}};
  int I[60] = {0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8,
               3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1};
  Geo g;
  for (int i = 0; i < 60; i += 3) {
    V3 a = norm(P[I[i]]) * r, b = norm(P[I[i + 1]]) * r, c = norm(P[I[i + 2]]) * r;
    V3 n = norm(a + b + c);
    g.push_back({{a, b, c}, {n, n, n}});
  }
  fixwind(g);
  return g;
}
inline Geo plane(float w, float h) {  // XY plane facing +z (three's PlaneGeometry)
  Geo g;
  V3 n{0, 0, 1};
  quad(g, {-w / 2, -h / 2, 0}, {w / 2, -h / 2, 0}, {w / 2, h / 2, 0}, {-w / 2, h / 2, 0}, n, n, n, n);
  fixwind(g);
  return g;
}
inline Geo torus(float R, float tube, float arc = 2 * PI, int rs = 6, int ts = 18) {
  Geo g;
  auto P = [&](int j, int i, V3& n) {
    float u = (float)i / ts * arc, vv = (float)j / rs * 2 * PI;
    V3 p{(R + tube * std::cos(vv)) * std::cos(u), (R + tube * std::cos(vv)) * std::sin(u), tube * std::sin(vv)};
    n = norm(p - V3{R * std::cos(u), R * std::sin(u), 0});
    return p;
  };
  for (int j = 0; j < rs; j++)
    for (int i = 0; i < ts; i++) {
      V3 na, nb, nc, nd;
      V3 a = P(j, i, na), b = P(j + 1, i, nb), c = P(j + 1, i + 1, nc), d = P(j, i + 1, nd);
      quad(g, a, b, c, d, na, nb, nc, nd);
    }
  fixwind(g);
  return g;
}

// ---------- scene graph ----------
struct Mat { V3 col{0.5f, 0.5f, 0.5f}; float a = 1; V3 em{}; bool ds = false; };
struct Opt { float a = -1; const char* e = nullptr; float ei = 1; bool ds = false; };
struct World;
struct Node;
struct Grow { Node* m; V3 base; float t0, t1; };
struct Item { Node* m = nullptr; float x = 0, y = 0, z = 0, a = 0, r = 0, sp = 0, t0 = 0, t1 = 0, k = 0; };
struct Person { Node *root = nullptr, *head = nullptr, *armL = nullptr, *armR = nullptr, *legL = nullptr, *legR = nullptr, *torso = nullptr; };
// jointed character (mannequin): every joint is a node you can rotate; rot.x < 0 swings a limb forward
struct Rig {
  Node *root = nullptr, *hips = nullptr, *chest = nullptr, *neck = nullptr, *head = nullptr;
  Node *shL = nullptr, *elL = nullptr, *handL = nullptr, *shR = nullptr, *elR = nullptr, *handR = nullptr;
  Node *hipL = nullptr, *kneeL = nullptr, *footL = nullptr, *hipR = nullptr, *kneeR = nullptr, *footR = nullptr;
  float hipY = 0.93f;
};

struct Node {
  World* w = nullptr;
  V3 pos, rot, scl{1, 1, 1};
  bool visible = true, useR = false;
  M4 R;                    // used instead of rot when useR (billboards)
  const Geo* geo = nullptr;
  Mat mat;
  std::vector<Node*> kids;
  // userData (shot state used by anim)
  std::vector<Grow> grow;
  std::map<std::string, Node*> ud;
  std::map<std::string, std::vector<Item>> list;
  std::map<std::string, Person> people;
  std::map<std::string, Rig> rigs;
  std::map<std::string, float> num;
  M4 local() const {
    M4 T; T.at(0, 3) = pos.x; T.at(1, 3) = pos.y; T.at(2, 3) = pos.z;
    M4 S; S.at(0, 0) = scl.x; S.at(1, 1) = scl.y; S.at(2, 2) = scl.z;
    return T * (useR ? R : euler(rot)) * S;
  }
};

struct Cam { V3 p, l; float fov = 50; V3 up{0, 1, 0}; };
using CamFn = std::function<Cam(float lt, float u)>;
struct Shot;
struct Renderer;
using AnimFn = std::function<void(Node* g, float lt, float u, const Cam& cam)>;
using DrawFn = std::function<void(Renderer& r, Shot& sh, float lt, float u)>;
struct Shot {
  std::string id;
  std::function<void(Node*)> build;
  CamFn cam;
  AnimFn anim;
  DrawFn draw;        // custom frame (split screens); replaces the default single-camera render
  CamFn camA, camB;   // split-screen cameras for draw
  Node* g = nullptr;
  float s = 0, e = 0;
  std::string cap, sub;
};

struct World {
  std::deque<Node> nodes;
  std::map<std::string, Geo> geos;
  const Geo* get(const std::string& k, const std::function<Geo()>& mk) {
    auto it = geos.find(k);
    if (it != geos.end()) return &it->second;
    return &(geos[k] = mk());
  }
  Node* make(Node* parent) {
    nodes.emplace_back();
    Node* n = &nodes.back();
    n->w = this;
    if (parent) parent->kids.push_back(n);
    return n;
  }
};

// ---------- scene helpers (same names and arguments as the three.js blockout) ----------
inline thread_local int64_t g_seed = 7;
inline float rng() { g_seed = (g_seed * 16807) % 2147483647; return (float)((double)g_seed / 2147483647.0); }
inline Mat mat(const char* c, Opt o) {
  Mat m; m.col = hex(c);
  if (o.a >= 0) m.a = o.a;
  if (o.e) m.em = hex(o.e) * o.ei;
  m.ds = o.ds;
  return m;
}
inline Node* Group(Node* parent, A3 p = {0, 0, 0}, A3 rot = {0, 0, 0}) {
  Node* n = parent->w->make(parent); n->pos = v(p); n->rot = v(rot); return n;
}
inline Node* mesh(Node* g, const Geo* geo, const char* c, A3 p, A3 rot, A3 sc, Opt o) {
  Node* n = g->w->make(g);
  n->geo = geo; n->mat = mat(c, o); n->pos = v(p); n->rot = v(rot); n->scl = v(sc);
  return n;
}
inline std::string key(const char* k, std::initializer_list<float> a) {
  std::string s = k; char b[32];
  for (float x : a) { std::snprintf(b, sizeof b, ":%.5g", x); s += b; }
  return s;
}
inline Node* B(Node* g, float w, float h, float d, const char* c, A3 p = {0, 0, 0}, A3 rot = {0, 0, 0}, Opt o = {}) {
  return mesh(g, g->w->get(key("box", {w, h, d}), [=] { return box(w, h, d); }), c, p, rot, {1, 1, 1}, o);
}
inline Node* S(Node* g, float r, const char* c, A3 p = {0, 0, 0}, A3 sc = {1, 1, 1}, Opt o = {}) {
  return mesh(g, g->w->get(key("sph", {r}), [=] { return sphere(r); }), c, p, {0, 0, 0}, sc, o);
}
inline Node* C(Node* g, float rt, float rb, float h, const char* c, A3 p = {0, 0, 0}, A3 rot = {0, 0, 0}, Opt o = {}) {
  return mesh(g, g->w->get(key("cyl", {rt, rb, h}), [=] { return cylinder(rt, rb, h); }), c, p, rot, {1, 1, 1}, o);
}
inline Node* P(Node* g, float w, float d, const char* c, A3 p = {0, 0, 0}, A3 rot = {-PI / 2, 0, 0}, Opt o = {}) {
  return mesh(g, g->w->get(key("plane", {w, d}), [=] { return plane(w, d); }), c, p, rot, {1, 1, 1}, o);
}
inline Node* I(Node* g, float r, const char* c, A3 p = {0, 0, 0}, A3 sc = {1, 1, 1}, Opt o = {}) {
  return mesh(g, g->w->get(key("ico", {r}), [=] { return ico(r); }), c, p, {0, 0, 0}, sc, o);
}
inline Node* T(Node* g, float R, float tube, float arc, const char* c, A3 p = {0, 0, 0}, A3 rot = {0, 0, 0}, Opt o = {}) {
  return mesh(g, g->w->get(key("torus", {R, tube, arc}), [=] { return torus(R, tube, arc); }), c, p, rot, {1, 1, 1}, o);
}

// easing and helpers (same as the three.js blockout)
inline float clamp(float x, float a = 0, float b = 1) { return std::min(b, std::max(a, x)); }
inline float E(float u) { return u < 0.5f ? 4 * u * u * u : 1 - std::pow(-2 * u + 2, 3.f) / 2; }
inline float EO(float u) { return 1 - std::pow(1 - clamp(u), 3.f); }
inline A3 L(A3 a, A3 b, float k) { return {a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k}; }
inline CamFn CAM(A3 p0, A3 p1, A3 l0, A3 l1, float fov, A3 up = {0, 1, 0}, bool ease = true) {
  return [=](float, float u) { float k = ease ? E(u) : u; return Cam{v(L(p0, p1, k)), v(L(l0, l1, k)), fov, v(up)}; };
}
inline Node* mossOn(Node* g, Node* m, float t0, float t1) {
  g->grow.push_back({m, m->scl, t0, t1}); m->visible = false; return m;
}
inline void grow(Node* g, float lt) {
  for (auto& it : g->grow) {
    float s = clamp((lt - it.t0) / std::max(0.001f, it.t1 - it.t0));
    it.m->visible = s > 0;
    float e = std::max(0.001f, EO(s));
    it.m->scl = it.base * e;
  }
}

// ---------- jointed characters ----------
// rig(g, pos, look): a 1.78 m mannequin (scaled by look.h) with real joints: neck, shoulders, elbows, wrists, hips,
// knees, ankles. A nose and a jaw show where the face points; joint balls show the pose. Feet at pos, faces +z
// (look.ry turns it). Pose it every frame with the helpers below (they reset first, then add up).
struct Look {
  const char *top = "#6b7078", *legs = "#44484e", *skin = "#a7aaa5", *joint = "#2f3236", *shoe = "#2a2c2f";
  float h = 1.78f, ry = 0, wide = 1;   // height in metres, facing (radians), build
  bool coat = false, pack = false, hood = false, cap = false;
  const char* packCol = "#3d4a3a";
};
inline Rig rig(Node* g, A3 p, Look o = {}) {
  Rig r; float k = o.h / 1.78f, w = o.wide;
  r.root = Group(g, p, {0, o.ry, 0}); r.root->scl = {k, k, k};
  r.hips = Group(r.root, {0, r.hipY, 0});
  B(r.hips, 0.34f * w, 0.18f, 0.21f, o.legs, {0, 0, 0});
  r.chest = Group(r.hips, {0, 0.08f, 0});
  B(r.chest, 0.30f * w, 0.22f, 0.19f, o.top, {0, 0.1f, 0});                 // waist
  B(r.chest, 0.42f * w, 0.30f, 0.23f, o.top, {0, 0.34f, 0});                // ribcage / shoulders
  if (o.coat) B(r.chest, 0.44f * w, 0.36f, 0.25f, o.top, {0, -0.12f, 0});  // coat skirt over the hips
  if (o.pack) B(r.chest, 0.32f, 0.44f, 0.18f, o.packCol, {0, 0.26f, -0.21f});
  r.neck = Group(r.chest, {0, 0.5f, 0});
  C(r.neck, 0.05f, 0.06f, 0.1f, o.skin, {0, 0.03f, 0});
  S(r.neck, 0.05f, o.joint, {0, 0, 0});
  r.head = Group(r.neck, {0, 0.07f, 0});
  S(r.head, 0.11f, o.skin, {0, 0.11f, 0}, {0.9f, 1.15f, 1.0f});
  B(r.head, 0.035f, 0.05f, 0.05f, o.skin, {0, 0.09f, 0.11f});              // nose: shows where he looks
  B(r.head, 0.13f, 0.04f, 0.09f, o.skin, {0, 0.0f, 0.05f});                // jaw
  B(r.head, 0.06f, 0.02f, 0.01f, o.joint, {-0.045f, 0.135f, 0.1f}); B(r.head, 0.06f, 0.02f, 0.01f, o.joint, {0.045f, 0.135f, 0.1f});  // brows/eyes
  if (o.hood) S(r.head, 0.135f, o.top, {0, 0.13f, -0.025f}, {0.95f, 1.1f, 1.0f});
  if (o.cap) C(r.head, 0.12f, 0.12f, 0.06f, o.top, {0, 0.2f, 0});
  for (int sd = -1; sd <= 1; sd += 2) {
    Node* sh = Group(r.chest, {0.23f * w * sd, 0.45f, 0});
    S(sh, 0.065f, o.joint);
    B(sh, 0.1f, 0.3f, 0.11f, o.top, {0, -0.15f, 0});
    Node* el = Group(sh, {0, -0.3f, 0}); S(el, 0.05f, o.joint);
    B(el, 0.085f, 0.27f, 0.09f, o.top, {0, -0.135f, 0});
    Node* hd = Group(el, {0, -0.28f, 0}); S(hd, 0.035f, o.joint);
    B(hd, 0.075f, 0.11f, 0.04f, o.skin, {0, -0.06f, 0});
    Node* hp = Group(r.hips, {0.1f * w * sd, -0.04f, 0}); S(hp, 0.075f, o.joint);
    B(hp, 0.15f, 0.42f, 0.16f, o.legs, {0, -0.21f, 0});
    Node* kn = Group(hp, {0, -0.43f, 0}); S(kn, 0.06f, o.joint);
    B(kn, 0.12f, 0.42f, 0.13f, o.legs, {0, -0.21f, 0});
    Node* ft = Group(kn, {0, -0.43f, 0}); S(ft, 0.045f, o.joint);
    B(ft, 0.11f, 0.07f, 0.26f, o.shoe, {0, -0.01f, 0.06f});
    if (sd < 0) { r.shL = sh; r.elL = el; r.handL = hd; r.hipL = hp; r.kneeL = kn; r.footL = ft; }
    else { r.shR = sh; r.elR = el; r.handR = hd; r.hipR = hp; r.kneeR = kn; r.footR = ft; }
  }
  return r;
}
// pose helpers: call pose(r) first each frame, then any mix of the others
inline void pose(Rig& r) {
  for (Node* n : {r.hips, r.chest, r.neck, r.head, r.shL, r.elL, r.handL, r.shR, r.elR, r.handR,
                  r.hipL, r.kneeL, r.footL, r.hipR, r.kneeR, r.footR}) n->rot = {0, 0, 0};
  r.hips->pos = {0, r.hipY, 0};
  r.shL->rot.z = -0.08f; r.shR->rot.z = 0.08f; r.elL->rot.x = r.elR->rot.x = -0.15f;   // relaxed arms
}
// walk cycle: t in seconds, pace = steps per second (1.8 walk, 2.8 run), amt 0..1 blends from standing
inline void walk(Rig& r, float t, float pace = 1.8f, float amt = 1, bool run = false) {
  float ph = t * pace * PI, s = std::sin(ph), c = std::cos(ph), A = run ? 0.75f : 0.45f;
  r.hipL->rot.x += -s * A * amt; r.hipR->rot.x += s * A * amt;
  r.kneeL->rot.x += std::max(0.f, c) * (run ? 1.3f : 0.7f) * amt; r.kneeR->rot.x += std::max(0.f, -c) * (run ? 1.3f : 0.7f) * amt;
  r.footL->rot.x += -0.2f * s * amt; r.footR->rot.x += 0.2f * s * amt;
  r.shL->rot.x += s * A * 0.8f * amt; r.shR->rot.x += -s * A * 0.8f * amt;
  r.elL->rot.x += (run ? -1.2f : -0.3f) * amt; r.elR->rot.x += (run ? -1.2f : -0.3f) * amt;
  r.hips->pos.y -= std::fabs(c) * (run ? 0.06f : 0.03f) * amt;
  r.hips->rot.y += s * 0.08f * amt; r.chest->rot.y -= s * 0.12f * amt;
  if (run) r.chest->rot.x += 0.25f * amt;
}
// the Turned: dragging lurch, head lolled, arms half raised
inline void shamble(Rig& r, float t, float pace = 1.1f, float amt = 1) {
  walk(r, t, pace, 0.6f * amt);
  float s = std::sin(t * pace * PI);
  r.chest->rot.x += 0.35f * amt; r.chest->rot.z += 0.12f * s * amt;
  r.head->rot.z += 0.35f * amt; r.head->rot.x += -0.2f * amt;
  r.shL->rot.x += -1.3f * amt; r.shR->rot.x += -0.9f * amt + 0.2f * s * amt;
  r.elL->rot.x += -0.3f * amt; r.kneeR->rot.x += 0.25f * amt;
}
// cough: k 0..1 how hard (hunch + hand to the mouth)
inline void cough(Rig& r, float k) {
  r.chest->rot.x += 0.45f * k; r.head->rot.x += 0.25f * k;
  r.shR->rot.x += -2.0f * k; r.shR->rot.z += -0.35f * k; r.elR->rot.x += -1.9f * k;
  r.hips->pos.y -= 0.03f * k;
}
// crouch: k 0..1 (knees bend, hips drop, back leans)
inline void crouch(Rig& r, float k) {
  r.hipL->rot.x += -1.2f * k; r.hipR->rot.x += -1.2f * k; r.kneeL->rot.x += 2.0f * k; r.kneeR->rot.x += 2.0f * k;
  r.footL->rot.x += -0.8f * k; r.footR->rot.x += -0.8f * k;
  r.hips->pos.y -= 0.42f * k; r.chest->rot.x += 0.5f * k;
}
// reach forward with one arm (side -1 left, +1 right), k 0..1, up = extra raise (radians)
inline void reach(Rig& r, int side, float k, float up = 0) {
  Node *sh = side < 0 ? r.shL : r.shR, *el = side < 0 ? r.elL : r.elR;
  sh->rot.x += (-1.4f - up) * k; el->rot.x += 0.12f * k;
}
// turn the head (yaw > 0 looks to his left) and nod (pitch > 0 looks down)
inline void lookTo(Rig& r, float yaw, float pitch = 0) { r.neck->rot.y += yaw * 0.4f; r.head->rot.y += yaw * 0.6f; r.head->rot.x += pitch; }
// breathe while standing still
inline void idle(Rig& r, float t) { r.chest->rot.x += 0.02f * std::sin(t * 1.6f); r.shL->rot.z += -0.02f * std::sin(t * 1.6f); r.shR->rot.z += 0.02f * std::sin(t * 1.6f); }

// ---------- renderer ----------
struct Light {
  V3 sky = hex("#d5dde6") * 1.5f, ground = hex("#30343a") * 1.5f;
  V3 key = hex("#eef3f8") * 2.0f, dir = norm({-8, 14, 10});
};
struct Renderer {
  int W, H, SS;                 // output size, supersampling
  int FW, FH;                   // framebuffer = W*SS x H*SS
  std::vector<V3> col;          // sRGB (three.js shades in linear, encodes, then applies fog and blends)
  std::vector<float> z;
  V3 bg = enc3(hex("#2b3036")), fog = enc3(hex("#2b3036"));
  float fogNear = 70, fogFar = 300, znear = 0.02f, zfar = 2000;
  Light light;
  Renderer(int w, int h, int ss) : W(w), H(h), SS(ss), FW(w * ss), FH(h * ss), col(FW * FH), z(FW * FH) {}
  void clear() { std::fill(col.begin(), col.end(), bg); std::fill(z.begin(), z.end(), 1e30f); }

  struct CV { float x, y, z, w; V3 c; float d; };  // clip-space vertex + lit colour + view depth
  struct Ctx { float vx, vy, vw, vh; int sx0, sy0, sx1, sy1; bool blend; float a; };

  V3 shade(V3 n, const Mat& m) const {
    float k = 0.5f * n.y + 0.5f;
    V3 hemi = light.ground * (1 - k) + light.sky * k;
    float nl = std::max(0.f, dot(n, light.dir));
    return mul(m.col, hemi + light.key * nl) * (1 / PI) + m.em;
  }

  void raster(const CV& A, const CV& Bv, const CV& Cv, const Ctx& cx) {
    auto scr = [&](const CV& p, float& sx, float& sy) {
      sx = cx.vx + (p.x / p.w * 0.5f + 0.5f) * cx.vw;
      sy = cx.vy + (1 - (p.y / p.w * 0.5f + 0.5f)) * cx.vh;
    };
    float x0, y0, x1, y1, x2, y2;
    scr(A, x0, y0); scr(Bv, x1, y1); scr(Cv, x2, y2);
    float area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
    if (std::fabs(area) < 1e-9f) return;
    int bx0 = std::max(cx.sx0, (int)std::floor(std::min({x0, x1, x2}))), bx1 = std::min(cx.sx1 - 1, (int)std::ceil(std::max({x0, x1, x2})));
    int by0 = std::max(cx.sy0, (int)std::floor(std::min({y0, y1, y2}))), by1 = std::min(cx.sy1 - 1, (int)std::ceil(std::max({y0, y1, y2})));
    if (bx0 > bx1 || by0 > by1) return;
    float iw0 = 1 / A.w, iw1 = 1 / Bv.w, iw2 = 1 / Cv.w;
    float ia = 1 / area;
    for (int y = by0; y <= by1; y++) {
      float py = y + 0.5f;
      for (int x = bx0; x <= bx1; x++) {
        float px = x + 0.5f;
        float w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) * ia;
        float w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) * ia;
        float w2 = 1 - w0 - w1;
        if (w0 < 0 || w1 < 0 || w2 < 0) continue;
        float q = w0 * iw0 + w1 * iw1 + w2 * iw2, iq = 1 / q;
        if (iq > zfar) continue;
        float zz = -q;  // depth test on 1/w (linear in screen space, no z-fighting for thin gaps at distance)
        int i = y * FW + x;
        if (zz >= z[i]) continue;
        float b0 = w0 * iw0 * iq, b1 = w1 * iw1 * iq, b2 = w2 * iw2 * iq;
        V3 c = enc3(A.c * b0 + Bv.c * b1 + Cv.c * b2);
        float d = A.d * b0 + Bv.d * b1 + Cv.d * b2;
        float f = clamp((d - fogNear) / (fogFar - fogNear));
        c = c * (1 - f) + fog * f;
        if (cx.blend) col[i] = c * cx.a + col[i] * (1 - cx.a);
        else { col[i] = c; z[i] = zz; }
      }
    }
  }

  struct Draw { const Node* n; M4 M; float depth; };
  void collect(const Node* n, const M4& parent, std::vector<Draw>& out, const M4& V) {
    if (!n->visible) return;
    M4 M = parent * n->local();
    if (n->geo) {
      V3 c = xf(V, {M.at(0, 3), M.at(1, 3), M.at(2, 3)});
      out.push_back({n, M, -c.z});
    }
    for (auto* k : n->kids) collect(k, M, out, V);
  }

  static M4 view(const Cam& c, M4* rotOut = nullptr) {
    V3 zz = c.p - c.l;
    if (dot(zz, zz) < 1e-12f) zz = {0, 0, 1};
    zz = norm(zz);
    V3 xx = cross(c.up, zz);
    if (dot(xx, xx) < 1e-12f) {  // up parallel to view: nudge like three.js
      V3 z2 = zz; if (std::fabs(c.up.z) == 1) z2.x += 1e-4f; else z2.z += 1e-4f;
      zz = norm(z2); xx = cross(c.up, zz);
    }
    xx = norm(xx);
    V3 yy = cross(zz, xx);
    M4 Rm;
    Rm.at(0, 0) = xx.x; Rm.at(0, 1) = yy.x; Rm.at(0, 2) = zz.x;
    Rm.at(1, 0) = xx.y; Rm.at(1, 1) = yy.y; Rm.at(1, 2) = zz.y;
    Rm.at(2, 0) = xx.z; Rm.at(2, 1) = yy.z; Rm.at(2, 2) = zz.z;
    if (rotOut) *rotOut = Rm;
    M4 Vm;
    Vm.at(0, 0) = xx.x; Vm.at(0, 1) = xx.y; Vm.at(0, 2) = xx.z; Vm.at(0, 3) = -dot(xx, c.p);
    Vm.at(1, 0) = yy.x; Vm.at(1, 1) = yy.y; Vm.at(1, 2) = yy.z; Vm.at(1, 3) = -dot(yy, c.p);
    Vm.at(2, 0) = zz.x; Vm.at(2, 1) = zz.y; Vm.at(2, 2) = zz.z; Vm.at(2, 3) = -dot(zz, c.p);
    return Vm;
  }
  static M4 camRot(const Cam& c) { M4 R; view(c, &R); return R; }

  // draw `root` with camera c into viewport (vx,vy,vw,vh) clipped to scissor (sx,sy,sw,sh); output-pixel units
  void render(const Node* root, const Cam& c, float aspect, float vx, float vy, float vw, float vh,
              float sx, float sy, float sw, float sh) {
    M4 V = view(c);
    float f = 1 / std::tan(c.fov * PI / 360);
    M4 Pm;
    Pm.at(0, 0) = f / aspect; Pm.at(1, 1) = f;
    Pm.at(2, 2) = -(zfar + znear) / (zfar - znear); Pm.at(2, 3) = -2 * zfar * znear / (zfar - znear);
    Pm.at(3, 2) = -1; Pm.at(3, 3) = 0;
    std::vector<Draw> ds;
    M4 I0;
    collect(root, I0, ds, V);
    Ctx cx{vx * SS, vy * SS, vw * SS, vh * SS,
           std::max(0, (int)std::lround(sx * SS)), std::max(0, (int)std::lround(sy * SS)),
           std::min(FW, (int)std::lround((sx + sw) * SS)), std::min(FH, (int)std::lround((sy + sh) * SS)), false, 1};
    std::vector<Draw> op, tr;
    for (auto& d : ds) (d.n->mat.a < 1 ? tr : op).push_back(d);
    std::sort(tr.begin(), tr.end(), [](const Draw& a, const Draw& b) { return a.depth > b.depth; });
    for (auto& d : op) drawMesh(d, V, Pm, c.p, cx);
    for (auto& d : tr) { cx.blend = true; cx.a = d.n->mat.a; drawMesh(d, V, Pm, c.p, cx); }
  }

  void drawMesh(const Draw& d, const M4& V, const M4& Pm, V3 eye, const Ctx& cx) {
    const Mat& m = d.n->mat;
    const NM N = nmat(d.M);
    for (const Tri& t : *d.n->geo) {
      V3 pw[3], nw[3];
      for (int k = 0; k < 3; k++) { pw[k] = xf(d.M, t.p[k]); nw[k] = xn(N, t.n[k]); }
      V3 fn = cross(pw[1] - pw[0], pw[2] - pw[0]);
      bool back = dot(fn, eye - pw[0]) < 0;
      if (back && !m.ds) continue;
      CV cv[3];
      for (int k = 0; k < 3; k++) {
        V3 pv = xf(V, pw[k]);
        V3 n = back ? nw[k] * -1 : nw[k];
        cv[k] = {Pm.at(0, 0) * pv.x, Pm.at(1, 1) * pv.y, Pm.at(2, 2) * pv.z + Pm.at(2, 3), -pv.z, shade(n, m), -pv.z};
      }
      // clip against the near plane (w > znear)
      CV poly[4]; int np = 0;
      for (int k = 0; k < 3; k++) {
        const CV &a = cv[k], &b = cv[(k + 1) % 3];
        bool ia = a.w > znear, ib = b.w > znear;
        if (ia) poly[np++] = a;
        if (ia != ib) {
          float s = (znear - a.w) / (b.w - a.w);
          poly[np++] = {a.x + (b.x - a.x) * s, a.y + (b.y - a.y) * s, a.z + (b.z - a.z) * s, znear,
                        a.c + (b.c - a.c) * s, a.d + (b.d - a.d) * s};
        }
      }
      for (int k = 1; k + 1 < np; k++) raster(poly[0], poly[k], poly[k + 1], cx);
    }
  }

  void frame(std::vector<uint8_t>& out) const {  // box-downsample to W x H sRGB
    out.resize((size_t)W * H * 3);
    float inv = 1.f / (SS * SS);
    for (int y = 0; y < H; y++)
      for (int x = 0; x < W; x++) {
        V3 s{};
        for (int j = 0; j < SS; j++)
          for (int i = 0; i < SS; i++) s = s + col[(y * SS + j) * FW + x * SS + i];
        s = s * inv;
        uint8_t* o = &out[((size_t)y * W + x) * 3];
        o[0] = byte(s.x); o[1] = byte(s.y); o[2] = byte(s.z);
      }
  }
};

// billboard: face the camera like `m.quaternion.copy(camera.quaternion)`
inline void faceCam(Node* m, const Cam& c) { m->useR = true; m->R = Renderer::camRot(c); }

// ---------- shots and the run loop ----------
inline std::vector<Shot>& registry() { static std::vector<Shot> r; return r; }
inline void def(const std::string& id, std::function<void(Node*)> build, CamFn cam, AnimFn anim = nullptr) {
  Shot s; s.id = id; s.build = build; s.cam = cam; s.anim = anim; registry().push_back(s);
}
// split screens show no timeline caption; capL/capR label each half (like the three.js split shots)
inline std::map<std::string, std::pair<std::string, std::string>>& splitCaps() { static std::map<std::string, std::pair<std::string, std::string>> m; return m; }
inline void defSplit(const std::string& id, std::function<void(Node*)> build, CamFn camA, CamFn camB, DrawFn draw,
                     const std::string& capL = "", const std::string& capR = "") {
  splitCaps()[id] = {capL, capR};
  Shot s; s.id = id; s.build = build; s.camA = camA; s.camB = camB; s.draw = draw; registry().push_back(s);
}

struct TL { std::string id, cap, sub; float s, e; };
inline std::vector<TL> readTimeline(const std::string& path) {  // tiny parser for [{"id","s","e","cap","sub"}]
  std::ifstream f(path);
  std::stringstream ss; ss << f.rdbuf();
  std::string j = ss.str();
  std::vector<TL> out;
  size_t i = 0;
  auto str = [&](size_t& k) {
    std::string r; k++;
    while (k < j.size() && j[k] != '"') { if (j[k] == '\\' && k + 1 < j.size()) { k++; r += j[k] == 'n' ? '\n' : j[k]; } else r += j[k]; k++; }
    k++; return r;
  };
  while ((i = j.find('{', i)) != std::string::npos) {
    TL t{}; size_t end = j.find('}', i);
    size_t k = i + 1;
    while (k < end) {
      if (j[k] == '"') {
        std::string name = str(k);
        k = j.find(':', k) + 1;
        while (j[k] == ' ') k++;
        if (j[k] == '"') { std::string val = str(k); if (name == "id") t.id = val; else if (name == "cap") t.cap = val; else if (name == "sub") t.sub = val; }
        else { float x = std::strtof(&j[k], nullptr); if (name == "s") t.s = x; else if (name == "e") t.e = x; }
        end = j.find('}', k);
      } else k++;
    }
    out.push_back(t); i = end + 1;
  }
  return out;
}

struct Run {
  World w;
  Node* root;
  std::vector<Shot> shots;
  explicit Run(const std::vector<TL>& tl) {
    root = w.make(nullptr);
    std::map<std::string, Shot> byId;
    for (auto& s : registry()) byId[s.id] = s;
    for (auto& t : tl) {
      auto it = byId.find(t.id);
      if (it == byId.end()) { std::fprintf(stderr, "no shot %s\n", t.id.c_str()); std::exit(1); }
      Shot s = it->second;
      s.g = w.make(root); s.g->visible = false;
      g_seed = 7 + std::atoi(t.id.c_str()) * 31;
      s.build(s.g);
      s.s = t.s; s.e = t.e; s.cap = t.cap; s.sub = t.sub;
      shots.push_back(s);
    }
  }
  int active(float t) const {
    for (size_t i = 0; i < shots.size(); i++) if (t >= shots[i].s && t < shots[i].e) return (int)i;
    return (int)shots.size() - 1;
  }
  void seek(Renderer& r, float t) {
    int i = active(t);
    Shot& sh = shots[i];
    float dur = sh.e - sh.s, lt = t - sh.s, u = clamp(lt / dur);
    r.clear();
    if (sh.draw) { sh.draw(r, sh, lt, u); return; }
    Cam c = sh.cam(lt, u);
    if (sh.anim) sh.anim(sh.g, lt, u, c);
    grow(sh.g, lt);
    sh.g->visible = true;
    r.render(sh.g, c, (float)r.W / r.H, 0, 0, r.W, r.H, 0, 0, r.W, r.H);
    sh.g->visible = false;
  }
};

// split-screen helper for DrawFn: render shot group with camera c in a viewport
inline void view(Renderer& r, Shot& sh, const Cam& c, float aspect, float vx, float vw, float sx, float sw) {
  sh.g->visible = true;
  r.render(sh.g, c, aspect, vx, 0, vw, r.H, sx, 0, sw, r.H);
  sh.g->visible = false;
}

inline std::string assTime(float t) {
  int cs = (int)std::lround(t * 100); char b[32];
  std::snprintf(b, sizeof b, "%d:%02d:%02d.%02d", cs / 360000, cs / 6000 % 60, cs / 100 % 60, cs % 100);
  return b;
}
inline std::string upper(std::string c) { for (auto& ch : c) ch = (char)std::toupper((unsigned char)ch); return c; }
inline void writeAss(const std::vector<TL>& tl, int W, int H, const std::string& path) {
  // same look as the three.js blockout: orange caption box at the top, dark subtitle box at the bottom
  float cs = W / 540.f * 1.3f;  // ASS font size is the line height; CSS px are the em box
  int top = (int)(H * 0.09), half = W / 2;
  std::ofstream f(path);
  f << "[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nPlayResX: " << W << "\nPlayResY: " << H << "\n\n[V4+ Styles]\n"
    << "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
    << "Style: Cap,Arial," << (int)(34 * cs) << ",&H00111111,&H00111111,&H00356BFF,&H00356BFF,-1,0,0,0,100,100,0,0,3," << (int)(6 * cs) << ",0,8,20,20," << top << ",1\n"
    << "Style: Half,Arial," << (int)(26 * cs) << ",&H00111111,&H00111111,&H00356BFF,&H00356BFF,-1,0,0,0,100,100,0,0,3," << (int)(5 * cs) << ",0,8,10,10," << top << ",1\n"
    << "Style: Sub,Arial," << (int)(25 * cs * 0.85f) << ",&H00F2F2F2,&H00F2F2F2,&H60000000,&H60000000,0,0,0,0,100,100,0,0,3," << (int)(5 * cs) << ",0,2,30,30," << (int)(H * 0.08) << ",1\n\n"
    << "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n";
  auto& sc = splitCaps();
  for (auto& t : tl) {
    std::string a = assTime(t.s), b = assTime(t.e);
    auto it = sc.find(t.id);
    if (it != sc.end()) {
      if (!it->second.first.empty()) f << "Dialogue: 0," << a << "," << b << ",Half,,0," << W - half << ",0,," << upper(it->second.first) << "\n";
      if (!it->second.second.empty()) f << "Dialogue: 0," << a << "," << b << ",Half,," << half << ",0,0,," << upper(it->second.second) << "\n";
    } else if (!t.cap.empty()) f << "Dialogue: 0," << a << "," << b << ",Cap,,0,0,0,," << upper(t.cap) << "\n";
    if (!t.sub.empty()) f << "Dialogue: 0," << a << "," << b << ",Sub,,0,0,0,," << t.sub << "\n";
  }
}

// usage: ./scene [--w 540 --h 960 --fps 16 --ss 2 --threads N --timeline timeline.json --out blockout.mp4
//                 --no-captions --from 0 --to DUR --stills 1.2,4.5]
inline int blk_main(int argc, char** argv) {
  std::map<std::string, std::string> a;
  for (int i = 1; i < argc; i++) {
    std::string k = argv[i];
    if (k.rfind("--", 0) == 0) { if (i + 1 < argc && std::string(argv[i + 1]).rfind("--", 0) != 0) a[k.substr(2)] = argv[++i]; else a[k.substr(2)] = "1"; }
  }
  auto get = [&](const char* k, const char* d) { auto it = a.find(k); return it == a.end() ? std::string(d) : it->second; };
  int W = std::stoi(get("w", "540")), H = std::stoi(get("h", "960")), fps = std::stoi(get("fps", "16")), ss = std::stoi(get("ss", "2"));
  int nth = std::stoi(get("threads", std::to_string(std::max(1u, std::thread::hardware_concurrency())).c_str()));
  std::string out = get("out", "blockout.mp4"), tlp = get("timeline", "timeline.json");
  auto tl = readTimeline(tlp);
  if (tl.empty()) { std::fprintf(stderr, "empty timeline %s\n", tlp.c_str()); return 1; }
  float DUR = tl.back().e;
  float t0 = std::stof(get("from", "0")), t1 = std::stof(get("to", std::to_string(DUR).c_str()));
  if (a.count("stills")) {  // PNG stills next to out (via ffmpeg), no video
    Run run(tl); Renderer r(W, H, ss); std::vector<uint8_t> px;
    std::stringstream ls(a["stills"]); std::string tok;
    while (std::getline(ls, tok, ',')) {
      float t = std::stof(tok);
      run.seek(r, t); r.frame(px);
      std::string png = out.substr(0, out.find_last_of('.')) + "_" + tok + ".png";
      std::string cmd = "ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s " + std::to_string(W) + "x" + std::to_string(H) + " -i - \"" + png + "\"";
      FILE* p = popen(cmd.c_str(), "w"); std::fwrite(px.data(), 1, px.size(), p); pclose(p);
      std::printf("%s\n", png.c_str());
    }
    return 0;
  }
  int f0 = (int)std::lround(t0 * fps), f1 = (int)std::lround(t1 * fps), nf = f1 - f0;
  nth = std::max(1, std::min(nth, nf));
  std::string base = out.substr(0, out.find_last_of('.'));
  std::vector<std::thread> th;
  std::atomic<int> done{0}, next{0};
  int nparts = std::min(nf, nth * 6);  // small chunks pulled from a queue: heavy shots don't stall one core
  for (int k = 0; k < nth; k++) {
    th.emplace_back([&] {
      Run run(tl);  // each thread owns its world (scenes animate nodes in place)
      Renderer r(W, H, ss);
      std::vector<uint8_t> px;
      for (int c; (c = next++) < nparts;) {
        int a0 = f0 + nf * c / nparts, a1 = f0 + nf * (c + 1) / nparts;
        std::string seg = base + ".part" + std::to_string(c) + ".mp4";
        std::string cmd = "ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s " + std::to_string(W) + "x" + std::to_string(H) +
                          " -r " + std::to_string(fps) + " -i - -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p -threads 1 \"" + seg + "\"";
        FILE* p = popen(cmd.c_str(), "w");
        for (int f = a0; f < a1; f++) {
          run.seek(r, (float)f / fps); r.frame(px);
          std::fwrite(px.data(), 1, px.size(), p);
          done++;
        }
        pclose(p);
      }
    });
  }
  for (auto& t : th) t.join();
  std::string lst = base + ".parts.txt";
  { std::ofstream l(lst); for (int k = 0; k < nparts; k++) { std::string s = base + ".part" + std::to_string(k) + ".mp4"; l << "file '" << s.substr(s.find_last_of('/') + 1) << "'\n"; } }
  bool caps = !a.count("no-captions");
  std::string cmd;
  if (caps) {
    std::string ass = base + ".ass";
    writeAss(tl, W, H, ass);
    cmd = "ffmpeg -y -v error -f concat -safe 0 -i \"" + lst + "\" -vf \"ass='" + ass + "'\" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p \"" + out + "\"";
  } else {
    cmd = "ffmpeg -y -v error -f concat -safe 0 -i \"" + lst + "\" -c copy \"" + out + "\"";
  }
  int rc = std::system(cmd.c_str());
  for (int k = 0; k < nparts; k++) std::remove((base + ".part" + std::to_string(k) + ".mp4").c_str());
  std::remove(lst.c_str());
  if (caps) std::remove((base + ".ass").c_str());
  std::printf("%s %d frames %dx%d @ %d fps, %d threads\n", out.c_str(), (int)done, W, H, fps, nth);
  return rc == 0 ? 0 : 1;
}
}  // namespace blk

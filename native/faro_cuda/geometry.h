#pragma once
#include <cmath>

struct V {
    double x, y, z;
};
struct Pose {
    // Row-major 3x4 rigid transform.
    double m[12];
};
struct Shape { int joint, kind; double dimensions[3]; Pose placement; };
struct Joint { int parent, kind, q; Pose placement; };
struct Pair { int a, b; };
struct Hit { double distance; V first, second, normal, local_first, local_second; };
// Shared with cuda_geometry.py via NumPy aligned descriptors.
static_assert(sizeof(Shape) == 128 && sizeof(Joint) == 112 && sizeof(Pair) == 8);
static_assert(sizeof(Pose) == 96 && sizeof(Hit) == 128);
#ifdef __CUDACC__
#define GEOM_INLINE __host__ __device__ inline
#else
#define GEOM_INLINE inline
#endif
GEOM_INLINE V operator+(V a,V b) { return {a.x+b.x,a.y+b.y,a.z+b.z}; }
GEOM_INLINE V operator-(V a,V b) { return {a.x-b.x,a.y-b.y,a.z-b.z}; }
GEOM_INLINE V operator*(V a,double k) { return {a.x*k,a.y*k,a.z*k}; }
GEOM_INLINE double dot(V a,V b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
GEOM_INLINE V axis(const Pose& t,int i) { return {t.m[i],t.m[4+i],t.m[8+i]}; }
GEOM_INLINE V local(const Pose& t,V p) {
    V v=p-axis(t,3);
    return {dot(v,axis(t,0)),dot(v,axis(t,1)),dot(v,axis(t,2))};
}
GEOM_INLINE void witnesses(Hit& h,const Pose& a,const Pose& b) {
    h.local_first=local(a,h.first);
    h.local_second=local(b,h.second);
}

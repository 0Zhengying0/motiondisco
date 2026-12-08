#include "geometry.h"
#include <cuda_runtime.h>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
void check(cudaError_t status) {
    if (status != cudaSuccess) throw std::runtime_error(cudaGetErrorString(status));
}
template<typename T> struct Buffer {
    T* ptr=nullptr;
    size_t capacity=0;
    ~Buffer() { cudaFree(ptr); }
    void reserve(size_t n) {
        if (n<=capacity) return;
        T* next;
        check(cudaMalloc(&next,n*sizeof(T)));
        cudaFree(ptr);
        ptr=next;
        capacity=n;
    }
    void upload(const T* host,size_t n) {
        reserve(n);
        if(n) check(cudaMemcpyAsync(ptr,host,n*sizeof(T),cudaMemcpyHostToDevice));
    }
    void download(T* host,size_t n) {
        if(n) check(cudaMemcpyAsync(host,ptr,n*sizeof(T),cudaMemcpyDeviceToHost));
    }
};
struct Scene {
    int nj,ns,np,nq;
    Buffer<Joint> joints;
    Buffer<Shape> shapes;
    Buffer<Pair> pairs;
    Buffer<double> q, retracted;
    Buffer<Pose> poses;
    Buffer<unsigned char> rigid;
    Buffer<Hit> hits;
};

__device__ Pose multiply(const Pose& a,const Pose& b) {
    Pose out;
    for(int row=0; row<3; ++row)
        for(int col=0; col<4; ++col) {
            double value=col==3 ? a.m[4*row+3] : 0.;
            for(int i=0;i<3;++i) value+=a.m[4*row+i]*b.m[4*i+col];
            out.m[4*row+col]=value;
        }
    return out;
}
__device__ Pose motion(int kind,const double* q) {
    Pose t={{1,0,0,0,0,1,0,0,0,0,1,0}};
    if(kind==3) {
        double x=q[3],y=q[4],z=q[5],w=q[6];
        return {{1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),q[0],
                 2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),q[1],
                 2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y),q[2]}};
    }
    double s,c;
    sincos(*q,&s,&c);
    int i=(kind+1)%3,j=(kind+2)%3;
    t.m[4*i+i]=c; t.m[4*j+j]=c; t.m[4*i+j]=-s; t.m[4*j+i]=s;
    return t;
}
// Each capsule or object follows its own joint chain, independently at every node.
__global__ void poses_kernel(const Joint* joints,const Shape* shapes,const double* q,
                             int nq,int nodes,int total,Pose* out,unsigned char* rigid) {
    int id=blockDim.x*blockIdx.x+threadIdx.x;
    if(id>=total) return;
    const Shape& s=shapes[id/nodes];
    Pose t=s.placement;
    for(int j=s.joint;j>=0;j=joints[j].parent) {
        const Joint& joint=joints[j];
        t=multiply(joint.placement,multiply(motion(joint.kind,q+(id%nodes)*nq+joint.q),t));
    }
    out[id]=t;
    // FARO can expose non-unit quaternions on an intermediate iterate. Coal
    // receives that same transform; analytic Euclidean projections need SO(3).
    V x=axis(t,0),y=axis(t,1),z=axis(t,2);
    rigid[id]=fabs(dot(x,x)-1)<1.e-10 && fabs(dot(y,y)-1)<1.e-10 &&
              fabs(dot(z,z)-1)<1.e-10 && fabs(dot(x,y))<1.e-10 &&
              fabs(dot(y,z))<1.e-10 && fabs(dot(x,z))<1.e-10;
}
__device__ double clamp(double t) { return fmin(1.,fmax(0.,t)); }

// A unique closest segment pair determines both capsule witnesses, including
// penetration of the spherical sweeps. Coal resolves non-unique configurations.
__device__ bool capsules(const Shape& a,const Pose& ta,const Shape& b,const Pose& tb,Hit& h) {
    V u=axis(ta,2)*a.dimensions[1],v=axis(tb,2)*b.dimensions[1];
    V first=axis(ta,3)-u*.5,second=axis(tb,3)-v*.5,w=first-second;
    double uu=dot(u,u),uv=dot(u,v),vv=dot(v,v),uw=dot(u,w),vw=dot(v,w);
    double det=uu*vv-uv*uv;
    if(det<=1.e-10*uu*vv || uu==0 || vv==0) return false;
    double s=clamp((uv*vw-vv*uw)/det),t=(uv*s+vw)/vv;
    if(t<0) { t=0; s=clamp(-uw/uu); }
    if(t>1) { t=1; s=clamp((uv-uw)/uu); }
    V p=first+u*s,r=second+v*t,delta=r-p;
    double length=sqrt(dot(delta,delta));
    if(length<1.e-9) return false;
    h.normal=delta*(1./length);
    h.distance=length-a.dimensions[0]-b.dimensions[0];
    h.first=p+h.normal*a.dimensions[0];
    h.second=r-h.normal*b.dimensions[0];
    return true;
}
// In box coordinates the squared distance to an AABB is convex along a
// segment. Its derivative is monotone. Send flat or penetrating cases to
// Coal, which supplies the solver's original witness selection.
__device__ double outside(double x,double extent) {
    return x-fmax(-extent,fmin(x,extent));
}
__device__ V excess(V p,const double* ext) {
    return {outside(p.x,ext[0]),outside(p.y,ext[1]),outside(p.z,ext[2])};
}
__device__ bool capsule_box(const Shape& cap,const Pose& a,const Shape& box,const Pose& b,Hit& h) {
    V at=axis(a,3),z=axis(a,2)*cap.dimensions[1];
    V start=local(b,at-z*.5);
    V dir={dot(z,axis(b,0)),dot(z,axis(b,1)),dot(z,axis(b,2))};
    const double* ext=box.dimensions;
    double left=0,right=1;
    double d0=dot(dir,excess(start,ext)),d1=dot(dir,excess(start+dir,ext));
    if(d0>0) right=0;
    else if(d1<0) left=1;
    else {
        for(int iter=0;iter<42;++iter) {
            double mid=.5*(left+right);
            double grad=dot(dir,excess(start+dir*mid,ext));
            if(grad>0) right=mid;
            else left=mid;
        }
    }
    double t=.5*(left+right);
    V diff=excess(start+dir*t,ext);
    double len=sqrt(dot(diff,diff));
    if(len<=cap.dimensions[0]+1.e-6) return false;
    double curvature=(fabs(diff.x)>1.e-7?dir.x*dir.x:0)+(fabs(diff.y)>1.e-7?dir.y*dir.y:0)+(fabs(diff.z)>1.e-7?dir.z*dir.z:0);
    if(curvature<1.e-5*dot(dir,dir)+1.e-18) return false;
    V world=axis(b,0)*diff.x+axis(b,1)*diff.y+axis(b,2)*diff.z;
    h.normal=world*(-1./len);
    V center=at+z*(t-.5);
    h.first=center+h.normal*cap.dimensions[0];
    h.second=center-world;
    h.distance=len-cap.dimensions[0];
    return true;
}
__global__ void pairs_kernel(const Shape* shapes,const Pair* pairs,const Pose* poses,
                             const unsigned char* rigid,int nodes,int total,Hit* hits) {
    int id=blockDim.x*blockIdx.x+threadIdx.x;
    if(id>=total) return;
    Pair p=pairs[id/nodes];
    const Pose& a=poses[p.a*nodes+id%nodes];
    const Pose& b=poses[p.b*nodes+id%nodes];
    const Shape& sa=shapes[p.a];
    Hit& h=hits[id];
    h.distance=NAN;
    if(!rigid[p.a*nodes+id%nodes] || !rigid[p.b*nodes+id%nodes]) return;
    if(sa.kind==0 && shapes[p.b].kind==0) {
        if(!capsules(sa,a,shapes[p.b],b,h)) return;
    } else if(sa.kind==0 && shapes[p.b].kind==1) {
        if(!capsule_box(sa,a,shapes[p.b],b,h)) return;
    } else if(sa.kind==1 && shapes[p.b].kind==2) {
        V up=axis(b,2);
        h.first=axis(a,3);
        for(int i=0;i<3;++i) {
            double slope=dot(axis(a,i),up);
            if(fabs(slope)<1.e-6) return;
            h.first=h.first+axis(a,i)*copysign(sa.dimensions[i],-slope);
        }
        h.normal=up*(-1.);
        h.distance=dot(up,h.first-axis(b,3));
        h.second=h.first-up*h.distance;
    } else if(sa.kind==0 && shapes[p.b].kind==2) {
        V up=axis(b,2),z=axis(a,2);
        double slope=dot(z,up);
        // Coal selects a midpoint for a horizontal cylinder axis. Defer
        // nearly horizontal cases to preserve its tolerance and tie-breaking.
        if(fabs(slope)<1.e-6) return;
        V end=axis(a,3)+z*copysign(.5*sa.dimensions[1],-slope);
        h.normal=up*(-1.);
        h.first=end-up*sa.dimensions[0];
        h.distance=dot(up,h.first-axis(b,3));
        h.second=h.first-up*h.distance;
    } else {
        return;
    }
    witnesses(h,a,b);
}
struct Reference { double q[7]; };
__device__ V cross(V a,V b) {
    return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
// Match Pinocchio SE3.integrate: body-frame twists, hemisphere relative
// to the reference, and first-order quaternion normalization.
__global__ void retract_kernel(Reference base,const double* twists,int nodes,double* result) {
    int k=blockIdx.x*blockDim.x+threadIdx.x;
    if(k>=nodes) return;
    const double* twist=twists+6*k;
    V v={twist[0],twist[1],twist[2]},w={twist[3],twist[4],twist[5]};
    double t2=dot(w,w),theta=sqrt(t2),sh,ch;
    sincos(.5*theta,&sh,&ch);
    double a,b,scale;
    if(t2<1.e-6) {
        a=.5-t2/24+t2*t2/720;
        b=1./6-t2/120+t2*t2/5040;
        scale=.5-t2/48+t2*t2/3840;
    } else {
        a=2*sh*sh/t2;
        b=(theta-2*sh*ch)/(theta*t2);
        scale=sh/theta;
    }
    V t=v+cross(w,v)*a+cross(w,cross(w,v))*b;
    V u={base.q[3],base.q[4],base.q[5]};
    double r=base.q[6];
    V pos=t+cross(u,cross(u,t)+t*r)*2.;
    V dq=w*scale;
    V xyz=u*ch+dq*r+cross(u,dq);
    double qw=r*ch-dot(u,dq);
    double sign=dot(xyz,u)+qw*r<0 ? -1. : 1.;
    double norm=sign*(3.-dot(xyz,xyz)-qw*qw)*.5;
    double* out=result+7*k;
    out[0]=base.q[0]+pos.x; out[1]=base.q[1]+pos.y; out[2]=base.q[2]+pos.z;
    out[3]=xyz.x*norm; out[4]=xyz.y*norm; out[5]=xyz.z*norm; out[6]=qw*norm;
}
thread_local std::string error;
}
extern "C" const char* md_geometry_error() { return error.c_str(); }
extern "C" void* md_geometry_create(const Joint* joints,int nj,const Shape* shapes,int ns,
                                    const Pair* pairs,int np,int nq) {
    try {
        auto scene=std::make_unique<Scene>();
        scene->nj=nj; scene->ns=ns; scene->np=np; scene->nq=nq;
        scene->joints.upload(joints,nj); scene->shapes.upload(shapes,ns); scene->pairs.upload(pairs,np);
        check(cudaStreamSynchronize(0));
        return scene.release();
    } catch(const std::exception& e) { error=e.what(); return nullptr; }
}
extern "C" void md_geometry_destroy(void* scene) { delete static_cast<Scene*>(scene); }
extern "C" int md_geometry_run(void* ptr,const double* q,int nodes,Pose* poses,Hit* hits) {
    try {
        Scene& s=*static_cast<Scene*>(ptr);
        size_t nt=size_t(nodes)*s.ns, nh=size_t(nodes)*s.np;
        if(nodes<=0 || nt>2147483500 || nh>2147483500) throw std::runtime_error("invalid horizon");
        s.q.upload(q,size_t(nodes)*s.nq);
        s.poses.reserve(nt); s.rigid.reserve(nt); s.hits.reserve(nh);
        if(nt) poses_kernel<<<(nt+127)/128,128>>>(s.joints.ptr,s.shapes.ptr,s.q.ptr,s.nq,nodes,nt,s.poses.ptr,s.rigid.ptr);
        if(nh) pairs_kernel<<<(nh+127)/128,128>>>(s.shapes.ptr,s.pairs.ptr,s.poses.ptr,s.rigid.ptr,nodes,nh,s.hits.ptr);
        check(cudaGetLastError());
        s.poses.download(poses,nt); s.hits.download(hits,nh);
        check(cudaStreamSynchronize(0));
        return 0;
    } catch(const std::exception& e) { error=e.what(); return -1; }
}
namespace { __global__ void probe_geometry() {} }
extern "C" int md_geometry_probe() {
    probe_geometry<<<1,1>>>();
    return cudaGetLastError()==cudaSuccess && cudaStreamSynchronize(0)==cudaSuccess;
}

extern "C" int md_geometry_retract(void* ptr,const double* x0,const double* twists,int nodes,double* result) {
    try {
        if(nodes<=0) throw std::runtime_error("invalid retraction horizon");
        Scene& s=*static_cast<Scene*>(ptr);
        Reference base;
        for(int i=0;i<7;++i) base.q[i]=x0[i];
        s.q.upload(twists,size_t(nodes)*6);
        s.retracted.reserve(size_t(nodes)*7);
        retract_kernel<<<(nodes+127)/128,128>>>(base,s.q.ptr,nodes,s.retracted.ptr);
        check(cudaGetLastError());
        s.retracted.download(result,size_t(nodes)*7);
        check(cudaStreamSynchronize(0));
        return 0;
    } catch(const std::exception& e) { error=e.what(); return -1; }
}

#include "geometry.h"
#include <coal/distance.h>
#include <coal/shape/geometric_shapes.h>
#include <limits>
#include <memory>
#include <string>
#include <vector>

namespace {
struct Fallback {
    std::vector<std::unique_ptr<coal::CollisionGeometry>> geometry;
    std::vector<Pair> pairs;
};
thread_local std::string error;
coal::Transform3s transform(const Pose& p) {
    using Matrix34=Eigen::Matrix<double,3,4,Eigen::RowMajor>;
    Eigen::Map<const Matrix34> m(p.m);
    return coal::Transform3s(m.leftCols<3>(),m.col(3));
}
V vec(const coal::Vec3s& p) { return {p.x(),p.y(),p.z()}; }
}
extern "C" const char* md_coal_error() { return error.c_str(); }
extern "C" void* md_coal_create(const Shape* shapes,int ns,const Pair* pairs,int np) {
    try {
        auto ctx=std::make_unique<Fallback>();
        for(int i=0;i<ns;++i) {
            auto d=shapes[i].dimensions;
            switch(shapes[i].kind) {
            case 0: ctx->geometry.push_back(std::make_unique<coal::Capsule>(d[0],d[1])); break;
            case 1: ctx->geometry.push_back(std::make_unique<coal::Box>(2*d[0],2*d[1],2*d[2])); break;
            case 2: ctx->geometry.push_back(std::make_unique<coal::Halfspace>(0.,0.,1.,0.)); break;
            default: throw std::runtime_error("unknown geometry");
            }
        }
        ctx->pairs.assign(pairs,pairs+np);
        return ctx.release();
    } catch(const std::exception& e) { error=e.what(); return nullptr; }
}
extern "C" void md_coal_destroy(void* ptr) { delete static_cast<Fallback*>(ptr); }
extern "C" int md_coal_finish(void* ptr,int nodes,const Pose* poses,Hit* hits) {
    try {
        auto& ctx=*static_cast<Fallback*>(ptr);
        coal::DistanceRequest request;
        coal::DistanceResult res;
        int count=0;
        for(size_t p=0;p<ctx.pairs.size();++p) {
            auto pair=ctx.pairs[p];
            for(int k=0;k<nodes;++k) {
                Hit& h=hits[p*nodes+k];
                if(!std::isnan(h.distance)) continue;
                auto& a=poses[pair.a*nodes+k];
                auto& b=poses[pair.b*nodes+k];
                res.clear();
                h.distance=coal::distance(ctx.geometry[pair.a].get(),transform(a),
                                          ctx.geometry[pair.b].get(),transform(b),request,res);
                h.first=vec(res.nearest_points[0]); h.second=vec(res.nearest_points[1]);
                h.normal=vec(res.normal);
                witnesses(h,a,b);
                ++count;
            }
        }
        return count;
    } catch(const std::exception& e) { error=e.what(); return -1; }
}

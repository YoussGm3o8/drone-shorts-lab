// Director: records link world poses, drives kinematic movers, broadcasts poses over UDP, replays poses.
#include <gz/sim/System.hh>
#include <gz/plugin/Register.hh>
#include <gz/sim/Util.hh>
#include <gz/sim/components/Name.hh>
#include <gz/sim/components/Pose.hh>
#include <gz/sim/components/Link.hh>
#include <gz/sim/components/Model.hh>
#include <gz/sim/components/ParentEntity.hh>
#include <gz/sim/components/LinearVelocityCmd.hh>
#include <gz/sim/components/AngularVelocityCmd.hh>
#include <gz/sim/components/LinearVelocity.hh>
#include <gz/sim/Link.hh>
#include <gz/sim/Model.hh>
#include <gz/math/Pose3.hh>
#include <sdf/Element.hh>
#include <fstream>
#include <sstream>
#include <map>
#include <set>
#include <vector>
#include <cmath>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>

using namespace gz;
using namespace sim;

struct Kick { std::string model; Entity ent{kNullEntity}; bool released{false}; double t0{0}, t1{0}; math::Vector3d v, w; };
struct Push { std::string model; Entity link{kNullEntity}; double t0{0}, t1{0}; math::Vector3d f, tq; };
struct Mover { std::string model; Entity ent{kNullEntity}; double t0{0}, vmax{0}, acc{1}, tstop{1e9}, dec{2}; double yawrate{0}, yt0{1e9}, yt1{1e9}; };
struct Frame { std::vector<std::pair<std::string, math::Pose3d>> poses; };

class Director : public System, public ISystemConfigure, public ISystemPreUpdate, public ISystemPostUpdate
{
public:
  std::ofstream rec; double recPeriod{0.02}, lastRec{-1}; std::set<std::string> track;
  std::vector<Mover> movers;
  std::vector<Kick> kicks; std::vector<Push> pushes;
  int sock{-1}; sockaddr_in addr{}; std::set<std::string> udpModels; double udpPeriod{0.02}, lastUdp{-1};
  std::vector<std::pair<double, Frame>> replay; size_t ri{0}; std::map<std::string, Entity> nameCache;

  void Configure(const Entity &, const std::shared_ptr<const sdf::Element> &_sdf, EntityComponentManager &, EventManager &) override
  {
    auto sdf = std::const_pointer_cast<sdf::Element>(_sdf);
    if (sdf->HasElement("record")) {
      auto r = sdf->GetElement("record");
      rec.open(r->Get<std::string>("file"));
      recPeriod = r->Get<double>("period", 0.02).first;
      std::istringstream ss(r->Get<std::string>("models")); std::string m; while (ss >> m) track.insert(m);
    }
    for (auto m = sdf->FindElement("mover"); m; m = m->GetNextElement("mover")) {
      Mover mv; mv.model = m->Get<std::string>("model"); mv.t0 = m->Get<double>("t0", 0).first;
      mv.vmax = m->Get<double>("vmax", 0).first; mv.acc = m->Get<double>("acc", 1).first;
      mv.tstop = m->Get<double>("tstop", 1e9).first; mv.dec = m->Get<double>("dec", 2).first;
      mv.yawrate = m->Get<double>("yawrate", 0).first; mv.yt0 = m->Get<double>("yt0", 1e9).first; mv.yt1 = m->Get<double>("yt1", 1e9).first;
      movers.push_back(mv);
    }
    for (auto m = sdf->FindElement("kick"); m; m = m->GetNextElement("kick")) {
      Kick k; k.model = m->Get<std::string>("model"); k.t0 = m->Get<double>("t0", 0).first; k.t1 = m->Get<double>("t1", 0).first;
      k.v = math::Vector3d(m->Get<double>("vx",0).first, m->Get<double>("vy",0).first, m->Get<double>("vz",0).first);
      k.w = math::Vector3d(m->Get<double>("wx",0).first, m->Get<double>("wy",0).first, m->Get<double>("wz",0).first);
      kicks.push_back(k);
    }
    for (auto m = sdf->FindElement("push"); m; m = m->GetNextElement("push")) {
      Push k; k.model = m->Get<std::string>("model"); k.t0 = m->Get<double>("t0", 0).first; k.t1 = m->Get<double>("t1", 0).first;
      k.f = math::Vector3d(m->Get<double>("fx",0).first, m->Get<double>("fy",0).first, m->Get<double>("fz",0).first);
      k.tq = math::Vector3d(m->Get<double>("tx",0).first, m->Get<double>("ty",0).first, m->Get<double>("tz",0).first);
      pushes.push_back(k);
    }
    if (sdf->HasElement("udp")) {
      auto u = sdf->GetElement("udp");
      sock = socket(AF_INET, SOCK_DGRAM, 0); addr.sin_family = AF_INET; addr.sin_port = htons(u->Get<int>("port", 9100).first);
      addr.sin_addr.s_addr = inet_addr("127.0.0.1");
      std::istringstream ss(u->Get<std::string>("models")); std::string m; while (ss >> m) udpModels.insert(m);
    }
    if (sdf->HasElement("replay")) {
      std::ifstream f(sdf->GetElement("replay")->Get<std::string>("file")); std::string line;
      while (std::getline(f, line)) {
        std::istringstream ls(line); double t; std::string n; double x,y,z,qw,qx,qy,qz;
        if (!(ls >> t >> n >> x >> y >> z >> qw >> qx >> qy >> qz)) continue;
        if (replay.empty() || std::abs(replay.back().first - t) > 1e-9) replay.push_back({t, Frame{}});
        replay.back().second.poses.push_back({n, math::Pose3d(x,y,z,qw,qx,qy,qz)});
      }
      gzmsg << "Director replay frames: " << replay.size() << std::endl;
    }
  }

  Entity byName(EntityComponentManager &ecm, const std::string &n) {
    auto it = nameCache.find(n); if (it != nameCache.end()) return it->second;
    Entity e = ecm.EntityByComponents(components::Name(n), components::Model());
    if (e != kNullEntity) nameCache[n] = e; return e;
  }

  void PreUpdate(const UpdateInfo &info, EntityComponentManager &ecm) override
  {
    double t = std::chrono::duration<double>(info.simTime).count();
    for (auto &mv : movers) {
      if (mv.ent == kNullEntity) mv.ent = byName(ecm, mv.model);
      if (mv.ent == kNullEntity) continue;
      double v = 0;
      if (t > mv.t0) v = std::min(mv.vmax, mv.acc * (t - mv.t0));
      if (t > mv.tstop) v = std::max(0.0, std::min(v, mv.vmax - mv.dec * (t - mv.tstop)));
      double w = (t > mv.yt0 && t < mv.yt1) ? mv.yawrate : 0.0;
      ecm.SetComponentData<components::LinearVelocityCmd>(mv.ent, math::Vector3d(v, 0, 0));
      ecm.SetComponentData<components::AngularVelocityCmd>(mv.ent, math::Vector3d(0, 0, w));
    }
    for (auto &k : pushes) {
      if (t < k.t0 || t > k.t1) continue;
      if (k.link == kNullEntity) { auto me = byName(ecm, k.model); if (me == kNullEntity) continue; for (auto e : ecm.EntitiesByComponents(components::Link(), components::Name("base_link"))) { if (topLevelModel(e, ecm) == me) { k.link = e; break; } } gzmsg << "push link " << k.link << std::endl; if (k.link == kNullEntity) continue; Link(k.link).EnableVelocityChecks(ecm, true); }
      Link(k.link).AddWorldWrench(ecm, k.f, k.tq);
    }
    for (auto &k : kicks) {
      if (t > k.t1 && !k.released && k.ent != kNullEntity) {
        ecm.RemoveComponent<components::LinearVelocityCmd>(k.ent); ecm.RemoveComponent<components::AngularVelocityCmd>(k.ent); k.released = true; continue; }
      if (t < k.t0 || t > k.t1) continue;
      if (k.ent == kNullEntity) k.ent = byName(ecm, k.model);
      if (k.ent == kNullEntity) continue;
      auto pc = ecm.Component<components::Pose>(k.ent); if (!pc) continue;
      auto rinv = pc->Data().Rot().Inverse();
      ecm.SetComponentData<components::LinearVelocityCmd>(k.ent, rinv * k.v);
      ecm.SetComponentData<components::AngularVelocityCmd>(k.ent, rinv * k.w);
    }
    if (!replay.empty()) {
      while (ri + 1 < replay.size() && replay[ri + 1].first <= t + 1e-9) ri++;
      if (replay[ri].first <= t + 1e-9) {
        for (auto &p : replay[ri].second.poses) {
          Entity e = byName(ecm, p.first); if (e == kNullEntity) continue;
          auto pc = ecm.Component<components::Pose>(e);
          if (pc) { *pc = components::Pose(p.second); ecm.SetChanged(e, components::Pose::typeId, ComponentState::OneTimeChange); }
        }
      }
    }
  }

  void PostUpdate(const UpdateInfo &info, const EntityComponentManager &ecm) override
  {
    double t = std::chrono::duration<double>(info.simTime).count();
    if (rec.is_open() && t - lastRec >= recPeriod - 1e-9) {
      lastRec = t;
      ecm.Each<components::Link, components::Name, components::ParentEntity>(
        [&](const Entity &e, const components::Link *, const components::Name *n, const components::ParentEntity *p) {
          (void)p; auto top = topLevelModel(e, ecm); auto mn = ecm.Component<components::Name>(top); if (!mn || !track.count(mn->Data())) return true;
          auto ps = worldPose(e, ecm);
          rec << t << ' ' << mn->Data() << "__" << n->Data() << ' ' << ps.Pos().X() << ' ' << ps.Pos().Y() << ' ' << ps.Pos().Z() << ' '
              << ps.Rot().W() << ' ' << ps.Rot().X() << ' ' << ps.Rot().Y() << ' ' << ps.Rot().Z() << '\n';
          return true; });
    }
    if (sock >= 0 && t - lastUdp >= udpPeriod - 1e-9) {
      lastUdp = t;
      for (auto &m : udpModels) {
        Entity e = ecm.EntityByComponents(components::Name(m), components::Model()); if (e == kNullEntity) continue;
        auto ps = worldPose(e, ecm);
        char buf[256]; int n = snprintf(buf, sizeof buf, "%.4f %s %.4f %.4f %.4f %.5f", t, m.c_str(), ps.Pos().X(), ps.Pos().Y(), ps.Pos().Z(), ps.Rot().Yaw());
        sendto(sock, buf, n, 0, (sockaddr *)&addr, sizeof addr);
      }
    }
  }
};
GZ_ADD_PLUGIN(Director, System, Director::ISystemConfigure, Director::ISystemPreUpdate, Director::ISystemPostUpdate)

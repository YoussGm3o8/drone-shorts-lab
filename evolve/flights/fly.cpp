// One drone, one flight. Physics program for ArduPilot's simulator (JSON interface), and also the pilot on the sticks.
//   fly INST WORKDIR GENOME SEED RACE_S TRACK|-      genome file: one line per motor, "x y spin" (m forward, m right, +1 = counter clockwise from above)
// Prints one JSON line. All numbers used are listed in the block below, sources in README.md.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <vector>
#include <random>
#include <string>
#include <unistd.h>
#include <signal.h>
#include <fcntl.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <sys/socket.h>
#include <arpa/inet.h>
using namespace std;
struct V{double x=0,y=0,z=0;};
V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} V operator*(V a,double k){return{a.x*k,a.y*k,a.z*k};}
V cr(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} double dt3(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} double nm(V a){return sqrt(dt3(a,a));}
// ---- numbers -------------------------------------------------------------------------------------------------
const double G=9.80665, RHO=1.225, PI=M_PI;
const double D=.1295;                       // 5.1 in propeller (T-Motor T5146)
const double CT0=.1935, CP0=.104;           // from the maker's table: 1587.5 g at 29002 rpm; shaft power there
const double KV=1950, RM=.204;              // V2306 V2 KV1950, series resistance that fits the maker's table (22.37 V, 36.78 A, 29002 rpm)
const double JR=8e-6;                       // rotor inertia, bell + propeller
const double VOC=25.2, RB=.018;             // 6S pack full, 18 mohm
const double M_BODY=.170, M_BAT=.208, M_ST=.044, M_ARM=80e-3; // kg, kg, kg per motor station (32 g motor, propeller, share of ESC, screws), kg/m of arm
const double CDA_F=.005, CDA_S=.007, CDA_T=.011, CDA_M=.0006; // m2: body front, side, top, each motor
const double ARM_W=.010, ARM_T=.005, CD_ARM=1.2;
// UIUC propeller data site, vol. 2, DA4052 5x4.92 at 7042 rpm, thrust and power against advance ratio, divided by the value at J=0.163
const double TJ[]={0,.163,.2025,.2442,.2851,.3250,.3636,.4073,.4491,.4907,.5329,.5682,.6088,.6520,.6944,.7347,.7764,.8165,.89};
const double TT[]={1.06,1,.978,.952,.920,.897,.855,.811,.767,.721,.674,.618,.552,.480,.399,.325,.242,.161,0};
const double TP[]={1.05,1,.971,.935,.901,.884,.849,.823,.800,.776,.753,.718,.672,.614,.542,.478,.397,.313,.15};
double itp(const double*Y,double j){ if(j<=0)return Y[0]; for(int i=1;i<19;i++) if(j<TJ[i]){double f=(j-TJ[i-1])/(TJ[i]-TJ[i-1]);return Y[i-1]+f*(Y[i]-Y[i-1]);} double s=(Y[18]-Y[17])/(TJ[18]-TJ[17]); return max(-.6,Y[18]+s*(j-TJ[18])); }
struct Mot{V r;int s;double w=0,T=0,I=0;};
typedef double M3[3][3];
bool inv3(M3 a,M3 b){double d=a[0][0]*(a[1][1]*a[2][2]-a[1][2]*a[2][1])-a[0][1]*(a[1][0]*a[2][2]-a[1][2]*a[2][0])+a[0][2]*(a[1][0]*a[2][1]-a[1][1]*a[2][0]); if(fabs(d)<1e-30)return false;
  for(int i=0;i<3;i++)for(int j=0;j<3;j++){int p=(j+1)%3,q=(j+2)%3,r=(i+1)%3,s=(i+2)%3; b[i][j]=(a[p][r]*a[q][s]-a[p][s]*a[q][r])/d;} return true;}
V mv(M3 m,V v){return{m[0][0]*v.x+m[0][1]*v.y+m[0][2]*v.z,m[1][0]*v.x+m[1][1]*v.y+m[1][2]*v.z,m[2][0]*v.x+m[2][1]*v.y+m[2][2]*v.z};}
struct Q{double w=1,x=0,y=0,z=0;};
V rot(Q q,V v){V u{q.x,q.y,q.z};V t=cr(u,v)*2;return v+t*q.w+cr(u,t);} V rti(Q q,V v){q.x=-q.x;q.y=-q.y;q.z=-q.z;return rot(q,v);}
double envd(const char*k,double d){const char*s=getenv(k);return s?atof(s):d;}
int main(int c,char**a){
  int inst=atoi(a[1]); string wd=a[2]; unsigned seed=atoi(a[4]); double RACE=atof(a[5]); string trk=c>6?a[6]:"-";
  vector<Mot> m; {FILE*f=fopen(a[3],"r");double x,y;int s;while(fscanf(f,"%lf %lf %d",&x,&y,&s)==3){Mot k;k.r={x,y,-.02};k.s=s;m.push_back(k);}fclose(f);} int n=m.size();
  // mass, centre of mass, inertia
  double W=0;V cg; vector<pair<V,double>> pm; M3 J={};
  auto addp=[&](V p,double k){pm.push_back({p,k});W+=k;cg=cg+p*k;};
  addp({0,0,0},M_BODY);addp({0,0,-.035},M_BAT); vector<double>L(n);
  for(int i=0;i<n;i++){addp(m[i].r,M_ST);double r=hypot(m[i].r.x,m[i].r.y);L[i]=max(0.,r-.03);for(int k=0;k<4;k++){double f=.03/max(r,1e-6)+(L[i]/max(r,1e-6))*(k+.5)/4;addp({m[i].r.x*f,m[i].r.y*f,-.005},M_ARM*L[i]/4);}}
  cg=cg*(1/W);
  auto box=[&](double k,double lx,double ly,double lz){J[0][0]+=k*(ly*ly+lz*lz)/12;J[1][1]+=k*(lx*lx+lz*lz)/12;J[2][2]+=k*(lx*lx+ly*ly)/12;};
  box(M_BODY,.10,.05,.035);box(M_BAT,.075,.038,.038);
  for(auto&p:pm){V r=p.first-cg;double k=p.second;J[0][0]+=k*(r.y*r.y+r.z*r.z);J[1][1]+=k*(r.x*r.x+r.z*r.z);J[2][2]+=k*(r.x*r.x+r.y*r.y);J[0][1]-=k*r.x*r.y;J[0][2]-=k*r.x*r.z;J[1][2]-=k*r.y*r.z;}
  J[1][0]=J[0][1];J[2][0]=J[0][2];J[2][1]=J[1][2]; M3 Ji;inv3(J,Ji);
  // full-throttle thrust standing still, pack sagging for all motors
  double Kt=60/(2*PI*KV),V0=VOC,w0=0,T1=0,Q1=0; for(int k=0;k<60;k++){double lo=0,hi=5000;for(int j=0;j<50;j++){double w=(lo+hi)/2,q=(V0-w*Kt)/RM*Kt-CP0*1.05/(2*PI)*RHO*pow(w/(2*PI),2)*pow(D,5);(q>0?lo:hi)=w;}w0=lo;double I=(V0-w0*Kt)/RM;V0=.7*V0+.3*(VOC-RB*I*n);}
  T1=CT0*1.06*RHO*pow(w0/(2*PI),2)*pow(D,4);Q1=CP0*1.05/(2*PI)*RHO*pow(w0/(2*PI),2)*pow(D,5);
  // mixer: same recipe for every drone: least-squares share of lift, roll, pitch, yaw about the centre of mass
  double B[4][16],A4[4][8]={}; for(int i=0;i<n;i++){B[0][i]=1;B[1][i]=-(m[i].r.y-cg.y)*10;B[2][i]=(m[i].r.x-cg.x)*10;B[3][i]=m[i].s*.1*1.;}
  for(int i=0;i<4;i++){for(int j=0;j<4;j++)for(int k=0;k<n;k++)A4[i][j]+=B[i][k]*B[j][k];A4[i][4+i]=1;}
  bool ok=true; for(int i=0;i<4&&ok;i++){int p=i;for(int r=i;r<4;r++)if(fabs(A4[r][i])>fabs(A4[p][i]))p=r;if(fabs(A4[p][i])<1e-9){ok=false;break;}for(int k=0;k<8;k++)swap(A4[i][k],A4[p][k]);double d=A4[i][i];for(int k=0;k<8;k++)A4[i][k]/=d;for(int r=0;r<4;r++)if(r!=i){double f=A4[r][i];for(int k=0;k<8;k++)A4[r][k]-=f*A4[i][k];}}
  double fa[4][16]={}; if(ok)for(int ax=0;ax<4;ax++){double mx=0;for(int i=0;i<n;i++){for(int j=0;j<4;j++)fa[ax][i]+=B[j][i]*A4[j][4+ax];mx=max(mx,ax?fabs(fa[ax][i]):fa[ax][i]);}for(int i=0;i<n;i++)fa[ax][i]*=(ax?.5:1.)/max(mx,1e-9);}
  for(int i=0;i<n;i++)fa[0][i]=max(0.,fa[0][i]);
  double sumf=0;for(int i=0;i<n;i++)sumf+=fa[0][i]; double hov=W*G/max(1e-6,sumf*T1);
  // tune: same recipe for every drone: loop speed WC rad/s from its own inertia and its own motors
  double WC=envd("WC",20),WCY=envd("WCY",6),DR=envd("DR",.015),IR=envd("IR",1.); double K[4]={}; for(int i=0;i<n;i++){K[1]+=fa[1][i]*T1*-(m[i].r.y-cg.y);K[2]+=fa[2][i]*T1*(m[i].r.x-cg.x);K[3]+=fa[3][i]*Q1*m[i].s;}
  double Pr=min(.6,WC*J[0][0]/max(1e-9,K[1])),Pp=min(.6,WC*J[1][1]/max(1e-9,K[2])),Py=min(2.,WCY*J[2][2]/max(1e-9,K[3]));
  if(c>7||!ok){printf("{\"ok\":%s,\"n\":%d,\"mass\":%.4f,\"T1\":%.2f,\"V\":%.2f,\"hover\":%.4f,\"P\":[%.4f,%.4f,%.4f],\"J\":[%.5f,%.5f,%.5f],\"cg\":[%.4f,%.4f],\"d\":0,\"why\":\"no mix\"}\n",ok?"true":"false",n,W,T1,V0,hov,Pr,Pp,Py,J[0][0],J[1][1],J[2][2],cg.x,cg.y);return 0;}
  mkdir(wd.c_str(),0755);mkdir((wd+"/scripts").c_str(),0755);unlink((wd+"/eeprom.bin").c_str());
  {FILE*f=fopen((wd+"/scripts/evo.lua").c_str(),"w");for(int i=0;i<n;i++)fprintf(f,"MotorsMatrix:add_motor_raw(%d,%.5f,%.5f,%.5f,%d)\nMotorsMatrix:set_throttle_factor(%d,%.5f)\n",i,fa[1][i],fa[2][i],fa[3][i],i+1,i,fa[0][i]);
   fprintf(f,"assert(MotorsMatrix:init(%d),'mix')\nmotors:set_frame_string('evo')\nlocal function u() if not arming:is_armed() and ahrs:healthy() and ahrs:initialised() and millis():tofloat()>9000 then arming:arm_force() end return u,100 end\nreturn u,1000\n",n);fclose(f);}
  {FILE*f=fopen((wd+"/p.parm").c_str(),"w");
   fprintf(f,"SIM_SPEEDUP 500\nSIM_RATE_HZ 800\nFRAME_CLASS 15\nFRAME_TYPE 1\nSCR_ENABLE 1\nSCR_HEAP_SIZE 200000\nLOG_BACKEND_TYPE %d\nARMING_SKIPCHK -1\nFS_THR_ENABLE 0\nFS_CRASH_CHECK 0\nFS_EKF_ACTION 0\nFS_VIBE_ENABLE 0\nFS_GCS_ENABLE 0\nFENCE_ENABLE 0\nINITIAL_MODE 2\nDISARM_DELAY 0\n",(int)envd("LOG",0));
   for(int i=1;i<=6;i++)fprintf(f,"FLTMODE%d 2\n",i); for(int i=0;i<8;i++)fprintf(f,"SERVO%d_FUNCTION %d\n",i+1,i<n?33+i:0);
   for(int i=1;i<=5;i++)fprintf(f,"RC%d_MIN 1000\nRC%d_MAX 2000\nRC%d_TRIM %d\n",i,i,i,i==3?1000:1500);
   fprintf(f,"INS_ACCOFFS_X .001\nINS_ACCOFFS_Y .001\nINS_ACCOFFS_Z .001\nINS_ACC2OFFS_X .001\nINS_ACC2OFFS_Y .001\nINS_ACC2OFFS_Z .001\nINS_ACCSCAL_X 1.001\nINS_ACC2SCAL_X 1.001\nCOMPASS_OFS_X 5\nCOMPASS_OFS_Y 13\nCOMPASS_OFS_Z -18\nCOMPASS_OFS2_X 5\nCOMPASS_OFS2_Y 13\nCOMPASS_OFS2_Z -18\nCOMPASS_OFS3_X 5\nCOMPASS_OFS3_Y 13\nCOMPASS_OFS3_Z -18\n");
   fprintf(f,"BATT_MONITOR 4\nATC_ANGLE_MAX 80\nPILOT_SPD_UP 5\nPILOT_ACC_Z 5\nMOT_PWM_MIN 1000\nMOT_PWM_MAX 2000\nMOT_SPIN_ARM .03\nMOT_SPIN_MIN .05\nMOT_SPIN_MAX 1\nMOT_THST_EXPO .49\nMOT_HOVER_LEARN 0\nMOT_THST_HOVER %.4f\nMOT_BAT_VOLT_MAX 0\nMOT_YAW_HEADROOM 200\n",min(.68,max(.125,hov)));
   fprintf(f,"INS_GYRO_FILTER 75\nATC_ACCEL_R_MAX 0\nATC_ACCEL_P_MAX 0\nATC_ACCEL_Y_MAX 0\nATC_INPUT_TC .15\nATC_RAT_RLL_P %.5f\nATC_RAT_RLL_I %.5f\nATC_RAT_RLL_D %.6f\nATC_RAT_PIT_P %.5f\nATC_RAT_PIT_I %.5f\nATC_RAT_PIT_D %.6f\nATC_RAT_YAW_P %.5f\nATC_RAT_YAW_I %.5f\nATC_RAT_YAW_D 0\nATC_ANG_RLL_P %.2f\nATC_ANG_PIT_P %.2f\nATC_ANG_YAW_P %.2f\nATC_RAT_RLL_FLTD 37\nATC_RAT_PIT_FLTD 37\nATC_RAT_RLL_FLTT 37\nATC_RAT_PIT_FLTT 37\nATC_RAT_YAW_FLTE 5\nATC_THR_MIX_MAN .5\nATC_THR_MIX_MAX .9\n",Pr,Pr*IR,Pr*DR,Pp,Pp*IR,Pp*DR,Py,Py*.1,envd("AP",5),envd("AP",5),envd("APY",3));
   double h=max(.125,min(.6,hov)); fprintf(f,"PSC_D_ACC_P %.4f\nPSC_D_ACC_I %.4f\n",h*envd("AZ",.25),2*h*envd("AZ",.25));
   if(getenv("EXTRA")){string e=getenv("EXTRA");for(char&ch:e){if(ch==';')ch='\n';if(ch=='=')ch=' ';}fprintf(f,"%s\n",e.c_str());}
   fclose(f);}
  int fd=socket(AF_INET,SOCK_DGRAM,0);int one=1;setsockopt(fd,SOL_SOCKET,SO_REUSEADDR,&one,sizeof one);sockaddr_in sa{};sa.sin_family=AF_INET;sa.sin_port=htons(9002+10*inst);sa.sin_addr.s_addr=inet_addr("127.0.0.1");if(bind(fd,(sockaddr*)&sa,sizeof sa)){perror("bind");return 1;}
  timeval tv{3,0};setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&tv,sizeof tv);
  string bin=getenv("SITL")?getenv("SITL"):string(getenv("HOME"))+"/ardupilot/build/sitl/bin/arducopter";
  pid_t pid=fork(); if(!pid){if(chdir(wd.c_str()))_exit(1);close(fd);int o=open("sitl.log",O_CREAT|O_TRUNC|O_WRONLY,0644);dup2(o,1);dup2(o,2);int z=open("/dev/null",O_RDONLY);dup2(z,0);string I="-I"+to_string(inst);
    execl(bin.c_str(),"arducopter","--model","JSON:127.0.0.1","--home","-35.363262,149.165237,584,0",I.c_str(),"--defaults","p.parm","--serial0","none","--serial1","none","--serial2","none","--serial4","none","--serial5","none","--serial6","none","--serial7","none","--serial8","none","--serial9","none",(char*)0);_exit(1);}
  mt19937 rg(seed);normal_distribution<double> N(0,1);
  V p,v,w,gu,gw;Q q;double t=0,Vb=VOC,Ib=0;bool gnd=true,crash=false;double tarm=-1,t0=-1,x0=0,y0=0,tcr=-1,best=0,vmax=0,lean=0,maxlean=0,zmin=1e9,zmax=0,Isum=0,wob=0;int nw=0;string why="finished"; double rc[5]={1500,1500,1000,1500,1500};
  uint8_t buf[256];char js[1024];uint32_t fc0=0;long steps=0;FILE*tf=trk!="-"?fopen(trk.c_str(),"wb"):0;double tn=0;sockaddr_in from;socklen_t fl; uint16_t pwm[32]={};
  double CLIMB=3,SET=2,TEND=60; bool up=false;
  while(true){
    fl=sizeof from;ssize_t r=recvfrom(fd,buf,sizeof buf,0,(sockaddr*)&from,&fl);if(r<40){why="sim stopped";break;}
    uint16_t rate;uint32_t fc;memcpy(&rate,buf+2,2);memcpy(&fc,buf+4,4);memcpy(pwm,buf+8,r>=72?64:32);if(rate<100)rate=400;
    if(steps&&fc==fc0&&0)continue;fc0=fc;steps++;double dt=1./rate;t+=dt;
    // pilot
    if(tarm<0&&pwm[0]>1010)tarm=t;
    if(tarm>0){double s=t-tarm; if(s>1)rc[2]=2000;if(s>1+CLIMB)rc[2]=1500; if(s>1+CLIMB+SET){if(t0<0){t0=t;x0=p.x;y0=p.y;}rc[1]=1000;}}
    if(tarm<0&&t>60){why="did not arm";break;}
    // wind: soft gusts, fresh every flight
    double k=dt/1.0,sg=.8*sqrt(2*k);gu=gu*(1-k)+V{N(rg),N(rg),N(rg)*.6}*sg;double kw=dt/.3,sw=.25*sqrt(2*kw);gw=gw*(1-kw)+V{N(rg),N(rg),N(rg)*.4}*sw;
    V vab=rti(q,v-gu);V wa=w-gw;
    // motors, propellers
    V F,Mo;double Itot=0;
    for(int i=0;i<n;i++){Mot&e=m[i];double u=min(1.,max(0.,(pwm[i]-1000)/1000.));V re=e.r-cg;V vl=vab+cr(wa,re);double rps=e.w/(2*PI);
      double va=-vl.z,Jx=rps>5?va/(rps*D):0;Jx=max(-.5,min(1.3,Jx));double T=CT0*itp(TT,Jx)*RHO*rps*rps*pow(D,4),Qp=CP0*itp(TP,Jx)/(2*PI)*RHO*rps*rps*pow(D,5);if(Qp<0)Qp=0;
      double I=(u*Vb-e.w*Kt)/RM;if(I<0)I*=.3;double dw=(I*Kt-Qp)/JR;e.w=max(0.,e.w+dw*dt);e.T=T;e.I=I;Itot+=max(0.,I)*u;
      double vi=hypot(vl.x,vl.y),mu=vi/max(20.,e.w*D/2);double H=min(.5*mu,.3)*max(0.,T);V f{0,0,-T};if(vi>1e-3){f.x-=H*vl.x/vi;f.y-=H*vl.y/vi;}
      double vm=nm(vl);f=f-vl*(.5*RHO*CDA_M*vm);F=F+f;Mo=Mo+cr(re,f);Mo.z+=e.s*(Qp+JR*dw);
      V h{0,0,(e.s>0?-1.:1.)*JR*e.w};Mo=Mo-cr(w,h);
      // arm: flow across a flat bar, four strips
      double r2=hypot(e.r.x,e.r.y);V d{e.r.x/r2,e.r.y/r2,0},s{-d.y,d.x,0};for(int j=0;j<4;j++){double rr=.03+L[i]*(j+.5)/4;V rp=V{d.x*rr,d.y*rr,-.005}-cg;V vv=vab+cr(wa,rp);double vs=dt3(vv,s),vz=vv.z,vp=sqrt(vs*vs+vz*vz),l=L[i]/4;V fa2=s*(-.5*RHO*CD_ARM*ARM_T*l*vp*vs)+V{0,0,-.5*RHO*CD_ARM*ARM_W*l*vp*vz};F=F+fa2;Mo=Mo+cr(rp,fa2);}
    }
    Vb=max(5.,VOC-RB*Itot);Ib=Itot;
    {double vm=nm(vab);V f{-.5*RHO*CDA_F*vm*vab.x,-.5*RHO*CDA_S*vm*vab.y,-.5*RHO*CDA_T*vm*vab.z};F=F+f;Mo=Mo+cr(V{0,0,-.015}-cg,f);}
    V acc;
    if(gnd){ if(-F.z>W*G){gnd=false;up=true;}else{p.z=0;v={};w={};q=Q();acc={0,0,-G};} }
    if(!gnd){acc=F*(1/W);V ga=rot(q,acc);ga.z+=G;v=v+ga*dt;p=p+v*dt;V Jw=mv(J,w);w=w+mv(Ji,Mo-cr(w,Jw))*dt;double wn=nm(w);if(wn>200)w=w*(200/wn);
      Q z=q;double hx=.5*dt;q.w+=hx*(-z.x*w.x-z.y*w.y-z.z*w.z);q.x+=hx*(z.w*w.x+z.y*w.z-z.z*w.y);q.y+=hx*(z.w*w.y-z.x*w.z+z.z*w.x);q.z+=hx*(z.w*w.z+z.x*w.y-z.y*w.x);double l=sqrt(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z);q.w/=l;q.x/=l;q.y/=l;q.z/=l;
      if(p.z>=0){double tl=acos(max(-1.,min(1.,rot(q,{0,0,1}).z)))*180/PI;if(t0<0&&tl<15&&v.z<1.5){gnd=true;p.z=0;v={};w={};q=Q();acc={0,0,-G};}else{crash=true;tcr=t;why="crash";}}
    }
    double tl=acos(max(-1.,min(1.,rot(q,{0,0,1}).z)))*180/PI;lean=tl;
    if(t0>0){best=max(best,p.x-x0);vmax=max(vmax,v.x);maxlean=max(maxlean,tl);zmin=min(zmin,-p.z);zmax=max(zmax,-p.z);Isum+=Ib*dt;wob+=(w.x*w.x+w.y*w.y);nw++;}
    if(tf&&tarm>0&&t>=tn){tn=t+.02-1e-9;float o[21]={(float)(t-tarm),(float)(t0>0?t-t0:-1),(float)p.x,(float)p.y,(float)p.z,(float)q.w,(float)q.x,(float)q.y,(float)q.z,(float)v.x,(float)v.y,(float)v.z,(float)Ib};for(int i=0;i<8;i++)o[13+i]=i<n?m[i].w:0;fwrite(o,4,21,tf);}
    if(crash)break; if(t0>0&&t-t0>=RACE)break; if(tarm>0&&!up&&t-tarm>4){why="never took off";break;}
    // reply
    int k2=snprintf(js,sizeof js,"\n{\"timestamp\":%.6f,\"imu\":{\"gyro\":[%.6f,%.6f,%.6f],\"accel_body\":[%.5f,%.5f,%.5f]},\"position\":[%.5f,%.5f,%.5f],\"quaternion\":[%.7f,%.7f,%.7f,%.7f],\"velocity\":[%.5f,%.5f,%.5f],\"rc\":{\"rc_1\":%.0f,\"rc_2\":%.0f,\"rc_3\":%.0f,\"rc_4\":%.0f,\"rc_5\":%.0f},\"battery\":{\"voltage\":%.3f,\"current\":%.2f}}\n",t,w.x,w.y,w.z,acc.x,acc.y,acc.z,p.x,p.y,p.z,q.w,q.x,q.y,q.z,v.x,v.y,v.z,rc[0],rc[1],rc[2],rc[3],rc[4],Vb,Ib);
    sendto(fd,js,k2,0,(sockaddr*)&from,fl);
  }
  kill(pid,SIGKILL);waitpid(pid,0,0);if(tf)fclose(tf);
  double d=0;if(t0>0)d=max(0.,p.x-x0);
  printf("{\"ok\":true,\"d\":%.2f,\"why\":\"%s\",\"t0\":%.2f,\"tcrash\":%.2f,\"side\":%.1f,\"vmax\":%.1f,\"vend\":%.1f,\"lean\":%.0f,\"maxlean\":%.0f,\"alt\":[%.1f,%.1f],\"wob\":%.2f,\"mah\":%.0f,\"n\":%d,\"mass\":%.4f,\"T1\":%.2f,\"hover\":%.4f,\"P\":[%.4f,%.4f,%.4f],\"cg\":[%.4f,%.4f],\"arm_t\":%.2f}\n",d,why.c_str(),t0>0?t0-tarm:-1,tcr>0?(t0>0?tcr-t0:tcr-tarm-6):-1,p.y-y0,vmax,v.x,lean,maxlean,zmin,zmax,nw?sqrt(wob/nw):0,Isum/3.6,n,W,T1,hov,Pr,Pp,Py,cg.x,cg.y,tarm);
}

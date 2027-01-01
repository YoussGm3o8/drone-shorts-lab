// "How many FPS does a drone need to fly?"  One drone, one flight. Physics for ArduPilot's JSON simulator link, and the pilot's sticks.
//   fps INST WORKDIR N SEED TSW TBALL BALLSPEED BALLDIR TEND TRACK|-
// N: how many times a second the flight controller runs (0 = as shipped, 400). TSW: seconds after arming when N starts (0 = from the start).
// TBALL: seconds after arming when the ball hits (0 = no ball). BALLDIR: degrees round the drone it comes from.
// The drone is the 249 g one from flipprop/ (same numbers, ported from quadp.py and flip.py). NED, body forward right down.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
#include <random>
#include <string>
#include <vector>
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
V cr(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} double nm(V a){return sqrt(dot(a,a));}
struct Q{double w=1,x=0,y=0,z=0;};
V rot(Q q,V v){V u{q.x,q.y,q.z};V t=cr(u,v)*2;return v+t*q.w+cr(u,t);} V rti(Q q,V v){q.x=-q.x;q.y=-q.y;q.z=-q.z;return rot(q,v);}
double envd(const char*k,double d){const char*s=getenv(k);return s?atof(s):d;} double cl(double x,double a,double b){return x<a?a:x>b?b:x;}
const double G=9.80665,RHO=1.225,PI=M_PI;
const double Mm=.249,Ix=.00045,Iy=.00055,Iz=.00085,ARM=.107,D=.119,TW=(.249+.300)/.249,TAU=.035,CD1=.015,CD2=.0057,FOOT=.045;
const double KT=.11*RHO*D*D*D*D,KQ=KT*D*.055,SMIN=.1,SMAX=.95,EX=.65;
// room (metres from where it takes off): forward, back, right, left, ceiling. Same as the one drawn.
double XF=1.9,XB=1.6,YR=1.7,YL=1.7,CEIL=2.5;
double BM=.012,BR=.035,BK=2200,BC=2.5;    // ball: mass, radius, stiffness, damping. Foam ball by default
int main(int c,char**a){
  if(c<11){fprintf(stderr,"args\n");return 1;}
  BM=envd("BM",BM);BR=envd("BR",BR);BK=envd("BK",BK);BC=envd("BC",BC);
  int inst=atoi(a[1]);string wd=a[2];int N=atoi(a[3]);unsigned seed=atoi(a[4]);double TSW=atof(a[5]),TB=atof(a[6]),BV=atof(a[7]),BD=atof(a[8])*PI/180,TEND=atof(a[9]);string trk=a[10];
  mkdir(wd.c_str(),0755);unlink((wd+"/eeprom.bin").c_str());
  mt19937 rg(seed*7919+13);normal_distribution<double> ND(0,1);uniform_real_distribution<double> U(-1,1);
  {FILE*f=fopen((wd+"/p.parm").c_str(),"w");
   fprintf(f,"SIM_SPEEDUP 500\nSIM_RATE_HZ 800\nFRAME_CLASS 1\nFRAME_TYPE 1\nLOG_BACKEND_TYPE %d\nARMING_SKIPCHK -1\nFS_THR_ENABLE 0\nFS_EKF_ACTION 0\nFS_VIBE_ENABLE 0\nFS_GCS_ENABLE 0\nFENCE_ENABLE 0\nDISARM_DELAY 0\nINITIAL_MODE 5\n",(int)envd("LOG",0));
   if(envd("LOG",0))fprintf(f,"LOG_BITMASK 131071\n");
   for(int i=1;i<=6;i++)fprintf(f,"FLTMODE%d 5\n",i);for(int i=0;i<4;i++)fprintf(f,"SERVO%d_FUNCTION %d\n",i+1,33+i);
   for(int i=1;i<=8;i++)fprintf(f,"RC%d_MIN 1000\nRC%d_MAX 2000\nRC%d_TRIM %d\n",i,i,i,i==3?1000:1500);
   fprintf(f,"INS_ACCOFFS_X .001\nINS_ACCOFFS_Y .001\nINS_ACCOFFS_Z .001\nINS_ACC2OFFS_X .001\nINS_ACC2OFFS_Y .001\nINS_ACC2OFFS_Z .001\nINS_ACCSCAL_X 1.001\nINS_ACC2SCAL_X 1.001\nCOMPASS_OFS_X 5\nCOMPASS_OFS_Y 13\nCOMPASS_OFS_Z -18\nCOMPASS_OFS2_X 5\nCOMPASS_OFS2_Y 13\nCOMPASS_OFS2_Z -18\nCOMPASS_OFS3_X 5\nCOMPASS_OFS3_Y 13\nCOMPASS_OFS3_Z -18\n");
   // the same tune the other shorts use for this drone, for every N
   fprintf(f,"BATT_MONITOR 4\nMOT_SPIN_MIN .1\nMOT_SPIN_MAX .95\nMOT_SPIN_ARM .05\nMOT_THST_EXPO .65\nMOT_THST_HOVER .44\nMOT_HOVER_LEARN 0\nMOT_BAT_VOLT_MAX 0\nMOT_PWM_MIN 1000\nMOT_PWM_MAX 2000\nINS_GYRO_FILTER 80\nINS_ACCEL_FILTER 40\nSIM_VIB_MOT_MAX 0\nSIM_ACC1_RND .05\nSIM_GPS1_NUMSATS 20\n"
     "ATC_RAT_RLL_P .10\nATC_RAT_RLL_I .10\nATC_RAT_RLL_D .0025\nATC_RAT_PIT_P .10\nATC_RAT_PIT_I .10\nATC_RAT_PIT_D .0025\nATC_RAT_YAW_P .4\nATC_RAT_YAW_I .05\nATC_ANG_RLL_P 10\nATC_ANG_PIT_P 10\nATC_ANG_YAW_P 5\n");
   if(getenv("EXTRA")){string e=getenv("EXTRA");for(char&ch:e){if(ch==';')ch='\n';if(ch=='=')ch=' ';}fprintf(f,"%s\n",e.c_str());}
   fclose(f);}
  int fd=socket(AF_INET,SOCK_DGRAM,0),one=1;setsockopt(fd,SOL_SOCKET,SO_REUSEADDR,&one,sizeof one);sockaddr_in sa{};sa.sin_family=AF_INET;sa.sin_port=htons(9002+10*inst);sa.sin_addr.s_addr=inet_addr("127.0.0.1");if(bind(fd,(sockaddr*)&sa,sizeof sa)){perror("bind");return 1;}
  timeval tv{4,0};setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&tv,sizeof tv);
  string bin=getenv("SITL")?getenv("SITL"):string(getenv("HOME"))+"/ardupilot/build/sitl/bin/arducopter";
  pid_t pid=fork();if(!pid){if(chdir(wd.c_str()))_exit(1);close(fd);int o=open("sitl.log",O_CREAT|O_TRUNC|O_WRONLY,0644);dup2(o,1);dup2(o,2);int z=open("/dev/null",O_RDONLY);dup2(z,0);string I="-I"+to_string(inst);
    execl(bin.c_str(),"arducopter","--model","JSON:127.0.0.1","--home","36.8,10.2,5,0",I.c_str(),"--defaults","p.parm","--serial0","none","--serial1","none","--serial2","none","--serial4","none","--serial5","none","--serial6","none","--serial7","none","--serial8","none","--serial9","none",(char*)0);_exit(1);}
  // what makes one flight differ from the next: motors within 3 %, balance within 2 mm, room air, start heading of the noise
  double mk[4];for(double&x:mk)x=1+.03*U(rg);V cg{.002*U(rg),.002*U(rg),0};double AIR=envd("AIR",.12);
  double ar=ARM*sqrt(.5);V arm[4]={{ar,ar,0},{-ar,-ar,0},{ar,-ar,0},{-ar,ar,0}};int sp[4]={1,1,-1,-1};double rmax=sqrt(TW*Mm*G/4/KT),rps[4]={};
  double rr=.165*sqrt(.5);V pts[]={{.07,.07,FOOT},{.07,-.07,FOOT},{-.07,.07,FOOT},{-.07,-.07,FOOT},{rr,rr,-.012},{rr,-rr,-.012},{-rr,rr,-.012},{-rr,-rr,-.012},{0,0,-.035},{.09,0,.01},{-.09,0,.01}};
  V p{0,0,-FOOT},v,w,wnd,wmo;Q q;V bp{0,0,-50},bv;int bs=0;double thit=-1,impulse=0,wk=0;
  double t=0,tarm=-1,ttilt=-1,tcrash=-1,zmn=9,zmx=0,mxl=0,far=0,wob=0;int nw=0;double hz=0,hz2=0;string why="finished";
  uint8_t buf[256];char js[1024];FILE*tf=trk!="-"?fopen(trk.c_str(),"wb"):0;double tn=0;sockaddr_in from;socklen_t fl;uint16_t pwm[32]={};V acc{0,0,-G};double rc[8]={1500,1500,1000,1500,1500,1500,1500,1000};
  double TKO=envd("TKO",1.35),THR=envd("THR",1800);
  while(true){
    fl=sizeof from;ssize_t r=recvfrom(fd,buf,sizeof buf,0,(sockaddr*)&from,&fl);if(r<40){why="sim stopped";break;}
    uint16_t rate;memcpy(&rate,buf+2,2);memcpy(pwm,buf+8,r>=72?64:32);if(rate<100)rate=400;double dt=1./rate;t+=dt;
    {static double HOLD=envd("HOLD",0),tnx=0;static uint16_t held[32]; // cross-check: brain at 400, but the motors only listen HOLD times a second
     if(HOLD>0&&tarm>0&&t-tarm>=5){if(t>=tnx-1e-7){if(tnx<t-1)tnx=t;tnx+=1/HOLD;memcpy(held,pwm,sizeof held);}memcpy(pwm,held,sizeof held);}}
    if(tarm<0&&pwm[0]>1010)tarm=t; double s=tarm>0?t-tarm:-1;
    if(tarm<0){if(t>14){rc[2]=1000;rc[3]=2000;}if(t>60){why="did not arm";break;}}else{rc[3]=1500;rc[2]=s<1?1000:s<1+TKO?THR:1500;}
    rc[7]=(N>0&&s>=TSW&&s>=0)?1000+N:1000;
    // room air: slow swirls the drone makes itself, plus small quick kicks on the body
    {double k=dt/.8,sg=AIR*sqrt(2*k);wnd=wnd*(1-k)+V{ND(rg),ND(rg),ND(rg)*.6}*sg;double k2=dt/.05,s2=.0006*(AIR/.12)*sqrt(2*k2);wmo=wmo*(1-k2)+V{ND(rg),ND(rg),ND(rg)*.3}*s2;}
    if(TB>0&&bs==0&&s>=TB-.45){ // throw the ball so that it arrives at the front or side motor .45 s later if the drone stays where it is now
      double T=.45;V tg=p+rot(q,V{cos(BD),sin(BD),0}*envd("BOFF",.095)+V{0,0,-envd("BUP",.012)});V from2=tg+V{cos(BD),sin(BD),0}*(BV*T);from2.z=tg.z+envd("BZ",.25);bp=from2;bv=(tg-from2)*(1/T);bv.z-=.5*G*T;
      for(int it=0;it<8;it++){V x=from2,u=bv;double hh=.001;for(double tt=0;tt<T;tt+=hh){V ac=V{0,0,G}-u*(.5*RHO*.47*PI*BR*BR*nm(u)/BM);u=u+ac*hh;x=x+u*hh;}bv=bv+(tg-x)*(1/T);}bs=1;}   // aim with the air drag in
    const int SUB=6;double h=dt/SUB;V asum;
    for(int k=0;k<SUB;k++){
      V F,M;double hgt=max(.02,-p.z);bool upr=rot(q,V{0,0,-1}).z<-.7;double ge=upr?1/(1-min(pow(.0595/(4*hgt),2),.35)):1;
      for(int i=0;i<4;i++){double x=(pwm[i]-1000)/1000.,u=cl((x-SMIN)/(SMAX-SMIN),0,1),th=(1-EX)*u+EX*u*u,tg=x>.02?max(rmax*sqrt(th),.12*rmax):0;rps[i]+=(tg-rps[i])*min(1.,h/TAU);
        double T=KT*rps[i]*rps[i]*mk[i]*ge;F.z-=T;V ra=arm[i]-cg;M=M+cr(ra,V{0,0,-T});M.z+=sp[i]*KQ*rps[i]*rps[i]*mk[i];}
      V vb=rti(q,v-wnd);double sv=nm(vb);F=F-V{vb.x,vb.y,vb.z*1.3}*(CD1+CD2*sv);M=M-V{w.x*(.004+.002*fabs(w.x))*.05,w.y*(.004+.002*fabs(w.y))*.05,w.z*(.004+.002*fabs(w.z))*.05};M=M+wmo;
      // floor, walls, ceiling
      double kz=Mm*G*4/.02/4,cz=sqrt(kz*Mm/4);
      for(V e:pts){V x=p+rot(q,e),vv=v+rot(q,cr(w,e));struct{V n;double pen;}W[6]={{{0,0,-1},x.z},{{0,0,1},-CEIL-x.z},{{-1,0,0},x.x-XF},{{1,0,0},-XB-x.x},{{0,-1,0},x.y-YR},{{0,1,0},-YL-x.y}};
        for(auto&o:W)if(o.pen>0){double vn=dot(vv,o.n),Nn=max(0.,2*kz*o.pen-cz*vn);V vt=vv-o.n*vn;double ht=nm(vt),f=min(.5*Nn,25*Mm*ht)/(ht+1e-6);V fe=o.n*Nn-vt*f;V fb=rti(q,fe);F=F+fb;M=M+cr(e,fb);}}
      // foam ball
      if(bs){V fb2;V d=rti(q,bp-p);double best=1e9;V cp;double rad=0; for(int i=-1;i<4;i++){V e;double r0;if(i<0){e={cl(d.x,-.06,.06),0,0};r0=.028;}else{double L=ARM+.0,l=cl(dot(d,arm[i])/(ARM*ARM),0,1);e=arm[i]*l;r0=l>.95?.014:.008;(void)L;}double g=nm(d-e)-r0;if(g<best){best=g;cp=e;rad=r0;}}
        double pen=BR-best;if(pen>0&&pen<.06){V n=d-cp;double l=nm(n);if(l>1e-6){n=n*(1/l);V cpp=cp+n*rad;V vr=rti(q,bv-v)-cr(w,cpp);double vn=dot(vr,n);double f=max(0.,BK*pen-BC*vn);V fo=n*f;V vt=vr-n*vn;double ht=nm(vt);fo=fo-vt*(min(.4*f,1.*ht)/(ht+1e-6));F=F-fo;M=M-cr(cpp,fo);fb2=rot(q,fo);impulse+=f*h;if(thit<0)thit=s;}}
        double bs2=nm(bv);V ab=fb2*(1/BM)+V{0,0,G}-bv*(.5*RHO*.47*PI*BR*BR*bs2/BM);bv=bv+ab*h;bp=bp+bv*h;
        if(bp.z>-BR){bp.z=-BR;if(bv.z>0)bv.z*=-.55;bv.x*=.9;bv.y*=.9;if(fabs(bv.z)<.15)bv.z=0;} if(bp.x>XF-BR&&bv.x>0&&thit>=0){bp.x=XF-BR;bv.x*=-.5;}if(bp.x<-XB+BR&&bv.x<0&&thit>=0){bp.x=-XB+BR;bv.x*=-.5;}if(bp.y>YR-BR&&bv.y>0&&thit>=0){bp.y=YR-BR;bv.y*=-.5;}if(bp.y<-YL+BR&&bv.y<0&&thit>=0){bp.y=-YL+BR;bv.y*=-.5;}}
      acc=F*(1/Mm);asum=asum+acc;V ga=rot(q,acc);ga.z+=G;v=v+ga*h;p=p+v*h;V Jw{Ix*w.x,Iy*w.y,Iz*w.z};V mo=M-cr(w,Jw);w=w+V{mo.x/Ix,mo.y/Iy,mo.z/Iz}*h;
      Q z=q;double hx=.5*h;q.w+=hx*(-z.x*w.x-z.y*w.y-z.z*w.z);q.x+=hx*(z.w*w.x+z.y*w.z-z.z*w.y);q.y+=hx*(z.w*w.y-z.x*w.z+z.z*w.x);q.z+=hx*(z.w*w.z+z.x*w.y-z.y*w.x);double l=sqrt(q.w*q.w+q.x*q.x+q.y*q.y+q.z*q.z);q.w/=l;q.x/=l;q.y/=l;q.z/=l;
    }
    acc=asum*(1./SUB);
    double tl=acos(cl(rot(q,{0,0,1}).z,-1,1))*180/PI;
    if(s>=max(TSW,1.)){if(tl>70&&ttilt<0)ttilt=s; if(ttilt<0){mxl=max(mxl,tl);if(s>4){zmn=min(zmn,-p.z);zmx=max(zmx,-p.z);}far=max(far,hypot(p.x,p.y));}}
    if(s>4&&ttilt<0){double lw=hypot(w.x,w.y);wob+=lw*lw;hz+=tl;nw++;}
    if(s>3.5&&-p.z<FOOT+.02&&tcrash<0)tcrash=s; if(s>1.5&&ttilt>0&&-p.z<.12&&tcrash<0)tcrash=s;
    if(tf&&tarm>0&&t>=tn){tn+=1/240.;if(tn<t-.1)tn=t;float o[24]={(float)s,(float)p.x,(float)p.y,(float)p.z,(float)q.w,(float)q.x,(float)q.y,(float)q.z,(float)v.x,(float)v.y,(float)v.z,(float)w.x,(float)w.y,(float)w.z,(float)rps[0],(float)rps[1],(float)rps[2],(float)rps[3],(float)bp.x,(float)bp.y,(float)bp.z,(float)bs,(float)(thit>=0),(float)pwm[0]};fwrite(o,4,24,tf);}
    if(s>=TEND)break; if(ttilt>0&&s>ttilt+envd("AFTER",.5)&&trk=="-"){why="tumbled";break;}
    double volt=12.4;int k2=snprintf(js,sizeof js,"\n{\"timestamp\":%.6f,\"imu\":{\"gyro\":[%.6f,%.6f,%.6f],\"accel_body\":[%.5f,%.5f,%.5f]},\"position\":[%.5f,%.5f,%.5f],\"quaternion\":[%.7f,%.7f,%.7f,%.7f],\"velocity\":[%.5f,%.5f,%.5f],\"rc\":{\"rc_1\":%.0f,\"rc_2\":%.0f,\"rc_3\":%.0f,\"rc_4\":%.0f,\"rc_5\":%.0f,\"rc_6\":%.0f,\"rc_7\":%.0f,\"rc_8\":%.0f},\"battery\":{\"voltage\":%.3f,\"current\":%.2f}}\n",t,w.x,w.y,w.z,acc.x,acc.y,acc.z,p.x,p.y,p.z,q.w,q.x,q.y,q.z,v.x,v.y,v.z,rc[0],rc[1],rc[2],rc[3],rc[4],rc[5],rc[6],rc[7],volt,6.);
    sendto(fd,js,k2,0,(sockaddr*)&from,fl);
  }
  kill(pid,SIGKILL);waitpid(pid,0,0);if(tf)fclose(tf);
  printf("{\"n\":%d,\"seed\":%u,\"why\":\"%s\",\"tarm\":%.1f,\"tumble\":%.2f,\"crash\":%.2f,\"maxtilt\":%.1f,\"meantilt\":%.2f,\"wob\":%.3f,\"alt\":[%.2f,%.2f],\"far\":%.2f,\"hit\":%.3f,\"imp\":%.4f,\"dir\":%.0f,\"bv\":%.1f}\n",N,seed,why.c_str(),tarm,ttilt,tcrash,mxl,nw?hz/nw:0,nw?sqrt(wob/nw):0,zmn,zmx,far,thit,impulse,BD*180/PI,BV);
}

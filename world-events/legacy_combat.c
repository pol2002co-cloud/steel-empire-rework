/* Original message 2005 resolves a single projectile impact. Operate on a
   private copy: the native projectile may still visit another target. */
#define LG_MARK 0x40000000u
typedef u32 (TC *LGMessage)(u32,u32,u32,u32);
static u32 lg_chief(u32 b){
 if(!b)return 0;
 u32 a=V(b+0x4c);if(!a||V(a)!=1)return 0;
 u32 p=V(a+0x34);return p&&(V(p+0x80)&LG_MARK)?p:0;
}
static u32 lg_actor(u32 b,int enemy,int i){
 u32 slots=b+(enemy?0x36c:0x228);
 u32 p=i==81?V(b+0x4b0):V(slots+4*i);
 if(i==81&&p)for(int k=0;k<81;k++)if(V(slots+4*k)==p)return 0;
 return p&&V(p+8)==V(b+(enemy?0x50:0x4c))?p:0;
}
static u32 lg_source(u32 b,u32 src){
 if(!src)return 0;
 for(int i=0;i<82;i++){
  u32 a=lg_actor(b,0,i);if(!a)continue;
  if(a==src)return a;
  if(V(a)==0x463268&&V(a+0xf8)==src)return a;
  if(V(a)==0x463298){u32 n=V(a+0x148);for(u32 k=0;k<n&&k<20;k++)if(V(a+0xf8+4*k)==src)return a;}
 }return 0;
}
static int lg_live(u32 a){return a&&V(a+0x138)&&(int)V(a+0x54)>0;}
static void lg_restore(u32 a,u32 pct){
 if(!lg_live(a))return;
 u32 cap=V(a+0x58),hp=V(a+0x54);if(hp>=cap)return;
 u32 gain=cap/100*pct+(cap%100)*pct/100+1;
 V(a+0x54)=gain>=cap-hp?cap:hp+gain;
}
EXPORT void SC we_legacy_order(u32 b,u32 skill){
 if(skill>=5||!lg_chief(b))return;
 EXRuntime *rt=exp_get(1);if(!rt)return;
 rt->order_board=b;rt->order=skill+1;
 if(skill==1)for(int i=0;i<82;i++)lg_restore(lg_actor(b,0,i),100);
 if(skill==4){
  /* Charm also leaves every surviving enemy shaken, including enemies
     that resisted the base command. */
  for(int i=0;i<82;i++){u32 a=lg_actor(b,1,i);if(lg_live(a))V(a+0x64)=V(a+0x64)/2;}
 }
}
static LGMessage lg_handler(u32 a){
 switch(V(a)){case 0x46320c:return (LGMessage)0x43e2f0;
 case 0x463268:return (LGMessage)0x43fa40;
 case 0x463298:return (LGMessage)0x441180;default:return 0;}
}
static int lg_distance(u32 a,u32 b){
 /* Actor +20/+24 are combat canvas coordinates in native pixels. */
 int dx=(int)V(a+0x20)-(int)V(b+0x20),dy=(int)V(a+0x24)-(int)V(b+0x24);
 return dx>=-75&&dx<=75&&dy>=-50&&dy<=50;
}
static int lg_roll(int chance){return ((u32 (*)(void))0x45046d)()%100<(u32)chance;}
static int lg_stat(u32 a,int base,int mod){
 int v=(int)V(a+base)+(int)V(a+mod);return v>0?v:0;
}
static void lg_hit(u32 a,const u32 *original,u32 extra,u32 order,u32 pass,u32 src,int secondary,int friendly){
 u32 pkt[13];for(int j=0;j<13;j++)pkt[j]=original[j];
 int defense=lg_stat(a,0x70,0xec),dodge=lg_stat(a,0x78,0xe4);
 if(friendly){
  for(int j=3;j<=6;j++)pkt[j]=pkt[j]-pkt[j]/4; /* Architect: allied cover. */
 }else{
  if(order==3){pkt[2]=dodge+101;pkt[0]=1;}
  else if(pass&2)pkt[2]+=40;
  if((pass&128)&&!pkt[0]&&lg_roll(35))pkt[0]=1;
  for(int j=3;j<=6;j++){
   if(secondary)pkt[j]=(pkt[j]+1)/2;
   if((pass&1)&&V(src+0x54)<=V(src+0x58)/2)pkt[j]+=pkt[j]/2;
   if(order==1)pkt[j]+=defense;
  }
 }
 lg_handler(a)(a,2005,PTR(pkt),extra);
}
EXPORT void SC we_legacy_impact(u32 a,u32 packet,u32 extra,u32 native){
 u32 b=V(a+4),chief=lg_chief(b);
 if(!chief||!packet){((LGMessage)native)(a,2005,packet,extra);return;}
 u32 pass=V(chief+0x80)&255;
 if(V(a+8)==V(b+0x4c)){
  if(pass&64)lg_hit(a,(u32 *)packet,extra,0,0,0,0,1);
  else ((LGMessage)native)(a,2005,packet,extra);
  return;
 }
 u32 src=lg_source(b,V(packet+0x30));
 if(!src||V(a+8)!=V(b+0x50)||!lg_live(a)){((LGMessage)native)(a,2005,packet,extra);return;}
 EXRuntime *rt=exp_get(0);u32 order=rt&&rt->order_board==b?rt->order:0;
 u32 hp=V(a+0x54);
 lg_hit(a,(u32 *)packet,extra,order,pass,src,0,0);
 if(order==4){
  for(int i=0;i<82;i++){
   u32 other=lg_actor(b,1,i);
   if(other&&other!=a&&lg_live(other)&&lg_handler(other)&&lg_distance(a,other))
    lg_hit(other,(u32 *)packet,extra,order,pass,src,1,0);
  }
 }
 if(V(a+0x54)>=hp||!lg_live(src))return;
 if(pass&4)lg_restore(src,8);
 if((pass&8)&&lg_roll(25))V(src+0x64)=V(src+0x68);
 if(pass&16)V(a+0x64)=V(a+0x64)>10?V(a+0x64)-10:0;
 if(pass&32)if(V(src)==0x463268||V(src)==0x463298)lg_restore(src,12);
}


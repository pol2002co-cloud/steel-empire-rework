/* Original message 2005 resolves a single projectile impact. Operate on a
   private copy: the native projectile may still visit another target. */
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
static int lg_distance(u32,u32);
/* Tactical state is scoped to the encounter. Character choices stay on the
   person and never get mixed into the command bitmask or the global save. */
typedef struct {
 u32 board,leader,turn,spent,action,trait,active,preview,press;
 u32 focus,guard,blocks,strikers[3],sum,hits;
 u32 spotted,spotter,observe_used,life_used,banner_used,reserve_used;
 u32 first_wave[82],armor[82],parry[82],parried[82];
 u32 aim,source,fx,age,notify;
 const char *notice;
} LGField;
typedef char CheckLGField[(sizeof(LGField)<=sizeof(((EXRuntime *)0)->legacy_runtime))?1:-1];
static const char *const lg_order_name[]={"","격려","회복","질타","노호","현혹"};
static void lg_flash(LGField *f,const char *label){
 f->notice=label;f->notify=44;
}
static LGField *lg_field(u32 b,u32 p,EXRuntime *rt){
 LGField *f=(LGField *)rt->legacy_runtime;
 if(f->board!=b||f->leader!=p){
    memset(f,0,sizeof(*f));f->board=b;f->leader=p;
    f->action=lg_choice(p,0);f->trait=lg_choice(p,1);
    f->turn=V(b+0x1e0);
    for(int k=0;k<82;k++)f->first_wave[k]=lg_actor(b,1,k);
 }
 if(f->turn!=V(b+0x1e0)){
    f->turn=V(b+0x1e0);f->active=f->preview=0;
    f->observe_used=f->spotted=f->focus=f->guard=f->blocks=0;
    memset(f->parry,0,sizeof(f->parry));
    memset(f->parried,0,sizeof(f->parried));
 }
 return f;
}
EXPORT void SC we_lg_reset(void){
 EXRuntime *rt=exp_get(0);if(!rt)return;
 memset(rt->legacy_runtime,0,sizeof(rt->legacy_runtime));
 rt->order=rt->order_board=0;
}
static int lg_index(u32 b,u32 a,int enemy){
 if(!a)return -1;
 for(int k=0;k<82;k++)if(lg_actor(b,enemy,k)==a)return k;
 return -1;
}
static int lg_blade(u32 a){
 if(V(a)!=0x46320c)return 0;
 u32 p=V(a+0x15c);return samurai(p)&&V(p+0xb4)==83;
}
static int lg_machine(u32 a){return V(a)==0x463268||V(a)==0x463298;}
static int lg_boss(EXRuntime *rt,u32 b,u32 a){
 const EXSave *s=&rt->save;
 return rt->raid_battle&&!rt->siege_front&&!rt->siege_native&&s->raid_kind>=3&&s->raid_kind<=6&&!s->war&&
        !s->convoy_battle&&!s->roaming_battle&&!s->defense_battle&&s->east_stage!=3&&a==V(b+0x204);
}
static u32 lg_fps(void){u32 fps=V(0x48d380);return fps&&fps<=240?fps:30;}
static u32 lg_weapons(u32 a){
 if(V(a)==0x463298)return V(a+0x148)>20?20:V(a+0x148);
 return 1;
}
static u32 lg_weapon(u32 a,u32 k){
 if(!lg_machine(a))return a;
 return V(a+0xf8+4*k);
}
static u32 lg_remaining(u32 a){
 u32 fastest=0;
 for(u32 i=0;i<lg_weapons(a);i++){
    u32 gun=lg_weapon(a,i);
    if(!gun||!V(gun+0x98)||V(gun+0x98)>999)continue;
    int ticks=(int)V(gun+0x154);
    if(V(gun+0x154)-0x80000001u<65535u)ticks=-(int)(V(gun+0x154)&65535);
    int remaining=(int)(V(gun+0x98)*lg_fps())-ticks;
    if(remaining<1)remaining=1;
    if(!fastest||(u32)remaining<fastest)fastest=remaining;
 }
 return fastest;
}
static void lg_clock(u32 a,u32 delay){
 /* Vehicle readiness lives on the firing subunit, not the hull. */
 for(u32 i=0;i<lg_weapons(a);i++){
    u32 gun=lg_weapon(a,i);
    if(!gun||!V(gun+0x98)||V(gun+0x98)>999)continue;
    int ticks=(int)V(gun+0x154);
    if(V(gun+0x154)-0x80000001u<65535u)ticks=-(int)(V(gun+0x154)&65535);
    int cap=(int)(V(gun+0x98)*lg_fps());
    if(ticks>cap)ticks=cap;
    if(delay)ticks-=(int)delay;
    else if(ticks<cap)ticks+=(cap-ticks)/2;
    V(gun+0x154)=ticks<0&&lg_machine(a)?0x80000000u+(u32)(-ticks):(u32)ticks;
 }
}
static void lg_reinforcements(LGField *f,EXRuntime *rt){
 if(f->trait!=3||f->reserve_used||!rt->raid_battle||rt->reserve_board)return;
 u32 count=0,b=f->board;
 for(int i=0;i<82&&count<3;i++){
    u32 a=lg_actor(b,1,i);
    if(!lg_live(a)||f->first_wave[i]==a||lg_boss(rt,b,a))continue;
    lg_clock(a,lg_fps()*2);count++;
 }
 if(count){f->reserve_used=1;lg_flash(f,"증원 감시 / 2초 지연");}
}
typedef struct {u32 target[3],time[3],size;const char *error;} LGPlan;
static void lg_insert(LGPlan *plan,u32 actor,u32 value,int slow){
 u32 pos=0;
 while(pos<plan->size&&(slow?plan->time[pos]>=value:plan->time[pos]<=value))pos++;
 if(pos>=3)return;
 if(plan->size<3)plan->size++;
 for(u32 j=plan->size-1;j>pos;j--){
    plan->target[j]=plan->target[j-1];plan->time[j]=plan->time[j-1];
 }
 plan->target[pos]=actor;plan->time[pos]=value;
}
static u32 lg_percent(u32 a,u32 value){return V(a+value+4)?100*V(a+value)/V(a+value+4):0;}
static LGPlan lg_plan(LGField *f,EXRuntime *rt,int automatic){
 LGPlan plan;memset(&plan,0,sizeof(plan));
 u32 b=f->board,act=f->action,fps=lg_fps(),friends=0,low=0,shooters=0;
 u32 high=0,weak=0,blade=0;
 int urgent=0;
 for(int k=0;k<82;k++){
    u32 a=lg_actor(b,0,k);
    if(!lg_live(a))continue;
    friends++;
    if(V(a+0x54)<=V(a+0x58)/2)urgent=1;
    if(lg_percent(a,0x64)<40)low++;
    int sword=lg_blade(a);
    if(sword&&!blade)blade=a;
    if(act==1&&(!sword||V(V(b+0x50)+0x18)!=2)&&lg_remaining(a))shooters++;
    if(act==2&&(!weak||lg_percent(a,0x54)<lg_percent(weak,0x54)))weak=a;
    if(act==4&&lg_machine(a)){
        u32 time=lg_remaining(a);
        if(time>1)lg_insert(&plan,a,time,1);
    }
 }
 if(automatic&&urgent&&(V(V(b+0x200)+0x3c)&2)){plan.error="회복 우선";return plan;}
 if(act==2)for(int i=0;i<82;i++){
    u32 a=lg_actor(b,0,i);
    if(lg_live(a)&&a!=weak&&V(a+0x54)>1&&(!high||lg_percent(a,0x54)>lg_percent(high,0x54)))high=a;
 }
 if(act==1||act==3||act==6)for(int k=0;k<82;k++){
    u32 foe=lg_actor(b,1,k);if(!lg_live(foe))continue;
    if(act==1)lg_insert(&plan,foe,V(foe+0x58),1);
    if(act==3){
        u32 time=lg_remaining(foe);if(time)lg_insert(&plan,foe,time,0);
    }
    if(act==6&&blade&&V(V(b+0x50)+0x18)!=2){
        /* Honor the same rank and screening checks as manual attack
           selection instead of measuring sprite positions. */
        typedef u32 (TC *LGTarget)(u32,u32,u32,u32);
        if(!automatic){lg_insert(&plan,foe,1,0);break;}
        for(int i=0;i<82;i++){
            u32 actor=lg_actor(b,0,i);
            if(lg_live(actor)&&lg_blade(actor)&&((LGTarget)0x43b760)(b,V(actor+0x34),foe,V(actor+0x9c))){
                blade=actor;lg_insert(&plan,foe,1,0);break;
            }
        }
        if(plan.size)break;
    }
 }
 switch(act){
 case 1:
    if(shooters<3||!plan.size)plan.error="공격할 아군 3기 필요";
    else if(automatic&&((!lg_boss(rt,b,plan.target[0])&&!(rt->siege_front&&rt->siege_front<=16&&rt->save.siege[rt->siege_front-1]==2))||lg_percent(plan.target[0],0x54)<50))plan.error="결전 대기";
    plan.size=plan.size?1:0;break;
 case 2:
    if(!weak||!high)plan.error="호위할 다른 아군 필요";
    else if(automatic&&(lg_percent(weak,0x54)>35||lg_percent(high,0x54)<70))plan.error="부상자 없음";
    plan.target[0]=weak;plan.target[1]=high;plan.size=2;break;
 case 3:
    if(!plan.size)plan.error="교란할 적 없음";
    else if(automatic&&(plan.size<2||plan.time[1]>2*fps))plan.error="교란 대기";
    if(plan.size>2)plan.size=2;break;
 case 4:
    if(!plan.size)plan.error="장전 중인 기체 없음";
    else if(automatic&&(plan.size<2||plan.time[1]<4*fps))plan.error="장전 대기";
    break;
 case 5:
    if(!friends||(automatic&&low*2<friends))plan.error="집결 대기";
    break;
 case 6:
    if(!blade)plan.error="일본도 사무라이 필요";
    else if(!plan.size)plan.error="지상 표적 없음";
    plan.target[0]=blade;plan.size=1;break;
 default:plan.error="전술 미선택";break;
 }
 return plan;
}
static void lg_execute(EXRuntime *rt,LGField *f,const LGPlan *plan){
 u32 b=f->board,act=f->action,fps=lg_fps();
 f->preview=0;f->spent=1;f->active=act;
 rt->order=0;rt->order_board=b;V(b+0x1f0)=1;
 f->fx=5+act;f->age=0;
 if(act==1)f->focus=plan->target[0];
 if(act==2){f->focus=plan->target[0];f->guard=plan->target[1];f->blocks=2;}
 if(act==3||act==4)for(u32 k=0;k<plan->size;k++){
    u32 a=plan->target[k];
    lg_clock(a,act==4?0:lg_boss(rt,b,a)?fps:3*fps);
 }
 if(act==5)for(int k=0;k<82;k++){
    u32 a=lg_actor(b,0,k);
    if(lg_live(a)&&lg_percent(a,0x64)<60)V(a+0x64)=V(a+0x68)*60/100;
 }
 lg_flash(f,lg_actions[act]);
}
static int lg_hot(u32 b){
 u32 m=V(0x487738),s=V(b+0x14);
 if(!m||!s||!V(m+4))return 0;
 int x=V(m+0x18)-V(s+0x48),y=V(m+0x1c)-V(s+0x4c);
 return x>=8&&x<172&&y>=5&&y<26;
}
EXPORT void SC we_lg_tick(u32 b,u32 automatic){
 u32 p=lg_chief(b);if(!p)return;
 EXRuntime *rt=exp_get(1);if(!rt)return;
 LGField *f=lg_field(b,p,rt);
 lg_reinforcements(f,rt);
 if(!f->action||f->spent)return;
 u32 lead=V(b+0x200);
 if(!lg_live(lead)||!V(b+0x204)||!V(b+0x50)||V(b+0x1f0)||V(b+0x1f4)||
    V(b+0x1d8)>(automatic?3u:0u)||V(0x4880e0)){f->preview=0;return;}
 if(!automatic){
    int hot=lg_hot(b);
    u32 keys=V(0x487f3c);
    int request=keys&&((T2)0x406390)(keys,'T',1);
    int mouse=hot&&(V(V(0x487738)+0x2c)&2);
    if(mouse&&!f->press)request=1;
    f->press=mouse;
    if(f->preview&&keys&&((T2)0x406390)(keys,'X',1)){f->preview=0;return;}
    if(!request)return;
 }
 LGPlan plan=lg_plan(f,rt,automatic);
 if(plan.error){if(!automatic)lg_flash(f,plan.error);f->preview=0;return;}
 if(!automatic&&!f->preview){f->preview=1;return;}
 lg_execute(rt,f,&plan);
}
static u32 lg_limit(u32 value,u32 cap){return value<cap?value:cap;}
static u32 lg_pct(u32 value,u32 pct){return value/100*pct+value%100*pct/100;}
static void lg_shield(LGField *f,u32 a,u32 *damage){
 int k=lg_index(f->board,a,0);if(k<0)return;
 u32 hit=*damage,hp=V(a+0x54);
 if(f->trait==4&&lg_machine(a)&&f->armor[k]!=a){
    f->armor[k]=a;hit-=lg_limit(hit,lg_pct(V(a+0x58),8));lg_flash(f,"예비 장갑 / 첫 피해 흡수");
 }
 if(f->trait==6&&f->parry[k]==a){
    f->parry[k]=0;hit-=lg_pct(hit,40);lg_flash(f,"흘려치기 / 피해 감소");
 }
 if(f->active==2&&f->focus==a&&f->blocks&&lg_index(f->board,f->guard,0)>=0&&lg_live(f->guard)){
    u32 guard=f->guard,split=lg_limit(hit/2,V(guard+0x54)-1);
    if(split){
        V(guard+0x54)-=split;hit-=split;f->blocks--;
        lg_flash(f,f->blocks?"호위 교대 / 1회 남음":"호위 교대 / 종료");
    }
 }
 if(hit>=hp&&f->trait==2&&!f->life_used&&hp<=lg_pct(V(a+0x58),35)){
    f->life_used=1;hit=hp-1;lg_flash(f,"최후의 보루 / HP 1");
 }
 if(hit>=hp&&f->trait==5&&!f->banner_used){
    f->banner_used=1;
    for(int i=0;i<82;i++){
        u32 ally=lg_actor(f->board,0,i);if(!lg_live(ally)||ally==a)continue;
        u32 cap=V(ally+0x68);V(ally+0x64)=lg_limit(cap,V(ally+0x64)+cap/5);
    }
    lg_flash(f,"군기 계승 / 사기 회복");
 }
 *damage=hit;
}
EXPORT u32 SC we_lg_adjust(u32 a,u32 damage){
 u32 b=V(a+4),p=lg_chief(b);
 if(!p||!(V(p+0x80)&LG_EQUIPPED)||!lg_live(a))return damage;
 EXRuntime *rt=exp_get(0);if(!rt)return damage;
 LGField *f=lg_field(b,p,rt);
 if(V(a+8)==V(b+0x4c)){
    lg_shield(f,a,&damage);
    return damage;
 }
 /* Only primary impacts enter the tactical pipeline. Add damage to
    this hit so kills, credit and loot go through a single native path. */
 if(a!=f->aim||!f->source||!lg_live(f->source)||V(a+8)!=V(b+0x50))return damage;
 u32 src=f->source,actual=lg_limit(damage,V(a+0x54)),extra=0,cap=V(a+0x58);
 int sword=lg_blade(src),boss=lg_boss(rt,b,a);
 if(sword&&f->trait==6){
    int k=lg_index(b,src,0);
    if(k>=0&&f->parried[k]!=src){f->parry[k]=src;f->parried[k]=src;}
 }
 if(sword&&f->active==6&&V(V(b+0x50)+0x18)!=2){
    extra=actual/2;
    if(boss)extra=lg_limit(extra,cap/100);
    lg_clock(a,boss?(lg_fps()+1)/2:lg_fps()*2);
    f->active=0;lg_flash(f,"발도 일섬 / 추가 타격");
 }
 if(f->active==1&&f->focus==a&&f->hits<3){
    for(u32 i=0;i<f->hits;i++)if(f->strikers[i]==src)return damage;
    f->strikers[f->hits++]=src;f->sum+=actual;
    if(f->hits==3){
        extra=lg_limit(lg_pct(f->sum,60),lg_pct(cap,boss?2:6));
        f->active=0;lg_flash(f,"협공 3/3 / 추가 타격");
    }else lg_flash(f,f->hits==1?"협공 1/3":"협공 2/3");
 }
 return damage+extra;
}
/* The stock board draw already owns the DirectDraw lock. All ink is
   clipped to that surface, including projected rings at the board edge. */
static void hud_line(u32,int,int,const char *,int);
typedef struct {
 unsigned char *pixels;
 int pitch,x,y,l,t,r,b;
 u32 surface;
} LGCanvas;
static void lg_ink(LGCanvas *c,int x,int y,int w,int h,int color){
 x+=c->x;y+=c->y;
 int right=x+w,bottom=y+h;
 if(x<c->l)x=c->l;if(y<c->t)y=c->t;
 if(right>c->r)right=c->r;if(bottom>c->b)bottom=c->b;
 if(right<=x)return;
 for(;y<bottom;y++)memset(c->pixels+y*c->pitch+x,color,right-x);
}
static void lg_caption(LGCanvas *c,int x,int y,const char *s,int color){
 char segment[29];
 while(*s){
    int n=0;while(s[n]){
        int k=(unsigned char)s[n]>=128?2:1;
        if(n+k>28)break;n+=k;
    }
    memcpy(segment,s,n);segment[n]=0;
    hud_line(c->surface,c->x+x,c->y+y,segment,color);
    x+=n*6;s+=n;
 }
}
static void lg_glyph(LGCanvas *c,u32 actor,u32 kind,int age,int color){
 if(!lg_live(actor))return;
 int x=V(actor+0x20),y=V(actor+0x24),radius=6+(age%18)/2;
 if(x<0||x>1000||y<0||y>740)return;
 if(kind==2||kind==7){
    y-=age/2;lg_ink(c,x-6,y-1,13,3,color);lg_ink(c,x-1,y-6,3,13,color);
 }else if(kind==1||kind==9){
    for(int k=0;k<7;k++)for(int side=-1;side<=1;side+=2){
        lg_ink(c,x+side*k,y+k-age/2,2,2,color);
        lg_ink(c,x+side*k,y+k+5-age/2,2,2,208);
    }
 }else if(kind==5||kind==10){
    for(int k=-8;k<=8;k++){
        int d=k<0?-k:k;
        lg_ink(c,x+k,y-8+d-age/3,2,2,color);
        lg_ink(c,x+k,y+8-d-age/3,2,2,208);
    }
 }else for(int i=-1;i<=1;i+=2)for(int j=-1;j<=1;j+=2){
    int r=kind==3?20-radius:radius;
    lg_ink(c,x+r*i-(i>0?4:0),y+r*j,6,2,color);
    lg_ink(c,x+r*i,y+r*j-(j>0?4:0),2,6,color);
 }
}
static void lg_link(LGCanvas *c,u32 from,u32 to){
 int x=V(from+0x20),y=V(from+0x24);
 int dx=V(to+0x20)-x,dy=V(to+0x24)-y;
 for(int i=0;i<=32;i++)lg_ink(c,x+dx*i/32,y+dy*i/32,2,2,80);
}
EXPORT void SC we_lg_draw(u32 b,u32 surface){
 u32 p=lg_chief(b);if(!p||!surface||!V(surface+0x14)||!V(surface+0x18))return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 LGField *f=lg_field(b,p,rt);
 LGCanvas pane={(unsigned char *)V(surface+0x50),V(surface+0x6c),V(surface+0x48),V(surface+0x4c),
    V(surface+0x54),V(surface+0x58),V(surface+0x5c)+1,V(surface+0x60)+1,surface},*c=&pane;
 if(!c->pixels||c->l<0||c->t<0||c->r>c->pitch||c->l>=c->r||c->t>=c->b)return;
 if(f->fx&&f->age<28){
    u32 kind=f->fx;
    int enemy=kind==3||kind==4||kind==5||kind==6||kind==8||kind==11;
    int color=kind==2||kind==7?32:enemy?68:210;
    for(int k=0;k<82;k++){
        u32 a=lg_actor(b,enemy,k);if(!lg_live(a))continue;
        if(kind==9&&!lg_machine(a))continue;
        lg_glyph(c,a,kind,f->age,color);
    }
    f->age++;
 }
 char caption[90];
 if(f->action){
    int hot=lg_hot(b),ready=!f->spent&&!V(b+0x1d8)&&!V(b+0x1f0)&&!V(b+0x1f4);
    lg_ink(c,8,5,164,21,ready?210:88);
    lg_ink(c,9,6,162,19,ready&&(f->preview||hot)?88:93);
    FMT(caption,"%s %s  %s",ready?"[T]":"[-]",lg_actions[f->action],f->spent?"사용함":ready?f->preview?"확정":"1회":"대기");
    lg_caption(c,14,9,caption,ready?210:146);
    if(f->trait){
        lg_ink(c,174,5,122,21,93);
        lg_caption(c,181,9,lg_traits[f->trait],80);
    }
 }
 if(f->preview&&V(b+0x50)){
    LGPlan plan=lg_plan(f,rt,0);
    if(!plan.error){
        for(u32 i=0;i<plan.size;i++){
            u32 target=plan.target[i];lg_glyph(c,target,6,9,210);
            if(f->action==3||f->action==4){
                u32 before=plan.time[i],fps=lg_fps();
                u32 after=f->action==4?(before+1)/2:before+(lg_boss(rt,b,target)?1:3)*fps;
                FMT(caption,"%d>%d초",(before+fps-1)/fps,(after+fps-1)/fps);
                lg_caption(c,(int)V(target+0x20)-12,(int)V(target+0x24)-21,caption,210);
            }
        }
        if(f->action==2)lg_link(c,plan.target[0],plan.target[1]);
    }
    lg_ink(c,8,27,402,38,93);
    lg_caption(c,14,30,plan.error?plan.error:lg_action_text[f->action],208);
    FMT(caption,"T 또는 클릭 확정 / X 취소%s%s",rt->order?" / 종료 ":"",rt->order<=5?lg_order_name[rt->order]:"");
    lg_caption(c,14,47,caption,210);
 }else if(f->notify||rt->order){
    const char *label=f->notify?f->notice:rt->order<=5?lg_order_name[rt->order]:"";
    lg_ink(c,8,27,212,19,93);
    lg_ink(c,8,27,3,19,210);
    lg_caption(c,14,30,"전승",210);
    lg_caption(c,45,30,label,208);
    if(f->notify)f->notify--;
 }
}
EXPORT void SC we_legacy_order(u32 b,u32 skill){
 if(skill>=5||!lg_chief(b))return;
 EXRuntime *rt=exp_get(1);if(!rt)return;
 rt->order_board=b;rt->order=skill+1;
 LGField *f=lg_field(b,lg_chief(b),rt);
 f->fx=skill+1;f->age=0;f->preview=0;
 lg_flash(f,lg_order_name[skill+1]);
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
static void lg_hit(u32 a,const u32 *original,u32 extra,u32 order,u32 pass,u32 src,int secondary,int friendly,int observed){
 u32 pkt[13];for(int j=0;j<13;j++)pkt[j]=original[j];
 int defense=lg_stat(a,0x70,0xec);
 if(friendly){
  for(int j=3;j<=6;j++)pkt[j]=pkt[j]-pkt[j]/4; /* Architect: allied cover. */
 }else{
  if(order==3){pkt[2]=0x40000000u;pkt[0]=1;}
  else if(observed)pkt[2]=0x40000000u;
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
 EXRuntime *state=packet&&b&&V(b+0x4c)&&V(V(b+0x4c))==1?exp_get(0):0;
 u32 adjusted[13];
 if(state&&packet){
  EXSave *s=&state->save;
  u32 ally=V(b+0x4c),type=V(ally+0x18);
  int defending=V(a+8)==ally;
  if(type<3&&(defending||(V(a+8)==V(b+0x50)&&lg_source(b,V(packet+0x30))))){
   for(int j=0;j<13;j++)adjusted[j]=V(packet+4*j);
   u32 rate=defending?100-s->study[type*2+1]*(type?3:2)-s->study[11]:
                      100+s->study[type*2]*(type?4:3)+s->study[6]+((s->ancient&8)?10:0);
   u32 chief_record=V(ally+0x34);
   u32 captain=chief_record?V(chief_record):0;
   {
    u32 actor=defending?a:lg_source(b,V(packet+0x30));
    u32 fighter=actor&&V(actor)==0x46320c?V(actor+0x15c):0;
    if(samurai(fighter)&&V(fighter+0xb4)==83){
     if(!defending&&V(V(b+0x50)+0x18)==2)return;
     if(defending){
      if((s->east_tech&2)&&adjusted[2]>30)adjusted[2]-=30;
     }else{
      if(s->east_tech&1)rate+=10;
      if((s->east_tech&4)&&lg_roll(10))adjusted[0]=1;
      if(s->east_tech&8)adjusted[2]+=30;
      if((s->east_tech&16)&&adjusted[5])adjusted[5]=120;
      if(s->east_tech&32)adjusted[3]+=adjusted[3]/2;
     }
    }
   }
   if(defending&&captain==273)rate=rate*4/5;
   if(!defending){
    if(captain==269)adjusted[2]+=20;
    if(captain==270&&type==0)rate+=20;
    if(captain==271&&type==1)rate+=25;
    if(captain==272&&type==2)rate+=20;
    if(captain==274&&lg_live(a))V(a+0x64)=V(a+0x64)>5?V(a+0x64)-5:0;
    if(captain==275&&adjusted[0])rate+=40;
    if(captain==276)rate+=20;
   }
   if(state->raid_battle&&!s->war&&s->east_stage!=3&&!s->convoy_battle&&!s->roaming_battle&&!s->defense_battle){
    if(s->raid_kind==4&&!defending&&lg_live(a)&&V(a+0x58)==7500&&V(a+0x54)<=3750)rate=rate*3/4;
    if(s->raid_kind==5&&!defending&&lg_live(a)&&V(a+0x58)==8500)adjusted[2]=adjusted[2]>20?adjusted[2]-20:0;
    if(s->raid_kind==6&&defending){
     u32 attacker=V(packet+0x30);
     for(int k=0;k<81;k++){
      u32 enemy=lg_actor(b,1,k);
      if(!lg_live(enemy)||V(enemy+0x58)!=18000)continue;
      if(enemy!=attacker&&V(enemy+0xf8)!=attacker)continue;
      u32 remaining=V(enemy+0x54);
      if(remaining<=12600)rate+=30;
      if(remaining<=7200)rate+=20;
      if(remaining<=2700)rate+=30;
      break;
     }
    }
   }
   for(int j=3;j<=6;j++)if(adjusted[j]<10000000)adjusted[j]=adjusted[j]*rate/100;
   if(!defending&&s->study[7]&&lg_roll(s->study[7]))adjusted[0]=1;
   if(defending){
    u32 chance=s->study[V(a)==0x46320c?8:9]*2;
    if(chance&&lg_roll(chance))lg_restore(a,5);
    if((s->ancient&32)&&V(a)!=0x46320c&&lg_roll(20))lg_restore(a,3);
   }
   packet=PTR(adjusted);
  }
 }
 if(!chief||!packet){((LGMessage)native)(a,2005,packet,extra);return;}
 u32 pass=V(chief+0x80)&255;
 LGField *f=state&&(V(chief+0x80)&LG_EQUIPPED)?lg_field(b,chief,state):0;
 if(V(a+8)==V(b+0x4c)){
  u32 morale=V(a+0x64);
  if(pass&64)lg_hit(a,(u32 *)packet,extra,0,0,0,0,1,0);
  else ((LGMessage)native)(a,2005,packet,extra);
  if(f&&f->active==5&&lg_live(a)&&V(a+0x64)<morale)V(a+0x64)=morale;
  return;
 }
 u32 src=lg_source(b,V(packet+0x30));
 if(!src||V(a+8)!=V(b+0x50)||!lg_live(a)){((LGMessage)native)(a,2005,packet,extra);return;}
 EXRuntime *rt=exp_get(0);u32 order=rt&&rt->order_board==b?rt->order:0;
 u32 hp=V(a+0x54);
 int observed=f&&f->trait==1&&f->spotted==a&&f->spotter!=src;
 if(f){f->aim=a;f->source=src;if(observed){f->spotted=0;lg_flash(f,"관측 사격 / 필중");}}
 lg_hit(a,(u32 *)packet,extra,order,pass,src,0,0,observed);
 if(f){
  f->aim=f->source=0;
  if(f->trait==1&&!f->observe_used&&lg_live(a)&&V(a+0x54)==hp){
    f->observe_used=1;f->spotted=a;f->spotter=src;lg_flash(f,"관측 사격 / 표식");
  }
 }
 if(order==4){
  for(int i=0;i<82;i++){
   u32 other=lg_actor(b,1,i);
   if(other&&other!=a&&lg_live(other)&&lg_handler(other)&&lg_distance(a,other))
   lg_hit(other,(u32 *)packet,extra,order,pass,src,1,0,0);
  }
 }
 if(V(a+0x54)>=hp||!lg_live(src))return;
 if(pass&4)lg_restore(src,8);
 if((pass&8)&&lg_roll(25))V(src+0x64)=V(src+0x68);
 if(pass&16)V(a+0x64)=V(a+0x64)>10?V(a+0x64)-10:0;
 if(pass&32)if(V(src)==0x463268||V(src)==0x463298)lg_restore(src,12);
}


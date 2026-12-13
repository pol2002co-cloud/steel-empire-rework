/* Sovereignty. World town numbers and historical country IDs come from
   town.dat. Row zero has no town, and is never a custom militia roster.
   Use one byte per nation, respecting both old nibble checks. */
enum { NS_RULE=1, NS_SETTLED=2, NS_PAID=4, NS_WIN=16, NS_LOST=32,
       NS_NEWS=48, NS_FIGHT=64, NS_COUNT=10 };
typedef struct {
    unsigned char capital,last,goal,rank,profile,level;
    const char *title;
    const char *story;
} Realm;
static const Realm realms[NS_COUNT]={
 {2,6,6,1,32,45,"왕국의 동쪽 길","라이트웨이브의 마차가 다시 왕도로 향합니다."},
 {7,15,12,1,33,50,"악티움의 통행증","대공의 역참에 새 통행증이 도착했습니다."},
 {16,18,17,1,40,52,"언더힐 수비 협약","언덕 아래 세 마을이 공동 경비에 서명했습니다."},
 {19,24,20,2,34,60,"카푸아의 봉인","왕실 문서고를 개방하고 새 칙령을 공표했습니다."},
 {27,30,26,2,39,85,"베른 복구단","흑철군이 떠난 자리에 공국의 복구단이 들어섰습니다."},
 {31,34,33,1,37,62,"우티카의 상인회","상인회가 봉쇄를 풀고 교역을 재개했습니다."},
 {40,45,41,2,39,80,"제국의 옛 인장","펠라에서 회수한 인장으로 새 통치 문서를 봉했습니다."},
 {46,52,47,2,36,68,"렛삼의 맹세","왕실 호위대가 렛삼 성문에서 새 영주에게 충성을 맹세했습니다."},
 {53,56,54,2,38,78,"칼라코스 재건","깽디쉬의 흔적을 지우고 해방 도시 대표단을 맞았습니다."},
 {57,62,59,2,37,74,"빅하버의 등대","밤바다에 등대가 켜지고 피난 선단이 돌아왔습니다."}
};
static __attribute__((noinline)) const Realm *realm_at(int i){return realms+i;}
static int realm_index(u32 id){
    if(id<2||id>62||id==28)return -1;
    for(int i=0;i<NS_COUNT;i++)if(id<=realms[i].last)return i;
    return -1;
}
static const char *nation_name(int i){
    u32 p=V(0x4609ac+4*(i+2));
    return p?(const char*)p:"현지 정부";
}
static int nation_script(int i){
    return (i==4&&G(11)>0&&G(11)<10)||(i==6&&G(8)>0&&G(8)<10)||
           (i==8&&G(10)>0&&G(10)<10);
}
static u32 ruler_model(u32 id){
    u32 m=V(0x4880e8);
    if(!m||!id||id>V(m)||!V(m+4))return 0;
    u32 p=V(m+4)+(id-1)*0x4e4;
    return V(p)==id?p:0;
}
static u32 national_commander(u32 t){
    for(int j=0;t&&j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(army_ok(a)&&V(a+8)==t&&V(a+0x18)<3&&
           (V(a+0x18)!=2||V(a+0x20)))return a;
    }
    return 0;
}
static int rival_faction(u32 group){
    for(int k=0;k<6;k++)if(group==raid_homes[k]-51)return k;
    return -1;
}
static int occupying_force(u32 t,const EXSave *s){
    if(s->fallen==V(t+4)&&s->invader&&s->invader<=6&&s->former)return s->invader-1;
    int k=rival_faction(V(t+8));
    if(k>=0)return k;
    if(!(V(t+0x10)&1))return -1;
    for(int j=0;j<15;j++){
        u32 a=V(t+0x50654+4*j);
        if(a&&V(a+8)==t&&V(a+0x1c)&&(k=rival_faction(V(a)))>=0)return k;
    }
    return -1;
}
static u32 appointed_leader(u32 a){
    u32 p=a?V(a+0x34):0;
    u32 model=p&&V(p+8)==3?ruler_model(V(p)):0;
    return model?model:ruler_model(14);
}
/* Never remove a local resident to install a foreign ruler. Retain the
   native resident separately for the stock writer and SetLord. Template
   records belong to the character manager, never a field army. */
static u32 original_lord(u32 t,LordSeat *seat){
    u32 lord=seat->resident,head=V(t+0x50a4c);
    if(!lord||!head)return lord;
    for(u32 node=V(head),n=0;node&&node!=head&&n<V(t+0x50a50);n++,node=V(node))
        if(V(node+8)==lord)return lord;
    return 0;
}
static void restore_lord(u32 t,LordSeat *seat){
    if(seat->town==t&&seat->acting&&V(t+0xa0)==seat->acting){
        V(t+0xa0)=original_lord(t,seat);
        if(V(t+0x509b0)==seat->acting)V(t+0x509b0)=V(t+0xa0);
        V(t+0x509a4)=V(t+8);
    }
    memset(seat,0,sizeof(*seat));
}
EXPORT u32 SC we_native_lord(u32 t,u32 mode){
    if(!t)return 0;
    u32 id=V(t+4);
    EXRuntime *rt=id>1&&id<=71?exp_get(0):0;
    LordSeat *seat=rt?&rt->seats[id]:0;
    if(seat&&seat->town==t&&seat->acting&&seat->acting==V(t+0xa0)){
        if(mode==2)return seat->owner;
        if(!mode)return original_lord(t,seat);
        restore_lord(t,seat);
    }
    return mode==2?V(t+8):V(t+0xa0);
}
static void apply_lord(EXRuntime *rt,u32 t,u32 model,u32 owner){
    LordSeat *seat=&rt->seats[V(t+4)];
    if(!model){
        if(seat->town)restore_lord(t,seat);
        return;
    }
    if(seat->town!=t||!seat->acting||V(t+0xa0)!=seat->acting){
        seat->town=t;seat->resident=V(t+0xa0);
    }
    seat->owner=owner;seat->acting=model;
    V(t+0xa0)=model;V(t+0x509b0)=model;V(t+0x509a4)=owner;
}
static void nation_reset(EXRuntime *rt){
    u32 w=world();
    if(w&&rt->world==w)for(int j=0;j<100;j++){
        u32 a=V(w+0x23c+j*4),t=a?V(a+0x7c):0;
        if(t&&V(t+4)>1&&V(t+4)<=71)restore_lord(t,&rt->seats[V(t+4)]);
    }
    memset(rt->seats,0,sizeof(rt->seats));
}
static int nation_battle(const EXSave *s){
    for(int i=0;i<NS_COUNT;i++)if(s->guards[0][i]&NS_FIGHT)return i+1;
    return 0;
}
static void nation_end(EXSave *s,u32 result){
    int i=nation_battle(s)-1;if(i<0)return;
    unsigned char *q=s->guards[0]+i;
    *q=(*q&NS_PAID)|(result==3?NS_RULE|NS_WIN:NS_LOST);
}
static int nation_pending(const EXSave *s){
    for(int i=0;i<NS_COUNT;i++)if(s->guards[0][i]&NS_NEWS)return 1;
    return 0;
}
static int realm_clear(EXSave *s,u32 t,int i){
    return t&&country(t)==i+2&&!(V(t+0x10)&1)&&s->fallen!=V(t+4);
}
static u32 nation_bonus(int i){return realms[i].level*10000u;}
static u32 acting_regent(EXRuntime *rt,int faction){
    u32 p=PTR(rt->regent[faction]),row=ruler_model(30);
    if(!row)return 0;
    if(!V(p)){
        memcpy((void*)p,(const void*)row,0x4e4);
        const char *name[]={"블랙파워 부관","화이트저스 부관","블랙크로우 부관","아이언메이스 부관","레이크데빌 부관","볼라이트닝 부관"};
        FMT((char*)(p+0x18),"%s",name[faction]);
    }
    return p;
}
static void nation_sync(EXRuntime *rt){
    u32 w=world();if(!w||rt->raid_battle||V(0x4880e0))return;
    EXSave *s=&rt->save;
    u32 monarch[NS_COUNT]={0};
    for(int i=0;i<NS_COUNT;i++){
        unsigned char *q=s->guards[0]+i;
        if(!(*q&NS_RULE)||nation_script(i))continue;
        const Realm *r=realm_at(i);u32 t=town(r->capital);
        if(!t)continue;
        u32 a=national_commander(t);
        if(!s->crown||!a||!realm_clear(s,t,i)){
            *q=(*q&NS_PAID)|NS_LOST;
            continue;
        }
        monarch[i]=appointed_leader(a);
        if(!(*q&NS_SETTLED)&&realm_clear(s,town(r->goal),i)&&s->militia[r->goal]>=r->rank){
            if(!(*q&NS_PAID))bank_reward(s,nation_bonus(i));
            *q=NS_RULE|NS_SETTLED|NS_PAID|NS_NEWS;
        }
    }
    for(int j=0;j<100;j++){
        u32 actor=V(w+0x23c+j*4),t=actor?V(actor+0x7c):0;
        if(!t)continue;
        u32 id=V(t+4),model=0,owner=0;
        if(id<=1||id>71)continue;
        int i=realm_index(id);
        if(i>=0&&!nation_script(i)){
            int k=occupying_force(t,s);
            if(k>=0){
                
                owner=raid_homes[k]-51;
                model=missing_chief(s,faction_chiefs[k])?acting_regent(rt,k):ruler_model(faction_chiefs[k]);
            }else if(monarch[i]&&(id==realms[i].capital||(s->guards[0][i]&NS_SETTLED))&&realm_clear(s,t,i)){
                model=monarch[i];owner=1;
            }
        }else if(id>=63){
            int k=rival_faction(id-51);
            if(k>=0&&G(94)==0x43504e31u&&(G(96)&(1u<<k))&&V(t+0xa0)){
                u32 gov=available_governor(s->governor[k]);
                model=gov?ruler_model(V(gov)):0;
                if(!model)model=appointed_leader(national_commander(t));
                owner=1;
            }else if(k>=0&&missing_chief(s,faction_chiefs[k])){
                u32 resident=we_native_lord(t,0);
                if(resident&&V(resident)==faction_chiefs[k]){model=acting_regent(rt,k);owner=id-51;}
            }
        }
        apply_lord(rt,t,model,owner);
    }
}
static const char *realm_lock(const EXSave *s,int i){
    if(!s->crown)return "포룸에서 제국을 먼저 선포하세요.";
    if(i==4&&axeros_stage(s)<3)return "흑철 용병단 탈환전에서 에포소스까지 되찾으세요.";
    if(i==6&&nation_script(i))return "카란토에서 그락쿠스형제 사건을 마무리하세요.";
    if(i==8&&G(10)!=10)return "깽디쉬박사 사건을 끝내고 샤르데나 왕실을 복원하세요.";
    if(nation_script(i))return "최후의 결전이 진행 중입니다. 원작 사건이 끝나면 통치할 수 있습니다.";
    return 0;
}
static int nation_news(u32 parent,EXSave *s){
    for(int i=0;i<NS_COUNT;i++){
        unsigned char *q=s->guards[0]+i;
        int n=*q&NS_NEWS;if(!n)continue;
        *q&=~NS_NEWS;
        const Realm *r=realm_at(i);char text[300];
        if(n==NS_NEWS)FMT(text,"%s %s의 통치권을 확보했습니다. 최초 안정화 포상은 %d만 겔더로 한 번만 지급됩니다.",r->story,nation_name(i),r->level);
        else if(n==NS_WIN)FMT(text,"%s의 영주가 교체됐습니다. 수도에 전투군단을 남기고 %s에 수비대 %d단계를 확보하세요.",town_name(r->capital),town_name(r->goal),r->rank);
        else FMT(text,"%s 통치권을 확보하지 못했거나 잃었습니다. 현지 영주에게 권한이 돌아갑니다.",town_name(r->capital));
        scene_say(parent,n==NS_LOST?82:80,r->title,text);return 1;
    }
    return 0;
}
static const char *lord_name(u32 t){
    u32 p=t?V(t+0xa0):0;
    return p&&*(unsigned char*)(p+0x18)?(const char*)(p+0x18):"공석";
}
static int realm_victory(EXSave *s,int i){
    if(i==4)return axeros_stage(s)==3;
    if(i==6)return G(88)==0x494d5032u&&(G(89)&32)&&town_actor(40)&&!V(town_actor(40)+0x14);
    return 0;
}
static void national_council(u32 parent,EXRuntime *rt,int i){
    const Realm *r=realm_at(i);EXSave *s=&rt->save;
    u32 t=town(r->capital);if(!t)return;
    unsigned char *q=s->guards[0]+i;
    char line[340],ask[120];
    const char *reason=realm_lock(s,i);
    FMT(line,"%s / 수도 %s / 영주 %s\n%s 수비대 %d/%d단계 / %s",nation_name(i),town_name(r->capital),lord_name(t),town_name(r->goal),s->militia[r->goal],r->rank,(*q&NS_PAID)?"최초 포상 수령":"안정화 시 최초 포상");
    scene_say(parent,80,r->title,line);
    if(reason){scene_say(parent,81,nation_name(i),reason);return;}
    if(*q&NS_RULE){
        if(*q&NS_SETTLED)FMT(line,"%s 전역을 통치합니다. 적이 빼앗은 도시는 탈환하면 복귀합니다. 수도에서 전투군단이 모두 철수하면 원래 영주가 돌아옵니다.",town_name(r->capital));
        else FMT(line,"수도에 전투군단을 유지하고 %s의 수비대를 %d단계까지 편성하세요. 적에게 넘어간 도시는 먼저 탈환하세요.",town_name(r->goal),r->rank);
        scene_say(parent,ART_GARRISON,r->title,line);return;
    }
    if(!realm_clear(s,t,i)){
        message(parent,"수도 수비군이나 점령군을 먼저 격퇴하세요.");return;
    }
    u32 a=national_commander(t);
    if(!a||!appointed_leader(a)){
        FMT(line,"%s에 전투군단을 주둔시키세요. 민간군단은 통치할 수 없습니다.",town_name(r->capital));message(parent,line);return;
    }
    if(!combat_ready()||nation_battle(s))return;
    int proven=realm_victory(s,i);
    FMT(line,"%d군단 / 새 영주 %s / 최초 포상 %d만 겔더\n수도에서 전투군단이 모두 철수하면 통치권을 잃습니다.",V(a+0x14),(const char*)(appointed_leader(a)+0x18),r->level);
    scene_say(parent,81,nation_name(i),line);
    if(proven)FMT(ask,"기존 승전 인정 / 영주 임명");
    else FMT(ask,"수도 점령전 / Lv%d",r->level);
    const char *opts[]={ask,"보류"};
    if(scene_select(parent,81,opts,2)!=0||!combat_ready()||realm_lock(s,i)||
       !realm_clear(s,t,i)||national_commander(t)!=a||(*q&NS_RULE)||nation_battle(s))return;
    *q=(*q&NS_PAID)|NS_FIGHT;
    if(proven){
        nation_end(s,3);nation_sync(rt);nation_news(parent,s);return;
    }
    s->raid_fighting=rt->raid_battle=1;
    if(!((F2)A_BATTLE)(a,r->profile*256+r->level)){
        *q&=~NS_FIGHT;s->raid_fighting=rt->raid_battle=0;
        message(parent,"점령전 준비에 실패했습니다. 수도 주둔군 편성을 확인하세요.");
    }
}
static void nation_menu(u32 parent,EXSave *s){
    EXRuntime *rt=exp_get(0);if(!rt||s!=&rt->save)return;
    nation_sync(rt);
    for(int b=0;;b=(b+3)%12){
        const char *opts[5];char labels[4][100];int count=b==9?1:3;
        for(int j=0;j<count;j++){
            int i=b+j;unsigned char q=s->guards[0][i];
            const char *status=realm_lock(s,i)?"사건 대기":(q&NS_SETTLED)?"통치":(q&NS_RULE)?"안정화 중":"미점령";
            FMT(labels[j],"%s / %s",town_name(realms[i].capital),status);opts[j]=labels[j];
        }
        FMT(labels[3],"다음 국가 %d/4",1+b/3);opts[count]=labels[3];opts[count+1]="닫기";
        int k=scene_select(parent,80,opts,count+2);
        if(k==count)continue;
        if(k>=0&&k<count)national_council(parent,rt,b+k);
        return;
    }
}

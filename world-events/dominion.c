/* Local units and world progression. No native pointers in the save extension. */
static const char *relics[]={"일식의 인장","거신의 철장","창공의 날개","황제의 휘장"};
static int dominion_news(u32 parent,EXSave *s){
 if(s->bulletin){
    const char *notes[]={"","포상금 50만 엘더. 해당 세력의 추가 보복 출격이 중단되며 점령한 본거지는 협약 수비로 전환됩니다.","여섯 전선이 잠잠해졌습니다. 종전 포상 500만 / 매월 국고 수입 50만.","연합군이 진지를 지켰습니다. 다시 출격할 수 있습니다.","전리품을 회수했습니다.","수비대가 패퇴해 주둔 단계가 하나 낮아졌습니다."};
    u32 event=s->bulletin;s->bulletin=0;
    if(event<=5)scene_say(parent,event==4?83:event==5?82:81,"전선 속보",notes[event]);return 1;
 }
 for(int k=0;k<2;k++)if(s->show[k]){
    char line[170];u32 city=s->show[k];s->show[k]=0;
    FMT(line,"%s에 %s이 도착했습니다. 광장에 불이 켜집니다.",town_name(city),route_names[6+k]);
    scene_say(parent,119,"순회 공연",line);
    scene_say(parent,47,"커튼콜","마지막 곡을 마치자 관객들이 일제히 박수를 보냅니다. 공연 수익 22,000 엘더가 정산 장부에 올랐습니다.");
    return 1;
 }
 return 0;
}
static int combat_ready(void){
 return !(G(81)||(G(82)&3)||G(19)||V(0x4880e0)||expedition_battle_active());
}
static int guard_job(const unsigned char *plan,int i){
 int job=(plan[i/2]>>((i&1)*4))&7;
 return job?job:i<9?5:i<19?6:2;
}
EXPORT u32 SC custom_guard(u32 t,const unsigned char *plan,u32 level){
 typedef u32 (SC *NewGuard)(u32,u32,u32,u32,u32);
 const int weapon[]={0,46,46,46,43,45,38,40};
 u32 a=((Allocate)0x450452)(0x55b0);if(!a)return 0;
 memset((void*)a,0,0x55b0);V(a)=12;V(a+4)=t;V(a+0x14)=15;V(a+0x55ac)=0x57454231;
 for(int i=0;i<31;i++){
    int j=guard_job(plan,i);
    if(!((NewGuard)A_PERSON)(a,i?i-1:39,j,level,weapon[j])){
       ((F1)A_DESTROY)(a);return 0;
    }
 }
 return a;
}
static void field_guard(u32 parent,EXRuntime *rt,u32 t){
 EXSave *s=&rt->save;u32 rank=s->militia[s->alert_city];
 if(!rank||rank>3||!combat_ready()||!V(0x4880e8)||!V(0x4880ec))return;
 u32 plan=s->tactics[s->alert_city];
 u32 a=plan==4?custom_guard(t,s->guards[s->alert_city],30+rank*15):((F3)A_ENEMY)(t,plan==1?6:plan==2?7:plan==3?8:40,30+rank*15);
 if(!a){message(parent,"현지 부대를 편성하지 못했습니다.");return;}
 /* Private placeholder number is never registered in a city or the player's army list. */
 V(a)=1;V(a+8)=t;V(a+0x14)=9;
 for(int i=0;i<81;i++){u32 p=V(a+0x60+4*i);if(p)V(p+0x10)=9;}
 s->defense_battle=s->field=s->raid_fighting=rt->raid_battle=1;
 if(!defense_start(s,a,rank)){
    V(a)=12;V(a+8)=0;V(a+0x14)=15;((F1)A_DESTROY)(a);
    s->defense_battle=s->field=s->raid_fighting=rt->raid_battle=0;
    message(parent,"방어전을 열 수 없습니다.");
 }
}
static void war_front_at(u32 parent,EXSave *s,int selected){
 EXRuntime *rt=exp_get(0);
 if(!rt||s->crown!=1){message(parent,s->crown?"연합 전쟁이 끝났습니다.":"먼저 제국을 선포하세요.");return;}
 const u32 profiles[]={21,25,24,26,28,27},levels[]={95,70,65,80,90,85};
 int k=selected;
 if(k<0){
 for(int base=0;;base=3-base){
    char lines[3][96];const char *opts[5];
    for(int j=0;j<3;j++){int k=base+j;FMT(lines[j],"%s Lv%d / %s",EX_RAIDS[profiles[k]-21].name,levels[k],(s->peace>>k)&1?"종전":"교전");opts[j]=lines[j];}
    opts[3]=base?"앞 전선 2/2":"다음 전선 1/2";opts[4]="닫기";
    int pick=scene_select(parent,81,opts,5);if(pick==3)continue;if(pick<0||pick>2)return;
    k=base+pick;
    break;
 }
 }
    if(s->peace&(1u<<k)){
        scene_say(parent,81,town_name(raid_homes[k]),G(96)&(1u<<k)?"종전 / 협약 수비 중. 주력 군단을 철수할 수 있습니다.":"종전 / 보복 출격 중단. 본거지를 점령하면 협약 수비가 시작됩니다.");return;
    }
    u32 t=town(1),a=t?choose_army(parent,t,-1):0;
    if(!army_ok(a)||V(a+8)!=t||V(a+0x18)>=3||!combat_ready()){message(parent,"포룸의 전투군단으로 출격하세요.");return;}
    s->war=k+1;s->raid_fighting=rt->raid_battle=1;
    if(!((F2)A_BATTLE)(a,profiles[k]*256+levels[k])){
        s->war=s->raid_fighting=rt->raid_battle=0;message(parent,"출격 실패");
    }return;
}
static void dominion_menu(u32 parent,EXSave *s){
 char line[192];int held=0;
 for(int i=0;i<6;i++)if(G(94)==0x43504e31u&&(G(96)&(1u<<i)))held++;
 int cleared=0,total=0;
 for(int j=0;j<6;j++)cleared+=(s->peace>>j)&1;
 for(int j=0;j<4;j++)total+=s->loot[j];
 int ruled=0;
 for(int i=0;i<10;i++)ruled+=(s->guards[0][i]&1)!=0;
 char war[64],stash[64],empire[64],capital[64];
 FMT(war,"연합 전선 / %s %d/6",cleared==6?"종전":"격파",cleared);
 FMT(stash,"전리품 / %d개 · 군단에 전달",total);
 if(s->crown)FMT(empire,"제국 현황 / 본거지 %d곳 · 월 %d만",held,s->crown==1?10:50);
 else FMT(empire,"제국 선포 / 본거지 %d/3 · 500만",held>3?3:held);
 FMT(capital,"수도 공략 / 제국 지도 %d/10",ruled);
 const char *rows[]={empire,war,stash,capital,"닫기"};
 int pick=scene_select(parent,80,rows,5);
 if(pick==3){nation_menu(parent,s);return;}
 if(pick==0){
 if(s->crown){
    scene_say(parent,80,"다음 작전",s->crown==1?
        "연합 전선에서 포룸 군단으로 여섯 세력을 격파하세요. 승리한 전선은 보복이 멈추고 협약 수비가 시작됩니다.":
        "수도에 전투군단을 보낸 뒤 제국 지도에서 다음 공성 시작을 누르세요. 세 방어선을 뚫고 주둔하면 영주가 임명됩니다.");
    return;
 }
    FMT(line,"본거지 %d/3곳 / 포룸 정부청사 %s / 자금 %d만 중 500만 사용. 선포하면 연합 전쟁이 시작됩니다.",held,town(1)&&facility(town(1),3)?"완공":"필요",V(resource(0))/10000);
    scene_say(parent,80,"건국 회의",line);
    if(held<3||!town(1)||!facility(town(1),3)||V(resource(0))<5000000)return;
    const char *opts[]={"500만 지불 / 건국","보류"};
    if(scene_select(parent,80,opts,2)==0&&V(resource(0))>=5000000&&!s->crown){
        V(resource(0))-=5000000;s->crown=1;
        scene_say(parent,80,"제국 선포","여섯 용병단이 연합했습니다. 포룸에서 전선을 선택하세요. 승리하면 보복이 멈추고 점령지 수비 비용이 면제됩니다.");
    }
 }else if(pick==1)war_front_at(parent,s,-1);
 else if(pick==2){
    if(!total){message(parent,"레이드에서 획득한 전리품을 여기서 군단 가방으로 옮길 수 있습니다.");return;}
    char labels[4][72];const char *items[5];
    for(int k=0;k<4;k++){FMT(labels[k],"%s / %d개",relics[k],s->loot[k]);items[k]=labels[k];}
    items[4]="닫기";int k=scene_select(parent,83,items,5);
    if(k<0||k>=4||!s->loot[k])return;
    u32 t=ui_town(parent);if(!t)t=town(1);if(!t)return;
    u32 a=choose_army(parent,t,-1);
    if(!army_ok(a)||V(a+8)!=t){message(parent,"현지 군단을 선택하세요.");return;}
    u32 m=V(0x4880ec);
    for(int j=0;j<80;j++){
        u32 slot=a+0x1a4+j*0x10c;if(V(slot))continue;
        if(m&&((T2)0x4162b0)(m,84+k,slot)){s->loot[k]--;FMT(line,"%s 획득 / 보관 중 %d개. 군단 가방에서 확인하세요.",relics[k],s->loot[k]);scene_say(parent,83,"전리품 인수",line);}
        else message(parent,"장비 자료를 확인하세요.");return;
    }
    message(parent,"군단 가방에 빈칸이 없습니다. 전리품은 보관됩니다.");
 }
}
/* Tavern-local copies live on its own cleanup list. Existing visitors remain
   first in that list for the stock bankroll write-back. */
EXPORT void SC we_inn_seat(u32 ui){
 if(!ui||!V(ui+0x50)||!town(1))return;
 EXRuntime *rt=exp_get(1);if(!rt)return;
 u32 city=V(V(ui+0x50)+4),head=V(ui+0xac);
 if(!head||!V(head+4)||V(V(head+4))!=head)return;
 for(int i=0;i<6;i++){u32 p=V(ui+0x88+4*i);if(p&&V(p)>=256&&V(p)<=276)return;}
 int n=0;
 /* Released captains take the first available seats. Keep a place for
    Forum officers, and never replace an existing patron in a full room. */
 for(int j=0;j<(city==1?21:8)&&n<3;j++){
    int i=j<8?j:(j-8+now()%13)%13;
    if(j<8?(n>=2||!company_hireable(&rt->save,i,city)):now()<i*5)continue;
    u32 row=j<8?guest_row(i):officer_template(i);
    if(!row||officer_owned(town(1),V(row)))continue;
    int slot=-1;
    for(int k=2;k<6;k++)if(!V(ui+0x88+4*k)){slot=k;break;}
    if(slot<0)break;
    u32 node=((Allocate)0x450452)(12+0x4e4);if(!node)return;
    u32 p=node+12;
    memcpy((void*)p,(void*)row,0x4e4);V(p+0xa4)=0;
    u32 tail=V(head+4);V(node)=head;V(node+4)=tail;V(node+8)=p;V(tail)=node;V(head+4)=node;V(ui+0xb0)++;
    V(ui+0x60)++;
    V(ui+0x88+4*slot)=p;V(ui+0x64+4*slot)=0;n++;
 }
}
EXPORT u32 SC we_inn_sign(u32 ui,u32 p){
 if(!p||V(p)<256||V(p)>276)return 0;
 if(!ui||!V(ui+0x50)||!town(1))return 1;
 u32 id=V(p),city=V(V(ui+0x50)+4),i=id<269?id-256:id-269;
 EXRuntime *rt=exp_get(1);if(!rt)return 1;
 u32 fee=id<269?20000+i*5000:companies[i].fee;
 if(id<269?(city!=1||now()<i*5):!company_hireable(&rt->save,i,city))return 1;
 if(officer_owned(town(1),id)){message(ui,"이미 계약했습니다.");return 1;}
 char line[120];FMT(line,"%s Lv%d / 계약금 %d 엘더 / 포룸 합류",(const char *)(p+0x18),V(p+0x48),fee);
 scene_say(ui,id>=269?108+i:35+i,"영입 계약",line);
 const char *opts[]={"계약","취소"};if(scene_select(ui,id>=269?108+i:35+i,opts,2)!=0)return 1;
 /* Tavern holds the player's cash until exit. Charge that wallet only on success. */
 u32 owner=V(ui+0xa0),wallet=owner?owner+0xa4:resource(0);
 if((int)V(wallet)<(int)fee||!sign_contract(town(1),id<269?officer_template(i):guest_row(i),0)){message(ui,"계약금과 명단을 확인하세요.");return 1;}
 V(wallet)-=fee;
 if(id>=269){rt->save.contracts|=1u<<i;rt->save.prison&=~(1u<<i);rt->save.recruit_until[i]=0;}
 scene_say(ui,35+id-256,"계약 성사","포룸 막사에 합류했습니다.");return 1;
}
/* Called under the bartender's modal guard. Return zero for native orders. */
EXPORT u32 SC we_inn_roster(u32 ui){
 EXRuntime *rt=exp_get(0);
 if(!rt||!ui||!V(ui+0x50)||!town(1))return 0;
 u32 rows[8],city=V(V(ui+0x50)+4);
 int total=0;
 for(int i=0;i<8;i++){
    if(!company_hireable(&rt->save,i,city))continue;
    u32 row=guest_row(i);
    if(row&&!officer_owned(town(1),V(row)))rows[total++]=row;
 }
 if(!total)return 0;
 const char *menu[]={"주점 주인과 대화","석방 지휘관 영입","닫기"};
 int mode=scene_select(ui,88,menu,3);
 if(mode!=1)return mode!=0;
 for(int base=0;;){
    char line[3][72];const char *opts[5];
    int count=total-base;if(count>3)count=3;
    for(int j=0;j<count;j++){
        u32 row=rows[base+j];
        FMT(line[j],"%s Lv%d / %d일",(const char *)(row+0x18),V(row+0x48),rt->save.recruit_until[V(row)-269]-now());
        opts[j]=line[j];
    }
    int n=count;
    if(total>3)opts[n++]="다음 명단";
    opts[n++]="닫기";
    int pick=scene_select(ui,108+V(rows[base])-269,opts,n);
    if(pick<0||pick>=n-1)return 1;
    if(pick<count)return we_inn_sign(ui,rows[base+pick]);
    base=base+count<total?base+count:0;
 }
}
/* Slots 0..7 are the travelling companies, 8 and 9 are the two raid sites.
   This is the one visibility test for the field, minimap and mouse. */
#define FOE_W 56
#define FOE_H 40
static int foe_position(EXSave *s,int i,int *x,int *y){
 if(i<8)return (s->contracts&(1u<<i))||s->recruit_until[i]>now()?0:patrol_xy(i,x,y);
 u32 kind=i==8?s->raid_kind:s->reserve_kind;
 u32 deadline=i==8?s->boss_deadline:s->reserve_deadline;
 if(!kind||kind>6||!s->raid_kind||s->raid_fighting||s->wave||
    (i==9&&(kind<3||s->raid_kind<3))||(kind>=3&&deadline&&now()>=deadline))return 0;
 u32 site=town_actor(i==8?s->raid_town:s->reserve_city);
 if(!site)return 0;
 *x=32*(int)V(site+0x34);*y=32*(int)V(site+0x38);
 return 1;
}
/* A route keeps its saved arrival date. Only performers stop for a day
   after arriving at a city. Never advance the journey from wall-clock time. */
static int party_point(EXSave *s,int i,int *x,int *y,int *left,int *duration){
    int src=(s->origin[i]&255)?(s->origin[i]&255):1,dst=s->route[i];
    u32 start=town_actor(src),end=town_actor(dst);
    if(!start||!end)return 0;
    int show=i>=6&&src>1;
    int span=(i<3?12:i<6?9:show?9:10)*24*256;
    int remain=(int)(s->arrival[i]*24-V(0x48d388));
    if(remain<0)remain=0;
    if(remain>span/256)remain=span;
    else if(remain)remain=remain*256-road_tick();
    *left=remain;*duration=span;
    return road_travel(src,dst,start,end,span-remain,span,0,x,y);
}
typedef void (TC *RouteBox)(u32,int,int,int,int,int,int);
static int ship_mini(const EXSave *s,int slot,int *x,int *y);
static int ship_field(const EXSave *s,u32 parent,u32 surface);
EXPORT void SC we_route_map(u32 panel){
 if(!panel||!world()||!MAIN_HWND||V(0x4880e0))return;
 u32 mini=V(panel+0x38),surface=V(panel+0x14);
 if(!surface||!mini||V(mini)!=0x460a6c||V(mini+0x28)!=world())return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 EXSave *s=&rt->save;int locked=0;
 for(int i=-16;i<11;i++){
    int x,y,ink=0;
    if(i>=8){
       ink=ship_mini(s,i-8,&x,&y);
       if(!ink)continue;
       x=x/64+(int)V(mini+0x3c);y=y/64+(int)V(mini+0x40);
    }else if(i<0){
       int slot=i+10;
       if(slot<0){
           if(!we_remnant_position(s,slot+6,&x,&y))continue;
        }else if(!foe_position(s,slot,&x,&y))continue;
       x=x/64+(int)V(mini+0x3c);
       y=y/64+(int)V(mini+0x40);
       if(slot<0)y-=2;else if(slot>=8)y-=3;
       else{int inset=3*camp_scale(patrol_time())/1024;x+=slot%2?inset:-inset;y+=inset;}
    }else{
    if(!s->route[i])continue;
    int left,span;
    if(!party_point(s,i,&x,&y,&left,&span))continue;
    x=x/64+(int)V(mini+0x3c);y=y/64+(int)V(mini+0x40);
    }
    if(x<2||y<2||x>93||y>74)continue;
    x+=(int)V(mini+4)-(int)V(panel+4);y+=(int)V(mini+8)-(int)V(panel+8);
    if(x<2||y<2||x+2>=(int)V(panel+12)||y+2>=(int)V(panel+16))continue;
    if(!locked){((u32 (TC *)(u32))0x403a70)(surface);locked=1;}
    ((RouteBox)0x403f90)(surface,x-2,y-2,x+2,y+2,0,0);
    ((RouteBox)0x403f90)(surface,x-1,y-1,x+1,y+1,i>=8?ink:i<-10?68:i<-2?127:i<0?215:i<3?0xd2:i<6?0xa0:182,0);
 }
 if(locked)((u32 (TC *)(u32))0x403a90)(surface);
}

/* Battle actors have been constructed and initialized before we hold the rear
   guard. The board owns them again before any stock result or cleanup pass. */
EXPORT void SC we_reserves(u32 b,u32 step){
 if(!b||!V(b+0x50)||V(V(b+0x50)+0x55ac)!=0x57454231||!MAIN_HWND||!world())return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 if(step==0){
    if(rt->save.wave!=1||!rt->raid_battle||rt->reserve_board)return;
    u32 n=0;
    for(int i=80;i>=0&&n<2;i--){
        u32 slot=b+0x36c+4*i,a=V(slot);
        if(!a||a==V(b+0x204)||V(a+8)!=V(b+0x50)||!V(a+0x138))continue;
        rt->reserve_slot[n]=slot;rt->reserve_unit[n]=a;n++;
        V(slot)=0;
    }
    if(n)rt->reserve_board=b;
    return;
 }
 if(rt->reserve_board!=b)return;
 if(step==1&&V(b+0x1e0)<2&&V(b+0x204)&&V(V(b+0x204)+0x138))return;
 for(int i=0;i<2;i++){
    u32 slot=rt->reserve_slot[i],unit=rt->reserve_unit[i];
    if(unit&&slot>=b+0x36c&&slot<b+0x4b0&&!V(slot))V(slot)=unit;
    rt->reserve_slot[i]=rt->reserve_unit[i]=0;
 }
 rt->reserve_board=0;
}

/* A shared layout in map pixels keeps the painted silhouettes and hit tests
   together. Never change the world position used for battle range. */
typedef struct {int x,y,index,model,flip,moving,w,h;} FieldUnit;
static int field_blocked(FieldUnit *units,int count,int x,int y,int width,int height){
 for(int k=0;k<count;k++){
    int dx=x-units[k].x,dy=y-units[k].y;
    int sx=(width+units[k].w)/2-2,sy=(height+units[k].h)/2;
    if(dx>-sx&&dx<sx&&dy>-sy&&dy<sy)return 1;
 }
 u32 w=world();if(!w)return 0;
 int sx=(width+FOE_W)/2-2,sy=(height+FOE_H)/2-1;
 for(int k=0;k<100;k++){
    u32 actor=V(w+0xac+4*k);if(!actor||!V(actor+0x808))continue;
    int ax=32*(int)V(actor+0x34)+16,ay=32*(int)V(actor+0x38)+16;
    int dx=x-ax,dy=y-ay;
    if(dx>-sx&&dx<sx&&dy>-sy&&dy<sy)return 1;
    /* Moving columns interpolate between tiles. */
    dx=x-(int)V(actor+0x2c);dy=y-(int)V(actor+0x30);
    if(V(actor+0x2c)&&V(actor+0x30)&&dx>-sx&&dx<sx&&dy>-sy&&dy<sy)return 1;
 }
 return 0;
}
static int field_layout(EXSave *s,u32 panel,FieldUnit *units){
 static const signed char positions[][2]={{0,0},{0,-40},{0,40},{56,0},{-56,0},
    {56,-40},{-56,-40},{56,40},{-56,40},{0,-80},{0,80},{112,0},{-112,0}};
 int count=0,width=V(panel+12),height=V(panel+16);
 u32 cam=V(panel+0x38);if(!cam||width<=0||height<=0)return 0;
 int cx=V(cam+8),cy=V(cam+12);
 for(int k=0;k<24;k++){
    int x,y,flip=0,model,home=0,tx=0,ty=0,fw=FOE_W,fh=FOE_H;
    if(k>=18){
        int f=k-18,dir=we_remnant_position(s,f,&x,&y);if(!dir)continue;
        x+=16;y+=16;tx=x;ty=y;flip=dir<0;
        model=field_models[f];home=s->bands[f].stage==2;
        if(home)y-=38;
    }else if(k<10){
        int dir=foe_position(s,k,&x,&y);if(!dir)continue;
        x+=16;y+=16;tx=x;ty=y;
        if(k<8){
            int t=patrol_time(),inset=camp_scale(t);
            x+=(k%2?34:-34)*inset/1024;y+=40*inset/1024;
            if(dir==1){
                home=1;model=field_models[k];
                u32 end=town_actor(company_site(k)==companies[k].inn?companies[k].route:companies[k].inn);
                flip=end&&32*(int)V(end+0x34)+16<tx;
            }else{
                int face=dir-2;flip=face>4;if(flip)face=8-face;
                int frames=(face==0||face==4)&&field_models[k]!=2?3:4;
                model=14+20*face+4*field_glow_ids[k]+(t/64+k)%frames;
            }
        }else{
            int kind=k==8?s->raid_kind:s->reserve_kind;
            model=kind>=3?kind:s->raid_origin==69?(kind==1?2:13):s->raid_origin==63&&kind==1?12:1;
            if(kind>=3){fw=RAID_W;fh=RAID_H;}
            home=1;y-=20+fh/2;flip=k==9;
        }
    }else{
        int i=k-10,remain,span;
        if(!s->route[i])continue;
        int dir=party_point(s,i,&x,&y,&remain,&span);if(!dir)continue;
        flip=dir<0;x+=16;y+=16;
        model=i<3?8:i<6?7:(s->origin[i]&255)>1&&remain==span?10:9;
        home=remain==span||!remain;tx=x;ty=y;
        int near=remain<span-remain?remain:span-remain;
        if(near<1024)y+=40*(1024-near)/1024;
    }
    if(x<cx-240||y<cy-180||x>=cx+width+240||y>=cy+height+180)continue;
    for(unsigned j=0;j<sizeof positions/sizeof positions[0];j++){
        int nx=x+positions[j][0]*fw/FOE_W,ny=y+positions[j][1]*fh/FOE_H;
        if(home&&nx>tx-16-fw/2&&nx<tx+16+fw/2&&ny>ty-16-fh/2&&ny<ty+16+fh/2)continue;
        if(nx<0||ny<0||field_blocked(units,count,nx,ny,fw,fh))continue;
        units[count++]=(FieldUnit){nx,ny,k,model,flip,!home,fw,fh};break;
    }
 }
 for(int j=0;j<count;j++){units[j].x-=cx+units[j].w/2;units[j].y-=cy+units[j].h/2;}
 return count;
}
static unsigned char field_ink(int model,int y,int x){
 const unsigned char *p=field_data+2*field_rows[model][y];
 return x>=p[0]&&x<p[1]?p[2+x-p[0]]:0;
}
static int field_opaque(unsigned char ink){
 return ink&&(ink<FIELD_GLOW_BASE||ink>FIELD_GLOW_BASE+2);
}
static int field_hit(const FieldUnit *f,int x,int y){
 x-=f->x;y-=f->y;
 if(x<0||x>=f->w||y<0||y>=f->h)return 0;
 if(f->flip)x=f->w-1-x;
 if(f->w==RAID_W)return raid_ink(f->model-3,y,x)||(x>=34&&x<62&&y>=24&&y<54);
 return ((f->index<8||f->index>=18)&&x>=7&&x<15&&y<9)||field_opaque(field_ink(f->model,y,x))||(x>=14&&x<42&&y>=16&&y<32);
}
static void march_order(u32 parent,EXRuntime *rt){
 EXSave *s=&rt->save;int x,y;
 if(!march_xy(s,&x,&y))return;
 u32 a=field_interceptor(x,y);
 char line[160];
 u32 ac=march_find(),force=ac?V(ac+0x808):0;
 if(force)FMT(line,"%s %s / Lv%d · %d명 · 차량 %d대 / %d일 남음. 두 칸 이내에서 요격 가능.",
   town_name(s->alert_city),march_data(ac)->progress==144?"포위 중":"진군 중",20+10*march_data(ac)->rank,
   V(force+0x1c),V(force+0x20),s->alert_end-now());
 else FMT(line,"%s 진군 대기 / %d일 남음. 도시에서 방어할 수 있습니다.",town_name(s->alert_city),s->alert_end-now());
 scene_say(parent,81,town_name(raid_homes[s->invader-1]),line);
 if(!a||!combat_ready())return;
 char label[56];FMT(label,"제%d군단 요격",V(a+0x14));
 const char *rows[]={label,"통과"};
 if(scene_select(parent,82,rows,2)!=0||!combat_ready()||!march_xy(s,&x,&y)||field_interceptor(x,y)!=a)return;
 u32 rank=s->militia[s->alert_city];if(!rank||rank>3)return;
 rt->raid_battle=s->raid_fighting=s->defense_battle=1;
 if(!defense_start(s,a,rank)){
   rt->raid_battle=s->raid_fighting=s->defense_battle=0;message(parent,"요격을 시작할 수 없습니다.");
 }
}
EXPORT u32 SC we_party_pick(u32 parent,u32 event){
 if(!event||!(V(event+0x14)&2)||!parent||V(parent)!=0x461954||!V(parent+0x38)||!MAIN_HWND||!world()||
    (G(82)&(AUTO_BUSY|3))||G(19)||V(0x4880e0)||expedition_battle_active())return 0;
 EXRuntime *rt=exp_get(0);if(!rt)return 0;
 EXSave *s=&rt->save;
 int px=V(event),py=V(event+4);
 if(px<0||py<0||px>=(int)V(parent+12)||py>=(int)V(parent+16))return 0;
 FieldUnit units[24];int n=field_layout(s,parent,units);
 int mx,my;
    if(march_xy(s,&mx,&my)){
      mx+=8-(int)V(V(parent+0x38)+8);my-=14+(int)V(V(parent+0x38)+12);
      if((px>=mx&&px<mx+14&&py>=my&&py<my+13)||
        (march_find()&&px>=mx-8&&px<mx+24&&py>=my+13&&py<my+45)){
        G(82)|=AUTO_BUSY;march_order(parent,rt);G(82)&=~AUTO_BUSY;return 1;
      }
    }
    for(int j=n-1;j>=0;j--){
    FieldUnit *f=&units[j];if(!field_hit(f,px,py))continue;
    int i=f->index;
    G(82)|=AUTO_BUSY;
    if(i>=18)remnant_contact(parent,rt,i-18);
    else if(i>=10)manage_party(parent,s,i-10);
    else if(i<8)company_meet(parent,rt,i);
    else{
        raid_sortie_at(parent,rt,i-8);
        if(i==9&&!s->raid_fighting)swap_raid(s);
    }
    G(82)&=~AUTO_BUSY;return 1;
 }
 return 0;
}
static void field_paint(u32 parent,u32 surface,const FieldUnit *f,u32 ticks){
 int pitch=V(surface+0x6c),ox=V(surface+0x48),oy=V(surface+0x4c);
 unsigned char *pixels=(unsigned char*)V(surface+0x50);
 if(!pixels||pitch<=0)return;
 int x=ox+f->x,y=oy+f->y;
 int l=V(surface+0x54),t=V(surface+0x58),r=V(surface+0x5c),b=V(surface+0x60);
 if(l<ox)l=ox;if(l<0)l=0;if(t<oy)t=oy;if(t<0)t=0;
 if(r>=ox+(int)V(parent+12))r=ox+(int)V(parent+12)-1;
 if(b>=oy+(int)V(parent+16))b=oy+(int)V(parent+16)-1;
 if(r>=pitch)r=pitch-1;
 if(x>r||x+f->w<=l||y>b||y+f->h<=t)return;
 /* Use the stock walk poses only on a journey. The hover target and
    battle range stay anchored to the map, independent of the frame. */
 int step=(ticks/120+f->index)&3, pose=f->model;
 if(pose==9&&f->moving)pose=114+step;
 else if(pose==10)pose=118+((ticks/165)&3);
 int wandering=f->index<8;
 int phase=(ticks/90+7*f->index)&31;
 int glow=wandering?(f->moving?5+pose-14:field_glow_ids[f->index]):0;
 for(int row=0;row<f->h;row++){
    int yy=y+row;
    if(yy<t||yy>b)continue;
    for(int col=0;col<f->w;col++){
        int xx=x+col;if(xx<l||xx>r)continue;
        int src=f->flip?f->w-1-col:col;
        if(f->w==RAID_W){
            unsigned char ink=raid_ink(pose-3,row,src);
            if(ink)pixels[yy*pitch+xx]=ink;
            continue;
        }
        unsigned char ink=field_ink(pose,row,src);
        if(!ink)continue;
        if(!field_opaque(ink)){
            if(!wandering)continue;
            int strength=ink-FIELD_GLOW_BASE+1;ink=0;
            int sweep=(phase+src/4+row/5)&31;
            if(sweep>15)sweep=31-sweep;
            if(strength==3)ink=sweep<3?209:sweep<8?210:211;
            else if(strength==2)ink=sweep<5?241:243;
            else if(strength==1&&!((src+row)&1))ink=sweep<5?243:245;
        }
        if(!ink)continue;
        pixels[yy*pitch+xx]=ink;
    }
 }
 if(f->index>=18){
     /* A forked red pennant marks hostile survivors, even while paused. */
     for(int j=0;j<19;j++)for(int k=0;k<12;k++){
       int xx=x+(f->flip?FOE_W-8-k:7+k),yy=y+j;
       if(xx<l||xx>r||yy<t||yy>b)continue;
       if(k==0)pixels[yy*pitch+xx]=240;
       else if(j<9&&k<=8+(j>4?j-4:4-j))pixels[yy*pitch+xx]=(k==4&&(j==2||j==3||j==4||j==6))?209:68;
     }
 }
 /* Small gilded guide pennant. Keep the hull and the rotor silhouettes clear. */
 if(wandering){
    /* Three short specular glints, staggered by company. Decorative light
       never participates in field_hit(), or crosses the sprite boundary. */
    for(int k=0;k<3;k++){
        int step=(phase+32-11*k)&31;
        if(step>8)continue;
        int size=step<=4?step:8-step;
        int sx=field_flares[glow][2*k],sy=field_flares[glow][2*k+1];
        for(int v=-size;v<=size;v++)for(int u=-size;u<=size;u++){
            int d=(u<0?-u:u)+(v<0?-v:v);
            if((u&&v&&(size<3||d>2))||sx+u>=56||sy+v>=40)continue;
            int xx=x+(f->flip?55-sx-u:sx+u),yy=y+sy+v;
            if(xx<l||xx>r||yy<t||yy>b)continue;
            pixels[yy*pitch+xx]=d==0?(size?208:210):d==size||u*v?211:d==1?208:209;
        }
    }
    int mast=x+(f->flip?FOE_W-1-7:7);
    for(int j=4;j<26&&mast>=l&&mast<=r;j++){
        if(field_opaque(field_ink(pose,j,7)))break;
        if(y+j>=t&&y+j<=b)pixels[(y+j)*pitch+mast]=247;
    }
    static const char flag[9][12]={"  g        ","  |####### ","  |ccccc#  ","  |cwwccc# ","  |ccccc#  ","  |####### ","  |        ","  |        ","  |        "};
    for(int j=0;j<9;j++)for(int k=0;k<11;k++){
        int xx=x+(f->flip?FOE_W-6-k:k+5),yy=y+j;
        if(k>=6&&((phase/4+k/3)&3)==1)yy++;
        char ch=flag[j][k];if(ch==' '||xx<l||xx>r||yy<t||yy>b)continue;
        pixels[yy*pitch+xx]=ch=='c'?field_colours[f->index]:ch=='w'?208:ch=='g'?210:ch=='|'?247:95;
    }
 }
}
static void route_field(u32 parent,u32 surface){
 u32 camera=V(parent+0x38);
 if(!camera||!MAIN_HWND)return;
 EXRuntime *rt=exp_get(0);if(!rt)return;
 EXSave *s=&rt->save;
 int locked=ship_field(s,parent,surface);
 /* Flags above strongholds and marching columns. */
 const char *flag[]={" xx           ","xGGx          "," xx xxxxxxx   "," xCxCCCCCCCxxx"," xCxCWCCCWCxx "," xCxCWWWWWCx  "," xCxCCGGGCCxx "," xCxCCCCCCCxxx"," xCxxxxxxxx   "," xGx          "," xGx          "," xGx          "," xxx          "};
 for(int i=0;i<7;i++){
    int march=i==6,home=!march,x,y;
    if(march){
       if(!march_xy(s,&x,&y))continue;
       x+=8-(int)V(camera+8);y-=14+(int)V(camera+12);
    }else{
       if((G(94)!=0x43504e31u||!(G(96)&(1u<<i)))&&!s->crown)continue;
       u32 point=town_actor(raid_homes[i]);if(!point)continue;
       x=32*(int)V(point+0x34)+2-(int)V(camera+8);
       y=32*(int)V(point+0x38)-13-(int)V(camera+12);
    }
    if(x<0||y<0||x+14>=(int)V(parent+12)||y+13>=(int)V(parent+16))continue;
    if(!locked){((u32 (TC *)(u32))0x403a70)(surface);locked=1;}
    x+=(int)V(surface+0x48);y+=(int)V(surface+0x4c);
    int pitch=V(surface+0x6c);unsigned char *px=(unsigned char*)V(surface+0x50);
    if(!px||pitch<14||x<0||y<0||x+14>pitch||x<(int)V(surface+0x54)||y<(int)V(surface+0x58)||x+14>(int)V(surface+0x5c)||y+13>(int)V(surface+0x60))continue;
    int pacified=home&&s->crown&&(s->peace&(1u<<i));
    int occupied=home&&G(94)==0x43504e31u&&(G(96)&(1u<<i));
    int dye=march?182:!occupied?(pacified?255:127):pacified?87:s->crown?182:114;
    for(int r=0;r<13;r++)for(int c=0;c<14;c++){
        char a=flag[r][c];if(a!=' ')px[(y+r)*pitch+x+c]=a=='x'?1:a=='W'?0xa0:a=='G'?0xd2:dye;
    }
 }
 FieldUnit units[24];int n=field_layout(s,parent,units);u32 ticks=0;
 for(int j=0;j<n;j++){
    FieldUnit *f=&units[j];
    if(f->x+f->w<=0||f->y+f->h<=0||f->x>=(int)V(parent+12)||f->y>=(int)V(parent+16))continue;
    if(!ticks&&(f->index<8||f->model==9||f->model==10)){NoticeApi api;ticks=notice_api(&api)?api.ticks():1;}
    if(!locked){((u32 (TC *)(u32))0x403a70)(surface);locked=1;}
    field_paint(parent,surface,f,ticks);
 }
 if(locked)((u32 (TC *)(u32))0x403a90)(surface);
}

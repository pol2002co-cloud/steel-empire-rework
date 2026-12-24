/* Uses the exchange modal's native hit testing, Escape handler and font. */
enum { P_SLOT=80,P_HULL=84,P_PORT=90,P_PREV=105,P_NEXT,P_SHOP,P_HOLD,P_PAGE,
       P_BUILD=110,P_TRADE,P_YARD,P_MAP,P_SAIL,P_ONE,P_FIVE,P_MAX,P_BUY,P_SELL,
       P_REPAIR,P_MOD,P_RETIRE=125,P_PLUS,P_MINUS,P_BEST,P_SELECT,
       P_FIRE=130,P_DODGE,P_PAY,P_RUN,P_DOWN_TEN=134,P_UP_TEN,P_PREVIEW=136,P_GOOD=140 };
enum { PAGE_MAP,PAGE_GOODS,PAGE_YARD };
typedef struct {
    Exchange ui;
    int slot,hull,base,to,tab,selling,selected,qty,page,suggest;
    int goods[GOODS],n,fee,iron;
    int preview;u32 preview_start;
    char action[80];
} Harbor;

static int port_next(int here,int start,int step){
    for(int k=0;k<SEA_PORTS;k++){
        start=(start+step+SEA_PORTS)%SEA_PORTS;
        int id=ports[start];
        if(id!=here&&port_open(id))return id;
    }
    return 0;
}
static int nearest_port(int id){
    int best=0,min=10000;
    for(int j=0;j<SEA_PORTS;j++)if(ports[j]!=id&&port_open(ports[j])){
        int d=sea_distance(port_index(id),j);
        if(d<min){min=d;best=ports[j];}
    }
    return best;
}
static int ship_estimate(const EXSave *s,const Vessel *v,int dest){
    int sum=0;
    for(int i=0;i<GOODS;i++)if(v->lot[i].units)
        sum+=v->lot[i].units*quotation(s,town(dest),i,0)-lot_cost(v->lot+i);
    return sum*100;
}
static int best_freight(const EXSave *s,int from,int to,int *gap){
    int best=-1;*gap=0;
    for(int i=0;i<GOODS;i++){
        if(!market_stock(town(from),i))continue;
        int margin=quotation(s,town(to),i,0)-quotation(s,town(from),i,1);
        if(margin>*gap){*gap=margin;best=i;}
    }
    return best;
}
static void harbor_pick(Harbor *h,int slot){
    Vessel *v=h->ui.s->fleet+slot;
    h->slot=slot;h->tab=PAGE_MAP;h->hull=1;h->suggest=-1;h->preview=0;
    h->to=v->dest?v->dest:v->state==SL_DOCK?nearest_port(v->port):0;
}
static const char *ship_status(const Vessel *v){
    static const char *const status[]={"건조 가능","건조 중","정박","항해 중","해적 출현","폭풍"};
    return status[v->state];
}
static int ship_left(const Vessel *v){
    int left=(int)(v->due-V(0x48d388));return left>0?left:0;
}
static void sea_meter(CmdPanel *p,int x,int y,int w,int amount,int color){
    cmd_box(p,x,y,w,5,95);if(amount)cmd_box(p,x,y,w*amount/100,5,color);
}
static void port_build_view(Harbor *h,CmdPanel *p){
    Exchange *b=&h->ui;char text[100];
    for(int i=1;i<=3;i++){
        int y=93+(i-1)*100;
        const Hull *m=hulls+i;
        xb_area(b,p,P_HULL+i-1,10,y,355,96,h->hull==i);
        hull_art(p,14,y+10,i,3);
        cmd_text(p,165,y+12,m->name,30,209);
        FMT(text,"적재 %d / 속도 %d / 함포 %d",m->capacity,m->speed,m->cannon);
        cmd_text(p,165,y+38,text,31,208);
        FMT(text,"%d겔더  ·  철 %d  ·  %d일",m->price,m->iron,i);
        cmd_text(p,165,y+65,text,31,80);
    }
    cmd_box(p,371,93,242,296,94);
    cmd_text(p,387,106,"조선소 · 신규 건조",30,209);
    FMT(text,"건조항  %s%s",town_name(h->base),h->base==1?" 외항":"");
    cmd_text(p,387,137,text,34,208);
    FMT(text,"보유 철 %d",V(resource(1)));cmd_text(p,387,159,text,33,80);
    int type=h->hull;
    cmd_text(p,387,195,hulls[type].name,34,209);
    cmd_text(p,387,219,type==1?"빠른 왕복과 도주에 유리합니다.":type==2?"많은 화물로 장거리 운항에 유리.":"강한 함포로 해적선을 상대합니다.",35,208);
    cmd_text(p,387,245,"빈 선대마다 한 척을 건조합니다.",35,80);
    cmd_text(p,387,267,"완성되면 입항 보고가 옵니다.",35,80);
    FMT(text,"%d겔더 · 철 %d",hulls[type].price,hulls[type].iron);
    cmd_text(p,387,308,text,34,209);
    xb_button(b,p,P_BUILD,383,338,218,39,"건조 주문",1);
}
/* The world clock is paused in the port. Preview interpolates the selected
   lane on the chart only and never advances the fleet or its incidents. */
static void chart_route(Harbor *h,CmdPanel *p,Vessel *v,int from,int to){
    Exchange *b=&h->ui;
    int x,y,dx,dy;
    if(v->state==SL_DOCK&&to>=0){
        xb_button(b,p,P_PREVIEW,20,102,122,25,h->preview?"미리보기 종료":"항로 미리보기",h->preview);
        if(!h->preview)return;
        int at=((b->sea_clock-h->preview_start)%10000)/10;
        int ahead=at<960?at+40:1000,behind=at>40?at-40:0;
        int u,w;
        sea_point(from,to,ahead,&dx,&dy);
        sea_point(from,to,behind,&u,&w);
        dx=(dx>u)-(dx<u);dy=(dy>w)-(dy<w);
        sea_point(from,to,at,&x,&y);
        x=12+3*x/2;y=94+10*y/9;
    }else if(v->state==SL_SAIL&&ship_position(v,&x,&y,&dx,&dy)){
        x=12+x*3/64;y=94+y*10/288;
    }else return;
    CmdPanel mask=*p;
    if(mask.l<p->x+12)mask.l=p->x+12;
    if(mask.r>p->x+372)mask.r=p->x+372;
    if(mask.t<p->y+94)mask.t=p->y+94;
    if(mask.b>p->y+394)mask.b=p->y+394;
    ship_marker(&mask,x,y,v->type,dx,dy,(b->sea_clock/110)&7,h->preview||ship_moving(v));
}
static void ocean_view(CmdPanel *p,int x,int y,int type,u32 ms,int moving){
    int phase=(ms/120)&7;
    cmd_box(p,x,y,222,88,93);
    /* Distant headlands, sky, brass sun and reflected light. */
    for(int i=0;i<5;i++)cmd_box(p,x,y+10*i,222,10,91-i);
    for(int j=-7;j<=7;j++){
        int w=(j==7||j==-7)?2:(j>=5||j<=-5)?5:7;
        cmd_box(p,x+174-w,y+19+j,2*w,1,j<0?209:240);
    }
    for(int i=0;i<74;i++){
        int n=i<30?30-i:i>51?i-51:0;
        int h=n/2+(i*3%5)+1;
        cmd_box(p,x+3*i,y+50-h,3,h,90);
    }
    cmd_box(p,x,y+50,222,38,92);
    cmd_box(p,x,y+50,222,1,85);
    for(int k=0;k<54;k++){
        int ix=(k*47+4000-(int)((ms/(moving?25:120))%206))%206;
        int iy=52+k*11%35;
        cmd_box(p,x+ix,y+iy,3+k%10,1,ix>=155&&ix<183?97:k%5==0?87:90);
    }
    int waterline=y+71;
    if(moving)for(int i=0;i<10;i++)cmd_box(p,x+5+((i*13+48-2*phase)%40),waterline+i%6,7,1,i%3?84:80);
    hull_art(p,x+37,y+4+(phase==2||phase==3?1:phase==6||phase==7?-1:0),type,3);
    for(int k=0;k<5;k++)cmd_box(p,x+34+k*32+phase,waterline+k%3,15,1,k%2?85:81);
}
static void port_chart(Harbor *h,CmdPanel *p,Vessel *v){
    Exchange *b=&h->ui;const unsigned char *run=atlas_land;
    static const unsigned char shade[]={94,88,90,91};
    cmd_box(p,10,92,364,305,91);cmd_box(p,12,94,360,300,94);
    for(int i=0;i<120;i++){
        int x=18+(i*131)%342,y=98+(i*77)%289;
        cmd_box(p,x,y,2+i%6,1,92);
    }
    for(int row=0;row<135;row++){
        int y=94+row*20/9,height=94+(row+1)*20/9-y;
        for(int x=0;x<120;){
            int n=*run>>2,ink=(*run++)&3;
            if(ink)cmd_box(p,12+x*3,y,n*3,height,shade[ink]);
            x+=n;
        }
    }
    int from=port_index(v->port),to=port_index(h->to);
    if(to>=0){
        int done=ship_progress(v);
        for(int f=0;f<=1000;f+=4){
            int x,y;sea_point(from,to,f,&x,&y);
            cmd_box(p,12+x*3/2,94+y*10/9,2,2,f<done?32:209);
        }
    }
    for(int i=0;i<SEA_PORTS;i++){
        int x=12+sea_xy[i][0]*3/2,y=94+sea_xy[i][1]*10/9,open=port_open(ports[i]);
        int color=i==from?32:i==to?209:open?208:145;
        if(v->state==SL_DOCK&&i!=from&&open&&!b->ticket){
            if(b->count<40)b->box[b->count++]=(ExchangeBox){P_PORT+i,x-8,y-8,17,17};
            if(b->hover==P_PORT+i)color=245;
        }
        cmd_box(p,x-4,y-4,9,9,95);
        cmd_box(p,x-3,y-3,7,7,color);cmd_box(p,x-1,y-1,3,3,95);
        if(i==from||i==to||b->hover==P_PORT+i){
            int label=x>270?x-91:x+7;
            int ly=i==from?y-18:y+6;
            if(ly>379)ly=379;
            cmd_box(p,label-2,ly-1,90,16,95);
            cmd_text(p,label,ly+1,town_name(ports[i]),14,color);
        }
    }
    chart_route(h,p,v,from,to);
}
static void port_map(Harbor *h,CmdPanel *p,Vessel *v){
    Exchange *b=&h->ui;char text[100];
    port_chart(h,p,v);
    cmd_box(p,378,92,235,305,94);
    hull_art(p,386,98,v->type,1);
    cmd_text(p,441,99,hulls[v->type].name,27,209);
    FMT(text,"%s · 내구 %d",ship_mod[v->mod],v->hp);cmd_text(p,441,117,text,27,208);
    FMT(text,"%s / 적재 %d/%d",town_name(v->port),ship_units(v),ship_capacity(v));cmd_text(p,388,143,text,35,208);
    if(v->state==SL_BUILD){
        cmd_text(p,389,186,"조선소에서 선체를 조립 중입니다.",35,209);
        FMT(text,"완성까지 %d시간",ship_left(v));cmd_text(p,389,214,text,35,208);
        sea_meter(p,389,246,208,100-100*ship_left(v)/(v->due-v->start),245);
        hull_art(p,419,282,v->type,3);return;
    }
    if(v->state==SL_DOCK){
        xb_button(b,p,P_PREV,385,165,48,29,"이전",0);
        xb_button(b,p,P_NEXT,557,165,48,29,"다음",0);
    }
    if(!h->to){cmd_text(p,436,174,"개방항 없음",18,80);return;}
    cmd_text(p,441,174,town_name(h->to),18,209);
    if(v->state==SL_SAIL){
        int percent=ship_progress(v)/10;
        ocean_view(p,384,195,v->type,b->sea_clock,ship_moving(v));
        FMT(text,"%s · %d%%",ship_moving(v)?"항해 중":ship_delay(v)?"대기 중":"입항 준비",percent);
        cmd_text(p,389,294,text,32,209);
        sea_meter(p,389,314,208,percent,32);
        FMT(text,"입항까지 %d시간",ship_left(v));cmd_text(p,389,333,text,33,208);
        FMT(text,"예상 매각 손익 %d",ship_estimate(b->s,v,h->to));
        cmd_text(p,389,359,text,35,80);return;
    }
    int preview=h->suggest>=0&&!ship_units(v);
    Sailing q=sea_preview(b->s,v,h->to,preview?5:ship_units(v));
    FMT(text,"항로 %d칸 · %d일 %d시간",q.distance,q.hours/24,q.hours%24);cmd_text(p,389,205,text,34,208);
    FMT(text,"해적 %d%%  /  폭풍 %d%%",q.risk,q.storm);cmd_text(p,389,226,text,34,68);
    FMT(text,"운항비 %d겔더",q.fee);cmd_text(p,389,247,text,34,80);
    int gain,g=best_freight(b->s,v->port,h->to,&gain);
    if(g>=0){trade_icon(p,389,266,g,1);FMT(text,"%s 개당 +%d",wares[g].name,gain*100);}
    else FMT(text,"추천 상품 없음");
    cmd_text(p,413,270,text,31,g>=0?32:80);
    int profit=(preview?gain*500:ship_estimate(b->s,v,h->to))-q.fee;
    FMT(text,preview?"추천 5개 순익 %d":"운항비 반영 손익 %d",profit);
    cmd_text(p,389,296,text,35,profit>0?32:208);
    xb_button(b,p,P_BEST,386,314,218,26,"추천 항로 찾기",0);
    xb_button(b,p,P_SAIL,386,345,218,39,preview?"추천 상품 5개 보기":v->hp<25?"출항 전 수리 필요":"출항 준비",1);
}
static int harbor_limit(Harbor *,Vessel *);
static void harbor_goods(Harbor *h,int selling){
    Vessel *v=h->ui.s->fleet+h->slot;
    h->tab=PAGE_GOODS;h->selling=selling;h->qty=1;h->page=0;h->n=0;
    
    for(int k=0;k<GOODS;k++){
        int g=(k+TRADE_BASE)%GOODS;
        if(selling?!v->lot[g].units:!market_stock(town(v->port),g))continue;
        h->goods[h->n++]=g;
        if(selling&&lot_origin(v->lot+g)!=v->port&&lot_origin(v->lot+h->goods[0])==v->port){
            h->goods[h->n-1]=h->goods[0];h->goods[0]=g;
        }
    }
    h->selected=h->n?h->goods[0]:0;
    if(selling&&h->n)h->qty=v->lot[h->selected].units;
    if(!selling&&h->suggest>=0)for(int k=0;k<h->n;k++)if(h->goods[k]==h->suggest){
        int max;
        h->page=k/7;h->selected=h->suggest;max=harbor_limit(h,v);h->qty=max<1?1:max<5?max:5;break;
    }
}
static int harbor_limit(Harbor *h,Vessel *v){
    if(!h->n)return 0;
    if(h->selling)return v->lot[h->selected].units;
    int room=ship_capacity(v)-ship_units(v);
    int cash=V(resource(0))/100/quotation(h->ui.s,town(v->port),h->selected,1);
    return room<cash?room:cash;
}
static void port_goods(Harbor *h,CmdPanel *p,Vessel *v){
    Exchange *b=&h->ui;char text[96];u32 t=town(v->port);
    xb_button(b,p,P_SHOP,10,93,113,30,"항구 상품",!h->selling);
    xb_button(b,p,P_HOLD,126,93,112,30,"선박 화물",h->selling);
    if(h->n>7){
        FMT(text,"다음 %d/%d",h->page+1,(h->n+6)/7);
        xb_button(b,p,P_PAGE,242,93,118,30,text,0);
    }
    cmd_text(p,22,135,"교역품",10,209);cmd_text(p,164,135,"매입",6,80);
    cmd_text(p,230,135,"매각",6,80);cmd_text(p,301,135,"보유",6,80);
    for(int k=0;k<7&&h->page*7+k<h->n;k++){
        int g=h->goods[h->page*7+k],y=155+34*k;
        xb_area(b,p,P_GOOD+k,10,y,350,32,g==h->selected);
        trade_icon(p,18,y+6,g,1);
        cmd_text(p,45,y+10,wares[g].name,16,g>=TRADE_BASE?209:208);
        if(market_stock(t,g))cmd_number(p,192,y+10,quotation(b->s,t,g,1)*100,208);
        else cmd_text(p,182,y+10,"-",1,80);
        cmd_number(p,261,y+10,quotation(b->s,t,g,0)*100,208);
        cmd_number(p,330,y+10,v->lot[g].units,32);
    }
    cmd_box(p,366,93,247,298,94);
    FMT(text,"%s  ·  선창 %d/%d",town_name(v->port),ship_units(v),ship_capacity(v));
    cmd_text(p,378,108,text,37,209);
    if(!h->n){cmd_text(p,378,172,"빈 선창입니다. 항구 상품을 고르세요.",37,208);return;}
    int g=h->selected,q=h->qty,price=quotation(b->s,t,g,!h->selling);
    trade_icon(p,378,143,g,2);cmd_text(p,425,147,wares[g].name,25,209);
    FMT(text,"단가 %d겔더",price*100);cmd_text(p,425,169,text,28,208);
    xb_button(b,p,P_MINUS,378,200,37,29,"-",0);
    cmd_number(p,460,209,q,209);
    xb_button(b,p,P_PLUS,474,200,37,29,"+",0);
    xb_button(b,p,P_DOWN_TEN,516,200,40,29,"-10",0);
    xb_button(b,p,P_UP_TEN,561,200,40,29,"+10",0);
    xb_button(b,p,P_ONE,378,234,45,27,"1개",0);
    xb_button(b,p,P_FIVE,427,234,45,27,"5개",0);
    xb_button(b,p,P_MAX,477,234,124,27,h->selling?"매각 전부":"매입 최대",0);
    FMT(text,"%s 총액 %d겔더",h->selling?"매각":"매입",price*q*100);
    cmd_text(p,378,278,text,36,208);
    if(h->selling){
        const CargoLot *l=v->lot+g;
        int gain=(price*q-lot_basis(l,q))*100;
        FMT(text,"매각 손익 %d겔더",gain);cmd_text(p,378,304,text,36,gain>0?32:68);
    }else if(h->to){
        int gain=(quotation(b->s,town(h->to),g,0)-price)*q*100;
        FMT(text,"%s 판매 시 %d",town_name(h->to),gain);
        cmd_text(p,378,304,text,36,gain>0?32:80);
    }
    xb_button(b,p,h->selling?P_SELL:P_BUY,377,340,224,40,h->selling?"선박 화물 매각":"선박에 매입",1);
}
static int ship_refit_price(int mod){return mod==1?40000:mod==2?55000:70000;}
static int ship_scrap(const Vessel *v){return hulls[v->type].price*v->hp/200;}
static void port_yard(Harbor *h,CmdPanel *p,Vessel *v){
    Exchange *b=&h->ui;char text[96];
    cmd_box(p,10,93,242,299,94);
    hull_art(p,58,106,v->type,3);cmd_text(p,40,192,hulls[v->type].name,31,209);
    FMT(text,"%s / 내구 %d",ship_mod[v->mod],v->hp);cmd_text(p,40,222,text,30,208);
    sea_meter(p,40,246,176,v->hp,32);
    FMT(text,"수리 %d겔더",(100-v->hp)*400);
    xb_button(b,p,P_REPAIR,22,276,218,38,text,0);
    FMT(text,"중고 매각 %d겔더",ship_scrap(v));xb_button(b,p,P_RETIRE,22,336,218,38,text,0);
    cmd_text(p,268,105,"선박 개조 · 한 종류만 장착",44,209);
    static const char *const tags[]={"적재 한도 24개 증가","하루 28칸 추가 · 도주 확률 +15%p","함포 +16 · 해적 위험 -8%p · 피해 감소"};
    for(int k=0;k<3;k++){
        int y=138+k*83;
        xb_area(b,p,P_MOD+k,262,y,351,76,v->mod==k+1);
        FMT(text,"%s / %d겔더%s",ship_mod[k+1],ship_refit_price(k+1),v->mod==k+1?"   장착 중":"");
        cmd_text(p,276,y+14,text,52,209);cmd_text(p,276,y+43,tags[k],52,208);
    }
}
static void port_hazard(Harbor *h,CmdPanel *p,Vessel *v){
    Exchange *b=&h->ui;char text[96];
    int pir=v->state==SL_PIRATE;
    cmd_box(p,10,95,600,296,94);
    FMT(text,"%s행 / %s",town_name(v->dest),pir?"해적선이 접근합니다!":"폭풍 경보");
    cmd_text(p,26,115,text,60,209);
    hull_art(p,21,150,v->type,3);
    if(pir)hull_art(p,177,150,4,3);
    else for(int k=0;k<18;k++)cmd_box(p,190+6*k,158+(k*7)%42,3,14,80);
    FMT(text,"아군 내구 %d",v->hp);cmd_text(p,42,237,text,21,208);sea_meter(p,41,257,113,v->hp,32);
    if(pir){
        FMT(text,"적선 내구 %d",v->event);cmd_text(p,191,237,text,21,208);sea_meter(p,189,257,112,v->event,68);
        cmd_text(p,27,289,"함포는 화력이 높지만 반격을 받습니다.",49,208);
        cmd_text(p,27,313,"회피 사격은 화력과 피해가 줄어듭니다.",49,208);
        cmd_text(p,27,337,"도주 실패나 대파 시 화물 1/4을 잃습니다.",49,80);
        FMT(text,"해적 격퇴 현상금 %d겔더",5000+ship_units(v)*500);
        cmd_text(p,340,156,text,41,209);
        cmd_text(p,340,185,"적선을 격퇴하면 자동으로 항해합니다.",43,80);
        FMT(text,"함포 사격  /  위력 %d",ship_strength(v));
        xb_button(b,p,P_FIRE,338,228,257,32,text,1);
        xb_button(b,p,P_DODGE,338,264,257,32,"회피 사격",0);
        FMT(text,"협상  /  %d겔더",ship_toll(v));xb_button(b,p,P_PAY,338,300,257,32,text,0);
        FMT(text,"도주  /  성공률 %d%%",escape_chance(v));xb_button(b,p,P_RUN,338,336,257,32,text,0);
    }else{
        cmd_text(p,25,297,"닻을 내리고 기다리면 피해를 피합니다.",48,208);
        cmd_text(p,25,324,"강행하면 내구가 줄지만 일정을 지킵니다.",48,208);
        xb_button(b,p,P_FIRE,338,228,257,32,"피항  /  24시간 대기",1);
        xb_button(b,p,P_DODGE,338,264,257,32,"강행  /  내구 -18",0);
    }
}
static void port_paint(Exchange *b,CmdPanel *p){
    Harbor *h=(Harbor *)b;
    Vessel *v=b->s->fleet+h->slot;
    char text[100];b->count=0;
    cmd_box(p,0,14,624,442,95);cmd_box(p,1,15,622,440,99);cmd_box(p,2,16,620,438,93);
    cmd_box(p,4,16,616,22,91);
    cmd_text(p,13,21,"항만 · 조선소",17,209);
    cmd_number(p,414,21,V(resource(0)),209);cmd_text(p,420,21,"겔더",4,208);
    xb_button(b,p,XB_CLOSE,493,16,120,22,"돌아가기 · Esc",0);
    for(int k=0;k<3;k++){
        Vessel *ship=b->s->fleet+k;
        int x=10+k*202;
        xb_area(b,p,P_SLOT+k,x,43,199,44,k==h->slot);
        FMT(text,"%d호선  %s",k+1,ship->type?hulls[ship->type].name:"신규 건조");
        cmd_text(p,x+9,50,text,30,k==h->slot?209:208);
        if(ship->type)FMT(text,"%s · %s",ship_status(ship),town_name(ship->dest?ship->dest:ship->port));
        else FMT(text,"건조항 · %s",town_name(h->base));
        cmd_text(p,x+9,68,text,30,ship->state>=SL_PIRATE?68:80);
    }
    if(!v->type)port_build_view(h,p);
    else if(v->state>=SL_PIRATE)port_hazard(h,p,v);
    else if(h->tab==PAGE_GOODS)port_goods(h,p,v);
    else if(h->tab==PAGE_YARD)port_yard(h,p,v);
    else port_map(h,p,v);
    cmd_box(p,10,403,603,42,94);
    int dock=v->state==SL_DOCK;
    const char *tip=b->note[0]?b->note:!v->type?"선종을 고르고 건조를 주문하세요. 내륙에서는 포룸 외항에 주문합니다.":
        v->state>=SL_PIRATE?"닫아도 선박은 대기합니다. 이곳에서 대응을 마치세요.":
        v->state==SL_BUILD?"교역소를 닫고 게임 시간을 진행하세요.":
        v->state==SL_SAIL?"세계 지도의 선박과 미니맵 항적을 확인하세요. 입항 뒤 화물 매매에서 판매합니다.":
        h->preview?"항로 미리보기 중 · 출항 비용은 들지 않습니다.":
        h->tab==PAGE_GOODS?"정박지 시세입니다. 운항비는 출항 때 냅니다.":
        h->tab==PAGE_YARD?"개조 시 기존 설비 교체 · 빈 배만 매각 가능":
        "지도에서 항구를 고르세요. 금색은 목적지입니다.";
    cmd_text(p,16,418,tip,dock?59:96,b->note[0]?209:208);
    if(dock){
        if(!h->tab){
            xb_button(b,p,P_TRADE,377,407,108,34,h->suggest>=0?"추천품 매입":"화물 매매",0);
            xb_button(b,p,P_YARD,489,407,119,34,"수리 · 개조",0);
        }else xb_button(b,p,P_MAP,377,407,231,34,"항로 지도로",0);
    }
    if(!b->ticket)return;
    cmd_box(p,123,141,378,170,95);cmd_box(p,125,143,374,166,245);
    cmd_box(p,126,144,372,164,94);cmd_box(p,129,147,366,30,91);
    FMT(text,"%d호선 · 주문 확인",h->slot+1);cmd_text(p,143,156,text,50,209);
    cmd_text(p,143,190,h->action,56,208);
    if(h->iron)FMT(text,"총액 %d겔더 · 철 %d",h->fee,h->iron);
    else FMT(text,"%s %d겔더",b->ticket==P_RETIRE||b->ticket==P_SELL?"받을 금액":"지불 금액",h->fee);
    cmd_text(p,143,219,text,56,209);
    xb_button(b,p,XB_YES,143,259,161,33,"확정",1);xb_button(b,p,XB_NO,318,259,161,33,"취소",0);
}
static int yard_order(Harbor *h,int op){
    Exchange *b=&h->ui;Vessel *v=b->s->fleet+h->slot;
    if(op==P_BUILD){
        const Hull *m=hulls+h->hull;
        if(v->state||!port_open(h->base)||h->fee!=m->price||h->iron!=m->iron)return 0;
        if(V(resource(0))<m->price||V(resource(1))<m->iron)return 0;
        V(resource(0))-=m->price;V(resource(1))-=m->iron;
        v->type=h->hull;v->state=SL_BUILD;v->port=h->base;v->hp=100;
        v->start=V(0x48d388);v->due=v->start+24*h->hull;
        return 1;
    }
    if(v->state!=SL_DOCK||!port_open(v->port))return 0;
    if(op==P_RETIRE){
        if(ship_units(v)||!exp_credit(ship_scrap(v),0,0))return 0;
        memset(v,0,sizeof(*v));harbor_pick(h,h->slot);return 1;
    }
    if(op==P_REPAIR){
        if(v->hp==100||h->fee!=(100-v->hp)*400)return 0;
    }else if(op>=P_MOD&&op<P_MOD+3){
        int mod=op-P_MOD+1;
        if(mod==v->mod||h->fee!=ship_refit_price(mod)||
           (mod!=1&&ship_units(v)>hulls[v->type].capacity))return 0;
    }else return 0;
    if(V(resource(0))<h->fee)return 0;
    V(resource(0))-=h->fee;
    if(op==P_REPAIR)v->hp=100;
    else v->mod=op-P_MOD+1;
    return 1;
}
static void harbor_confirm(Harbor *h){
    Exchange *b=&h->ui;int op=b->ticket;b->ticket=0;
    Vessel *v=b->s->fleet+h->slot;
    if(op==P_BUY||op==P_SELL){
        int g=h->selected,q=h->qty;
        int cost=lot_basis(v->lot+g,q);
        if(!ship_trade(b->s,v,g,op==P_BUY,b->price,q)){
            FMT(b->note,"잔액, 항구 시세, 선창과 정박 상태를 확인하세요.");return;
        }
        if(op==P_BUY){
            h->suggest=-1;
            FMT(b->note,"%s %d개 선적 완료 · 항로 지도에서 출항하세요.",wares[g].name,q);
            h->qty=1;
        }else{
            FMT(b->note,"%s %d개 매각 · 손익 %d겔더",wares[g].name,q,h->fee-100*cost);
            harbor_goods(h,ship_units(v)>0);
        }
    }else if(op==P_SAIL){
        if(!ship_depart(b->s,v,h->to))FMT(b->note,"항구 개방 상태, 내구와 운항비를 확인하세요.");
        else FMT(b->note,"%s행 출항 완료 · 교역소를 닫으면 시간이 흐릅니다.",town_name(v->dest));
    }else if(!yard_order(h,op))FMT(b->note,"잔액과 철, 선창 여유, 항구 상태를 확인하세요.");
    else FMT(b->note,"%s 완료",h->action);
}
static void recommend_sea(Harbor *h,Vessel *v){
    Exchange *b=&h->ui;
    int loaded=ship_units(v),peak=-2000000000,best=0;
    for(int i=0;i<SEA_PORTS;i++){
        int dest=ports[i],gain;
        if(dest==v->port||!port_open(dest))continue;
        Sailing q=sea_preview(b->s,v,dest,loaded?loaded:5);
        if(loaded)gain=ship_estimate(b->s,v,dest);
        else{
            int g=best_freight(b->s,v->port,dest,&gain);
            if(g<0)continue;
            gain*=500;
        }
        int net=gain-q.fee;
        if(net>peak){peak=net;best=dest;}
    }
    if(!best){FMT(b->note,"거래 가능한 항구를 찾지 못했습니다.");return;}
    h->to=best;
    int gap;
    h->suggest=loaded?-1:best_freight(b->s,v->port,best,&gap);
    FMT(b->note,"%s · %s 예상 손익 %d",town_name(best),loaded?"화물":"추천 5개",peak);
}
static void port_board(u32 parent,EXSave *s,u32 t,int selected){
    Harbor h={0};Exchange *b=&h.ui;b->s=s;b->ledger=40;b->t=t;
    h.base=port_open(V(t+4))?V(t+4):1;
    int first=selected>=0?selected:0;
    if(selected<0)for(int i=0;i<3;i++)if(s->fleet[i].state>=SL_PIRATE){first=i;break;}
    harbor_pick(&h,first);
    if(selected>=0&&s->fleet[first].state==SL_DOCK)harbor_goods(&h,1);
    for(;;){
        int id=xb_open(b,parent);
        if(id<=XB_CLOSE)return;
        b->note[0]=0;
        if(b->ticket){
            if(id==XB_YES)harbor_confirm(&h);
            else b->ticket=0;
            continue;
        }
        if(id>=P_SLOT&&id<P_SLOT+3){harbor_pick(&h,id-P_SLOT);continue;}
        Vessel *v=s->fleet+h.slot;
        h.iron=h.fee=0;
        if(!v->state){
            if(id>=P_HULL&&id<P_HULL+3)h.hull=id-P_HULL+1;
            if(id==P_BUILD){
                const Hull *m=hulls+h.hull;
                FMT(h.action,"%s 건조 주문 · %d일",m->name,h.hull);
                h.fee=m->price;h.iron=m->iron;b->ticket=id;
            }
            continue;
        }
        if(v->state>=SL_PIRATE&&id>=P_FIRE&&id<=P_RUN){
            ship_action(s,v,id-P_FIRE,b->note);continue;
        }
        if(v->state!=SL_DOCK)continue;
        if(id==P_PREVIEW&&h.to){
            h.preview=!h.preview;h.preview_start=b->sea_clock;
            continue;
        }
        h.preview=0;
        if(id==P_MAP)h.tab=PAGE_MAP;
        if(id==P_YARD)h.tab=PAGE_YARD;
        if(id==P_HOLD||id==P_SHOP||id==P_TRADE){
            harbor_goods(&h,id==P_HOLD||(id==P_TRADE&&ship_units(v)));
            continue;
        }
        if(id==P_NEXT||id==P_PREV||(id>=P_PORT&&id<P_PORT+SEA_PORTS))h.suggest=-1;
        if(id>=P_PORT&&id<P_PORT+SEA_PORTS){
            int to=ports[id-P_PORT];
            if(to!=v->port&&port_open(to))h.to=to;
        }
        if(id==P_NEXT||id==P_PREV)h.to=port_next(v->port,port_index(h.to),id==P_NEXT?1:-1);
        if(id==P_BEST)recommend_sea(&h,v);
        if(id==P_SAIL&&h.to){
            if(h.suggest>=0){harbor_goods(&h,0);continue;}
            if(v->hp<25){FMT(b->note,"내구 25 미만입니다. 수리 · 개조를 누르세요.");continue;}
            Sailing q=sea_quote(s,v,h.to);
            FMT(h.action,"%s행 · 화물 %d개 · 해적 %d%% · 폭풍 %d%%",town_name(h.to),ship_units(v),q.risk,q.storm);
            h.fee=q.fee;b->ticket=id;
        }
        if(id==P_PAGE||(id>=P_GOOD&&id<P_GOOD+7)){
            if(id==P_PAGE)h.page=(h.page+1)%((h.n+6)/7);
            int k=h.page*7+(id==P_PAGE?0:id-P_GOOD);
            if(k<h.n){
                h.selected=h.goods[k];h.qty=h.selling?v->lot[h.selected].units:1;
            }
        }
        if(id==P_ONE)h.qty=1;
        if(id==P_FIVE){int max=harbor_limit(&h,v);h.qty=max<1?1:max<5?max:5;}
        if(id==P_MINUS&&h.qty>1)h.qty--;
        if(id==P_DOWN_TEN)h.qty=h.qty>10?h.qty-10:1;
        if(id==P_PLUS||id==P_UP_TEN){
            int max=harbor_limit(&h,v);
            if(max>h.qty){
                h.qty+=id==P_PLUS?1:10;
                if(h.qty>max)h.qty=max;
            }
        }
        if(id==P_MAX||id==P_BUY||id==P_SELL){
            int limit=harbor_limit(&h,v);
            if(!limit)FMT(b->note,"보유 화물, 적재 공간과 겔더를 확인하세요.");
            else if(id==P_MAX)h.qty=limit;
            else if(h.qty>limit)FMT(b->note,"%d개까지 가능합니다. 수량을 조절하세요.",limit);
            else{
                b->price=quotation(s,town(v->port),h.selected,id==P_BUY);
                h.fee=b->price*h.qty*100;b->ticket=id;
                FMT(h.action,"%s · %s %d개 %s",town_name(v->port),wares[h.selected].name,h.qty,id==P_BUY?"매입":"매각");
            }
        }
        if(id==P_REPAIR){
            if(v->hp==100){FMT(b->note,"이미 수리가 끝난 선박입니다.");continue;}
            h.fee=(100-v->hp)*400;b->ticket=id;FMT(h.action,"선박 수리 · 내구 100 회복");
        }
        if(id==P_RETIRE){
            if(ship_units(v)){FMT(b->note,"화물을 전부 매각한 뒤 배를 파세요.");continue;}
            h.fee=ship_scrap(v);b->ticket=id;FMT(h.action,"%s 중고 매각",hulls[v->type].name);
        }
        if(id>=P_MOD&&id<P_MOD+3){
            int mod=id-P_MOD+1;
            if(v->mod==mod){FMT(b->note,"이미 장착한 설비입니다.");continue;}
            if(mod!=1&&ship_units(v)>hulls[v->type].capacity){FMT(b->note,"확장 선창을 비운 후 설비를 교체하세요.");continue;}
            h.fee=ship_refit_price(mod);b->ticket=id;FMT(h.action,"%s 장착 · 이전 설비 제거",ship_mod[mod]);
        }
    }
}


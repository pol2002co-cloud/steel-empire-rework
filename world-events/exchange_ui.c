/* The trading board owns a native modal selector without stock text rows.
   All navigation and pending tickets live only on its caller's stack. */
enum { XB_CLOSE=1, XB_LIST, XB_LOG, XB_ARMY, XB_SUPPLY, XB_HELP, XB_OLD, XB_CITY,
       XB_BUY, XB_SELL, XB_ONE, XB_FIVE, XB_LESS, XB_MORE, XB_FULL, XB_ALL,
       XB_YES, XB_NO, XB_GOOD=20, XB_CONVOY=30, XB_ROUTE=40,
       XB_HIGH=43, XB_LOW, XB_NEAR, XB_PREV, XB_NEXT, XB_TOWN=50,
       XB_MONTH=58, XB_LAST_MONTH, XB_LOCAL, XB_CARGO, XB_CATALOG, XB_PAGE_BACK, XB_PAGE_NEXT, XB_SOURCE, XB_EVENT, XB_HOME,
       XB_PATH, XB_SAFE, XB_GAIN, XB_PICK, XB_GUILD=74, XB_INVEST, XB_RETURN,
       XB_ARRIVE, XB_PORT };
typedef struct {int id,x,y,w,h;} ExchangeBox;
typedef struct {
    EXSave *s;
    u32 t,army,origin;
    int no,g,q,ledger,hover,pressed,count;
    int dest[3],bid[3],source[3],ask[3],ticket,price;
    int filter,page,goods,statement;
    unsigned char order[GOODS];
    int sort,first,n;
    unsigned char cities[62];
    char note[124];
    ExchangeBox box[40];
    int chosen,safe;
    struct TradeRoute {int city,back,out,home,risk,backrisk,distance;} routes[3];
    int returnCity,returnGood,returnQty,returnProfit;
    int arrived,arrivalMode;
    u32 sea_clock;
    int row;
} Exchange;

static void port_board(u32 parent,EXSave *s,u32 t,int selected);
static int port_arrived(const EXSave *s,u32 t);

static int xb_live(const Exchange *b){
    return b->no&&market_present(b->t,b->army)&&V(b->army+0x14)==b->no&&
        (!b->s->holds[b->no-1].chief||V(V(b->army+0x34))==b->s->holds[b->no-1].chief);
}
static void xb_set(Exchange *b,int no){
    u32 key[8]={0,0,0,1,no};
    b->returnCity=b->arrivalMode=0;
    b->no=no;b->army=no?resolve_army(key):0;
    b->q=1;b->ledger=0;b->filter=0;b->g=-1;
    for(int i=0;no&&i<GOODS;i++)if(b->s->holds[no-1].lot[i].units){b->filter=1;b->g=i;break;}
}
/* A ledger shortcut is anchored to the legion's actual garrison. It never
   changes the city window or turns an in-transit actor into a merchant. */
static u32 xb_station(u32 a){
    if(!army_ok(a)||!V(a+8))return 0;
    u32 t=V(a+8),id=V(t+4);
    return id&&id<=62&&town(id)==t&&market_present(t,a)?t:0;
}
/* A load bought here has not yet arrived from elsewhere. */
static int xb_import(const CargoHold *h,u32 t){
    for(int g=0;g<GOODS;g++)
        if(h->lot[g].units&&h->lot[g].source!=V(t+4))return g;
    return -1;
}
static int xb_arrival(const Exchange *b){
    int first=0;
    for(int i=0;i<15;i++){
        u32 a=V(b->t+0x50654+4*i);
        if(!market_present(b->t,a))continue;
        int no=V(a+0x14);
        const CargoHold *h=&b->s->holds[no-1];
        if(h->chief!=V(V(a+0x34))||xb_import(h,b->t)<0)continue;
        if(no==b->no)return no;
        if(!first)first=no;
    }
    int ship=first?-1:port_arrived(b->s,b->t);
    return ship>=0?-1-ship:first;
}
static void xb_unload(Exchange *b){
    if(!xb_live(b))return;
    const CargoHold *h=b->s->holds+b->no-1;
    int g=xb_import(h,b->t);
    if(g<0)return;
    b->filter=b->arrivalMode=1;b->g=g;b->q=h->lot[g].units;
    FMT(b->note,"%s · 제%d군단 %s %d개. 손익을 보고 매각을 누르세요.",
        town_name(V(b->t+4)),b->no,wares[g].name,b->q);
}
static int xb_limit(const Exchange *b,int buy){
    if(!xb_live(b))return 0;
    CargoHold *h=b->s->holds+b->no-1;
    if(!buy)return h->lot[b->g].units;
    if(!market_stock(b->t,b->g))return 0;
    int free=market_capacity(b->s,b->army)-load_count(h);
    int cash=V(resource(0))/100/quotation(b->s,b->t,b->g,1);
    return free<=0?0:free<cash?free:cash;
}
/* Port boards share this modal, so their ids live beside the market's. */
enum { P_SLOT=80,P_HULL=84,P_PORT=90,P_PREV=105,P_NEXT,P_SHOP,P_HOLD,P_PAGE,
       P_BUILD=110,P_TRADE,P_YARD,P_MAP,P_SAIL,P_ONE,P_FIVE,P_MAX,P_BUY,P_SELL,
       P_REPAIR,P_MOD,P_RETIRE=125,P_PLUS,P_MINUS,P_BEST,P_SELECT,
       P_FIRE=130,P_DODGE,P_PAY,P_RUN,P_DOWN_TEN=134,P_UP_TEN,P_PREVIEW=136,P_MISSION,P_SAFE,P_QUICK,P_GOOD=140 };
/* One table drives both the key and the letter painted on its button. A key only
   reaches a control that the last paint registered, exactly like a click. */
static const struct {unsigned char key,id;} xb_keys[]={
    {13,XB_YES},{'T',XB_LIST},{'L',XB_LOG},{'C',XB_CITY},{'G',XB_ARMY},{'H',XB_HELP},
    {'U',XB_SUPPLY},{'U',XB_HOME},{'D',XB_EVENT},{'R',XB_PATH},{'V',XB_GUILD},{'P',XB_PORT},
    {'A',XB_ARRIVE},{'A',XB_RETURN},{'Q',XB_LOCAL},{'W',XB_CARGO},{'E',XB_CATALOG},
    {'Q',XB_HIGH},{'W',XB_LOW},{'E',XB_NEAR},{'Q',XB_GAIN},{'W',XB_SAFE},
    {'Q',XB_MONTH},{'W',XB_LAST_MONTH},{'B',XB_BUY},{'S',XB_SELL},{'M',XB_FULL},{'N',XB_ALL},
    {'B',XB_INVEST},{37,XB_LESS},{39,XB_MORE},{33,XB_PAGE_BACK},{34,XB_PAGE_NEXT},
    {33,XB_PREV},{34,XB_NEXT},
    {'Q',P_SLOT},{'W',P_SLOT+1},{'E',P_SLOT+2},{'T',P_TRADE},{'T',P_MAP},{'Y',P_YARD},
    {'A',P_SAFE},{'F',P_QUICK},{'D',P_MISSION},{'V',P_PREVIEW},{'R',P_BEST},{'G',P_SAIL},
    {37,P_PREV},{39,P_NEXT},{37,P_MINUS},{39,P_PLUS},{34,P_PAGE},{'Z',P_SHOP},{'X',P_HOLD},
    {'M',P_MAX},{'B',P_BUY},{'S',P_SELL},{'B',P_BUILD},{'R',P_REPAIR},{'N',P_RETIRE},
};
#define XB_KEYS ((int)(sizeof(xb_keys)/sizeof(xb_keys[0])))
/* Numbered rows: 1 picks the first visible line of whichever list is open. */
/* `walk`: the arrows may step through it, because choosing a line only selects. The
   other lists act on a press, and an arrow must never give an order. */
static const struct {unsigned char id,n,walk;} xb_rows[]={
    {XB_GOOD,8,1},{XB_CONVOY,9},{XB_TOWN,8},{XB_PICK,3},{P_GOOD,7,1},{P_HULL,3,1},{P_MOD,3},{P_FIRE,4}};
#define XB_ROWS ((int)(sizeof(xb_rows)/sizeof(xb_rows[0])))
static int xb_row(int id){
    for(int i=0;i<XB_ROWS;i++)if(id>=xb_rows[i].id&&id<xb_rows[i].id+xb_rows[i].n)return i;
    return -1;
}
static int xb_mark(int id){
    int r=xb_row(id);
    if(r>=0)return '1'+id-xb_rows[r].id;
    for(int i=0;i<XB_KEYS;i++)if(xb_keys[i].id==id)return xb_keys[i].key>='A'?xb_keys[i].key:0;
    return 0;
}
static int xb_shown(const Exchange *b,int id){
    for(int i=0;i<b->count;i++)if(b->box[i].id==id)return id;
    return 0;
}
static int xb_press(Exchange *b,u32 keys){
    int id=0;
    /* Drain every board key each tick: a key for a hidden button must not wait
       for the next page and open an order there. */
    for(int i=0;i<XB_KEYS;i++)
        if(((T2)0x406390)(keys,xb_keys[i].key,0)&&!id)id=xb_shown(b,xb_keys[i].id);
    for(int k=0;k<9;k++)if(((T2)0x406390)(keys,'1'+k,1)&&!id)
        for(int i=0;i<XB_ROWS&&!id;i++)if(k<xb_rows[i].n)id=xb_shown(b,xb_rows[i].id+k);
    for(int i=0;i<XB_KEYS;i++)((T2)0x406390)(keys,xb_keys[i].key,1);
    for(int k=38;k<=40;k+=2)if(((T2)0x406390)(keys,k,1)&&!id&&b->row){
        int next=b->row+k-39,r=xb_row(next);
        if(r>=0&&xb_rows[r].walk&&r==xb_row(b->row))id=xb_shown(b,next);
    }
    return id;
}
static int xb_target(Exchange *b,int x,int y){
    for(int i=0;i<b->count;i++){
        ExchangeBox *r=b->box+i;
        if(x>=r->x&&x<r->x+r->w&&y>=r->y&&y<r->y+r->h)return r->id;
    }
    return 0;
}
static void xb_area(Exchange *b,CmdPanel *p,int id,int x,int y,int w,int h,int active){
    if(!b->ticket||id==XB_YES||id==XB_NO){
        if(b->count<sizeof(b->box)/sizeof(b->box[0]))b->box[b->count++]=(ExchangeBox){id,x,y,w,h};
        if(active&&xb_row(id)>=0)b->row=id;
    }
    int hot=id==b->hover;
    cmd_box(p,x,y,w,h,active?245:hot?210:91);
    cmd_box(p,x+1,y+1,w-2,h-2,hot?89:active?91:92);
    if(active||hot)cmd_box(p,x,y,3,h,active?245:210);
}
static void xb_button(Exchange *b,CmdPanel *p,int id,int x,int y,int w,int h,
                      const char *label,int active){
    xb_area(b,p,id,x,y,w,h,active);
    int len=cmd_length(label),max=(w-6)/6;
    if(len>max)len=max;
    char mark[2]={(char)xb_mark(id),0};
    /* The letter takes its own column so it never touches the label. */
    int lead=mark[0]&&w-6*len>=16?12:0;
    if(lead)cmd_text(p,x+4,y+(h-12)/2,mark,1,b->hover==id?209:145);
    cmd_text(p,x+lead+(w-lead-6*len)/2,y+(h-12)/2+(b->pressed==id),label,len,
             active||b->hover==id?209:208);
}
static void xb_diff(CmdPanel *p,int right,int y,int delta){
    char text[24];
    /* The thousands helper works on won amounts, so drop the unit afterwards. */
    FMT(text,"%s%d겔더",delta>0?"+":"",delta);
    text[cmd_length(text)-4]=0;
    cmd_text(p,right-6*cmd_length(text),y,text,18,delta>0?32:delta<0?68:80);
}
/* Pages are display-only. Each button resolves to a fixed commodity ID
   before the next selection, even when a sale removes a carried item. */
static void xb_goods(Exchange *b,int reset){
    const CargoHold *h=b->no?b->s->holds+b->no-1:0;
    int found=-1;
    b->goods=0;
    for(int i=0;i<GOODS;i++){
        int g=b->filter==0?(i+TRADE_BASE)%GOODS:i;
        if(b->filter==0&&!market_stock(b->t,g))continue;
        if(b->filter==1&&(!h||!h->lot[g].units))continue;
        if(b->g==g)found=b->goods;
        b->order[b->goods++]=g;
    }
    if(!b->goods){
        /* Empty hold. Keep a valid quote and a usable route to the shop. */
        b->filter=0;
        FMT(b->note,"이 군단에는 화물이 없습니다. 현지 상품을 표시합니다.");
        xb_goods(b,1);return;
    }
    if(found<0||reset){found=0;b->g=b->order[0];b->q=1;}
    b->page=found/8;
}
static void xb_goods_page(Exchange *b,int next){
    int pages=(b->goods+7)/8;
    if(!pages)return;
    b->page=(b->page+pages+next)%pages;
    b->g=b->order[b->page*8];b->q=1;
}
static void xb_page_buttons(Exchange *b,CmdPanel *p,int x,int y,int page,int count){
    char line[24];
    FMT(line,"%d / %d",page+1,(count+7)/8);
    xb_button(b,p,XB_PAGE_BACK,x,y,44,23,"이전",0);
    cmd_text(p,x+55,y+6,line,7,208);
    xb_button(b,p,XB_PAGE_NEXT,x+96,y,44,23,"다음",0);
}
static int xb_source_price(const Exchange *b){
    if(market_stock(b->t,b->g))return quotation(b->s,b->t,b->g,1);
    return b->source[0]?b->ask[0]:0;
}
static int xb_origin_cost(const Exchange *b,int qty){
    const CargoLot *l=b->no?b->s->holds[b->no-1].lot+b->g:0;
    return l&&l->units?l->cost*qty/l->units:qty*xb_source_price(b);
}
static void xb_graph(Exchange *b,CmdPanel *p){
    u32 day=now(),first=day>6?day-6:0;
    int g=b->g,c=trade_region(b->t),bars[7],low=300,high=0;
    char line[96];
    for(u32 i=0;i<=day-first;i++){
        int v=bars[i]=market_baseline(b->s,b->t,g,first+i);
        if(v<low)low=v;if(v>high)high=v;
    }
    int shock=market_shock(c,g,day/7),bonus=market_bonus(b->s,b->t,g,day);
    cmd_box(p,401,72,212,106,94);
    cmd_box(p,407,77,44,44,91);
    trade_icon(p,409,79,g,2);
    cmd_text(p,458,79,wares[g].name,12,209);
    FMT(line,"%d~%d%%",low,high);
    cmd_text(p,547,79,line,10,80);
    cmd_box(p,458,96,147,25,93);
    for(int k=0;k<7;k++){
        int x=460+21*k;
        if(k<6-(day-first)){cmd_box(p,x,119,17,1,91);continue;}
        int v=bars[k-6+(day-first)];
        int h=4+18*(v-low)/(high-low+1);
        cmd_box(p,x,120-h,17,h,k==6?245:145);
        cmd_box(p,x,120-h,17,2,k==6?209:80);
    }
    FMT(line,"%s %d일  계절 %d%%p  거래 %d%%p",shock>0?"품귀":shock<0?"과잉":"보통",
        7-day%7,market_season(g,day),market_pressure(b->s,c,g));
    cmd_text(p,409,130,line,33,80);
    if(bonus)FMT(line,"%s +%d%%p · %d일 남음",market_reason(b->t,g,day),bonus,market_days(day));
    else if(!market_stock(b->t,g))FMT(line,"현지 매각만 가능 · 산지 확인");
    else FMT(line,"%s · %s",g>=TRADE_BASE?"지역 특산품":"일반 상품",
             market_producer(b->t,g)?"산지":market_buyer(b->t,g)?"수요지":"일반 시세");
    cmd_text(p,409,153,line,33,bonus?209:208);
}
static void xb_prices(Exchange *b,CmdPanel *p){
    EXSave *s=b->s;
    u32 t=b->t,today=now();
    int c=trade_region(t),g=b->g;
    CargoHold *h=b->no?s->holds+b->no-1:0;
    const CargoLot *lot=h?h->lot+g:0;
    int units=lot?lot->units:0,stock=market_stock(t,g),price=stock?quotation(s,t,g,1):0;
    int qty=units&&units<b->q?units:b->q,base=xb_origin_cost(b,qty);
    char line[128];
    xb_button(b,p,XB_LOCAL,10,72,77,23,"현지 상품",b->filter==0);
    xb_button(b,p,XB_CARGO,89,72,77,23,"보유 화물",b->filter==1);
    xb_button(b,p,XB_CATALOG,168,72,77,23,"전체 도감",b->filter==2);
    if(b->goods>8)xb_page_buttons(b,p,255,72,b->page,b->goods);
    else {FMT(line,"%d종",b->goods);cmd_text(p,344,78,line,6,80);}
    cmd_box(p,10,98,385,20,91);
    cmd_text(p,16,102,"상품 (1~8키)",13,209);
    cmd_text(p,114,102,"시세%",5,80);cmd_text(p,156,102,"전일",4,80);
    cmd_text(p,207,102,"매입",4,80);cmd_text(p,260,102,"매각",4,80);
    cmd_text(p,296,102,"보유",4,80);cmd_text(p,333,102,"개당 손익",10,80);
    for(int k=0;k<8&&b->page*8+k<b->goods;k++){
        int i=b->order[b->page*8+k];
        int y=119+k*26,sell=quotation(s,t,i,0);
        int rate=market_baseline(b->s,t,i,today),v=rate+market_pressure(s,c,i);
        int sold=market_stock(t,i),bonus=market_bonus(b->s,t,i,today);
        xb_area(b,p,XB_GOOD+k,10,y,385,25,i==g);
        trade_icon(p,16,y+2,i,1);
        cmd_text(p,41,y+7,wares[i].name,11,i==g||i>=TRADE_BASE?209:208);
        cmd_number(p,142,y+7,v,bonus?209:v<90?32:v>125?209:208);
        xb_diff(p,181,y+7,today?rate-market_baseline(b->s,t,i,today-1):0);
        if(sold)cmd_number(p,232,y+7,quotation(s,t,i,1)*100,208);
        else cmd_text(p,220,y+7,"-",1,145);
        cmd_number(p,284,y+7,sell*100,bonus?209:208);
        cmd_number(p,315,y+7,h?h->lot[i].units:0,80);
        if(h&&h->lot[i].units)xb_diff(p,388,y+7,(sell-lot_average(h->lot+i))*100);
        else cmd_text(p,376,y+7,"-",1,145);
    }
    xb_graph(b,p);
    cmd_box(p,401,181,212,20,91);
    cmd_text(p,409,185,"추천 도시",10,209);
    cmd_text(p,514,185,"단가",4,80);
    FMT(line,"%d개 손익",qty);cmd_text(p,551,185,line,10,80);
    for(int j=0;j<4;j++){
        int dest=j?b->dest[j-1]:b->source[0],val=j?b->bid[j-1]:b->ask[0],y=202+j*28;
        if(!dest){
            if(!j)cmd_text(p,409,y+7,stock?"이 마을만 판매합니다.":"현재 매입 가능한 곳 없음",32,80);
            else if(j==1)cmd_text(p,409,y+7,"다른 판매처가 없습니다.",32,80);
            continue;
        }
        xb_area(b,p,j?XB_ROUTE+j-1:XB_SOURCE,401,y,212,27,0);
        cmd_text(p,407,y+7,j?"판매":"매입",4,j?209:32);
        cmd_text(p,435,y+7,town_name(dest),12,208);
        cmd_number(p,552,y+7,val*100,208);
        if(j&&!base)cmd_text(p,596,y+7,"-",1,145);
        else xb_diff(p,607,y+7,100*(j?qty*val-base:qty*(quotation(s,t,g,0)-val)));
    }
    cmd_box(p,10,328,385,19,94);
    if(units)FMT(line,"%s / 평균 원가 %d겔더 · %s",wares[g].name,lot_average(lot)*100,town_name(lot->source));
    else if(stock)FMT(line,"%s / %s · 현지 매입 %d겔더",wares[g].name,g>=TRADE_BASE?"특산품":"일반 상품",price*100);
    else if(b->source[0])FMT(line,"%s / %s 매입 기준 · %d겔더",wares[g].name,town_name(b->source[0]),b->ask[0]*100);
    else FMT(line,"%s / 이 지역에서 매입할 수 없습니다.",wares[g].name);
    cmd_text(p,16,331,line,61,208);
    xb_button(b,p,XB_PATH,401,316,212,28,"왕복 교역로",1);
    cmd_text(p,14,360,"수량",4,208);
    xb_button(b,p,XB_LESS,45,351,28,29,"-",0);
    cmd_number(p,101,360,b->q,209);
    xb_button(b,p,XB_MORE,111,351,28,29,"+",0);
    xb_button(b,p,XB_ONE,146,351,34,29,"1개",b->q==1);
    xb_button(b,p,XB_FIVE,183,351,34,29,"5개",b->q==5);
    xb_button(b,p,XB_FULL,220,351,84,29,"매입 최대",0);
    xb_button(b,p,XB_ALL,307,351,88,29,"매각 전부",0);
    int canbuy=xb_limit(b,1),cansell=xb_limit(b,0);
    xb_button(b,p,XB_BUY,401,351,104,29,"매입",b->q<=canbuy);
    xb_button(b,p,XB_SELL,509,351,104,29,b->arrivalMode&&b->filter==1?"화물 매각":"매각",b->q<=cansell);
    if(stock)FMT(line,"매입 가능 %d개 · 총액 %d겔더",canbuy,b->q*price*100);
    else FMT(line,"현지 미취급 · 매입처로 이동하세요.");
    cmd_text(p,14,390,line,46,stock?208:80);
    if(b->q<=cansell){
        int sell=quotation(s,t,g,0),profit=b->q*sell-lot->cost*b->q/units;
        FMT(line,"대금 %d겔더 · 손익 %d겔더",sell*b->q*100,profit*100);
        cmd_text(p,308,390,line,48,profit<0?68:32);
    }else cmd_text(p,308,390,"화물 보유 시 매각 손익을 표시합니다.",48,80);
}
static void xb_ledger(Exchange *b,CmdPanel *p){
    cmd_box(p,10,72,603,23,91);
    cmd_text(p,19,78,"군단 / 군단장",16,209);
    cmd_text(p,185,78,"현재 위치",10,80);
    cmd_text(p,334,78,"적재",4,80);
    cmd_text(p,415,78,"총 원가",10,80);
    cmd_text(p,502,78,"주둔지 매각 손익",20,80);
    for(int i=0;i<9;i++){
        int y=98+30*i;
        CargoHold *h=&b->s->holds[i];int units=load_count(h);
        u32 key[8]={0,0,0,1,i+1},a=resolve_army(key);
        u32 at=xb_station(a);
        int live=army_ok(a),ok=live&&(!h->chief||V(V(a+0x34))==h->chief),sum=0,profit=0;
        if(units||live)xb_area(b,p,XB_CONVOY+i,10,y,603,28,b->no==i+1);
        else cmd_box(p,10,y,603,28,94);
        cmd_number(p,32,y+8,i+1,209);
        cmd_text(p,52,y+8,live?(const char *)(V(a+0x34)+0x18):"미편성",20,live?208:145);
        const char *loc=!ok?(units?"군단장 확인":"-"):V(a+8)?town_name(V(V(a+8)+4)):"이동 중";
        cmd_text(p,185,y+8,loc,20,!ok&&units?68:at&&ok?209:80);
        for(int g=0;g<GOODS;g++){
            sum+=h->lot[g].cost;
            if(at&&ok)profit+=h->lot[g].units*quotation(b->s,at,g,0)-h->lot[g].cost;
        }
        cmd_number(p,353,y+8,units,units?209:145);
        cmd_number(p,458,y+8,100*sum,units?208:145);
        if(at&&ok)xb_diff(p,600,y+8,profit*100);
        else cmd_text(p,590,y+8,"-",1,80);
    }
    cmd_text(p,14,384,"금색 주둔지를 누르면 그곳에서 거래합니다.",48,208);
    xb_button(b,p,XB_MONTH,320,373,143,32,"월간 거래 결산",1);
    if((b->s->artifacts>>5)&511u)
        xb_button(b,p,XB_OLD,469,373,144,32,"이전 계약 정산",1);
}
/* Totals are saved in hundreds. Append the two zeroes as digits to keep
   the full range of a month's revenue, including signed gains and losses. */
static void xb_money(CmdPanel *p,int right,int y,u32 amount,int sign,int color){
    char text[18];int n=17,digits=0;text[n]=0;
    if(amount){text[--n]='0';text[--n]='0';digits=2;}
    do{
        if(digits&&digits%3==0)text[--n]=',';
        text[--n]='0'+amount%10;amount/=10;digits++;
    }while(amount);
    if(sign)text[--n]=sign>0?'+':'-';
    cmd_text(p,right-(17-n)*6,y,text+n,17-n,color);
}
static void xb_monthly(Exchange *b,CmdPanel *p){
    int previous=b->ledger==4;
    u32 month=trade_month()-previous;
    const struct TradeMonth *m=&b->s->ledger[(month-1)%2];
    int recorded=month&&m->month==month;
    char caption[64];
    /* Month stamps reserve 0 for empty. The HUD's year starts at day 0. */
    if(month)FMT(caption,"월간 거래 결산 / %d년 %d월",(month-1)/12,(month-1)%12+1);
    else FMT(caption,"월간 거래 결산 / 첫 달입니다");
    cmd_text(p,17,81,caption,48,209);
    xb_button(b,p,XB_MONTH,367,72,121,28,"이번 달",!previous);
    xb_button(b,p,XB_LAST_MONTH,492,72,121,28,"지난달",previous);
    cmd_box(p,10,105,603,22,91);
    cmd_text(p,18,110,"품목",4,209);cmd_text(p,100,110,"판매 수량",10,80);
    cmd_text(p,231,110,"매출",4,80);cmd_text(p,311,110,"매각 원가",10,80);
    cmd_text(p,427,110,"실현 손익",10,209);cmd_text(p,525,110,"현재 보유 원가",14,80);
    u32 held=0;
    for(int j=0;j<9;j++)for(int g=0;g<GOODS;g++)held+=lot_cost(b->s->holds[j].lot+g);
    for(int j=0;j<3;j++)for(int g=0;g<GOODS;g++)held+=lot_cost(b->s->fleet[j].lot+g);
    for(int k=0;k<=8;k++){
        int total=k==8,i=b->statement*8+k,y=129+k*27;
        u32 units=0,income=0,basis=0,stock=0;
        if(recorded){
            units=total?market_sum(m->units):m->units[i];
            income=total?market_sum(m->income):m->income[i];
            basis=total?market_sum(m->basis):m->basis[i];
        }
        if(total)stock=held;
        else{
            for(int j=0;j<9;j++)stock+=lot_cost(b->s->holds[j].lot+i);
            for(int j=0;j<3;j++)stock+=lot_cost(b->s->fleet[j].lot+i);
        }
        cmd_box(p,10,y,603,total?31:26,total?91:i%2?94:92);
        if(total)cmd_box(p,10,y,603,1,245);
        cmd_box(p,498,y+2,1,22,91);
        if(!total)trade_icon(p,14,y+3,i,1);
        y+=total?10:7;
        int color=total?209:units?208:145;
        cmd_text(p,total?18:37,y,total?"전체 합계":wares[i].name,11,units||total?209:208);
        cmd_number(p,154,y,units,color);
        xb_money(p,255,y,income,0,color);
        xb_money(p,365,y,basis,0,color);
        int sign=income>basis?1:income<basis?-1:0;
        xb_money(p,481,y,sign>0?income-basis:basis-income,sign,sign>0?32:sign<0?68:80);
        xb_money(p,603,y,stock,0,stock?208:145);
    }
    cmd_text(p,16,388,!month?"이전 달이 없습니다.":!recorded?"이 달에 기록된 매각이 없습니다.":
        "모든 군단·선박 · 24종 합계 / 겔더",42,208);
    xb_page_buttons(b,p,286,380,b->statement,GOODS);
    xb_button(b,p,XB_LOG,446,380,167,26,"화물 장부로 돌아가기",0);
}
static void xb_compare(Exchange *b){
    int keys[62],g=b->g;
    b->n=0;
    u32 from=town_actor(V(b->t+4));
    for(int id=1;id<=62;id++){
        u32 city=town(id);
        if(!trade_destination(city)||city==b->t||(b->sort==1&&!market_stock(city,g)))continue;
        int score=b->sort==0?-quotation(b->s,city,g,0):
                  b->sort==1?quotation(b->s,city,g,1):dist(from,town_actor(id));
        int j=b->n++;
        while(j&&keys[j-1]>score){
            b->cities[j]=b->cities[j-1];keys[j]=keys[j-1];j--;
        }
        b->cities[j]=id;keys[j]=score;
    }
    if(b->first>=b->n)b->first=0;
}
static void xb_cities(Exchange *b,CmdPanel *p){
    int g=b->g;
    const CargoLot *l=b->no?b->s->holds[b->no-1].lot+g:0;
    int owned=l&&l->units,cost=owned?lot_average(l):xb_source_price(b);
    char text[112];
    if(b->sort==1)FMT(text,"%s / 여기서 팔면 %d겔더",wares[g].name,quotation(b->s,b->t,g,0)*100);
    else if(cost)FMT(text,"%s / %s %d",wares[g].name,owned?"화물 평균":market_stock(b->t,g)?"현지 매입":"산지 매입",cost*100);
    else FMT(text,"%s / 매입처 없음",wares[g].name);
    trade_icon(p,14,76,g,1);
    cmd_text(p,39,81,text,35,209);
    xb_button(b,p,XB_HIGH,259,72,117,28,"매각가 높은 순",b->sort==0);
    xb_button(b,p,XB_LOW,379,72,117,28,"매입가 낮은 순",b->sort==1);
    xb_button(b,p,XB_NEAR,499,72,114,28,"가까운 순",b->sort==2);
    cmd_box(p,10,105,603,22,91);
    cmd_text(p,18,110,"교역 도시 (1~8키)",18,209);
    cmd_text(p,147,110,"거리",4,80);cmd_text(p,197,110,"권역",4,80);
    cmd_text(p,250,110,"시황",4,80);cmd_text(p,312,110,"시세%",5,80);
    cmd_text(p,374,110,"전일",4,80);cmd_text(p,431,110,"매입",4,80);
    cmd_text(p,496,110,"매각",4,80);cmd_text(p,547,110,b->sort==1?"귀환 차익":"개당 차익",10,80);
    u32 day=now(),from=town_actor(V(b->t+4));
    for(int i=0;i<8&&i+b->first<b->n;i++){
        int y=129+i*29,id=b->cities[i+b->first];
        u32 city=town(id);
        int c=trade_region(city),offer=quotation(b->s,city,g,0);
        int src=market_producer(city,g),dst=market_buyer(city,g),bonus=market_bonus(b->s,city,g,day);
        int value=market_baseline(b->s,city,g,day),shock=market_shock(c,g,day/7);
        xb_area(b,p,XB_TOWN+i,10,y,603,28,0);
        cmd_text(p,18,y+8,town_name(id),18,208);
        cmd_number(p,171,y+8,dist(from,town_actor(id)),80);
        cmd_text(p,197,y+8,src?"산지":dst?"수요":"일반",4,src?32:dst?209:80);
        cmd_text(p,242,y+8,bonus?market_reason(city,g,day):shock>0?"품귀":shock<0?"과잉":"보통",8,bonus||shock>0?209:shock<0?32:80);
        cmd_number(p,340,y+8,value+market_pressure(b->s,c,g),208);
        xb_diff(p,398,y+8,day?value-market_baseline(b->s,city,g,day-1):0);
        int ask=market_stock(city,g)?quotation(b->s,city,g,1):0;
        if(ask)cmd_number(p,457,y+8,ask*100,208);
        else cmd_text(p,446,y+8,"-",1,145);
        cmd_number(p,522,y+8,offer*100,bonus?209:208);
        if(b->sort==1)xb_diff(p,601,y+8,100*(quotation(b->s,b->t,g,0)-ask));
        else if(cost)xb_diff(p,601,y+8,100*(offer-cost));
        else cmd_text(p,579,y+8,"-",1,145);
    }
    if(!b->n)cmd_text(p,18,152,"현재 거래 가능한 다른 도시가 없습니다.",58,80);
    FMT(text,"%d곳 · 직선 거리 · 특수 시황 %d일 남음",b->n,market_days(day));
    cmd_text(p,15,380,text,63,80);
    if(b->n>8){
        xb_button(b,p,XB_PREV,403,370,65,31,"이전",0);
        FMT(text,"%d / %d",b->first/8+1,(b->n+7)/8);
        cmd_text(p,491,380,text,9,208);
        xb_button(b,p,XB_NEXT,548,370,65,31,"다음",0);
    }
}
/* TRADE_ROUTES */
/* GUILD_PANEL */
static void port_paint(Exchange *,CmdPanel *);
static void xb_paint_contents(Exchange *b,CmdPanel *p){
    if(b->ledger==40){port_paint(b,p);return;}
    b->count=0;
    char line[128];
    /* Leave the stock date and resource HUD above the panel. */
    cmd_box(p,0,14,624,442,95);
    cmd_box(p,1,15,622,440,99);cmd_box(p,2,16,620,438,93);
    cmd_box(p,3,16,618,18,91);cmd_box(p,4,34,616,1,245);
    cmd_sprite(p,10,15,PIC_GOLD);cmd_text(p,34,19,"교역소",6,209);
    cmd_text(p,81,19,town_name(V(b->t+4)),16,208);
    for(int g=TRADE_BASE;g<GOODS;g++){
        int bonus=market_bonus(b->s,b->t,g,now());
        if(!bonus)continue;
        FMT(line,"%s · %s +%d%%p / %d일 >",market_reason(b->t,g,now()),wares[g].name,bonus,market_days(now()));
        xb_button(b,p,XB_EVENT,181,16,236,18,line,1);
        break;
    }
    cmd_number(p,500,19,V(resource(0)),209);cmd_text(p,507,19,"겔더",4,208);
    xb_button(b,p,XB_CLOSE,539,16,75,18,"Esc 닫기",0);
    xb_button(b,p,XB_LIST,10,39,84,27,"시세·매매",!b->ledger);
    xb_button(b,p,XB_LOG,97,39,78,27,"화물 장부",b->ledger==1||b->ledger==3||b->ledger==4);
    xb_button(b,p,XB_CITY,178,39,78,27,"도시 비교",b->ledger==2);
    if(b->no){
        int num=load_count(&b->s->holds[b->no-1]);
        if(xb_live(b))FMT(line,"%d군단 %d/%d · 교체",b->no,num,market_capacity(b->s,b->army));
        else FMT(line,"%d군단 열람 · 교체",b->no);
    }else FMT(line,"운송 군단 선택");
    xb_button(b,p,XB_ARMY,259,39,136,27,line,0);
    if(b->t!=b->origin)xb_button(b,p,XB_HOME,401,39,131,27,"처음 마을로",0);
    else if(b->t==town(1))xb_button(b,p,XB_SUPPLY,401,39,131,27,"조합 기체 납품",0);
    xb_button(b,p,XB_HELP,535,39,78,27,"도움말",0);
    if(b->ledger==6)xb_guild(b,p);
    else if(b->ledger==5)xb_routes(b,p);
    else if(b->ledger>=3)xb_monthly(b,p);
    else if(b->ledger==2)xb_cities(b,p);
    else if(b->ledger)xb_ledger(b,p);
    else xb_prices(b,p);
    cmd_box(p,10,412,603,34,94);cmd_box(p,10,412,3,34,245);
    const char *tip=b->note[0]?b->note:b->ledger==2?
        (b->sort==1?"매입처를 누르면 이동할 수 있습니다. 귀환 차익은 여기로 돌아와 팔 때 개당 손익입니다.":
        "보유한 상품의 판매처를 누르면 이동할 수 있습니다. 행사와 가격은 도착 시 바뀔 수 있습니다."):
        b->ledger==6?"명성은 마지막 매입 도시와 다른 곳에서 이익을 내고 팔 때 1개당 1점씩 오릅니다.":
        b->ledger==5?"수량은 시세 · 매매에서 정하세요. 매입 후 같은 행의 출발을 눌러 이동을 승인하세요.":
        b->ledger>=3?"실현 손익 = 매출 - 매각 원가. 현재 보유 원가는 지금 남은 화물의 매입액입니다.":
        b->ledger?"주둔 중인 군단을 누르면 그 마을의 교역소가 열립니다. 이동 중에는 열람만 가능합니다.":
        b->arrived<0?"선박이 입항했습니다. 도착 화물을 누르면 화물 매각 화면이 열립니다.":
        b->arrived&&!b->arrivalMode?"도착 화물에서 해당 군단의 상품을 선택하고 매각할 수 있습니다.":
        !b->no?"육로 교역은 주둔 군단이 필요합니다. 해상 교역은 항만 · 조선소를 누르세요.":
        !xb_live(b)?"열람 중입니다. 현지에 주둔한 군단과 적재 당시 군단장을 선택하세요.":
        b->s->holds[b->no-1].lot[b->g].units?
        "판매처를 누르면 이동 명령을 내릴 수 있습니다. 도착한 날의 시세로 거래합니다.":
        "금색 이름은 특산품입니다. 매입처로 이동하거나 현지에서 산 뒤 판매처를 누르세요.";
    if(b->returnCity&&!b->ledger){
        int loaded=b->s->holds[b->no-1].lot[b->returnGood].units;
        if(loaded)FMT(line,"%s 귀환 · %s 운송",town_name(b->returnCity),wares[b->returnGood].name);
        else FMT(line,"%s행 · %s 매입 +%d겔더",town_name(b->returnCity),wares[b->returnGood].name,b->returnProfit*100);
        xb_button(b,p,XB_RETURN,357,413,256,32,line,1);
        cmd_text(p,19,423,b->note[0]?b->note:"귀환 추천은 현재 개당 차익입니다.",55,209);
    }else{
        int split=0,n=cmd_length(tip),color=b->note[0]?209:208;
        if(n>59)for(int i=1;i<=59;i++)if(tip[i]==' ')split=i;
        if(split){
            cmd_text(p,19,415,tip,split,color);
            cmd_text(p,19,430,tip+split+1,59,color);
        }else cmd_text(p,19,423,tip,59,color);
        xb_button(b,p,XB_PORT,379,413,112,32,"항만 · 조선소",0);
        if(b->arrived>0)FMT(line,"도착 화물 · %d군단",b->arrived);
        else FMT(line,b->arrived?"도착 화물 · 선박":"도착 화물 찾기");
        xb_button(b,p,XB_ARRIVE,493,413,120,32,line,b->arrived!=0);
    }
    if(!b->ticket)return;
    if(b->ticket==XB_INVEST){xb_guild_ticket(b,p);return;}
    int buy=b->ticket==XB_BUY;
    cmd_box(p,125,146,374,162,95);cmd_box(p,126,147,372,160,245);
    cmd_box(p,127,148,370,158,94);cmd_box(p,129,150,366,28,91);
    FMT(line,"%s 확인 / 제%d군단 · %s",buy?"매입":"매각",b->no,(const char *)(V(b->army+0x34)+0x18));
    cmd_text(p,144,158,line,50,209);
    FMT(line,"%s %d개 · 단가 %d겔더",wares[b->g].name,b->q,b->price*100);
    cmd_text(p,144,189,line,48,208);
    trade_icon(p,439,185,b->g,2);
    FMT(line,"거래 총액 %d겔더",b->q*b->price*100);
    cmd_text(p,144,211,line,52,209);
    if(buy&&b->chosen)FMT(line,"%s 판매 예상 손익 %d겔더",town_name(b->chosen),(quotation(b->s,town(b->chosen),b->g,0)-b->price)*b->q*100);
    else if(buy&&b->dest[0])FMT(line,"%s 판매 예상 손익 %d겔더",town_name(b->dest[0]),(b->bid[0]-b->price)*b->q*100);
    else if(buy)FMT(line,"판매처가 열리면 화물을 운송하세요.");
    else{
        const CargoLot *l=b->s->holds[b->no-1].lot+b->g;
        FMT(line,"실현 손익 %d겔더",l->units?(b->price*b->q-l->cost*b->q/l->units)*100:0);
    }
    cmd_text(p,144,233,line,54,208);
    xb_button(b,p,XB_YES,143,260,161,32,buy?"매입 확정 · Enter":"매각 확정 · Enter",1);
    xb_button(b,p,XB_NO,318,260,161,32,"취소 · Esc",0);
}
static void TC xb_paint(u32 d){
    u32 s=V(d+0x14);
    if(!s)return;
    ((HudSurface)0x403a70)(s);
    CmdPanel p={(unsigned char *)V(s+0x50),V(s+0x6c),V(s+0x48),V(s+0x4c),
        V(s+0x54),V(s+0x58),V(s+0x5c)+1,V(s+0x60)+1,s};
    if(p.bits&&p.l>=0&&p.t>=0&&p.r<=p.pitch&&p.l<p.r&&p.t<p.b)
        xb_paint_contents((Exchange *)V(d+0x3c),&p);
    ((HudSurface)0x403a90)(s);
}
static void TC xb_mouse(u32 d,u32 event){
    Exchange *b=(Exchange *)V(d+0x3c);
    u32 flags=V(event+0x14);
    int id=xb_target(b,V(event),V(event+4));
    b->hover=id;
    if(flags&2)b->pressed=id;
    if(flags&4){
        if(id&&b->pressed==id){V(d+0x2c)=id;V(d+0x28)=0;}
        b->pressed=0;
    }
}
static void TC xb_tick(u32 d){
    Exchange *b=(Exchange *)V(d+0x3c);
    if(b->ledger==40){
        NoticeApi api;
        if(notice_api(&api))b->sea_clock=api.ticks();
    }
    u32 keys=V(0x487f3c);
    if(keys&&V(d+0x28)&&!V(0x4880e0)&&((T2)0x406390)(keys,27,1)){
        V(d+0x2c)=b->ticket?XB_NO:XB_CLOSE;V(d+0x28)=0;
    }
    /* Nothing is registered before the first paint, so early keys wait. */
    if(keys&&b->count&&V(d+0x28)&&!V(0x4880e0)){
        int id=xb_press(b,keys);
        if(id){V(d+0x2c)=id;V(d+0x28)=0;}
    }
}
static const u32 exchange_table[5]={0x412fc0,PTR(xb_paint),PTR(xb_tick),PTR(xb_mouse),0x413320};
typedef u32 (TC *ExchangeInit)(u32,u32,int,int);
typedef u32 (TC *ExchangeExec)(u32);
static int xb_open(Exchange *b,u32 parent){
    u32 buf[19]={0},d=PTR(buf);
    ((CmdTick)0x412f40)(d);
    ((ExchangeInit)0x413080)(d,parent,8,12);
    int id=-1;
    if(V(d+0x14)){
        ((CmdRect)0x413700)(d,8,12,624,456);
        V(d+0x3c)=PTR(b);V(d)=PTR(exchange_table);
        if(V(0x487f3c))((T2)0x406390)(V(0x487f3c),27,1);
        b->count=b->hover=b->pressed=b->row=0;
        id=((ExchangeExec)0x413240)(d);
    }
    ((CmdTick)0x412fe0)(d);
    return id;
}
static int exchange_board(u32 parent,EXSave *s,u32 t,int ledger){
    /* Non-window command callers use the same pricing and settlement via the
       compact selector. Only a native city surface can host a market board. */
    if(!trade_destination(t)||!parent||!V(parent+0x14)||!V(0x487738))return 0;
    Exchange b={0};b.s=s;b.origin=b.t=t;b.q=1;b.g=-1;
    for(int i=0;i<15;i++){
        u32 a=V(t+0x50654+i*4);
        if(!market_present(t,a))continue;
        int no=V(a+0x14);
        if(!b.no||load_count(&s->holds[no-1]))xb_set(&b,no);
        if(xb_live(&b)&&load_count(&s->holds[no-1]))break;
    }
    if(ledger<0){xb_set(&b,-ledger);xb_unload(&b);ledger=0;} /* A chosen arrival. */
    xb_goods(&b,0);b.ledger=ledger;
    for(;;){
        if(ui_town(parent)!=b.origin||!trade_destination(b.origin)||!trade_destination(t))return 1;
        if(!b.ledger)xb_goods(&b,0);
        if(!b.ledger||b.ledger==2)market_sources(s,t,b.g,b.source,b.ask);
        if(b.ledger==5&&!b.ticket)xb_plan(&b);
        if(b.ledger==2)xb_compare(&b);
        else if(!b.ledger)market_offers(s,t,b.g,b.dest,b.bid);
        b.arrived=xb_arrival(&b);
        int id=xb_open(&b,parent);
        if(id<=XB_CLOSE)return 1;
        b.note[0]=0;
        if(b.ticket==XB_INVEST){
            b.ticket=0;
            if(id==XB_YES){
                if(xb_live(&b)&&guild_invest(s,t,b.army,b.price))
                    FMT(b.note,"상회 %d단계 투자 완료 · 산지 매입가와 수송 위험에 바로 반영됩니다.",b.price+1);
                else FMT(b.note,"투자 조건이 바뀌었습니다. 명성, 자금, 주둔 군단을 확인하세요.");
            }
            continue;
        }
        if(b.ticket){
            int buy=b.ticket==XB_BUY,chosen=b.chosen;
            b.chosen=0;
            b.ticket=0;
            if(id!=XB_YES)continue;
            const CargoLot *lot=s->holds[b.no-1].lot+b.g;
            int source=lot->source,fame=guild_fame(s);
            int basis=buy||!lot->units?0:lot->cost*b.q/lot->units;
            if(!market_settle(s,t,b.army,b.no,b.g,buy,b.price,b.q)){
                FMT(b.note,"거래 조건이 바뀌었습니다. 군단장, 잔액과 보관 한도, 화물을 확인하세요.");
            }else if(buy){
                if(!chosen||b.ledger)b.returnCity=0;
                if(!b.ledger&&chosen&&chosen==b.returnCity)FMT(b.note,"%s %d개 매입 · 귀환을 눌러 이동하세요.",wares[b.g].name,b.q);
                else if(chosen)FMT(b.note,"%s %d개 매입 완료 · %s 행을 눌러 제%d군단에 출발 명령을 내리세요.",wares[b.g].name,b.q,town_name(chosen),b.no);
                else FMT(b.note,"%s %d개 매입 완료 · 왕복 교역로나 오른쪽 판매처에서 출발하세요.",wares[b.g].name,b.q);
                b.q=lot->units;
            }else{
                xb_return_offer(&b,source,b.g,b.q);
                FMT(b.note,"%s %d개 매각 · 손익 %d겔더 · 명성 +%d",wares[b.g].name,b.q,100*(b.q*b.price-basis),guild_fame(s)-fame);
                b.q=1;
                if(b.filter==1&&!load_count(s->holds+b.no-1)){b.filter=b.arrivalMode=0;b.g=-1;}
                else if(b.arrivalMode&&!lot->units){
                    b.g=xb_import(s->holds+b.no-1,t);
                    if(b.g>=0)b.q=s->holds[b.no-1].lot[b.g].units;
                    else b.arrivalMode=0;
                }
            }
            continue;
        }
        if(id==XB_PORT){port_board(parent,s,t,-1);continue;}
        if(id==XB_ARRIVE){
            int arrived=xb_arrival(&b);
            if(arrived<0)port_board(parent,s,t,-1-arrived);
            else if(arrived){
                xb_set(&b,arrived);
                xb_unload(&b);
            }else{
                b.ledger=1;b.arrivalMode=1;
                FMT(b.note,"현지에 도착한 화물이 없습니다. 장부에서 금색 주둔지를 누르면 그곳에서 매매합니다.");
            }
            continue;
        }
        if(id==XB_RETURN&&b.returnCity){
            int dest=b.returnCity;
            if(!xb_live(&b)||!trade_destination(town(dest))||t==town(dest)){
                b.returnCity=0;FMT(b.note,"현재 주둔지와 귀환 도시를 확인하세요.");continue;
            }
            b.g=b.returnGood;b.filter=b.arrivalMode=0;
            const CargoLot *lot=s->holds[b.no-1].lot+b.g;
            if(lot->units){
                market_destination(parent,s,t,b.g,lot_average(lot),b.army,dest);
                if(!market_present(t,b.army))return 1;
            }else{
                int limit=xb_limit(&b,1);
                if(!limit){FMT(b.note,"적재 칸과 잔액을 확인하세요.");continue;}
                b.q=b.returnQty<limit?b.returnQty:limit;
                b.chosen=dest;b.price=quotation(s,t,b.g,1);b.ticket=XB_BUY;
            }
            continue;
        }
        if(id==XB_PATH||id==XB_SAFE||id==XB_GAIN){
            b.returnCity=0;
            if(id!=XB_PATH)b.safe=id==XB_SAFE;
            b.ledger=5;
            continue;
        }
        if(id==XB_GUILD){b.ledger=6;continue;}
        if(id==XB_INVEST){
            int lv=guild_level(s,t);
            if(!xb_live(&b))FMT(b.note,"투자하려면 현지에 주둔한 운송 군단을 선택하세요.");
            else if(lv>=3)FMT(b.note,"이미 최고 단계에 도달했습니다.");
            else if(guild_fame(s)<guild_need(lv))FMT(b.note,"상인 명성이 %d점 더 필요합니다. 다른 도시에서 이익을 내고 판매하세요.",guild_need(lv)-guild_fame(s));
            else if(V(resource(0))<(u32)guild_fee(lv))FMT(b.note,"투자금이 부족합니다. 현재 단계의 투자 비용은 %d겔더입니다.",guild_fee(lv));
            else{b.ticket=XB_INVEST;b.price=lv;}
            continue;
        }
        if(id>=XB_PICK&&id<XB_PICK+3){
            int dest=b.routes[id-XB_PICK].city;
            if(!xb_live(&b)){FMT(b.note,"현지에 주둔한 운송 군단을 선택하세요.");continue;}
            if(!dest||town(dest)==t||!trade_destination(town(dest))){FMT(b.note,"현재 이용할 수 없는 교역로입니다.");continue;}
            CargoLot *lot=s->holds[b.no-1].lot+b.g;
            if(!lot->units){
                int limit=xb_limit(&b,1);
                if(!limit)FMT(b.note,"시세 · 매매에서 현지 상품과 적재 칸, 보유 겔더를 확인하세요.");
                else if(b.q>limit)FMT(b.note,"최대 %d개까지 가능합니다. 시세 · 매매에서 수량을 낮추세요.",limit);
                else {b.chosen=dest;b.price=quotation(s,t,b.g,1);b.ticket=XB_BUY;}
            }else{
                market_destination(parent,s,t,b.g,lot_average(lot),b.army,dest);
                if(!market_present(t,b.army))return 1;
            }
            continue;
        }
        if(id==XB_LOG){
            b.ledger=1;b.statement=b.arrivalMode=0;
            u32 month=trade_month();
            const struct TradeMonth *m=&s->ledger[(month-1)%2];
            if(m->month==month)for(int g=0;g<GOODS;g++)if(m->units[g]){b.statement=g/8;break;}
        }
        if(id==XB_EVENT){
            for(int g=TRADE_BASE;g<GOODS;g++)if(market_bonus(s,t,g,now())){
                b.ledger=b.arrivalMode=0;b.filter=2;b.g=g;b.q=1;
                FMT(b.note,"%s 수요 증가 · 오른쪽 매입처에서 사서 여기로 가져오세요. 할증은 매각가에 포함됩니다.",wares[g].name);
                break;
            }
        }
        if(id>=XB_LOCAL&&id<=XB_CATALOG){b.returnCity=b.arrivalMode=0;b.filter=id-XB_LOCAL;xb_goods(&b,1);}
        if(id==XB_PAGE_BACK||id==XB_PAGE_NEXT){
            int step=id==XB_PAGE_BACK?-1:1;
            if(b.ledger>=3)b.statement=(b.statement+step+GOODS/8)%(GOODS/8);
            else{
                xb_goods_page(&b,step);
                if(b.arrivalMode&&b.filter==1)b.q=s->holds[b.no-1].lot[b.g].units;
            }
        }
        if(id==XB_MONTH||id==XB_LAST_MONTH)b.ledger=id==XB_MONTH?3:4;
        if(id==XB_LIST)b.ledger=0;
        if(id==XB_CITY){b.ledger=2;b.first=0;}
        if(id>=XB_HIGH&&id<=XB_NEAR){b.sort=id-XB_HIGH;b.first=0;}
        if(id==XB_PREV&&b.n)b.first=b.first?b.first-8:8*((b.n-1)/8);
        if(id==XB_NEXT)b.first=b.first+8<b.n?b.first+8:0;
        if(id==XB_HELP){
            scene_say(parent,ART_TRADE,"단축키","버튼의 글자가 단축키입니다. 1~8 줄 선택, 위아래 이전 다음 줄, 좌우 수량, PgUp PgDn 쪽 넘김. Enter는 확인 창에서만 확정하고 Esc는 닫습니다. 해적과 폭풍 대응은 누르면 바로 실행합니다.");
            scene_say(parent,ART_TRADE,"가격 읽기","시세 100은 기준가입니다. 산지에서는 싸고 수요지에서는 비쌉니다. 전일과 그래프는 매매 영향을 뺀 시세의 변동입니다.");
            scene_say(parent,ART_TRADE,"주간 장세","매주 권역마다 한 품목이 품귀, 다른 품목이 공급 과잉이 됩니다. 매입하면 오르고 매각하면 내립니다. 거래 영향은 매주 절반이 됩니다.");
            scene_say(parent,ART_TRADE,"현지 상품과 특산품","현지 상품만 살 수 있고 보유 화물은 다른 마을에서도 팔 수 있습니다. 상단의 행사 이름을 눌러 지금 비싸게 팔리는 특산품을 확인하세요.");
            scene_say(parent,ART_TRADE,"가격 비교","매입 행은 다른 마을에서 사서 여기서 팔 때, 판매 행은 화물을 가져가 팔 때의 예상 손익입니다. 특수 시황은 기간 한정이며 가격에 이미 포함됩니다.");
            scene_say(parent,ART_TRADE,"군단 운송","도착하면 교역소의 도착 화물을 누르세요. 군단 교체로 다른 군단도 고를 수 있습니다. 다른 도시의 화물은 장부의 금색 주둔지를 누르세요.");
            scene_say(parent,ART_TRADE,"왕복 교역로","시세 · 매매에서 상품과 수량을 고른 뒤 왕복 교역로를 여세요. 갈 때와 올 때의 상품별 차익, 습격 위험을 비교하고 먼저 매입한 뒤 출발하세요.");
            scene_say(parent,ART_TRADE,"상회 투자","왕복 교역로 아래에서 상회에 투자하세요. 매입한 도시를 떠나 이익을 내고 팔면 명성이 올라 다음 단계에 투자할 수 있습니다.");
            scene_say(parent,ART_TRADE,"습격 주의","적재 후 운송 중에는 산적과 해적, 용병단이 습격합니다. 민간군단은 전투군단을 두 칸 안에 두거나 협상과 도주를 이용하세요.");
        }
        if(id==XB_OLD&&((s->artifacts>>5)&511u))market_old(parent,s,t);
        if(id==XB_SUPPLY)supply_office(parent);
        if(id==XB_ARMY){
            u32 a=market_carrier(parent,s,t,0);
            if(a){
                int g=b.g,filter=b.filter,arrivals=b.arrivalMode;
                xb_set(&b,V(a+0x14));
                if(arrivals)xb_unload(&b);
                else if(filter!=1){b.g=g;b.filter=filter;}
            }
        }
        if(id==XB_HOME){
            t=b.t=b.origin;
            xb_set(&b,0);
            for(int i=0;i<15;i++){
                u32 a=V(t+0x50654+i*4);
                if(market_present(t,a)){xb_set(&b,V(a+0x14));break;}
            }
        }
        if(id>=XB_CONVOY&&id<XB_CONVOY+9){
            int arrivals=b.arrivalMode;
            xb_set(&b,id-XB_CONVOY+1);
            u32 at=xb_station(b.army);
            if(at&&at!=t){
                t=b.t=at;
                FMT(b.note,"제%d군단 주둔지 %s 교역소입니다. 이곳의 시세로 매매합니다.",b.no,town_name(V(t+4)));
                if(!xb_live(&b))b.note[0]=0;
            }
            if(at&&arrivals)xb_unload(&b);
        }
        if(id>=XB_GOOD&&id<XB_GOOD+8){
            b.returnCity=0;
            b.g=b.order[b.page*8+id-XB_GOOD];
            b.q=b.arrivalMode&&b.filter==1?s->holds[b.no-1].lot[b.g].units:1;
        }
        if(id==XB_LESS&&b.q>1)b.q--;
        if(id==XB_MORE&&b.q<60)b.q++;
        if(id==XB_ONE)b.q=1;
        if(id==XB_FIVE)b.q=5;
        if(id==XB_FULL||id==XB_ALL||id==XB_BUY||id==XB_SELL){
            int buy=id==XB_FULL||id==XB_BUY,limit=xb_limit(&b,buy);
            if(!xb_live(&b))FMT(b.note,"운송 군단을 선택하세요. 해당 군단과 적재 당시 군단장이 이 도시에서 대기해야 합니다.");
            else if(buy&&!market_stock(t,b.g))FMT(b.note,"여기서 살 수 없습니다. 오른쪽 매입처를 누르거나 도시 비교에서 산지를 찾으세요.");
            else if(!limit)FMT(b.note,buy?"빈 적재 칸과 보유 겔더를 확인하세요.":"이 상품을 보유하고 있지 않습니다.");
            else if(id==XB_FULL||id==XB_ALL)b.q=limit;
            else if(b.q>limit)FMT(b.note,"%d개까지 가능합니다. 수량을 조절하거나 최대 수량을 누르세요.",limit);
            else{b.ticket=id;b.price=quotation(s,t,b.g,buy);}
        }
        if(id==XB_SOURCE||(id>=XB_TOWN&&id<XB_TOWN+8)||(id>=XB_ROUTE&&id<XB_ROUTE+3)){
            int sourcing=id==XB_SOURCE||(id>=XB_TOWN&&b.sort==1);
            int dest=id==XB_SOURCE?b.source[0]:id>=XB_TOWN?b.cities[b.first+id-XB_TOWN]:b.dest[id-XB_ROUTE];
            if(dest<=0)continue;
            if(!trade_destination(town(dest))||town(dest)==t){
                FMT(b.note,"현재 도시를 제외한 교역 가능한 일반 도시를 선택하세요.");continue;
            }
            CargoLot *lot=b.no?s->holds[b.no-1].lot+b.g:0;
            int owned=lot&&lot->units;
            u32 a=xb_live(&b)?b.army:0;
            if(sourcing){
                if(!market_stock(town(dest),b.g)){FMT(b.note,"해당 마을에서 이 물건을 취급하지 않습니다.");continue;}
                int ask=quotation(s,town(dest),b.g,1);
                char info[182];
                FMT(info,"%s / %s 매입 %d겔더 / 이곳에 돌아와 팔면 개당 %d겔더 예상. 가격은 도착 시 달라질 수 있습니다.",town_name(dest),wares[b.g].name,ask*100,100*(quotation(s,t,b.g,0)-ask));
                if(a&&load_count(s->holds+b.no-1)){
                    int risk=caravan_risk(s,V(t+4),dest,load_count(s->holds+b.no-1));
                    FMT(info,"%s / %s 매입 %d겔더 · 귀환 시 개당 %d겔더 예상. 현재 화물 운송 중 습격 위험 %d%%.",town_name(dest),wares[b.g].name,ask*100,100*(quotation(s,t,b.g,0)-ask),risk);
                }
                scene_say(parent,ART_TRADE,"매입처로 이동",info);
                if(a)order_city_move(parent,dest,0,0,a);
                else FMT(b.note,"이동하려면 현지 운송 군단을 선택하세요.");
            }else{
                int cost=owned?lot_average(lot):xb_source_price(&b);
                if(!cost){FMT(b.note,"현재 매입 가능한 도시가 없습니다.");continue;}
                market_destination(parent,s,t,b.g,cost,owned?a:0,dest);
                if(!owned)FMT(b.note,"먼저 상품을 매입한 뒤 판매처를 누르세요.");
            }
            if(a&&!market_present(t,a))return 1;
        }
    }
}

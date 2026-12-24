/* Read-only objective overlay for the native town and world screens. */
#define OBJECTIVE_ROWS 4
#define OBJECTIVE_BYTES 28
#define HUD_MASK_WIDTH (OBJECTIVE_BYTES*6+4)
#define HUD_MASK_HEIGHT 16
#define HUD_LINE_STEP 17
enum { HUD_BATTLE, HUD_DELIVERY, HUD_ORDER, HUD_STORY, HUD_WORK, HUD_TRAVEL };

typedef struct {
    int count;
    char row[OBJECTIVE_ROWS][OBJECTIVE_BYTES+1];
    unsigned char kind[OBJECTIVE_ROWS];
} ObjectiveLines;
typedef u32 (TC *HudSurface)(u32);
typedef u32 (TC *HudText)(u32,int,int,const char *);


static void hud_copy(char *out,const char *in,int limit) {
    int n=0;
    while(n<limit && in[n]) {
        unsigned char c=in[n];
        if(c<0x20 || c=='@' || c=='#') break;
        if(c>=0x80) {
            if(n+1>=limit || !in[n+1]) break;
            out[n]=in[n]; ++n;
        }
        out[n]=in[n]; ++n;
    }
    out[n]=0;
}

static void hud_add(ObjectiveLines *lines,int kind,const char *text) {
    if(lines->count<OBJECTIVE_ROWS) {
        lines->kind[lines->count]=kind;
        hud_copy(lines->row[lines->count],text,OBJECTIVE_BYTES);
    }
    ++lines->count;
}

static const char *hud_target(u32 id) {
    return id && id<=100 ? town_name(id) : "목적지 확인";
}

static void hud_native(ObjectiveLines *lines) {
    u32 manager=V(0x48d394),head,node,count;
    char text[104];
    if(!manager || !(head=V(manager+4))) return;
    count=V(manager+8);
    if(count>4096) return;
    for(node=V(head); node && node!=head && count; node=V(node),--count) {
        const u32 *q=(const u32 *)(node+8);
        if(q[0]!=2) continue;
        if(q[1]==1) {
            FMT(text,"수송 %s",hud_target(q[4]));
        } else if(q[1]==0) {
            FMT(text,"탈환 %s",hud_target(q[4]));
        } else {
            FMT(text,"의뢰 %s",hud_target(q[4]));
        }
        hud_add(lines,q[1]==1?HUD_DELIVERY:q[1]==0?HUD_BATTLE:HUD_ORDER,text);
    }
}

static void hud_rework(ObjectiveLines *lines) {
    char label[33], text[104];
    if(V(S_BASE)!=S_MAGIC) return;
    for(int i=0;i<3;i++) {
        u32 *c=card(i);
        const Event *e;
        const Choice *ch;
        if(!c || STATUS(c)!=2 || ID(c)>=WORLD_EVENT_COUNT) continue;
        e=&EVENTS[ID(c)];
        ch=chosen(c);
        hud_copy(label,e->title,32);
        if(TRAVELLING(c) && e->goal==7)
            FMT(text,"현장 %s",hud_target(c[2]));
        else if(TRAVELLING(c) && e->goal==5)
            FMT(text,"포룸 귀환 %s",quest_building(e->building));
        else if(e->goal==1 || e->goal==6)
            FMT(text,"%s %s",e->goal==1?"방문":"점령",hud_target(c[2]));
        else if(e->goal==5)
            FMT(text,"%s 건설",quest_building(e->building));
        else if(ch && ch->cost_machine)
            FMT(text,"%s %s",quest_machine(ch->cost_machine),hud_target(c[2]));
        else if(ch && ch->cost_item && TRAVELLING(c))
            FMT(text,"%s %s",quest_item(ch->cost_item),hud_target(c[2]));
        else if(ch && ch->cost_item)
            FMT(text,"납품 %s %d개",quest_item(ch->cost_item),ch->cost_count);
        else if(ch && e->goal==2 && !(FLAGS(c)&1)) {
            int resource=0;
            while(resource<3 && !ch->cost[resource]) ++resource;
            if(resource<3 && TRAVELLING(c))
                FMT(text,"%s%d %s",resource==0?"금":resource==1?"철":"석유",ch->cost[resource],hud_target(c[2]));
            else if(resource<3)
                FMT(text,"납품 %s %d",resource==0?"금":resource==1?"철":"석유",ch->cost[resource]);
            else FMT(text,"이벤트 %s",label);
        } else
            FMT(text,"이벤트 %s",label);
        hud_add(lines,e->goal==6?HUD_BATTLE:HUD_ORDER,text);
    }
}

static void hud_story(ObjectiveLines *lines) {
    const u32 *entry=(const u32 *)UI_STORY_TABLE;
    char goal[OBJECTIVE_BYTES+1];
    for(int i=0;entry && i<UI_STORY_COUNT;i++,entry+=6) {
        u32 state=V(entry[1]);
        if(!state || state>=10) continue;
        hud_copy(goal,(const char *)V(entry[2]+state*4),OBJECTIVE_BYTES);
        if(*goal) hud_add(lines,HUD_STORY,goal);
    }
}

static void hud_queues(ObjectiveLines *lines,const EXSave *s) {
    static const char * const projects[]={
        "", "운용 최적화 I", "운용 최적화 II", "운용 최적화 III",
        "중장갑 해병", "야전 정비", "상단 협약", "원거리 통상"
    };
    u32 research=(s->artifacts>>18)&7u;
    char name[29],text[64];
    if(research) {
        u32 days=((s->artifacts>>21)-now())&2047u;
        FMT(text,"연구 %d일 %s",days<1024?days:0,projects[research]);
        hud_add(lines,HUD_WORK,text);
    }
    if(s->subject) {
        int cut=0;
        hud_copy(name,subjects[s->subject-1],28);
        for(int i=0;name[i];i++)if(name[i]==' ')cut=i; /* the bonus does not fit the row */
        name[cut]=0;
        FMT(text,"연구 %d일 %s",s->finish>now()?s->finish-now():0,name);
        hud_add(lines,HUD_WORK,text);
    }
    if(s->recipe && s->recipe<=EX_RECIPE_COUNT) {
        u32 days=s->due>now()?s->due-now():0;
        hud_copy(name,EX_RECIPES[s->recipe-1].name,28);
        FMT(text,"제작 %d일 %s",days,name);
        hud_add(lines,HUD_WORK,text);
    }
}

static void hud_expeditions(ObjectiveLines *lines) {
    EXRuntime *rt=exp_get(0);
    char label[33],text[104];
    if(!rt) return;
    hud_queues(lines,&rt->save);
    {
        u32 order=(rt->save.artifacts>>5)&511u;
        if(order) {
            FMT(text,"무역 %s",(rt->save.completed>>16)&15u?
                hud_target(order&127):"포룸 적재");
            hud_add(lines,HUD_DELIVERY,text);
        }
    }
    for(int i=0;i<4;i++) {
        const EXRun *run=&rt->save.runs[i];
        u32 days;
        if((run->status!=1 && run->status!=2) || run->mission>=7) continue;
        days=run->due>now()?run->due-now():0;
        hud_copy(label,EX_MISSIONS[run->mission].name,32);
        FMT(text,"파견 %d일 %s",days,label);
        hud_add(lines,HUD_TRAVEL,text);
    }
}

/* Rasterize into a private mask with the native CP949 font. Only glyphs and
   their one-pixel shadow are copied to the locked framebuffer. */
static void hud_line(u32 surface,int left,int top,const char *text,int color) {
    unsigned char mask[HUD_MASK_HEIGHT][HUD_MASK_WIDTH];
    u32 font[0x84/4];
    int length=0;
    while(text[length]) ++length;
    int width=length*6+3;
    int stride=V(surface+0x6c);
    int x0=V(surface+0x54),y0=V(surface+0x58);
    int x1=V(surface+0x5c),y1=V(surface+0x60);
    unsigned char *pixels=(unsigned char *)V(surface+0x50);
    if(!pixels||stride<=0||!width)return;
    memcpy(font,(void *)surface,sizeof(font));
    memset(mask,0,sizeof(mask));
    font[0x34/4]=HUD_MASK_WIDTH;
    font[0x38/4]=font[0x3c/4]=0;
    font[0x40/4]=HUD_MASK_WIDTH-1;
    font[0x44/4]=HUD_MASK_HEIGHT-1;
    font[0x50/4]=PTR(mask);
    font[0x54/4]=font[0x58/4]=font[0x74/4]=font[0x78/4]=font[0x7c/4]=0;
    font[0x80/4]=0xa0;
    ((HudText)0x403bd0)(PTR(font),0,0,text);

    for(int pass=1;pass>=0;pass--)for(int y=0;y<HUD_MASK_HEIGHT;y++) {
        int py=top+y+pass;
        if(py<y0||py>y1)continue;
        for(int x=0;x<width;x++) {
            int px=left+x+pass;
            if(mask[y][x]&&px>=x0&&px<=x1)
                pixels[py*stride+px]=pass?0:color;
        }
    }
}

/* Fixed 9-pixel glyphs keep the categories distinct even without color. */
static void hud_mark(unsigned char *p,int stride,int kind) {
    static const unsigned short shapes[][9]={
        {257,387,198,108,56,108,238,68,130},  /* crossed swords */
        {0,511,387,325,297,273,257,511,0},   /* letter */
        {126,66,90,66,90,66,90,66,126},      /* orders */
        {16,16,56,124,511,124,56,16,16},    /* story */
        {124,40,40,40,68,186,253,257,254},  /* flask */
        {256,448,496,508,240,152,12,6,1}    /* voyage */
    };
    static const unsigned char colors[]={0x7d,0xd2,0x20,0x6b,0x40,0x50};
    for(int y=0;y<9;y++,p+=stride)
        for(int x=0;x<9;x++)if(shapes[kind][y]&(1<<x))p[x]=colors[kind];
}

static int cmd_present(u32 parent);
EXPORT void SC we_objectives_draw(u32 parent) {
    ObjectiveLines lines;
    u32 surface;
    int visible,extra,right,top,width=88;
    char more[16];
    if(!parent || (V(parent)!=0x462738 && V(parent)!=0x461954) ||
       !world() || V(0x4880e0) || G(19) || !V(0x46019c)) return;
    if(V(parent+0xc)<256 || V(parent+0x10)<180) return;
    surface=V(parent+0x14);
    if(!surface) return;

    if(V(parent)==0x461954)route_field(parent,surface);
    if(cmd_present(parent))return;
    if(!V(surface+0x14)||!V(surface+0x18))return;
    lines.count=0;
    hud_native(&lines);
    hud_rework(&lines);
    hud_story(&lines);
    hud_expeditions(&lines);
    visible=lines.count<OBJECTIVE_ROWS?lines.count:OBJECTIVE_ROWS;
    extra=lines.count-visible;
    if(extra) {FMT(more,"+%d",extra);width=126;}
    for(int i=0;i<visible;i++){
        int n=0;while(lines.row[i][n])++n;
        if(width<24+6*n)width=24+6*n;
    }
    /* The plate is informational. Keep the same hit area while hidden so
       pointing at a town or army behind it never toggles it on and off. */
    int height=20+visible*HUD_LINE_STEP;
    /* 405b40 copies all six words, including wheel and button flags. */
    u32 mouse=V(0x487738),cursor[6];
    if(mouse&&((T1)0x405b40)(mouse,PTR(cursor))){
        u32 x=V(parent+4)+V(parent+0xc)-8-width,y=V(parent+8)+24;
        if(cursor[0]-x<(u32)width&&cursor[1]-y<(u32)height)return;
    }

    ((HudSurface)0x403a70)(surface);
    right=(int)(V(surface+0x48)+V(parent+0xc))-8;
    top=(int)V(surface+0x4c)+24;
    int left=right-width,stride=V(surface+0x6c);
    unsigned char *pixels=(unsigned char*)V(surface+0x50);
    /* Never slide across the map during partial repaints of the viewport. */
    if(pixels&&left>=0&&top>=0&&right<=stride&&left>=(int)V(surface+0x54)&&
       top>=(int)V(surface+0x58)&&right-1<=(int)V(surface+0x5c)&&top+height-1<=(int)V(surface+0x60)){
        unsigned char *base=pixels+top*stride+left;
        for(int y=0;y<height;y++){
            unsigned char *p=base+y*stride;
            memset(p,y==0?0xf2:y==height-1?0:y==19?0x57:y<19?0x5b:0x5d,width);
            p[0]=0x63;p[width-1]=0x5f;
            if(y>=2&&y<=17)memset(p+3,0x5e,19);
        }
        hud_line(surface,left+6,top+4,"F8",0xd2);
        hud_line(surface,left+27,top+4,"진행 상황",0xd0);
        if(extra)hud_line(surface,left+85,top+4,more,0xd2);
        for(int i=0;i<visible;i++){
            int y=20+i*HUD_LINE_STEP;
            hud_mark(base+(y+3)*stride+5,stride,lines.kind[i]);
            hud_line(surface,left+18,top+y+2,lines.row[i],0xa0);
        }
    }
    ((HudSurface)0x403a90)(surface);
}

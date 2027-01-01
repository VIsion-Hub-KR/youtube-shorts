"""숏츠 9편의 실제 장면. 비슷한 그림을 찾아 고쳐 쓴다.

장면 함수는 (프레임 번호, 본편 시각 초)를 받아 가로 1080, 세로 1060 그림을 돌려준다.
위아래 가장자리 30과 110은 잘린다. 자막 상자가 세로 800~910 사이를 덮으므로 글자는 780 위에 둔다.
CUTS는 편마다 (시작 초, 장면)이다. NEAR는 가까운 얼굴, FAR는 먼 얼굴이다.
새로 만들 때는 초를 직접 적는 대신 cue("자막의 말")을 쓴다.
"""
from shortskit import *

# ───────── 1 트레이너
def s_gym(n,t):
    im=bg(.5,.45);g=G();k=1-u(t,293.65,.2)
    if k>0:barbell(g,540,330+8*sin(t*3),860,4*float(np.clip((t-290.5)/.9,0,1)),k,14)
    if t>293.6:
        for i in range(10):d=(.5-.5*cos((t-295.6)*4.1))*u(t,295.6,.3);sq(g,150+(i%5)*195,(430,722)[i//5],1.0,d,SUB*.6+TX*.4,u(t,293.72+.08*i,.2))
        for yy in(438,730):g.l([(70,yy),(1010,yy)],LN,2,.9)
    im=put(im,g,.5);g=G();word(g,540,640,'헬스장',6,130,u(t,290.6,.2)*k,k=pop(t,290.6));c=sum(t>293.72+.08*i for i in range(10))
    if c:W1=g.tw('트레이너',5,76);W2=g.tw(f'{c}명',6,104);X=540-(W1+W2+26)/2;g.t(X,112,'트레이너',5,76,SUB);g.t(X+W1+26,106,f'{c}명',6,104,HI)
    return put(im,g,.4)
def s_clap(n,t):
    im=bg(.4,.5);g=G()
    for i in range(3):sq(g,640+i*150,700,.95,.5-.5*cos((t-295.6)*4.1),SUB*.6+TX*.4,.8)
    g.l([(80,708),(1000,708)],LN,2,.9);me(g,290,700,2.75,TX,1,1,t);im=put(im,g,.55);g=G();a=u(t,299.35,.2);chip(g,750,190,'아이고 잘합니다',70,a,0,'m',pop(t,299.35))
    if a>0:g.poly([(500,236),(560,250),(470,292)],NV,a*.96)
    word(g,750,372,'박수만 쳤다',6,100,u(t,300.4,.2),HI,k=pop(t,300.4));return put(im,g,.4)
def s_month(n,t):
    im=bg(.5,.5);g=G();lg=float(ss((t-304.3)/1.2))
    for i in range(30):f=pop(t,302.9+.04*i,.25);g.rr(372+i*21,62,386+i*21,118,5,SUB,.3);(g.rr(372+i*21,62,386+i*21,118,5,OR_,f) if f>0 else None)
    sq(g,300,590,1.7,.35-.35*cos((t-302.85)*3.6),TX,1,lg);me(g,790,590,2.1,TX,1,0,t);g.l([(90,600),(990,600)],LN,2.4,.9);im=put(im,g,.55);g=G();g.t(90,92,'한 달 뒤',6,76,TX)
    e=u(t,306.38,.2);g.t(300,655,'트레이너',5,54,SUB,'m',1-e);g.t(790,655,'나',5,54,SUB,'m',1-e);word(g,540,700,'내 다리는 그대로',6,104,e,HI,k=pop(t,306.38));return put(im,g,.4)
def s_hand(n,t):
    im=bg(.5,.45);g=G();person(g,170,270,1.35,TX,1);agent(g,905,255,1.2,1,t);q=1-.9*float(ss((t-316.4)/2.2));m=u(t,315.3,.3)
    for Y in(205,335):g.l([(310,Y),(765,Y)],LN,2.4,.8)
    if m>0:muscle(g,540,500,900,88,q,m,t=t)
    im=put(im,g,.6);g=G();p1=float(ss((t-311.9)/.8));p2=float(ss((t-311.2)/.9));b=.5-.5*cos((t-314.9)*7) if 314.9<t<316.7 else 0
    g.t(170,410,'나',6,62,TX,'m');g.t(905,410,'AI',6,62,TX,'m');g.t(500,92,'넘겨도 된다',5,54,SUB,'m',u(t,313.45,.25));chip(g,lerp(390,690,p1),205,'일',60,1,0,'m');chip(g,lerp(405,670,p2),335,'판단',60,1,1,'m',1+b*1.2);im=put(im,g,.4)
    g=G();two(g,t,316.4,'생각하는 근육이','빠져나간다',640,735,86,t1=316.92);return put(im,g,.4)
# ───────── 2 ㅇㅋ ㄱㄱ
def s_cards(n,t):
    im=bg(.5,.45);g=G();L=G();dm=1-.55*u(t,43.6,.4)
    for i in range(3):
        t0=38.1+.0*i if t<0 else (39.4,39.8,40.2)[i];a=u(t,t0,.25)*dm;y0=70+i*146+(1-pop(t,t0,.5))*40
        if a<=0:continue
        g.rr(90,y0,990,y0+122,18,NV,a);g.rr(90,y0,990,y0+122,18,SUB,.7*a,2.4);g.o(160,y0+61,32,SUB,.9*a,2.4);L.t(160,y0+61,str(i+1),6,42,TX,'m',a);rows(g,225,y0+36,[640,560,690][i],1,1,SUB,a,i+3,13);rows(g,225,y0+74,[420,600,330][i],1,1,SUB,.5*a,i+9,13)
    if t<39.6:
        b=1-u(t,39.3,.25);agent(g,540,330,1.7,b,t)
        for i in range(3):g.o(480+i*60,590,15,TX,b*(.3+.7*abs(sin(t*3-i*.6))))
    a=u(t,45.4,.2);y0=524+(1-pop(t,45.4,.5))*50
    if a>0:g.rr(90,y0,990,y0+210,20,AC,.28*a);g.rr(90,y0,990,y0+210,20,OR_,a,5);g.o(180,y0+105,46,AC,a);L.t(180,y0+105,'4',6,62,TX,'m',a);word(L,610,y0+105,'네 번째 답',6,112,a,k=pop(t,45.4))
    return put(put(im,g,.5),L,.4)
def s_say(n,t):
    im=bg(.5,.45);g=G();L=G();g.rr(70,80,1010,400,24,AC,.22);g.rr(70,80,1010,400,24,OR_,1,5);word(L,540,180,'네가 알아서',6,112,u(t,49.95,.2),k=pop(t,49.95));word(L,540,306,'판단하고 진행해',6,112,u(t,50.6,.2),k=pop(t,50.6))
    for tx,t0,X in(('ㅇㅋ',52.55,70),('ㄱㄱ',53.85,555)):
        a=u(t,t0,.2);q=pop(t,t0,.4);pr=max(math.exp(-((t-z)/.09)**2) for z in((t0+.45,55.5,56.1,56.7,57.3) if X<100 else (t0+.45,55.8,56.4,57.0)))
        if a>0:y0=470+(1-q)*40+pr*10;g.rr(X,y0,X+455,y0+230,115,AC*(1+.3*pr),a);g.rr(X,y0,X+455,y0+230,115,HI,a*.9,3);L.t(X+228,y0+122,tx,7,170,TX,'m',a)
    return put(put(im,g,.35),L,.4)
def s_name(n,t):
    im=bg(.5,.45);g=G();y0,y1=55,775;X0,X1=230,850;er=lambda i:1-.93*u(t,61.6+i*.12,.5);g.rr(X0,y0,X1,y1,16,NV,.95);g.rr(X0,y0,X1,y1,16,SUB,.9,3);rows(g,X0+55,y0+55,330,1,1,TX,.95,2,20,lambda i:er(0));rows(g,X0+55,y0+120,510,10,44,SUB,.9,14,12,lambda i:er(i+1))
    for i in range(10):
        z=1-er(i+1)
        if z>.1:dash(g,[(X0+55+510*v,y0+126+i*44) for v in np.linspace(0,1 if i%6!=5 else .55,60)],SUB,2,.4*z,1,2)
    g.l([(X0+50,y0+590),(X1-50,y0+590)],LN,2.4);im=put(im,g,.3);g=G();g.t(X0+55,y0+655,'작성자',5,50,SUB);g.t(X1-55,y0+652,'내 이름',6,88,TX,'r');im=put(im,g,.45)
    if t>62.:g=G();word(g,540,y0+320,'?',6,360,u(t,62.1,.3),OR_,k=pop(t,62.1,.6));im=put(im,g,.8)
    return im
# ───────── 3 역할 둘
def s_scale(n,t):
    im=bg(.5,.45);g=G();L=G();PX,PY=540,108;an=.02*sin(t*2)+.15*pop(t,323.35,.5)+.13*pop(t,324.1,.5);ln=275;b1=pop(t,323.3,.45);b2=pop(t,324.0,.45);A_=(PX-ln*cos(an),PY-ln*sin(an));B_=(PX+ln*cos(an),PY+ln*sin(an));g.l([A_,B_],TX,9);g.o(PX,PY,18,OR_);g.l([(PX,PY),(PX,590)],SUB,6,.8);g.l([(PX-90,592),(PX+90,592)],SUB,7,.8)
    for X,Y in(A_,B_):b_=Y+360;g.l([(X,Y),(X-130,b_)],SUB,2.6);g.l([(X,Y),(X+130,b_)],SUB,2.6);g.l([(X-150,b_),(X+150,b_)],TX,8)
    person(g,A_[0],A_[1]+282,1.15,TX,1);yb=B_[1]+356
    for i,(tx,b) in enumerate((('똑똑하다',b1),('많이 안다',b2))):
        if b>0:yy=yb-38-i*74-(1-b)*90;g.rr(B_[0]-122,yy-33,B_[0]+122,yy+33,12,AC,min(1,b*2));L.t(B_[0],yy,tx,6,50,TX,'m',min(1,b*2))
    agent(g,B_[0],yb-74*(b1+b2)-62,.6,1,t);im=put(put(im,g,.5),L,.2);g=G();g.t(A_[0],A_[1]+415,'나',6,62,TX,'m');g.t(B_[0],B_[1]+415,'AI',6,62,TX,'m');word(g,540,718,'알아서 잘하겠지',6,100,u(t,324.95,.2),HI,k=pop(t,324.95));return put(im,g,.4)
def s_deal(n,t):
    im=bg(.5,.45);g=G();L=G()
    for i in range(8):
        keep=i in(1,6);X=78+(i%4)*236;Y=75+(i//4)*236;a=u(t,329.3+.05*i,.2);o=1 if keep else 1-.86*u(t,330.5+.1*((i*5)%8),.25);h_=u(t,331.2,.3) if keep else 0;g.rr(X,Y,X+216,Y+216,24,NV*(1-h_)+AC*h_,a*o);g.rr(X,Y,X+216,Y+216,24,SUB*(1-h_)+HI*h_,a*o*.9,3);person(g,X+108,Y+128,.95,TX,a*o,6)
    im=put(im,g,.5);word(L,540,655,'남는 역할은 딱 2개',6,112,u(t,331.5,.2),k=pop(t,331.5));return put(im,L,.4)
def s_vic(n,t):
    im=bg(.5,.4);g=G();L=G();agent(g,210,230,1.3,1,t);person(g,780,420,1.7,TX,1)
    for i in range(4):
        q=float(np.clip((t-334.2-i*.5)/.6,0,1))
        if q>0:X=lerp(330,780,q);Y=lerp(230,222-i*52,q)-70*sin(pi*q);g.rr(X-78,Y-22,X+78,Y+22,10,OR_);[g.l([(X-10,Y-10*s),(X+10,Y+10*s)],TX,5) for s in(-1,1)]
    im=put(im,g,.5);L.t(210,395,'AI',6,62,TX,'m');word(L,540,640,'희생양',7,136,u(t,334.5,.2),HI,k=pop(t,334.5));L.t(540,745,'AI가 잘못한 일을 책임진다',5,54,TX,'m',u(t,334.8,.25));return put(im,L,.4)
def s_chase(n,t):
    im=bg(.5,.4);g=G();L=G();agent(g,880,250,1.35,1,t*2);person(g,200,300,1.7,TX,1);sp=t-337.3
    for i in range(7):
        q=(sp*.95+i/7)%1
        if sp*.95+i/7>1 or i<2:X=lerp(745,375,q);Y=250+34*sin(i*2.1);b=min(1,8*q*(1-q));g.rr(X-27,Y-35,X+27,Y+35,7,NV,b);g.rr(X-27,Y-35,X+27,Y+35,7,HI,b,4);[g.l([(X-13,Y-14+j*14),(X+13,Y-14+j*14)],HI,3.4,b) for j in range(3)]
    for i in range(min(11,int(sp*2.2))):g.rr(345,520-i*19,440,533-i*19,4,OR_)
    im=put(im,g,.5);L.t(200,480,'나',6,62,TX,'m');L.t(880,440,'AI',6,62,TX,'m');word(L,540,640,'따라잡는 사람',7,126,u(t,339.9,.2),HI,k=pop(t,339.9));L.t(540,745,'AI가 끝낸 일을 급히 이해한다',5,54,TX,'m',u(t,340.3,.25));return put(im,L,.4)
# ───────── 4 효율
def s_curve(n,t):
    im=bg(.5,.45);X0,X1,T,Bt=90,990,300,750;xc=600;off=u(t,243.7,.5);g=G();[g.l([(X0,T+i*90),(X1,T+i*90)],LN,1.6,.35,cap=False) for i in range(6)];f=lambda v:Bt-12-430*(v**1.7);q=np.linspace(0,1,300);P=[(X0+v*(X1-X0),f(v)) for v in q];cut=(xc-X0)/(X1-X0);e=cut*float(ss((t-237.3)/3.4))**.8;A_=[p for p,v in zip(P,q) if v<=max(e,.012)]
    pa=skia.Path();pa.moveTo(X0,Bt);[pa.lineTo(float(a),float(b)) for a,b in A_];pa.lineTo(float(A_[-1][0]),Bt);pa.close();c=lambda a:skia.Color4f(*[v/255 for v in OR_],a).toColor();g.c.drawPath(pa,skia.Paint(AntiAlias=True,Shader=skia.GradientShader.MakeLinear([skia.Point(0,350),skia.Point(0,Bt)],[c(.5*(1-.55*off)),c(0)])));im=put(im,g,0);g=G();g.l(A_,OR_*(1-.4*off)+LN*.4*off,9);g.o(*A_[-1],30,OR_,.28);g.o(*A_[-1],13,TX);z=pop(t,241.3,.6)
    if z>0:g.l([(xc,Bt),(xc,Bt-(Bt-235)*z)],TX,3.4,.9,cap=False)
    B_=[p for p,v in zip(P,q) if v>cut];w=float(ss((t-243.3)/1.0))
    for i in range(0,int((len(B_)-1)*w),6):g.l(B_[i:i+3],SUB,4,.7*(1-.7*i/len(B_)))
    im=put(im,g,.6);g=G();d=1-.5*off;w1=g.tw('효율',6,120);w2=g.tw('생산성',6,120);X=540-(w1+w2+90)/2;word(g,X,125,'효율',6,120,u(t,237.4,.2)*d,al='l',k=pop(t,237.4));g.o(X+w1+45,132,9,OR_,u(t,238.,.2)*d);word(g,X+w1+90,125,'생산성',6,120,u(t,238.,.2)*d,al='l',k=pop(t,238.));word(g,xc+28,300,'2027',5,138,u(t,241.4,.2),HI,al='l',k=pop(t,241.4));return put(im,g,.4)
def s_ruler(n,t):
    im=bg(.5,.45);g=G();r_=float(ss((t-250.3)/.5))-float(ss((t-251.0)/.6));end=90+430*pop(t,247.35,1.0)+120*r_;s_=u(t,250.9,.4);gear(g,295,225,118,t*1.1,OR_,1);g.o(295,225,22,OR_);person(g,800,245,1.55,TX*(1-s_)+HI*s_,.55+.45*s_,8)
    for i in range(0,93):
        X=90+i*10
        if X>end:break
        L=70 if i%10==0 else 46 if i%5==0 else 28;g.l([(X,430),(X,430+L)],OR_ if i%10==0 else SUB,4 if i%10==0 else 2.4,1 if i%10==0 else .7)
    g.l([(90,430),(end,430)],OR_,6);im=put(im,g,.6);g=G();g.t(295,580,'기계',6,92,TX,'m');g.t(800,580,'사람',6,92,TX,'m',.55+.45*s_);b=u(t,250.4,.15);word(g,540,708,'기계를 재는 단위',6,104,u(t,247.5,.2)*(1-b),k=pop(t,247.5));word(g,540,708,'사람을 재는 자가 아니다',6,94,b,HI,k=pop(t,250.4));return put(im,g,.4)
# ───────── 5 엔진과 운전대
def s_book(n,t):
    im=bg(.5,.45);g=G();q=pop(t,4.7,.6);X,Y=540,415+(1-q)*50
    for i in range(6):g.l([(X+227+i*6,Y-325+i*6),(X+227+i*6,Y+330+i*3)],SUB,2,.8-.1*i)
    g.rr(X-230,Y-335,X+225,Y+335,12,NV,.97);g.rr(X-230,Y-335,X+225,Y+335,12,SUB,.9,3);g.l([(X-190,Y-333),(X-190,Y+333)],SUB,2,.6);g.l([(X-140,Y+135),(X-140+310*pop(t,5.0,.8),Y+135)],OR_,6);im=put(im,g,.25);g=G();g.t(X-144,Y-75,'서늘한',6,118,TX,'l');g.t(X-144,Y+55,'대화',6,118,TX,'l');return put(im,g,.45)
def s_eng(n,t):
    im=bg(.5,.45);g=G();a=pop(t,7.45,.6);gear(g,270,290-(1-a)*40,135,t*1.1,OR_,1);g.o(270,290-(1-a)*40,24,OR_);f=pop(t,9.2,.6);b=u(t,9.4,.25)
    if f>.03:g.l([(430,290),(430+180*f,290)],LN,3.4,.9)
    if b>0:wheel(g,805,290,185,.30*sin((t-9.4)*2.1),b,TX,pop(t,10.2,.5));q=(t*.7)%1;g.o(430+180*q,290,9,HI,b*min(1,6*q*(1-q)))
    im=put(im,g,.7);g=G();g.t(270,545,'AI',5,66,SUB,'m');word(g,270,665,'엔진',6,130,u(t,8.,.2),k=pop(t,8.));g.t(805,545,'사람',5,66,SUB,'m',b);word(g,805,665,'운전대',6,130,u(t,9.38,.2),HI,k=pop(t,9.38));return put(im,g,.4)
def s_gauge(n,t):
    im=bg(.5,.5);v=.10+.30*pop(t,13.0,1.4)+.54*float(ss((t-14.4)/1.4));v+=.008*sin(t*21)*float(np.clip((v-.3)*2,0,1));g=gauge(im,540,470,405,min(v,.97),1);im=put(im,g,.7);g=G();g.t(540,565,'운전대 없음',5,58,SUB,'m',u(t,12.0,.25));two(g,t,14.5,'벽에 박는 속도도','더 빨라진다',650,745,92,t1=14.85);return put(im,g,.4)
def s_par(n,t):
    im=bg(.5,.5);g=G();T0=[17.15]+[18.6+.2*i for i in range(9)];c=0;XY=[(540+(j-1)*330,330) for j in range(3)]+[(540+(j-1.5)*258,535) for j in range(4)]+[(540+(j-1)*330,740) for j in range(3)]
    for i,t0 in enumerate(T0):
        a=u(t,t0,.2)
        if a<=0:continue
        c+=1;X,Y=XY[i];v=.05+.86*float(ss((t-t0-.05)/.9))+.012*sin(t*19+i*2)*u(t,t0+.8,.3);gauge(None,X,Y+(1-pop(t,t0,.5))*36,108,v,a,False,g)
    im=put(im,g,.6);g=G();W1=g.tw('엔진',5,96);W2=g.tw(f'{c}개',6,132);X=540-(W1+W2+30)/2;g.t(X,122,'엔진',5,96,SUB);g.t(X+W1+30,114,f'{c}개',6,132,HI);return put(im,g,.4)
def s_wheel(n,t):
    im=bg(.5,.42);g=G();wheel(g,540,410,340,.24*sin((t-26.6)*1.3),u(t,26.4,.2),TX,pop(t,26.9,.6));im=put(im,g,.6);g=G();word(g,540,416,'?',6,190,u(t,27.9,.25),OR_,k=pop(t,27.9));return put(im,g,.8)
# ───────── 6 AI 10개
def s_ten(n,t):
    im=bg(.5,.5);g=G();r=R(4);c=0
    for i in range(10):
        t0=254.15+.13*i;a=u(t,t0,.2);r_=r.uniform(.5,1,3)
        if a<=0:continue
        c+=1;X=70+(i%2)*480;Y=196+(i//2)*116+(1-pop(t,t0,.4))*30;g.rr(X,Y,X+460,Y+100,16,NV,a);g.rr(X,Y,X+460,Y+100,16,SUB,.8*a,2.4);agent(g,X+62,Y+50,.34,a,t+i)
        for j in range(3):
            w=300*r_[j]*float(np.clip(((t*1.5+i*.31)%1.7)*3-j,0,1))
            if w>12:g.rr(X+125,Y+24+j*23,X+125+w,Y+34+j*23,5,HI if (i+j)%7==0 else SUB,.9*a)
    im=put(im,g,.45);g=G();W1=g.tw('AI',5,96);W2=g.tw(f'{c}개',6,124);X=540-(W1+W2+28)/2;g.t(X,112,'AI',5,96,SUB);g.t(X+W1+28,106,f'{c}개',6,124,HI);return put(im,g,.4)
def s_bub(n,t):
    im=bg(.5,.45);g=G();L=G();r=R(9)
    for i in range(7):   # 먼저 쏟아지는 작은 말풍선
        t0=258.95+.3*i;X=(190,820,520,880,210,640,330)[i];Y=(250,330,210,560,650,470,420)[i];b=u(t,t0,.2)*(1-.85*u(t,261.3,.3));g.rr(X-120,Y-42,X+120,Y+42,42,NV,b);g.rr(X-120,Y-42,X+120,Y+42,42,SUB,.8*b,2.4);rows(g,X-80,Y-7,160,1,1,SUB,b,i+2,13)
    for i,(tx,t0) in enumerate((('이건 이렇게 했습니다',261.4),('이건 어떻게 할까요?',262.8),('확인해 주세요',264.7))):
        a=u(t,t0,.2);y_=265+i*172+(1-pop(t,t0,.45))*40;agent(g,115,y_,.68,a,t);chip(L,205,y_,tx,72,a,1 if t<(262.8,264.7,999)[i] else 0,'l')
    im=put(im,g,.45);word(L,540,112,'쉬지 않고 말을 건다',6,96,u(t,259.0,.2),k=pop(t,259.));return put(im,L,.35)
def s_one(n,t):
    im=bg(.5,.6);g=G()
    for i in range(10):
        X=140+(i%5)*200;Y=115+(i//5)*155;P=bez((X,Y+66),(X,Y+150),(540+(X-540)*.2,370),(540+(X-540)*.06,425));b=pop(t,267.6+.05*i,.5);g.l(part(P,max(b,.02)),LN,2.6,.9*(b>0));p=P[int(((t*.9+i*.17)%1)*59)];g.o(*p,8,HI,1.*(b>.9))
    for i in range(10):agent(g,140+(i%5)*200,115+(i//5)*155,.58,1,t+i)
    person(g,540,555,1.35,OR_ if t>268.9 else TX,1,9);im=put(im,g,.55);g=G();word(g,540,715,'읽는 건 나 혼자',6,112,u(t,268.9,.2),HI,k=pop(t,268.9));return put(im,g,.4)
def s_att(n,t):
    im=bg(.5,.45);g=G();N=40;on=N-31*float(np.clip((t-272.0)/2.2,0,1))
    for i in range(N):X=100+i*(880/(N-1));q=float(np.clip(on-i,0,1));h_=lerp(60,125,q);g.l([(X,400-h_),(X,400+h_)],OR_*q+SUB*(1-q),lerp(5,12,q),lerp(.4,1,q))
    im=put(im,g,.6);g=G();word(g,540,150,'주의력',6,140,1,k=pop(t,271.36));word(g,540,665,'쓸수록 닳는다',6,112,u(t,271.8,.2),HI,k=pop(t,271.8));return put(im,g,.4)
def s_long(n,t):
    im=bg(.5,.45);g=G();X0,X1,y0,y1=130,950,55,775;g.rr(X0,y0,X1,y1,20,NV,.9);g.rr(X0,y0,X1,y1,20,SUB,.8,3);g.c.save();g.c.clipRect(skia.Rect.MakeLTRB(X0,y0+14,X1,y1-14));s_=min(max(t-277.4,0),3.4)*230+max(t-280.8,0)*26;rows(g,X0+55,y0+60-s_,710,44,50,SUB,.95*(1-.66*float(ss((t-279.9)/1.4))),77,15);g.c.restore();im=put(im,g,.2);g=G();g2=u(t,278.5,.2)*(1-u(t,281.7,.2));q=pop(t,281.85,.45);q2=pop(t,283.1,.45);word(g,540,420,'안 읽힌다',6,140,u(t,280.0,.25)*(1-u(t,281.75,.15)) if 0 else 0);chip(g,540,420-q2*105+(1-q)*50,'다시 이야기해봐',86,u(t,281.85,.2),1,'m');chip(g,540,530+(1-q2)*50,'더 쉽게 이야기해봐',86,u(t,283.1,.2),1,'m');return put(im,g,.4)
# ───────── 7 세대
def hd(g,no,t,t0,y_=118):
    a=u(t,t0,.2);w1=g.tw(no,6,124);w2=g.tw('세대',6,84);X=540-(w1+w2+8)/2;g.t(X,y_,no,6,124,OR_,a=a);g.t(X+w1+8,y_+12,'세대',6,84,TX,a=a)
def s_ax(n,t):
    im=bg(.5,.45);g=G();L=G();Y=430;g.l([(70,Y),(70+940*pop(t,106.2,.8),Y)],LN,4);g.l([(70,Y),(70+810*pop(t,106.3,1.0),Y)],OR_,8)
    for i,X in enumerate((200,540,880)):
        a=u(t,106.3+.25*i,.2);on=i==2;c=TX if on else SUB;g.o(X,Y,22,B,a);g.o(X,Y,22,OR_,a,6);person(g,X-84,Y-170,.78,c,a,6);(person(g,X+72,Y-170,.78,c,a,6) if i==0 else pc(g,X+68,Y-170,.56,c,a,5) if i==1 else agent(g,X+78,Y-180,.72,a,t));L.t(X,Y+95,f'{i+1}세대',6,84,TX if on else SUB,'m',a)
    g.o(880,Y,42+6*sin(t*4),OR_,u(t,106.9,.2),4);im=put(im,g,.55);word(L,540,690,'지금은 3세대',6,124,u(t,106.4,.2),HI,k=pop(t,106.4));return put(im,L,.4)
def s_g1(n,t):
    im=bg(.5,.45);g=G();person(g,210,365,1.75,TX,1,8);person(g,870,365,1.75,TX,u(t,109.5,.25),8)
    if t>110.2:flow(g,LIN(380,700,320),t,1);flow(g,LIN(380,700,375),t,u(t,111.3,.3),True)
    b=pop(t,114.9,.5);ab=u(t,114.9,.2)
    if ab>0:
        X,Y=445,535+(1-b)*30;d=np.array([.62,-.78])*1.15;e=np.array([.78,.62])*1.15;p=lambda s_,v:(X+d[0]*s_+e[0]*v,Y+d[1]*s_+e[1]*v);g.l([p(-62,0),p(-34,-13),p(66,-13),p(66,13),p(-34,13),p(-62,0)],HI,6,ab);g.l([p(-34,-13),p(-34,13)],HI,4,ab);g.l([p(44,-13),p(44,13)],HI,4,ab)
    b=pop(t,115.5,.5);ab=u(t,115.5,.2)
    if ab>0:X,Y=620,535+(1-b)*30;g.rr(X-56,Y-72,X+56,Y+72,10,HI,ab,6);g.l([(X-30,Y-72),(X-30,Y+72)],HI,4,ab);[g.l([(X-10,Y-34+i*29),(X+36-(i==2)*16,Y-34+i*29)],HI,4,ab*u(t,116.6+.25*i,.2)) for i in range(4)]
    im=put(im,g,.55);g=G();hd(g,'1',t,108.9);word(g,540,700,'Human to Human',6,98,u(t,109.9,.2),k=pop(t,109.9));return put(im,g,.4)
def s_g2(n,t):
    im=bg(.5,.45);g=G();person(g,185,410,1.6,TX,1,8);X,Y=760,400;pc(g,X,Y,1.72,TX,u(t,121.0,.25),8)
    if t>121.5:flow(g,LIN(340,495,345),t,1,n=3);flow(g,LIN(340,495,400),t,u(t,127.7,.3),True,n=3)
    c=1-u(t,126.85,.25)
    for i in range(5):
        for j in range(4):
            q=u(t,125.0+.07*(i*4+j),.12)*c
            if q>0:g.rr(X-178+j*91,Y-128+i*40,X-178+j*91+[68,52,62,44][(i+j)%4],Y-113+i*40,7,HI if j==0 else SUB,q)
    for i,v in enumerate((60,105,85,150,130,200)):
        q=pop(t,126.95+.08*i,.5)
        if q>0:g.rr(X-166+i*57,Y+76-v*.86*q,X-130+i*57,Y+78,6,OR_ if i==5 else SUB)
    if t>122.2:px,py=X+60+80*sin(t*1.3),Y+20+50*cos(t*1.7);g.poly([(px+a*1.6,py+b*1.6) for a,b in((0,0),(0,46),(11,36),(20,55),(28,51),(19,33),(34,32))],TX,u(t,122.2,.2))
    im=put(im,g,.5);g=G();hd(g,'2',t,121.2);word(g,540,700,'Human to PC',6,98,u(t,122.25,.2),k=pop(t,122.25));return put(im,g,.4)
def s_g3(n,t):
    im=bg(.5,.45);g=G();person(g,195,400,1.7,TX,1,8);agent(g,850,385,1.5,u(t,132.5,.25),t);g.l(part(LIN(350,690,350),pop(t,133.5,.6)),LN,3,.9);im=put(im,g,.6);g=G();a=u(t,136.5,.2)*(1-u(t,138.2,.2));chip(g,lerp(430,620,float(ss((t-137.2)/.9))),350,'목표',66,a,1,'m')
    for i,t0 in enumerate((138.0,138.5,139.0)):g.arc(850,385,182,-90+i*120+6,108*pop(t,t0,.5),OR_,11,u(t,t0,.1),True)
    chip(g,lerp(620,450,pop(t,139.2,.7)),440,'결과',66,u(t,139.2,.2),0,'m');im=put(im,g,.45);g=G();hd(g,'3',t,132.26);word(g,540,700,'Human to Agents',6,98,u(t,133.8,.2),k=pop(t,133.8));return put(im,g,.4)
NX=[(540,350),(190,215),(890,215),(190,490),(890,490),(540,125),(540,570)]
def s_g4(n,t):
    im=bg(.5,.4);g=G();E_=[(0,1),(0,2),(0,3),(0,4),(0,5),(0,6),(1,5),(5,2),(1,3),(2,4),(3,6),(6,4)];T=[140.6+.13*i for i in range(7)]
    for i,(a_,b_) in enumerate(E_):
        t0=max(T[a_],T[b_])+.1
        if t>t0:p,q=np.array(NX[a_],float),np.array(NX[b_],float);d=(q-p)/np.hypot(*(q-p));p,q=p+d*88,q-d*88;flow(g,[tuple(p+(q-p)*v) for v in np.linspace(0,1,60)],t+i*.37,u(t,t0,.3),i%2==1,2,HI,.6)
    for i,(X,Y) in enumerate(NX):agent(g,X,Y,.88 if i==0 else .70,u(t,T[i],.2),t*(1 if i%2 else -1))
    im=put(im,g,.55);g=G();word(g,540,715,'Agents to Agents',6,98,u(t,141.4,.2),HI,k=pop(t,141.4));return put(im,g,.4)
# ───────── 8 요약
def s_three(n,t):
    im=bg(.5,.45);g=G();d=1-.5*u(t,355.9,.3)
    for i,w in enumerate((760,860,600)):q=pop(t,353.55+i*.25,.45);g.rr(110,205+i*56,110+max(w*q,1),229+i*56,12,TX,d*(q>0))
    ta=u(t,355.7,.25);sq(g,330,700,1.35,.5-.5*cos((t-355.7)*3.4),SUB*.5+TX*.5,ta) if ta>0 else None
    if ta>0:g.l([(150,710),(930,710)],LN,3,ta)
    im=put(im,g,.5);g=G();g.t(110,120,'AI 세 줄 요약',6,104,TX,a=u(t,353.6,.15)*(.5+.5*d));word(g,700,520,'트레이너가',6,92,u(t,356.1,.2),k=pop(t,356.1));word(g,700,625,'대신 든 무게',6,92,u(t,356.5,.2),HI,k=pop(t,356.5));return put(im,g,.4)
def s_page(n,t):
    im=bg(.5,.45);g=G();X0,X1,y0,y1=90,800,55,425;g.rr(X0,y0,X1,y1,16,NV,.95);g.rr(X0,y0,X1,y1,16,SUB,.9,3);c=1+(t-361.5)*.42;i=int(c);f=c-i;rows(g,X0+55,y0+52,590,6,50,SUB,.95,33,15,lambda j:1 if j<=c else .4);yy=y0+59+i*50;g.rr(X0+40,yy-22,X0+40+615*max(f,.03),yy+22,8,OR_,.5);X,Y=880,170;g.o(X,Y,125,B);g.o(X,Y,125,TX,1,7);[g.l([(X+104*cos(q*pi/6),Y+104*sin(q*pi/6)),(X+115*cos(q*pi/6),Y+115*sin(q*pi/6))],SUB,5) for q in range(12)];m=(t-361)*5.2;g.l([(X,Y),(X+90*cos(m-pi/2),Y+90*sin(m-pi/2))],HI,7);g.l([(X,Y),(X+58*cos(m/12-pi/2),Y+58*sin(m/12-pi/2))],TX,9);im=put(im,g,.3);g=G()
    chip(g,540,508,'하루 한 장도 벅차다',74,u(t,364.2,.2),0,'m',pop(t,364.2));chip(g,540,658,'힘든 게 정상이다',80,u(t,366.5,.2),1,'m',pop(t,366.5));return put(im,g,.4)
def s_fiber(n,t):
    im=bg(.5,.45);g=G();q=np.linspace(0,1,120);br=float(ss((t-370.7)/.35));am=85*min(1,(t-369.2)*1.4);d=1-.5*u(t,371.9,.4);Y0=170
    if br<=0:g.l([(90+900*v,Y0+am*sin(v*pi*3)*sin((t-369.3)*7)) for v in q],SUB,11)
    else:
        for s,rng in((-1,q[:56]),(1,q[64:])):g.l([(90+900*v+s*26*br,Y0+60*sin(v*9)*abs(v-.5)*1.6+s*20*br) for v in rng],SUB,11,d)
        for k in range(9):th=k*.7+.2;g.l([(540+36*cos(th),Y0+36*sin(th)),(540+(36+(26+k%3*16)*br)*cos(th),Y0+(36+(26+k%3*16)*br)*sin(th))],HI,6,br*d)
    m=u(t,371.7,.25);kk=.2+.27*pop(t,372.5,.5)+.27*pop(t,373.1,.5)+.26*pop(t,373.8,.5);h1=sum(math.exp(-((t-z)/.10)**2) for z in(374.9,375.5,376.1))
    if m>0:muscle(g,540,505,920,120,kk*(1-.16*h1),m,130,t=t)
    im=put(im,g,.6);g=G();w=g.tw('철사',6,80)+g.tw('구부리면 끊어진다',5,60)+34;X=540-w/2;g.t(X,318,'철사',6,80,TX,a=d);g.t(X+g.tw('철사',6,80)+34,321,'구부리면 끊어진다',5,60,SUB,a=u(t,370.4,.2)*d);word(g,540,712,'근육은 쓸수록 강해진다',6,96,u(t,371.9,.2),HI,k=pop(t,371.9));return put(im,g,.4)
# ───────── 9 사람이 정할 일
def s_hund(n,t):
    im=bg(.5,.45);g=G();L=G();H1,H2=(2,2),(9,4);pos=lambda c:(40+c[0]*84.0+36,62+c[1]*66+23);A_,B_=pos(H1),pos(H2);q=float(ss((t-649.0)/.6));lk=u(t,648.1,.25);lx,ly=lerp(A_[0],B_[0],q),lerp(A_[1],B_[1],q);dm=1-.55*u(t,646.6,.4)
    for j in range(11):
        for i in range(12):
            X,Y=40+i*84.0,62+j*66;dd=math.hypot(X-540,Y-400);a=u(t,644.5+dd/420+.2*((i*7+j*13)%5)/5,.2)
            if a<=0 or (i,j) in(H1,H2):continue
            b=min(1,dm+lk*max(0,1-math.hypot(X+36-lx,Y+23-ly)/190));g.rr(X,Y,X+72,Y+50,8,NV,a*b);g.rr(X,Y,X+72,Y+50,8,SUB,.8*a*b,2.2);g.l([(X+13,Y+17),(X+56-(i+j)%3*8,Y+17)],SUB,4.4,a*b);g.l([(X+13,Y+32),(X+44+(i*j)%3*5,Y+32)],SUB,4.4,a*b*.7)
    for c,t0 in((H1,648.2),(H2,649.5)):X,Y=pos(c);a=u(t,t0,.2);P=[(X-36,Y-23),(X+36,Y-23),(X+36,Y+27),(X-36,Y+27),(X-36,Y-23)];dash(g,[tuple(np.array(P[s_])*(1-v)+np.array(P[s_+1])*v) for s_ in range(4) for v in np.linspace(0,1,14)],HI,5,a,2,1)
    g.o(lx,ly,105,OR_,lk,10);g.l([(lx+75,ly+75),(lx+145,ly+145)],OR_,20,lk);im=put(im,g,.4)
    a=u(t,644.9,.2)*(1-u(t,648.0,.2));b=u(t,649.6,.2)
    def box(w,y0_,y1_,a,c):
        if a>0:L.rr(540-w/2,y0_,540+w/2,y1_,24,B,.95*a);L.rr(540-w/2,y0_,540+w/2,y1_,24,c,a,4)
    box(700,320,500,a,SUB);word(L,540,410,'답은 수백 개',6,124,a,k=pop(t,644.9))
    yb=330 if 0 else 560;box(900,yb-20,yb+205,b,OR_);word(L,540,yb+38,'빠진 것을 찾는 일은',6,84,b,k=pop(t,649.6));word(L,540,yb+140,'사람만 할 수 있다',6,98,b,HI,k=pop(t,649.75));return put(im,L,.4)
def s_fast(n,t):
    im=bg(.5,.6);g=G();S=(540,560);g.o(*S,22,TX)
    for i,E_ in enumerate(((110,420),(200,170),(430,95),(690,95),(890,180),(980,430))):
        Q=[tuple(np.array(S,float)*(1-v)+np.array(E_)*v) for v in np.linspace(0,1,80)];e=float(ss((t-653.4-.10*i)/.45));g.l(part(Q,max(e,.02)),SUB,4,.8)
        for j in range(3):p=(t*1.7+j/3+i*.13)%1;k_=int(p*79);m=max(0,k_-11);g.l(Q[m:k_+1] if k_>m else Q[:2],HI,13,e*min(1,6*p*(1-p)))
        g.o(*E_,20,TX,e)
    im=put(im,g,.6);g=G();word(g,540,700,'AI는 더 빨리 데려다준다',6,94,u(t,654.3,.2),k=pop(t,654.3));return put(im,g,.4)
def s_route(n,t):
    im=bg(.5,.5);P=lambda v:(140+760*v+70*sin(v*6.5),720-560*v+50*sin(v*7.2));g=G();q=np.linspace(0,1,160);dash(g,[P(v) for v in q],SUB,3.4,.5,2,2);e=.30*float(ss((t-657.3)/.9))+.32*float(ss((t-659.0)/1.0))+.38*float(ss((t-661.6)/1.6))
    for i in range(159):
        if q[i]<e:g.l([P(q[i]),P(q[i+1])],AC*(1-q[i])+HI*q[i],13)
    g.o(*P(0),22,TX);p=(t*.7)%1;a=u(t,662.9,.2);g.o(*P(1),24,HI,a);g.o(*P(1),30+50*p,OR_,a*(1-p),5);W3=((.30,'어디로',(185,40),657.8),(.62,'왜',(125,60),659.2),(1,'어떻게 함께',(-150,-5),662.9));[g.o(*P(v),19,TX,u(t,t0,.2)) for v,_,_,t0 in W3[:2]];im=put(im,g,.55);g=G()
    for v,tx,(dx,dy),t0 in W3:
        X,Y=P(v);a=u(t,t0,.2)
        if v==1:X,Y,dx,dy=400,140,0,0
        if a>0:word(g,X+dx,Y+dy,tx,6,120,a,HI if v==1 else TX,k=pop(t,t0))
    return put(im,g,.35)
def s_drive(n,t):
    im=bg(.5,.35);g=G();vx,vy=540+22*sin((t-669)*.9),385
    for s in(-1,1):g.l([(vx+s*5,vy),(540+s*700,1060)],SUB,4,.85)
    for k in range(10):q=((k+t*2.2)%10)/10;a=.02+q**2.1*.98;b=a+.028+a*.10;w=1.5+a*13;c=lambda v:vx+(540-vx)*v;g.poly([(c(a)-w*a-1,vy+700*a),(c(a)+w*a+1,vy+700*a),(c(b)+w*b+1,vy+700*b),(c(b)-w*b-1,vy+700*b)],HI,.95*min(1,q*6))
    g.l([(0,vy),(W,vy)],LN,2,.7);im=put(im,g,.5);gr=pop(t,675.5,.6);an=5*sin((t-669)*.9);cx,cy,r=540,880,370;g=G();g.c.save();g.c.rotate(an,cx,cy);g.arc(cx,cy,r,0,360,h('0D131E'),58);[g.arc(cx,cy,r+k,0,360,TX*.8,3.4,.95) for k in(-28,28)]
    if gr>0:[g.arc(cx,cy,r,c-15*gr,30*gr,OR_,56,gr,False) for c in(-134,-46)]
    for s in(-1,1):g.poly([(cx+s*345,cy-80),(cx+s*110,cy-110),(cx+s*110,cy-30),(cx+s*345,cy-20)],h('121A28'));g.l([(cx+s*340,cy-80),(cx+s*122,cy-108)],SUB,3,.8)
    g.o(cx,cy-35,130,h('121A28'));g.o(cx,cy-35,130,SUB,.8,3);g.c.restore();im=put(im,g,.4);g=G();o=1-u(t,675.3,.2)
    for i,(tx,t0) in enumerate((('방향을 정하고',669.4),('이유를 설명하고',670.6),('함께 나아간다',672.1))):word(g,540,105+i*108,tx,6,92,o*u(t,t0,.2),HI if i==2 else TX,k=pop(t,t0))
    a=u(t,675.45,.2);word(g,540,130,'사람이 잡아야 할',6,104,a,k=pop(t,675.45));word(g,540,275,'운전대',7,160,a,HI,k=pop(t,675.6));return put(im,g,.4)

CUTS={1:[(0,NEAR),(288.12,FAR),(290.46,s_gym),(297.17,NEAR),(299.30,s_clap),(302.85,s_month),(308.81,FAR),(311.10,s_hand)],
2:[(0,NEAR),(36.45,FAR),(38.0,s_cards),(47.84,NEAR),(49.92,s_say),(57.60,FAR),(60.14,s_name),(65.40,NEAR)],
3:[(0,NEAR),(323.24,s_scale),(327.42,FAR),(329.25,s_deal),(334.08,s_vic),(337.34,s_chase),(343.43,NEAR)],
4:[(0,NEAR),(237.38,s_curve),(245.29,FAR),(247.29,s_ruler)],
5:[(0,NEAR),(1.25,FAR),(2.59,NEAR),(4.67,s_book),(7.42,s_eng),(11.80,s_gauge),(17.31,s_par),(22.86,FAR),(24.86,NEAR),(26.44,s_wheel)],
6:[(0,NEAR),(254.09,s_ten),(257.68,FAR),(258.88,s_bub),(267.06,s_one),(271.36,s_att),(274.23,FAR),(275.99,NEAR),(277.24,s_long)],
7:[(0,NEAR),(104.23,FAR),(106.15,s_ax),(108.90,s_g1),(118.08,NEAR),(119.87,FAR),(121.0,s_g2),(128.92,NEAR),(131.47,FAR),(132.26,s_g3),(140.56,s_g4)],
8:[(0,NEAR),(353.5,s_three),(359.07,FAR),(361.44,s_page),(369.15,s_fiber)],
9:[(0,NEAR),(644.45,s_hund),(652.24,FAR),(653.35,s_fast),(656.99,s_route),(665.79,NEAR),(667.04,FAR),(669.3,s_drive)]}

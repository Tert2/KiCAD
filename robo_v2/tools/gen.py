import re,os,math,uuid,sys,json,copy
T='/tmp/claude-1000/s/582444929910/scratchpad'; OUT=T+'/out'
THREE='--three' in sys.argv
SRC=os.environ.get('SRC','/home/terraria/github_data/KiCAD/robo/robo.kicad_sch')
class Q(str):pass
def parse(s):
    st=[[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)',s):
        if m[2]=='(':st.append([])
        elif m[2]==')':x=st.pop();st[-1].append(x)
        else:st[-1].append(Q(m[1]) if m[1] is not None else m[3])
    return st[0][0]
def ser(x,d=0):
    if isinstance(x,Q):return '"%s"'%x
    if isinstance(x,str):return x
    if not any(isinstance(y,list) for y in x):return '('+' '.join(ser(y) for y in x)+')'
    i=0
    while i<len(x) and not isinstance(x[i],list):i+=1
    return '('+' '.join(ser(y) for y in x[:i])+''.join('\n'+'\t'*(d+1)+ser(y,d+1) for y in x[i:])+'\n'+'\t'*d+')'
g=lambda x,k:[y for y in x if isinstance(y,list) and y and y[0]==k]
K='/usr/share/kicad/symbols/'; Y=os.path.expanduser('~/.local/share/kicad/10.0/symbols/Yamaha.kicad_sym')
_c={}
def lib(l):
    if l not in _c:
        p=Y if l=='Yamaha' else K+l+'.kicad_sym'
        _c[l]={s[1]:s for s in g(parse(open(p).read()),'symbol')}
    return _c[l]
def flat(s,d,new):
    e=g(s,'extends')
    if e:
        b=copy.deepcopy(d[e[0][1]]); old=b[1]
        mine={p[1]:p for p in g(s,'property')}
        b=[mine.pop(p[1]) if isinstance(p,list) and p[0]=='property' and p[1] in mine else p for p in b]
    else:b=copy.deepcopy(s); old=b[1]
    for u in g(b,'symbol'):u[1]=Q(new+u[1][len(old):])
    b[1]=Q(new);return b
def setp(s,k,v):
    for p in g(s,'property'):
        if p[1]==k:p[2]=Q(v)
def get(lid):
    l,n=lid.split(':',1)
    if l=='robo':
        src,val,fp,ds={'TLV9001TIDCK':(('Amplifier_Operational','MCP6001-OT'),'TLV9001TIDCKR','Package_TO_SOT_SMD:SOT-353_SC-70-5','https://www.ti.com/lit/ds/symlink/tlv9001.pdf'),
          'TC78H653L':(('Yamaha','TC78H653'),'TC78H653FTG','Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias','https://toshiba.semicon-storage.com/info/TC78H653FTG_datasheet_en_20190404.pdf'),
          'LMR51610Y':(('Regulator_Switching','LMR50410'),'LMR51610YDBVR','Package_TO_SOT_SMD:SOT-23-6','https://www.ti.com/lit/ds/symlink/lmr51610.pdf')}[n]
        d=lib(src[0]);s=flat(d[src[1]],d,n)
        if n=='TC78H653L':
            for u in g(s,'symbol'):
                for p in g(u,'pin'):
                    if g(p,'name')[0][1].startswith('OUT'):p[1]='passive'   # Large mode: OUT1+OUT2, OUT3+OUT4 are paralleled
            return s
        setp(s,'Value',n);setp(s,'Footprint',fp);setp(s,'Datasheet',ds);setp(s,'Description','pin numbers checked against TI datasheet');return s
    d=lib(l);return flat(d[n],d,n)
def pins(s):
    r=[]
    for u in g(s,'symbol'):
        a,b=u[1].rsplit('_',2)[1:]
        if a in'01' and b in'01':
            for p in g(u,'pin'):
                at=g(p,'at')[0];r.append((g(p,'number')[0][1],g(p,'name')[0][1],float(at[1]),float(at[2]),int(float(at[3]))))
    return r
LIB={};PIN={}
def use(lid):
    if lid not in LIB:
        s=get(lid);PIN[lid]=pins(s);s[1]=Q(lid);LIB[lid]=s
    return PIN[lid]
old=parse(open(SRC).read())
ROOT=g(old,'uuid')[0][1]; OLDU={}
for s in g(old,'symbol'):
    OLDU[next(p[2] for p in g(s,'property') if p[1]=='Reference'),g(s,'lib_id')[0][1]]=g(s,'uuid')[0][1]
NS=uuid.UUID('5b1c0e0e-7d0c-4b7e-9a1e-0f0f0f0f1616');cnt=[0]
def uid(k=None):
    cnt[0]+=1;return Q(uuid.uuid5(NS,k or str(cnt[0])))
body=[];SPEC={};npwr=[0];BOM=[]
f=lambda v:('%.4f'%v).rstrip('0').rstrip('.') if v else '0'
def eff(just=None,size=1.27):
    e=['effects',['font',['size',str(size),str(size)]]]
    if just:e.append(['justify']+just.split())
    return e
def prop(k,v,x,y,a=0,just=None,hide=False):
    p=['property',Q(k),Q(v),['at',f(x),f(y),str(a)]]
    if hide:p.append(['hide','yes'])
    return p+[eff(just)]
def wire(x1,y1,x2,y2):body.append(['wire',['pts',['xy',f(x1),f(y1)],['xy',f(x2),f(y2)]],['stroke',['width','0'],['type','default']],['uuid',uid()]])
def inst(lid,ref,val,fp,x,y,props,dnp=False,bom=True,ds='~'):
    u=OLDU.get((ref,lid)) or uid('sym'+ref)
    body.append(['symbol',['lib_id',Q(lid)],['at',f(x),f(y),str(props.get('rot',0))],['unit','1'],['exclude_from_sim','no'],['in_bom','yes' if bom else 'no'],['on_board','yes'],['dnp','yes' if dnp else 'no'],['uuid',Q(u)],
      *props['p'],prop('Footprint',fp,x,y,hide=True),prop('Datasheet',ds,x,y,hide=True),
      *[['pin',Q(n),['uuid',uid()]] for n in dict.fromkeys(p[0] for p in PIN[lid])],
      ['instances',['project',Q('robo'),['path',Q('/'+ROOT),['reference',Q(ref)],['unit','1']]]]])
PWR={'GND':('power:GND',0),'+3V3':('power:+3V3',1),'VBUS':('power:VBUS',1),'+BATT':('power:+BATT',1),'VMOT':('power:VCC',1),'VSYS':('power:VCC',1)}
def power(net,x,y,d):
    lid,up=PWR[net];use(lid);npwr[0]+=1
    rot={(0,1):0,(1,0):90,(0,-1):180,(-1,0):270}[d] if not up else {(0,-1):0,(-1,0):90,(0,1):180,(1,0):270}[d]
    k=3.4;just={(1,0):'left',(-1,0):'right'}.get(d);vx,vy=x+d[0]*k,y+d[1]*(k+.4)
    j=just
    if rot==90:j={'left':'right','right':'left'}[just]
    inst(lid,'#PWR%03d'%npwr[0],net,'',x,y,{'rot':rot,'p':[prop('Reference','#PWR%03d'%npwr[0],x,y,hide=True),prop('Value',net,vx,vy,90 if rot in(90,270) else 0,j)]})
def label(net,x,y,d,flat=False):
    a,j={(1,0):(0,'left bottom'),(-1,0):(180,'right bottom'),(0,-1):(90,'left bottom'),(0,1):(270,'right bottom')}[d]
    if flat:a,j=0,'left bottom'
    body.append(['label',Q(net),['at',f(x),f(y),str(a)],eff(j),['uuid',uid()]])
def end(net,x,y,d,flat=False):
    (power(net,x,y,d) if net in PWR else label(net,x,y,d,flat))
def part(lid,ref,val,fp,x,y,nets,stub=2.54,dnp=False,small=False,ds='~',vpos=None,stubs={}):
    ps=use(lid);seen=set();spec={}
    xs=[p[2] for p in ps];ys=[p[3] for p in ps]
    if small:pr=[prop('Reference',ref,x+1.9,y-1,0,'left'),prop('Value',val,x+1.9,y+1,0,'left')]
    else:
        vx,vy=vpos or (x+min(xs)+2.54,y-max(ys)-3.5);pr=[prop('Reference',ref,vx,vy-2.2,0,'left'),prop('Value',val,vx,vy,0,'left')]
    inst(lid,ref,val,fp,x,y,{'p':pr},dnp,ds=ds);BOM.append((ref,val,fp,dnp))
    for num,name,px,py,a in ps:
        assert num in nets,(ref,num,name)
        n=nets[num];spec[num]=n;X,Yy=x+px,y-py
        if (px,py) in seen:continue
        seen.add((px,py))
        d=(-round(math.cos(math.radians(a))),round(math.sin(math.radians(a))))
        if n is None:
            body.append(['no_connect',['at',f(X),f(Yy)],['uuid',uid()]]);continue
        st=stub if n not in PWR or not small else 0
        if small and n not in PWR:st=2.54
        st=stubs.get(num,st)
        if st:wire(X,Yy,X+d[0]*st,Yy+d[1]*st)
        end(n,X+d[0]*st,Yy+d[1]*st,d,flat=small)
    assert set(nets)<=set(p[0] for p in ps),(ref,set(nets)-set(p[0] for p in ps))
    SPEC[ref]=spec
def text(t,x,y,size=1.27):body.append(['text',Q(t.replace('\n','\\n')),['exclude_from_sim','no'],['at',f(x),f(y),'0'],eff('left top',size=size),['uuid',uid()]])
def box(t,x1,y1,x2,y2,note=''):
    body.append(['rectangle',['start',f(x1),f(y1)],['end',f(x2),f(y2)],['stroke',['width','0.2'],['type','dash']],['fill',['type','none']],['uuid',uid()]])
    text(t,x1+1.5,y1+1.2,2)
    if note:text(note,x1+1.5,y1+5)
R1='Yamaha:R1005';C05='Yamaha:1005';C16='Yamaha:C1608'
def row(x,y,items,dx=15.24):
    for i,it in enumerate(items):
        if it is None:continue
        ref,val,a,b=it[:4];o=it[4] if len(it)>4 else {}
        k=ref[0]
        if k=='R':l,fp='Device:R_Small',R1
        elif o.get('pol'):l,fp='Device:C_Polarized_Small',o['fp']
        else:l,fp='Device:C_Small',o.get('fp',C05)
        part(l,ref,val,o.get('fp',fp),x+dx*i,y,{'1':a,'2':b},small=True,dnp=o.get('dnp',False))
G='GND'
# 3輪: 左前 FL, 右前 FR, 後 R
MOT=['FL','FR','R'] if THREE else ['M1','M2','M3','M4']
IN34=os.environ.get('IN34','GND')
def build():
    c16={'fp':C16}
    box('USB-C / USB PD 9V request',12,12,142,100,'CH221K asks a PD charger for 9V (R9=20k). With a 5V-only port the ESP32 runs, but the battery is not charged.')
    u={n:None for n,*_ in use('Connector:USB_C_Receptacle_USB2.0_16P')}
    for n in u:
        if n in('A4','A9','B4','B9'):u[n]='VBUS'
        elif n in('A1','A12','B1','B12','SH','S1'):u[n]=G
    u.update({'A5':'CC1','B5':'CC2','A6':'USB_D+','B6':'USB_D+','A7':'USB_D-','B7':'USB_D-'})
    part('Connector:USB_C_Receptacle_USB2.0_16P','J10','USB_C_Receptacle_USB2.0_16P','Yamaha:USB_C_Receptacle_GCT_USB4110',33.02,50.8,u,vpos=(20.32,27.5))
    part('Yamaha:CH221K','U5','CH221K','Package_TO_SOT_SMD:SOT-23-6',88.9,36.83,{'1':'PD_VDD','2':G,'3':None,'4':'CC1','5':'CC2','6':'PD_CFG'},ds='https://akizukidenshi.com/goodsaffix/CH224.pdf')
    row(71.12,62.23,[('R1','5k1','CC1',G),('R2','5k1','CC2',G),('R8','1k','VBUS','PD_VDD'),('R9','20k 1%','PD_VDD','PD_CFG')])
    row(71.12,86.36,[('C20','1u/16V','PD_VDD',G,c16),('C21','10u/25V','VBUS',G,c16),('C22','0.1u/50V','VBUS',G),('R10','100k','VBUS','VBUS_SNS'),('R11','33k','VBUS_SNS',G)])
    box('NiMH 4-cell charger',146,12,272,100,'250mA, 10h timer, 4 cells. Thermistor (10k NTC) at J6 is required: no charge when open.')
    part('Yamaha:BQ25172','U6','BQ25172DSGR','Package_SON:Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm_ThermalVias',187.96,38.1,{'1':'VBUS','2':'CHG_ISET','3':'CHG_TS','4':G,'5':'CHG_STAT','6':'CHG_TMR','7':'CHG_VSET','8':'+BATT','9':G},stubs={'1':12.7,'8':12.7},ds='https://www.ti.com/lit/ds/symlink/bq25172.pdf')
    part('Connector:Conn_01x02_Pin','J6','NTC 10k (NCP15XH103)','Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal',236.22,38.1,{'1':'CHG_TS','2':G})
    row(152.4,64.77,[('R12','1k2 1%','CHG_ISET',G),('R13','18k 1%','CHG_TMR',G),('R14','11k 1%','CHG_VSET',G),('C23','1u/25V','VBUS',G,c16),('C24','10u/16V','+BATT',G,c16),('R15','10k','+3V3','CHG_STAT'),('R16','1k','+3V3','CHG_LED')])
    part('Device:LED_Small','D5','Red (CHG)','Yamaha:D1005',246.38,88.9,{'1':'CHG_STAT','2':'CHG_LED'})
    box('Battery, main switch, diode OR',276,12,408,100,'Motors: battery direct (no diode). Logic: VBUS or battery through CUHS20S30.')
    part('Connector:Conn_01x02_Pin','J5','BATT 4x eneloop','Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal',287.02,38.1,{'1':'BATT_IN','2':G})
    part('Device:Fuse_Small','F1','5A fuse','Fuse:Fuse_1206_3216Metric',320.04,38.1,{'1':'BATT_IN','2':'+BATT'},vpos=(317,34))
    part('Transistor_FET:AO3401A','Q1','SSM3J332R','Package_TO_SOT_SMD:SOT-23',353.06,38.1,{'1':'SW_GATE','2':'+BATT','3':'VMOT'},vpos=(358.5,38),ds='https://toshiba.semicon-storage.com/ap-en/semiconductor/product/mosfets/12v-300v-mosfets/detail.SSM3J332R.html')
    part('Switch:SW_SPDT','SW3','POWER','Yamaha:SS-22SSDP2',383.54,38.1,{'1':G,'2':'SW_ON','3':None},vpos=(378,28))
    row(284.48,64.77,[('R17','100k','+BATT','SW_GATE'),('C25','0.1u/50V','+BATT','SW_GATE'),('R18','10k','SW_GATE','SW_ON'),('C4','220u/50V','VMOT',G,{'pol':1,'fp':'Capacitor_SMD:CP_Elec_10x10.5'}),('C3','100uF 16V','VSYS',G,{'pol':1,'fp':'Capacitor_THT:CP_Radial_D6.3mm_P2.50mm'}),('R19','100k','VMOT','VBAT_SNS'),('R20','100k','VBAT_SNS',G),('C26','0.1u','VBAT_SNS',G)])
    part('Yamaha:CUHS20S30','D3','CUHS20S30','Yamaha:CUHS20F30H3F',299.72,88.9,{'1':'VSYS','2':'VBUS'})
    part('Yamaha:CUHS20S30','D4','CUHS20S30','Yamaha:CUHS20F30H3F',350.52,88.9,{'1':'VSYS','2':'VMOT'})
    box('3.3V 1A buck',12,104,142,160,'LMR51610Y: 1.1MHz, PFM. 0.8V x (1 + 75k/24k) = 3.30V')
    part('robo:LMR51610Y','U7','LMR51610YDBVR','Package_TO_SOT_SMD:SOT-23-6',35.56,128.27,{'1':'BUCK_CB','2':G,'3':'BUCK_FB','4':'VSYS','5':'VSYS','6':'BUCK_SW'},ds='https://www.ti.com/lit/ds/symlink/lmr51610.pdf')
    part('Device:L_Small','L1','8.2uH','Yamaha:CDPH4D19FNP220MC',71.12,124.46,{'1':'BUCK_SW','2':'+3V3'},small=True)
    row(86.36,124.46,[('C27','0.1u/50V','BUCK_CB','BUCK_SW'),('C28','10u/25V','VSYS',G,c16),('C29','0.1u/50V','VSYS',G)])
    row(71.12,147.32,[('C30','10u/16V','+3V3',G,c16),('C31','10u/16V','+3V3',G,c16),('R21','75k 1%','+3V3','BUCK_FB'),('R22','24k 1%','BUCK_FB',G)])
    box('ESP32-C3 (main)',12,164,142,300)
    e={n:None for n,*_ in use('RF_Module:ESP32-C3-WROOM-02')}
    e.update({'1':'+3V3','2':'EN','9':G,'19':G,'18':'SDA','17':'SCL','16':'IO2','15':'VBUS_SNS','3':'IMU_INT1','4':'CHG_STAT','7':'IO8','8':'BOOT','10':'NEO','11':'U_RXD','12':'U_TXD','13':'USB_D-','14':'USB_D+'})
    part('RF_Module:ESP32-C3-WROOM-02','U1','ESP32-C3-WROOM-02','Yamaha:ESP32-C3-WROOM-02',45.72,200.66,e,vpos=(48,175))
    row(88.9,180.34,[('R3','10k','+3V3','EN'),('C1','1u','EN',G),('R23','10k','+3V3','IO2')])
    row(88.9,203.2,[('R6','10k','+3V3','BOOT'),('C2','0.1u','BOOT',G),('R24','10k','+3V3','IO8')])
    row(88.9,226.06,[('C12','0.1u','+3V3',G),('C32','10u/16V','+3V3',G,c16)])
    row(119.38,226.06,[('R4','4k7','+3V3','SDA'),])
    row(130.81,226.06,[('R5','4k7','+3V3','SCL'),])
    use('Switch:SW_MEC_5E')
    part('Switch:SW_MEC_5E','SW1','RESET','Yamaha:THAF01NCR',35.56,254,{'1':G,'2':G,'3':'EN','4':'EN'})
    part('Switch:SW_MEC_5E','SW2','BOOT','Yamaha:THAF01NCR',73.66,254,{'1':G,'2':G,'3':'BOOT','4':'BOOT'})
    text('UPDI programming from ESP32 UART: D1 cathode is on TXD (TXD pulls the line low)',15,266)
    part('Diode:1N4148W','D1','1N4148W','Diode_SMD:D_SOD-123',40.64,275.59,{'1':'U_TXD','2':'U_RXD'})
    row(71.12,275.59,[('R7','470','U_RXD','UPDI')])
    part('Connector:Conn_01x03_Pin','J7','UPDI','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',106.68,273.05,{'1':'UPDI','2':G,'3':'+3V3'})
    if THREE:
        box('Motor controller ATtiny1616 (I2C slave, 6ch PWM, 10MHz at 3.3V)',146,104,272,182,'TCA0 split: PB0-2, PA3-5 (WO0-5).  TWI moved to PA1/PA2 (PORTMUX).')
        tn={'1':'+3V3','20':G,'16':'UPDI','17':'SDA','18':'SCL','11':'FL_IN1','10':'FL_IN2','9':'FR_IN1','19':'FR_IN2','2':'R_IN1','3':'R_IN2','4':'BEMF_FL','5':'BEMF_FR','6':'BEMF_R','7':None,'8':'MOT_STBY','14':'VBAT_SNS','12':None,'13':None,'15':None}
    else:
        box('Motor controller ATtiny1616 (I2C slave, 8ch PWM, 10MHz at 3.3V)',146,104,272,182,'TCA0 split: PB0-2, PA3-5.  TCD0: PC0, PC1.  TWI moved to PA1/PA2 (PORTMUX).')
        tn={'1':'+3V3','20':G,'16':'UPDI','17':'SDA','18':'SCL','11':'M1_IN1','10':'M1_IN2','9':'M2_IN1','19':'M2_IN2','2':'M3_IN1','3':'M3_IN2','12':'M4_IN1','13':'M4_IN2','4':'BEMF1','5':'BEMF2','6':'BEMF3','7':'BEMF4','8':'MOT_STBY','14':'VBAT_SNS','15':None}
    part('MCU_Microchip_ATtiny:ATtiny1616-S','U4','ATtiny1616-SN','Package_SO:SOIC-20W_7.5x12.8mm_P1.27mm',187.96,147.32,tn,vpos=(191,119))
    row(226.06,134.62,[('C33','0.1u','+3V3',G),('R25','10k','MOT_STBY',G)])
    box('IMU BMI323 (I2C 0x68)',146,186,272,246)
    part('Yamaha:BMI323','U8','BMI323','Yamaha:BMI323',180.34,208.28,{'1':G,'2':None,'3':None,'4':'IMU_INT1','5':'+3V3','6':G,'7':G,'8':'+3V3','9':None,'10':None,'11':None,'12':'+3V3','13':'SCL','14':'SDA'},ds='https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi323-ds000.pdf',vpos=(160,200),stubs={'5':7.62,'7':7.62})
    row(236.22,210.82,[('C34','0.1u','+3V3',G),('C35','0.1u','+3V3',G)])
    box('NeoPixel 5x5mm + output for more LEDs',146,250,272,300)
    part('LED:WS2812B','D2','WS2812B','LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm',177.8,276.86,{'1':'+3V3','2':'NEO_OUT','3':G,'4':'NEO_D'},vpos=(182,266.5))
    row(212.09,276.86,[('R26','330','NEO','NEO_D'),('C36','0.1u','+3V3',G)])
    part('Connector:Conn_01x03_Pin','J8','NEO OUT','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',246.38,276.86,{'1':'+3V3','2':'NEO_OUT','3':G},stubs={'1':12.7})
    FP_TC='Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias'; FP_XH='Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal'
    if THREE:
        box('Motor drivers: TC78H653 LARGE mode (1 motor per IC, OUT1+OUT2 / OUT3+OUT4)',276,104,408,234,'FL = front left, FR = front right, R = rear (ESP32 side is the front)')
        units=[('U2','FL','J1','C16','C15','C37',303.53,140.97),('U3','FR','J2','C17','C14','C38',368.3,140.97),('U14','R','J3','C18','C45','C46',303.53,198.12)]
        for ref,m,j,cx,c1,c2,x,y in units:
            t={'4':f'{m}_IN1','5':f'{m}_IN2','2':IN34 if IN34!='SAME' else f'{m}_IN1','1':IN34 if IN34!='SAME' else f'{m}_IN2','6':'MOT_STBY','16':G,'15':'+3V3','10':f'{m}_A','9':f'{m}_A','11':f'{m}_B','12':f'{m}_B','14':'VMOT','[3,7]':None,'[8,13,17]':G}
            part('robo:TC78H653L',ref,'TC78H653FTG',FP_TC,x,y,t,vpos=(x+4.5,y-19))
        for i,(ref,m,j,cx,c1,c2,x,y) in enumerate(units):
            bx,by=345.44+ (0 if i<2 else 0),178+i*0
        for i,(ref,m,j,cx,c1,c2,x,y) in enumerate(units):
            yy=182.88+i*15.24
            part('Connector:Conn_01x02_Pin',j,{'FL':'MOTOR FL','FR':'MOTOR FR','R':'MOTOR R'}[m],FP_XH,340.36,yy,{'1':f'{m}_A','2':f'{m}_B'},vpos=(331,yy-3.8))
            row(360.68,yy+1.27,[(cx,'10n',f'{m}_A',f'{m}_B'),(c1,'0.1u','VMOT',G),(c2,'10u/16V','VMOT',G,c16)],dx=12.7)
        box('Back-EMF sensing (read while outputs are OFF)',276,238,408,300,'BEMF_x = 1.65V + 0.25 x (x_A - x_B)')
        for i,m in enumerate(MOT):
            x=292.1+i*30.48
            part('Yamaha:INA500CIDCKR',f'U{9+i}','INA500CIDCKR','Package_TO_SOT_SMD:SOT-363_SC-70-6',x,259.08,{'1':f'{m}_A','2':G,'3':f'{m}_B','4':f'BEMF_{m}','5':'VREF','6':'+3V3'},vpos=(x+1.5,251.7),ds='https://www.ti.com/lit/ds/symlink/ina500.pdf',stubs={'5':7.62})
        part('robo:TLV9001TIDCK','U13','TLV9001TIDCKR','Package_TO_SOT_SMD:SOT-353_SC-70-5',386.08,259.08,{'1':'VREF','2':G,'3':'VREF_IN','4':'VREF','5':'+3V3'},vpos=(388,249.5),ds='https://www.ti.com/lit/ds/symlink/tlv9001.pdf')
        row(294.64,287.02,[('R27','10k 1%','+3V3','VREF_IN'),('R28','10k 1%','VREF_IN',G),('C39','0.1u','VREF_IN',G),('C40','0.1u','+3V3',G),('C41','0.1u','+3V3',G),('C42','0.1u','+3V3',G),('C43','0.1u','+3V3',G)],dx=12.7)
    else:
        box('Motor drivers (IN mode, small mode)',276,104,408,214)
        for k,(ref,y,a,b,ja,jb,ca,cb,c1,c2) in enumerate([('U2',137.16,1,2,'J1','J2','C16','C17','C15','C37'),('U3',187.96,3,4,'J3','J4','C18','C19','C14','C38')]):
            t={'4':f'M{a}_IN1','5':f'M{a}_IN2','2':f'M{b}_IN1','1':f'M{b}_IN2','6':'MOT_STBY','16':G,'15':G,'10':f'M{a}A','9':f'M{a}B','11':f'M{b}A','12':f'M{b}B','14':'VMOT','[3,7]':None,'[8,13,17]':G}
            part('Yamaha:TC78H653',ref,'TC78H653FTG',FP_TC,304.8,y,t,vpos=(309,y-19))
            part('Connector:Conn_01x02_Pin',ja,f'MOTOR{a}',FP_XH,345.44,y-10.16,{'1':f'M{a}A','2':f'M{a}B'})
            part('Connector:Conn_01x02_Pin',jb,f'MOTOR{b}',FP_XH,345.44,y+10.16,{'1':f'M{b}A','2':f'M{b}B'})
            row(365.76,y-7.62,[(ca,'10n',f'M{a}A',f'M{a}B'),(c1,'0.1u','VMOT',G)]);row(365.76,y+12.7,[(cb,'10n',f'M{b}A',f'M{b}B'),(c2,'10u/16V','VMOT',G,c16)])
        box('Back-EMF sensing (read while outputs are OFF)',276,218,408,300,'BEMFx = 1.65V + 0.25 x (MxA - MxB)')
        for i in range(4):
            x=292.1+i*30.48
            part('Yamaha:INA500CIDCKR',f'U{9+i}','INA500CIDCKR','Package_TO_SOT_SMD:SOT-363_SC-70-6',x,243.84,{'1':f'M{i+1}A','2':G,'3':f'M{i+1}B','4':f'BEMF{i+1}','5':'VREF','6':'+3V3'},vpos=(x+1.5,236.5),ds='https://www.ti.com/lit/ds/symlink/ina500.pdf',stubs={'5':7.62})
        part('robo:TLV9001TIDCK','U13','TLV9001TIDCKR','Package_TO_SOT_SMD:SOT-353_SC-70-5',294.64,281.94,{'1':'VREF','2':G,'3':'VREF_IN','4':'VREF','5':'+3V3'},vpos=(296,272.5),ds='https://www.ti.com/lit/ds/symlink/tlv9001.pdf')
        row(312.42,281.94,[('R27','10k 1%','+3V3','VREF_IN'),('R28','10k 1%','VREF_IN',G),('C39','0.1u','VREF_IN',G),('C40','0.1u','+3V3',G),('C41','0.1u','+3V3',G),('C42','0.1u','+3V3',G),('C43','0.1u','+3V3',G),('C44','0.1u','+3V3',G)],dx=12.7)
    for n,(x,y) in {'VBUS':(20.32,91.44),'GND':(30.48,91.44),'VMOT':(40.64,91.44),'VSYS':(50.8,91.44),'+3V3':(60.96,91.44)}.items():
        use('power:PWR_FLAG');npwr.append(0);r='#FLG%03d'%(len(npwr)-1)
        up=-1 if n!='GND' else 1
        power(n,x,y,(0,up))
        inst('power:PWR_FLAG',r,'PWR_FLAG','',x,y,{'rot':0 if up==1 else 180,'p':[prop('Reference',r,x,y,hide=True),prop('Value','PWR_FLAG',x,y,hide=True)]})
if __name__=='__main__':
    build()
    title='3-wheel omni robot: ESP32-C3 + ATtiny1616' if THREE else '4WD omni robot: ESP32-C3 + ATtiny1616'
    sch=['kicad_sch',['version',g(old,'version')[0][1]],['generator',Q('eeschema')],['generator_version',Q('10.0')],['uuid',Q(ROOT)],['paper',Q('User'),'420','345'],['title_block',['title',Q(title)],['date',Q('2026-12-21' if THREE else '2026-12-20')]],['lib_symbols',*LIB.values()],*body,['sheet_instances',['path',Q('/'),['page',Q('1')]]],['embedded_fonts','no']]
    open(OUT+'/robo.kicad_sch','w').write(ser(sch)+'\n')
    ls=[get('robo:'+n) for n in(('TLV9001TIDCK','LMR51610Y','TC78H653L') if THREE else ('TLV9001TIDCK','LMR51610Y'))]
    open(OUT+'/robo.kicad_sym','w').write(ser(['kicad_symbol_lib',['version','20251024'],['generator',Q('kicad_symbol_editor')],['generator_version',Q('10.0')],*ls])+'\n')
    open(OUT+'/sym-lib-table','w').write('(sym_lib_table\n\t(version 7)\n\t(lib (name "robo") (type "KiCad") (uri "${KIPRJMOD}/robo.kicad_sym") (options "") (descr ""))\n)\n')
    json.dump({'spec':SPEC,'bom':BOM},open(T+'/spec.json','w'),ensure_ascii=False)
    print('parts',len(BOM))

import sys, json
sys.path.insert(0, __import__('os').path.dirname(__file__))
from make_routines import Author, person, R
H=999
OUT={}
def crowd(section, people):
    return {"$schema":"../../../schemas/routines.schema.json","kind":"routines","schema_version":"0.1",
            "crowds":[{"id":f"vgb.crowd.{section}","section":f"vgb.section.{section}","clock":"vgb.clock.square","people":people}]}
def stand(pid,spr,at,face,A,home=None,dusk_wait=False):
    at=A.pt(at); r={'day':([['go',list(at)]] if home else [])+[['look',face],['wait',600]]}
    if home: r['dusk']=[['look','down'],['work',4]]+A.phaseF(at,[('go',home),('enter',H)]); r['dawn']=A.phaseF(home,[('go',at)])+[['look',face],['work',600]]
    return person(pid,spr,24 if home else 0,at,r)
def walker(pid,spr,speed,loop,home,A,waits=None):
    st=A.pt(loop[0]); steps=[('wait',2)]
    for i,p in enumerate(loop[1:]+[loop[0]]):
        steps.append(('go',p))
        if waits and i in waits: steps+= [('look',waits[i][0]),('wait',waits[i][1])]
    r={'day':A.phase(st,steps)}
    if home: r['dusk']=A.phaseF(st,[('go',home),('enter',H)])
    return person(pid,spr,speed,st,r)
def errand(pid,spr,speed,frm,to,A,wait=8,stay=None):
    """walks out of a door/edge, stands a while, goes back in, again and again"""
    a=A.pt(frm); b=A.pt(to)
    r={'day':A.phase(a,[('wait',3),('go',b),('look',stay or 'down'),('wait',wait),('go',a),('enter',10)]),
       'dusk':A.phaseF(a,[('go',a),('enter',H)])}
    return person(pid,spr,speed,a,r)

# --- church terrace (atrio) ---
A=Author('church_terrace',{})
# terrace v8 (2026-12-21): 1220x1115, atrio rows 842-978, front stair to the square x338-532
door=(490,846); gate=(435,1096)
T=[stand('chela_flores','vgb.spr.abuela_2',(406,856),'left',A,home=gate),
   stand('tamalera','vgb.spr.res_food',(650,930),'left',A,home=gate),
   stand('rezando_cruz','vgb.spr.abuela_0',(415,934),'up',A,home=door),
   stand('senor_banca','vgb.spr.hombre_1',(251,930),'down',A,home=gate),
   errand('feligresa_1','vgb.spr.mujer_2',26,gate,door,A,wait=2,stay='up'),
   errand('feligres_2','vgb.spr.hombre_0',28,door,(560,920),A,wait=10,stay='left'),
   walker('ninos_atrio_1','vgb.spr.nino_1',52,[(420,884),(620,884),(620,950),(366,955)],gate,A),
   walker('ninos_atrio_2','vgb.spr.nino_4',50,[(620,950),(366,955),(420,884),(620,884)],gate,A),
   stand('pareja_mirador','vgb.spr.mujer_3',(960,432),'up',A),
   errand('sacristan','vgb.spr.res_municipal',30,(708,846),(660,880),A,wait=6,stay='left')]
OUT['church_terrace']=T
# --- church interior ---
A=Author('church',{})
OUT['church']=[stand('vela_rezo','vgb.spr.abuela_3',(115,262),'up',A),
   stand('rezo_pasillo','vgb.spr.hombre_2',(338,470),'up',A),
   walker('sacristana','vgb.spr.mujer_1',20,[(260,320),(560,320),(560,300)],None,A,waits={0:('up',8),1:('up',6)})]
# --- climbing lane ---
A=Author('climbing_lane',{})
foot=(626,1072); top=(1020,20); l1w=(40,360); l2w=(10,680)
OUT['climbing_lane']=[
   walker('abuela_escalera','vgb.spr.abuela_1',18,[foot,(760,700),(820,420),(760,700)],foot,A,waits={1:('right',6)}),
   walker('cargador','vgb.spr.res_repair',30,[top,(820,420),foot,(820,420)],top,A),
   walker('nino_lado_1','vgb.spr.nino_0',54,[(200,385),(560,400),(780,425),(560,400)],(160,350),A),
   walker('nina_lado_1','vgb.spr.nino_3',50,[(560,400),(200,385),(120,375),(200,385)],(160,350),A),
   stand('vecinas_1','vgb.spr.mujer_4',(300,392),'right',A,home=(160,350)),
   stand('vecinas_2','vgb.spr.abuela_4',(326,394),'left',A,home=(420,360)),
   stand('tendero_esquina','vgb.spr.res_produce',(498,380),'down',A,home=(480,360)),
   walker('vecino_lado_2','vgb.spr.hombre_3',26,[l2w,(400,690),(660,715),(400,690)],l2w,A,waits={2:('right',8)}),
   person('cafe_cliente','vgb.spr.hombre_4',0,A.pt((560,1066)),{'day':[['look','left'],['wait',600]]}),
   walker('paseo_noche','vgb.spr.mujer_0',24,[foot,(700,880),(780,640),(700,880)],foot,A)]
# --- riverside west ---
A=Author('riverside_west',{})
wedge=(4,322); callejon=(230,8); estair=(820,8)
OUT['riverside_west']=[
   stand('juguera','vgb.spr.res_cafe',(465,333),'down',A,home=callejon),
   stand('banca_1','vgb.spr.nino_1',(545,352),'down',A,home=callejon),
   stand('banca_2','vgb.spr.nino_4',(575,352),'down',A,home=estair),
   stand('pescador','vgb.spr.hombre_0',(655,455),'down',A,home=estair),
   walker('paseante','vgb.spr.mujer_3',24,[wedge,(400,322),(700,325),(1000,322),(700,325),(400,322)],wedge,A,waits={2:('down',6)}),
   walker('ninos_callejon','vgb.spr.nino_0',50,[callejon,(230,300),(420,330)],callejon,A),
   walker('abuelo_escalera','vgb.spr.hombre_4',18,[estair,(820,300),(900,322),(820,300)],estair,A,waits={2:('down',10)})]
# --- hillside homes, lower half ---
A=Author('hillside_lower',{})
callejon=(825,706); calle=(1300,672); arriba=(1300,424); casa=(554,346); tienda=(1228,650); sendero=(170,548)
OUT['hillside_lower']=[
   stand('tendera','vgb.spr.res_food',(1220,652),'down',A,home=calle),
   stand('vecina_banca','vgb.spr.abuela_3',(1010,652),'down',A,home=calle),
   stand('vecino_banca','vgb.spr.hombre_1',(1036,652),'down',A,home=callejon),
   errand('vecina_del_patio','vgb.spr.mujer_4',24,casa,(478,360),A,wait=12,stay='up'),
   errand('agua','vgb.spr.mujer_1',26,arriba,(1120,600),A,wait=9,stay='right'),
   walker('ninos_plazuela','vgb.spr.nino_2',52,[(1060,560),(1100,480),(1100,660),(940,668)],calle,A),
   walker('subida','vgb.spr.hombre_0',24,[callejon,(765,660),(765,450),(420,446),(230,290),(420,446),(765,450),(765,660)],callejon,A,waits={4:('up',6)}),
   walker('paseo_calle','vgb.spr.mujer_2',26,[calle,(500,672),(60,624),(500,672)],calle,A,waits={2:('up',8)})]
# --- hillside homes, upper half ---
A=Author('hillside_upper',{})
abajo=(242,716); plaza=(1296,692); mercado=(1071,20)
OUT['hillside_upper']=[
   stand('vecina_mirador','vgb.spr.abuela_1',(935,410),'down',A,home=plaza),
   stand('vecino_mirador','vgb.spr.hombre_4',(1003,410),'down',A,home=plaza),
   errand('lava_ropa','vgb.spr.mujer_0',24,(624,672),(648,678),A,wait=14,stay='down'),
   errand('riega_huerta','vgb.spr.hombre_2',24,mercado,(735,160),A,wait=14,stay='up'),
   walker('ninos_tinaco','vgb.spr.nino_3',52,[(830,440),(700,455),(780,380),(890,440)],plaza,A),
   walker('sube_del_centro','vgb.spr.mujer_3',24,[plaza,(1058,680),(1062,440),(400,460),(250,640),(400,460),(1062,440),(1058,680)],plaza,A,waits={3:('down',4)}),
   walker('baja_a_la_capilla','vgb.spr.hombre_3',26,[mercado,(1070,300),(1070,440),(380,470),(242,700),(380,470),(1070,440),(1070,300)],mercado,A)]
# --- school and basketball court ---
A=Author('school_court',{})
calle=(16,226); calle2=(16,428); rio=(16,644); reja=(443,280); salon=(618,199)
OUT['school_court']=[
   stand('vende_antojitos','vgb.spr.res_food',(650,302),'left',A,home=calle),
   stand('maestra','vgb.spr.mujer_4',(840,212),'down',A,home=reja),
   walker('ninos_patio_1','vgb.spr.nino_1',52,[(690,215),(840,240),(980,262),(720,235)],reja,A),
   walker('ninos_patio_2','vgb.spr.nino_4',50,[(960,255),(700,225),(620,215),(860,245)],reja,A),
   walker('juega_cancha_1','vgb.spr.nino_2',54,[(500,450),(650,500),(840,470),(700,530)],calle2,A),
   walker('juega_cancha_2','vgb.spr.nino_3',54,[(860,470),(720,460),(520,510),(640,440)],calle2,A),
   errand('compra_antojo','vgb.spr.mujer_2',26,calle,(574,304),A,wait=10,stay='up'),
   walker('vuelta_al_rio','vgb.spr.hombre_1',26,[rio,(640,640),(1070,630),(1060,400),(700,318),(256,300),(256,430)],rio,A,waits={2:('down',5)}),
   stand('mira_el_juego','vgb.spr.hombre_4',(705,322),'down',A,home=calle)]
# --- cemetery, Calvario chapel and look-out ---
A=Author('cemetery',{})
camino=(578,774)
OUT['cemetery']=[
   stand('reza_cruz','vgb.spr.abuela_2',(341,178),'up',A,home=camino),
   stand('cuida_tumba','vgb.spr.mujer_1',(290,226),'left',A,home=camino),
   errand('trae_flores','vgb.spr.hombre_2',24,camino,(290,322),A,wait=14,stay='left'),
   stand('mira_valle_1','vgb.spr.hombre_4',(700,545),'down',A,home=camino),
   stand('mira_valle_2','vgb.spr.mujer_3',(728,545),'down',A,home=camino),
   walker('sube_al_calvario','vgb.spr.abuela_4',18,[(560,700),(500,512),(620,440),(736,385),(736,245),(736,385),(620,440),(500,512)],camino,A,waits={3:('up',10)})]
# --- coffee edge ---
A=Author('coffee_edge',{})
plaza=(20,450); calle=(20,736); escuela=(771,808); panteon=(740,24); casa=(946,258)
OUT['coffee_edge']=[
   stand('fila_molino_1','vgb.spr.mujer_1',(70,702),'up',A,home=calle),
   stand('fila_molino_2','vgb.spr.abuela_3',(98,706),'left',A,home=calle),
   stand('rastrilla_cafe','vgb.spr.hombre_2',(436,600),'left',A,home=escuela),
   stand('voltea_cafe','vgb.spr.mujer_4',(546,566),'right',A,home=escuela),
   errand('carga_costales','vgb.spr.res_repair',28,(862,612),(500,622),A,wait=7,stay='up'),
   stand('abuelo_corredor','vgb.spr.hombre_4',(1010,268),'down',A,home=casa),
   walker('ninos_cafetal','vgb.spr.nino_2',52,[(480,410),(640,340),(760,268),(600,360)],plaza,A),
   walker('sube_al_panteon','vgb.spr.abuela_1',20,[plaza,(420,400),(740,270),(766,180),panteon,(766,180),(740,270),(420,400)],plaza,A),
   walker('vuelta_del_camino','vgb.spr.hombre_0',26,[calle,(420,690),(780,640),(1080,570),(1210,400),(1100,275),(800,280),(400,410)],calle,A,waits={4:('left',6)})]
# --- orchards ---
A=Author('orchards',{})
camino=(18,402); paseo=(18,603); casa=(679,284)
OUT['orchards']=[
   stand('corta_naranja','vgb.spr.hombre_2',(200,232),'up',A,home=camino),
   stand('puesto_fruta','vgb.spr.mujer_4',(604,314),'left',A,home=casa),
   stand('escoge_fruta','vgb.spr.hombre_4',(850,280),'up',A,home=casa),
   stand('nino_playa','vgb.spr.nino_2',(520,726),'down',A,home=paseo),
   errand('carga_durazno','vgb.spr.res_repair',28,(505,372),(840,284),A,wait=7,stay='up'),
   walker('vuelta_del_rio','vgb.spr.abuela_1',20,[camino,(110,380),(200,332),(300,312),(450,312),(590,314),(700,304),(850,320),(930,370),(985,440),(960,520),(912,600),(800,608),(400,608),(110,605)],camino,A,waits={11:('down',8)})]
# --- maize fields (cart track y 198-232, cross paths x 770, x 326 and y 500, west path x 60, ditch path y 790) ---
A=Author('maize_fields',{})
rio=(1064,14); llegada=(1300,92); milpa=(1300,472); casa=(933,180); bloque=(585,176)
OUT['maize_fields']=[
   stand('lava_ropa','vgb.spr.mujer_2',(700,180),'up',A,home=bloque),
   stand('abuelo_portal','vgb.spr.hombre_4',(985,199),'down',A,home=casa),
   stand('sombra_mango','vgb.spr.hombre_1',(190,640),'down',A,home=bloque),
   errand('riega_milpa','vgb.spr.hombre_2',28,casa,(600,706),A,wait=9,stay='down'),
   walker('ninos_milpa','vgb.spr.nino_1',52,[(770,300),(770,500),(1066,440),(770,500),(326,512),(326,300),(326,214),(770,214)],bloque,A),
   walker('camino_al_rio','vgb.spr.mujer_0',26,[rio,(1080,190),(770,214),(60,216),(60,500),(150,600),(60,500),(60,216),(770,214),(1080,190)],rio,A,waits={5:('down',6)}),
   walker('vuelta_milpa','vgb.spr.hombre_0',26,[milpa,(1000,488),(770,508),(770,740),(778,790),(1100,790),(778,790),(770,740),(770,508),(1000,488)],milpa,A,waits={5:('up',6)})]
for name,people in OUT.items():
    bad=[]
    for p in people:
        bad+=A.check(p) if False else []
    f=R+f'{name}.json'
    json.dump(crowd(name,people),open(f,'w'),indent=1,ensure_ascii=False); open(f,'a').write('\n')
    print(name,len(people))

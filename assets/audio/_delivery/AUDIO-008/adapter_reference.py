#!/usr/bin/env python3
"""Local AUDIO-008 reference selection fixtures, NOT engine code or contract.
Inputs are proposed semantic adapter values supplied by the authoritative resolver.
No prediction of hits, damage, propulsion, fracture or gameplay outcomes.
"""
import json, math, pathlib
PRIMARY={'punch':'clean_punch','heavy':'heavy_contact','snap_high_kick':'snap_kick','airborne_punch':'air_punch','airborne_kick':'air_kick','sprint_knee':'flying_knee','spin':'spin_contact','push':'push_contact','charge':'heavy_contact','area':'heavy_contact','grounded':'grounded','low_kick':'kick_power','paddle':'heavy_contact','throw':'heavy_contact'}
MOTION={'spin':'spin_motion','area':'area_release','charge':'charge_release','swing_release':'swing_release'}
# Motion IDs remain provisional; lead maps exact ART012/GP006 markers.
class Selector:
    def __init__(self):self.reset()
    def reset(self):
        self.seen=set();self.states={};self.failed=set();self.loops=set();self.epochs=set()
    def once(self,key):
        if key in self.seen:return False
        self.seen.add(key);return True
    def loop(self,actor,cue,on):
        key=(actor,cue)
        if on and key not in self.loops:self.loops.add(key);return ['start:'+cue]
        if not on and key in self.loops:self.loops.remove(key);return ['stop:'+cue]
        return []
    def select(self,e):
        k=e['type'];a=e.get('actor','player');s=e.get('serial',0);t=e.get('target','none');out=[]
        if k=='reset':
            out=['stop:'+c for _,c in sorted(self.loops)];self.reset();return out
        if k=='motion':
            g=MOTION.get(e.get('action'))
            return [g] if g and e.get('committed') and self.once(('motion',a,s,g)) else []
        if k=='charge_state':
            out+=self.loop(a,'charge_loop',bool(e.get('active')))
            if e.get('active') and e.get('ready') and self.once(('ready',a,s)):out+=['charge_ready']
            return out
        if k=='swing_state':return self.loop(a,'swing_hold',bool(e.get('held') and e.get('rotating')))
        if k=='parry':return ['parry_reward'] if e.get('success') and self.once(('parry',a,s,t)) else []
        if k=='miss':
            # Resolver must send miss once at activation close, not per target or sweep sample.
            return ['attack_whiff'] if e.get('resolved') and not e.get('any_contact') and self.once(('miss',a,s)) else []
        if k=='contact':
            if not e.get('resolved') or not e.get('contact') or not self.once(('hit',a,s,t)):return []
            damage=e.get('damage',0)
            if e.get('parried'):return [] # separate defender success event; do not double-trigger.
            if e.get('guarded'):return ['guard_deflect']
            if e.get('immune') and damage==0:return ['immune']
            if damage<=0 and not e.get('physical_impulse'):return []
            if e.get('resisted'):out=['resisted']
            else:out=[PRIMARY.get(e.get('action'),'clean_punch')]
            if e.get('critical') and damage>0:out+=['critical_accent']
            elif e.get('effective') and damage>0 and not e.get('resisted'):out+=['effective_flash']
            return out
        if k=='launch':return ['launch_rise'] if e.get('actual') and self.once(('launch',a,s,t)) else []
        if k=='land':return ['heavy_land'] if e.get('actual') and e.get('intensity',0)>=.12 and self.once(('land',a,s,t)) else []
        if k=='boss_warning':return [e.get('cue','boss_warning_a')] if e.get('committed') and e.get('cue','boss_warning_a') in ('boss_warning_a','boss_warning_b','area_warning') and self.once(('warning',a,s)) else []
        if k=='material':
            # Dedup only actual contact episodes; no sound on hypothetical fracture or broadphase.
            if not e.get('actual'):return []
            i=e.get('intensity',0);family=e.get('family');component=e.get('component',t)
            if not isinstance(i,(int,float)) or not math.isfinite(i) or not 0<=i<=1:return []
            key=('material',tuple(sorted((a,t))),s,component)
            if i<.08 or not self.once(key):return []
            if family=='sheet':return ['sheet_crush' if e.get('crushed') else 'sheet_scuff']
            if family=='glass':
                level=e.get('glass_state',0);old=self.states.get(('glass',component),0)
                if level>old and level in (1,2):self.states[('glass',component)]=level;return ['glass_break' if level==2 else 'glass_craze']
                return []
            if family=='masonry':
                fractured=e.get('fractured') and self.once(('fractured',component));return ['masonry_fracture' if fractured else 'masonry_hit']
            if family=='concrete':
                level=e.get('dent_stage',0);old=self.states.get(('dent',component),0)
                if level>old:self.states[('dent',component)]=level;return ['concrete_slam','concrete_dent']
                return ['concrete_slam']
            if family=='metal':return ['metal_panel']
            if family=='chassis':
                out=['chassis_heavy' if i>=.70 else 'chassis_light']
                level=e.get('severity',0);old=self.states.get(('crush',component),0)
                if level>old:self.states[('crush',component)]=level;out+=['metal_panel']
                return out
            if family=='wood':return ['wood_cascade']
            return []
        if k=='detach':
            c=e.get('component',t);g={'engine':'engine_detach','door':'detach_door','hood':'detach_hood','wheel':'detach_wheel'}.get(e.get('part'))
            return [g] if g and e.get('actual') and self.once(('detach',a,c)) else []
        if k=='propulsion':
            if e.get('failed') and a not in self.failed:
                self.failed.add(a);out+=self.loop(a,'boost_loop',False)+self.loop(a,'sputter_loop',False)+['engine_fail','engine_cutout']
            if a in self.failed:return out
            out+=self.loop(a,'boost_loop',bool(e.get('boost_active') and e.get('powered')))
            out+=self.loop(a,'sputter_loop',bool(e.get('powered') and e.get('damaged')))
            return out
        if k=='scrape':return self.loop(a,'wheel_scrape',bool(e.get('moving') and e.get('actual_contact')))
        return []

def fixtures():
    tests=[]
    def test(name,steps):
        o=Selector();actual=[];expected=[]
        for e,want in steps:actual.append(o.select(e));expected.append(want)
        tests.append(dict(name=name,steps=[x for x,_ in steps],actual=actual,expected=expected,passed=actual==expected))
    hit=lambda **kw:dict(dict(type='contact',resolved=True,contact=True,damage=10,serial=1,target='npc'),**kw)
    mat=lambda **kw:dict(dict(type='material',actual=True,intensity=.8,actor='car',target='wall',serial=1,component='panel'),**kw)
    for action,g in PRIMARY.items():test('resolved_'+action,[(hit(action=action),[g])])
    test('unresolved',[(hit(resolved=False),[])]);test('no_contact',[(hit(contact=False),[])])
    test('guard_no_critical',[(hit(guarded=True,critical=True),['guard_deflect'])]);test('true_immunity',[(hit(immune=True,damage=0),['immune'])]);test('stagger_resist_damage',[(hit(resisted=True,damage=4),['resisted'])]);test('compound_resist_crit',[(hit(resisted=True,critical=True),['resisted','critical_accent'])]);test('actual_crit',[(hit(critical=True),['clean_punch','critical_accent'])]);test('effective',[(hit(effective=True),['clean_punch','effective_flash'])]);test('no_damage_no_impulse',[(hit(damage=0),[])]);test('push_impulse',[(hit(action='push',damage=0,physical_impulse=True),['push_contact'])])
    test('multi_target_once',[(hit(action='spin'),['spin_contact']),(hit(action='spin'),[]),(hit(action='spin',target='npc2'),['spin_contact'])]);test('parry_no_duplicate',[(hit(parried=True),[]),({'type':'parry','success':True,'serial':1},['parry_reward']),({'type':'parry','success':True,'serial':1},[])]);test('whiff_not_contact',[({'type':'miss','resolved':True,'any_contact':False},['attack_whiff']),({'type':'miss','resolved':True,'any_contact':False},[])]);test('partial_aoe_no_whiff',[({'type':'miss','resolved':True,'any_contact':True},[])])
    test('committed_spin',[({'type':'motion','action':'spin','committed':False},[]),({'type':'motion','action':'spin','committed':True},['spin_motion']),({'type':'motion','action':'spin','committed':True},[])])
    test('charge_cancel',[({'type':'charge_state','active':True},['start:charge_loop']),({'type':'charge_state','active':True,'ready':True},['charge_ready']),({'type':'charge_state','active':True,'ready':True},[]),({'type':'charge_state','active':False},['stop:charge_loop'])])
    test('swing_release',[({'type':'swing_state','held':True,'rotating':False},[]),({'type':'swing_state','held':True,'rotating':True},['start:swing_hold']),({'type':'swing_state','held':False,'rotating':False},['stop:swing_hold']),({'type':'motion','action':'swing_release','committed':True},['swing_release'])])
    test('actual_launch_land',[({'type':'launch','actual':False},[]),({'type':'launch','actual':True},['launch_rise']),({'type':'land','actual':True,'intensity':.4},['heavy_land']),({'type':'land','actual':True,'intensity':.4},[])])
    test('warning_once',[({'type':'boss_warning','committed':True},['boss_warning_a']),({'type':'boss_warning','committed':True},[])])
    test('sheet_not_crash',[(mat(family='sheet',crushed=True),['sheet_crush']),(mat(family='sheet',serial=2),['sheet_scuff'])]);test('no_hypothetical_fracture',[(mat(family='glass',actual=False,glass_state=2),[])]);test('glass_monotonic',[(mat(family='glass',glass_state=1),['glass_craze']),(mat(family='glass',glass_state=1,serial=2),[]),(mat(family='glass',glass_state=2,serial=3),['glass_break']),(mat(family='glass',glass_state=2,serial=4),[]),(mat(family='glass',glass_state=1,serial=5),[])])
    test('masonry_fracture_once',[(mat(family='masonry',fractured=True),['masonry_fracture']),(mat(family='masonry',fractured=True,serial=2),['masonry_hit'])]);test('concrete_stage',[(mat(family='concrete',dent_stage=0),['concrete_slam']),(mat(family='concrete',dent_stage=1,serial=2),['concrete_slam','concrete_dent']),(mat(family='concrete',dent_stage=1,serial=3),['concrete_slam'])]);test('vehicle_separated_contacts',[(mat(family='chassis',severity=1),['chassis_heavy','metal_panel']),(mat(family='chassis',severity=1),[]),(mat(family='chassis',severity=2,serial=2),['chassis_heavy','metal_panel'])]);test('minor_vehicle',[(mat(family='chassis',intensity=.2),['chassis_light'])]);test('below_threshold',[(mat(family='chassis',intensity=.01),[])]);test('nan_reject',[(mat(family='chassis',intensity=float('nan')),[])])
    test('detach_edge',[({'type':'detach','part':'engine','component':'eng','actual':False},[]),({'type':'detach','part':'engine','component':'eng','actual':True},['engine_detach']),({'type':'detach','part':'engine','component':'eng','actual':True},[])])
    test('terminal_no_motor_restart',[({'type':'propulsion','powered':True,'boost_active':True,'damaged':True},['start:boost_loop','start:sputter_loop']),({'type':'propulsion','failed':True},['stop:boost_loop','stop:sputter_loop','engine_fail','engine_cutout']),({'type':'propulsion','powered':True,'boost_active':True},[]),({'type':'scrape','moving':True,'actual_contact':True},['start:wheel_scrape']),({'type':'scrape','moving':False,'actual_contact':True},['stop:wheel_scrape'])])
    test('reset_rearms',[({'type':'detach','part':'wheel','component':'w','actual':True},['detach_wheel']),({'type':'reset'},[]),({'type':'detach','part':'wheel','component':'w','actual':True},['detach_wheel'])]);test('reset_stops_loops',[({'type':'swing_state','held':True,'rotating':True},['start:swing_hold']),({'type':'reset'},['stop:swing_hold'])])
    # JSON standard representation of rejected nonfinite fixture.
    for case in tests:
        for e in case['steps']:
            if isinstance(e.get('intensity'),float) and not math.isfinite(e['intensity']):e['intensity']='NaN (nonfinite fixture)'
    assert all(x['passed'] for x in tests)
    return {'passed':len(tests),'total':len(tests),'scope':'Local proposed reference selection; no native engine, collision or mixer validation.','cases':tests}
if __name__=='__main__':
    p=pathlib.Path(__file__).with_name('adapter_tests.json');r=fixtures();p.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n');print(r['passed'],r['total'])

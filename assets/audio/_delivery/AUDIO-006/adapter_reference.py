"""Local audio-only proposal, not an engine/shared event schema. Deterministic edge tests.
Input times ms, normalized intensity 0..1, speed m/s. Contact authority stays with lead.
"""
from dataclasses import dataclass,field
import json,sys
@dataclass
class Adapter:
    epoch: int=0
    seen: set=field(default_factory=set)
    last: dict=field(default_factory=dict)
    loops: set=field(default_factory=set)
    def reset(self):
        stop=sorted(self.loops);self.epoch+=1;self.seen.clear();self.last.clear();self.loops.clear();return stop
    def once(self,key):
        if key in self.seen:return False
        self.seen.add(key);return True
    def collision(self,vehicle,episode,intensity,confirmed,damage_delta=0,severity='moderate'):
        if not confirmed or not .08<=intensity<=1 or not self.once(('collision',vehicle,episode)):return []
        out=['body_heavy' if intensity>=.35 else 'body_light']
        # A buckle replaces generic crunch; never double the layer on one onset.
        out.append('buckle_'+severity if damage_delta>0 and severity in ('moderate','severe','terminal') else ('metal_heavy' if intensity>=.7 else 'metal_light'))
        return out
    def component(self,vehicle,component,kind,old,new):
        if kind=='glass' and (old,new) in (('intact','cracked'),('intact','shattered'),('cracked','shattered')):
            if self.once(('glass',vehicle,component,new)):return ['glass_crack' if new=='cracked' else 'glass_shatter']
        if old=='attached' and new=='detached' and kind in ('door','hood','wheel','other') and self.once(('detach',vehicle,component)):
            return ['detach_'+kind if kind!='other' else 'debris_tail']
        return []
    def failure(self,vehicle,was_running,now_running,failed,mechanical_transition=False):
        out=[]
        if mechanical_transition and self.once(('mechanical_fail',vehicle)):out.append('mechanical_fail')
        if was_running and not now_running and failed and self.once(('cutout',vehicle)):
            out.append('engine_cutout')  # state_loops emits the required stop transition
        return out
    def state_loops(self,vehicle,speed,slip,contact,loose,damaged,running):
        want=set()
        if contact and slip>=.45:want.add((vehicle,'scrape_loop'))
        if contact and speed>=.35 and loose:want.add((vehicle,'drag_loop'))
        if loose and speed>=.5:want.add((vehicle,'rattle_loop'))
        if damaged and running:want.add((vehicle,'sputter_loop'))
        old={x for x in self.loops if x[0]==vehicle};self.loops=(self.loops-old)|want
        return {'start':sorted(want-old),'stop':sorted(old-want)}
    def plant(self,actor,action,marker,foot,confirmed,loaded,kind):
        if not confirmed or not loaded or kind not in ('plant_step','weight_shift'):return []
        return [kind] if self.once(('plant',actor,action,marker,foot)) else []
    def combat(self,actor,action,confirmed,outcome,action_label,launch=False,combo=None,critical=False,effective=False):
        if not self.once(('combat',actor,action)):return []
        if not confirmed:return ['miss'] if outcome=='whiff' else []
        if outcome in ('guard','immune','resisted'):return [outcome]
        if outcome!='hit':return []
        base='high_kick' if action_label in ('high_kick_L','high_kick_R') else ('grounded' if action_label=='grounded' else ('kick' if action_label=='kick' else 'punch'))
        # One outcome accent per hit, launch is separate actual motion event; keep priority, not full stacked stingers.
        accent='critical' if critical else 'effective' if effective else 'finisher_jjk' if combo=='J-J-K' else 'finisher_jl' if combo=='J-L' else None
        return [base]+([accent] if accent else [])+(['launch_accent'] if launch and base=='high_kick' else [])

def test():
    a=Adapter(); tests=[]
    def eq(name,actual,expected):
        assert actual==expected,(name,actual,expected);tests.append({'case':name,'pass':True,'actual':actual})
    eq('no phantom impact',a.collision('car','e0',.9,False),[])
    eq('below threshold',a.collision('car','e1',.02,True),[])
    eq('first crush',a.collision('car','e2',.4,True,.2,'moderate'),['body_heavy','buckle_moderate'])
    eq('persistent push duplicate',a.collision('car','e2',.9,True,.3,'severe'),[])
    eq('later genuine severe impact',a.collision('car','e3',.8,True,.3,'severe'),['body_heavy','buckle_severe'])
    eq('late wreck impact no new crush',a.collision('car','e4',.8,True,0,'terminal'),['body_heavy','metal_heavy'])
    eq('crack',a.component('car','windshield','glass','intact','cracked'),['glass_crack'])
    eq('no repeated crack',a.component('car','windshield','glass','intact','cracked'),[])
    eq('shatter',a.component('car','windshield','glass','cracked','shattered'),['glass_shatter'])
    eq('no repeated shatter',a.component('car','windshield','glass','cracked','shattered'),[])
    eq('direct side shatter',a.component('car','side_L','glass','intact','shattered'),['glass_shatter'])
    eq('door detach',a.component('car','door_L','door','attached','detached'),['detach_door'])
    eq('no duplicate detach',a.component('car','door_L','door','attached','detached'),[])
    eq('wheel detach',a.component('car','wheel_L','wheel','attached','detached'),['detach_wheel'])
    eq('damaged running',a.state_loops('car',0,0,False,False,True,True),{'start':[('car','sputter_loop')],'stop':[]})
    eq('mechanical impairment',a.failure('car',True,True,False,True),['mechanical_fail'])
    eq('terminal cutout',a.failure('car',True,False,True),['engine_cutout'])
    eq('no repeated cutout',a.failure('car',True,False,True),[])
    eq('wreck coasting contact',a.state_loops('car',2,1,True,True,True,False),{'start':[('car','drag_loop'),('car','rattle_loop'),('car','scrape_loop')],'stop':[('car','sputter_loop')]})
    eq('stationary wreck silent',a.state_loops('car',0,0,False,True,True,False),{'start':[],'stop':[('car','drag_loop'),('car','rattle_loop'),('car','scrape_loop')]})
    eq('unloaded foot',a.plant('p','1','m','L',True,False,'plant_step'),[])
    eq('loaded foot',a.plant('p','1','m','L',True,True,'plant_step'),['plant_step'])
    eq('held input no duplicate',a.plant('p','1','m','L',True,True,'plant_step'),[])
    eq('confirmed high kick launch',a.combat('p','2',True,'hit','high_kick_L',True),['high_kick','launch_accent'])
    eq('duplicate contact',a.combat('p','2',True,'hit','high_kick_L',True),[])
    eq('high kick guarded',a.combat('p','3',True,'guard','high_kick_L',True,'J-J-K'),['guard'])
    eq('high kick whiff',a.combat('p','4',False,'whiff','high_kick_R',True),['miss'])
    eq('real chain JJK',a.combat('p','5',True,'hit','kick',False,'J-J-K'),['kick','finisher_jjk'])
    eq('real chain JL',a.combat('p','6',True,'hit','kick',False,'J-L'),['kick','finisher_jl'])
    eq('critical supersedes finisher',a.combat('p','7',True,'hit','kick',False,'J-L',True),['kick','critical'])
    eq('immune no impact',a.combat('p','8',True,'immune','kick'),['immune'])
    eq('resisted no full finisher',a.combat('p','9',True,'resisted','kick',False,'J-L'),['resisted'])
    a.reset();eq('reset allows new glass edge',a.component('car','windshield','glass','intact','cracked'),['glass_crack'])
    return {'scope':'audio adapter fixture only; not actual runtime or physics authority','passed':len(tests),'tests':tests}
if __name__=='__main__':
    data=test();print(json.dumps(data,indent=2));

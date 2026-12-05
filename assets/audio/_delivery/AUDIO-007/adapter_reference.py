#!/usr/bin/env python3
"""Engine-neutral AUDIO-007 local audio-selection reference. Not a shared contract.
Run: python adapter_reference.py > adapter_tests.json
Inputs already resolved by lead's engine, never damage/physics decisions.
"""
import json
class Adapter:
    def __init__(self): self.reset()
    def reset(self):
        self.seen=set();self.loops=set();self.failed=set();self.fractures=set();self.contact_eps=set()
    def once(self,key,cue):
        if key in self.seen:return []
        self.seen.add(key);return [cue]
    def loop(self,who,cue,active):
        key=(who,cue)
        if active and key not in self.loops:self.loops.add(key);return ['start:'+cue]
        if not active and key in self.loops:self.loops.remove(key);return ['stop:'+cue]
        return []
    def event(self,e):
        k=e['kind'];a=e.get('actor','player');i=e.get('activation','a');t=e.get('target','target');c=e.get('component','');p=e.get('episode','');key=(a,i)
        if k=='reset':
            out=['stop:'+cue for who,cue in sorted(self.loops)];self.reset();return out
        if k=='charge_state':return self.loop(a,'charge_loop',bool(e.get('active')) and not e.get('canceled',False))
        if k=='charge_ready':return self.once((key,k),'charge_ready') if (a,'charge_loop') in self.loops and e.get('committed') else []
        if k in ('charge_release','charge_cancel'):
            out=self.loop(a,'charge_loop',False)
            if k=='charge_release' and e.get('committed'):out+=self.once((key,k),'charge_release')
            return out
        if k=='spin':return self.once((key,k),'spin_sweep') if e.get('committed') else []
        if k=='area_activation':return self.once((key,k),'area_pulse') if e.get('committed') else []
        if k=='warning':
            name=e.get('cue');return self.once((key,k),name) if e.get('visible') and e.get('committed') and name in ('boss_warning_a','boss_warning_b','area_warning') else []
        if k=='throw_release':return self.once((key,k,t),'throw_release') if e.get('resolved') and e.get('actual_release') else []
        if k=='hit':
            if not e.get('resolved'):return []
            hk=(key,k,t)
            if hk in self.seen:return []
            self.seen.add(hk)
            outcome=e.get('outcome');damage=e.get('damage',0)
            if outcome=='parry':return ['parry_confirm']
            if outcome=='miss':return ['miss']
            if outcome=='immune' or damage<=0:return ['immune'] if outcome=='immune' else ([] if outcome!='guard' else ['guard_clack'])
            if outcome=='guard':return ['guard_clack']
            if outcome=='resisted':out=['resisted']
            else:out=[{'heavy':'fight_heavy','high_kick':'kick_power','kick':'kick_power','grounded':'grounded','charge':'fight_heavy','throw':'fight_heavy'}.get(e.get('attack'),'fight_light')]
            # Compound crit/resisted is real when resolver explicitly supplies crit=true, positive damage.
            if e.get('critical'):out.append('critical_flash')
            elif e.get('effective') and outcome!='resisted':out.append('effective_flash')
            return out
        if k=='launch':return self.once((key,k,t,p),'launch_rise') if e.get('resolved') and e.get('actual_launch') else []
        if k=='landing':return self.once((t,k,p),'land_heavy') if e.get('ground_contact') and e.get('impulse_ns',0)>0 and e.get('intensity',0)>=.35 else []
        if k=='collision':
            if not e.get('resolved') or not e.get('separated_episode') or e.get('intensity',0)<.08:return []
            ep=(tuple(sorted((a,t))),p)
            if ep in self.contact_eps:return []
            self.contact_eps.add(ep);return ['vehicle_slam' if e.get('material')=='vehicle' and e['intensity']>=.70 else ('body_heavy' if e.get('material')=='vehicle' and e['intensity']>=.35 else ('body_light' if e.get('material')=='vehicle' else {'wall':'wall_hit','floor':'floor_hit'}.get(e.get('material'),'pin_tap')))]
        if k=='fracture':
            if not e.get('resolved') or not e.get('state_changed'):return []
            edge=(t,c,e.get('new_state'))
            if edge in self.fractures:return []
            self.fractures.add(edge);material=e.get('material')
            cue={'wall':'wall_fracture','floor':'floor_crater','vehicle':'crumple_deep','glass_crack':'glass_crack','glass_shatter':'glass_shatter','door':'detach_door','hood':'detach_hood','wheel':'detach_wheel'}.get(material)
            return [cue] if cue else []
        if k=='propulsion':
            if e.get('failed') and a not in self.failed:
                self.failed.add(a);return self.loop(a,'boost_loop',False)+self.loop(a,'sputter_loop',False)+['mechanical_fail','engine_cutout']
            return []
        if k=='boost':
            active=bool(e.get('active') and e.get('propulsion') and a not in self.failed);out=self.loop(a,'boost_loop',active)
            return (['boost_start']+out) if out==['start:boost_loop'] else out
        if k=='scrape':return self.loop(a,'wheel_scrape',bool(e.get('moving_contact') and abs(e.get('relative_speed_mps',0))>.25))
        return []

def tests():
    results=[]
    def test(name,events,want):
        ad=Adapter();got=[ad.event(e) for e in events];results.append({'name':name,'events':events,'expected':want,'actual':got,'pass':got==want})
    def event(k,**kw):return dict(kind=k,**kw)
    hit=lambda **kw:dict(kind='hit',resolved=True,damage=10,**kw)
    test('unresolved no impact',[event('hit',resolved=False)],[[]]);test('miss',[hit(outcome='miss')],[['miss']]);test('parry not guard or critical',[hit(outcome='parry',critical=True)],[['parry_confirm']]);test('guard not damage confirmation',[hit(outcome='guard',critical=True)],[['guard_clack']]);test('immune no critical',[event('hit',resolved=True,damage=0,outcome='immune',critical=True)],[['immune']]);test('zero damage neutral silent',[event('hit',resolved=True,damage=0,outcome='hit')],[[]]);test('light',[hit(outcome='hit')],[['fight_light']]);test('heavy',[hit(outcome='hit',attack='heavy')],[['fight_heavy']]);test('heavy critical',[hit(outcome='hit',attack='heavy',critical=True)],[['fight_heavy','critical_flash']]);test('real compound critical resisted',[hit(outcome='resisted',critical=True)],[['resisted','critical_flash']]);test('effective',[hit(outcome='hit',effective=True)],[['fight_light','effective_flash']]);test('critical takes accent precedence',[hit(outcome='hit',critical=True,effective=True)],[['fight_light','critical_flash']]);test('actual high kick',[hit(outcome='hit',attack='high_kick')],[['kick_power']]);test('grounded',[hit(outcome='hit',attack='grounded')],[['grounded']]);test('AoE per target dedupe',[event('area_activation',committed=True),event('area_activation',committed=True),hit(target='1',outcome='hit'),hit(target='1',outcome='hit'),hit(target='2',outcome='hit')],[['area_pulse'],[],['fight_light'],[],['fight_light']]);test('charge lifecycle',[event('charge_state',active=True),event('charge_state',active=True),event('charge_ready',committed=True),event('charge_ready',committed=True),event('charge_release',committed=True),event('charge_release',committed=True)],[['start:charge_loop'],[],['charge_ready'],[],['stop:charge_loop','charge_release'],[]]);test('canceled charge',[event('charge_state',active=True),event('charge_cancel'),event('charge_release',committed=False)],[['start:charge_loop'],['stop:charge_loop'],[]]);test('unstarted ready silent',[event('charge_ready',committed=True)],[[]]);test('spin once',[event('spin',committed=False),event('spin',committed=True),event('spin',committed=True)],[[],['spin_sweep'],[]]);test('boss visible and committed',[event('warning',cue='boss_warning_a',visible=False,committed=True),event('warning',cue='boss_warning_a',visible=True,committed=True),event('warning',cue='boss_warning_a',visible=True,committed=True)],[[],['boss_warning_a'],[]]);test('other boss',[event('warning',cue='boss_warning_b',visible=True,committed=True)],[['boss_warning_b']]);test('area warning',[event('warning',cue='area_warning',visible=True,committed=True)],[['area_warning']]);test('actual throw only',[event('throw_release',resolved=True,actual_release=False),event('throw_release',resolved=True,actual_release=True),event('throw_release',resolved=True,actual_release=True)],[[],['throw_release'],[]]);test('actual launch only',[event('launch',resolved=True,actual_launch=False),event('launch',resolved=True,actual_launch=True,episode='1'),event('launch',resolved=True,actual_launch=True,episode='1')],[[],['launch_rise'],[]]);test('ground contact only',[event('landing',ground_contact=False,impulse_ns=50,intensity=.8),event('landing',ground_contact=True,impulse_ns=50,intensity=.8),event('landing',ground_contact=True,impulse_ns=50,intensity=.8)],[[],['land_heavy'],[]]);test('weak landing no heavy',[event('landing',ground_contact=True,impulse_ns=10,intensity=.2)],[[]]);test('vehicle collision episode pair dedupe',[event('collision',actor='car',target='wall',resolved=True,separated_episode=True,intensity=.8,material='vehicle',episode='1'),event('collision',actor='wall',target='car',resolved=True,separated_episode=True,intensity=.8,material='vehicle',episode='1'),event('collision',actor='car',target='wall',resolved=True,separated_episode=True,intensity=.8,material='vehicle',episode='2')],[['vehicle_slam'],[],['vehicle_slam']]);test('solid wall and floor distinct nonfracture',[event('collision',resolved=True,separated_episode=True,intensity=.5,material='wall',episode='1'),event('collision',resolved=True,separated_episode=True,intensity=.5,material='floor',episode='2')],[['wall_hit'],['floor_hit']]);test('sustained contact no crash',[event('collision',resolved=True,separated_episode=False,intensity=.9,material='vehicle')],[[]]);test('minor vs moderate car',[event('collision',resolved=True,separated_episode=True,intensity=.2,material='vehicle',episode='1'),event('collision',resolved=True,separated_episode=True,intensity=.5,material='vehicle',episode='2')],[['body_light'],['body_heavy']]);test('floor fracture edge',[event('fracture',resolved=True,state_changed=False,material='floor'),event('fracture',resolved=True,state_changed=True,material='floor',new_state='broken'),event('fracture',resolved=True,state_changed=True,material='floor',new_state='broken')],[[],['floor_crater'],[]]);test('wall fracture edge',[event('fracture',resolved=True,state_changed=True,material='wall',new_state='broken')],[['wall_fracture']]);test('vehicle progression',[event('fracture',resolved=True,state_changed=True,material='vehicle',new_state=2),event('fracture',resolved=True,state_changed=True,material='vehicle',new_state=3)],[['crumple_deep'],['crumple_deep']]);test('cutout once and boost disabled',[event('boost',active=True,propulsion=True),event('propulsion',failed=True),event('propulsion',failed=True),event('boost',active=True,propulsion=True)],[['boost_start','start:boost_loop'],['stop:boost_loop','mechanical_fail','engine_cutout'],[],[]]);test('coasting scrape after failure',[event('propulsion',failed=True),event('scrape',moving_contact=True,relative_speed_mps=3),event('scrape',moving_contact=False,relative_speed_mps=0)],[['mechanical_fail','engine_cutout'],['start:wheel_scrape'],['stop:wheel_scrape']]);test('reset clears loop and failure latch',[event('boost',active=True,propulsion=True),event('reset'),event('propulsion',failed=True),event('reset'),event('boost',active=True,propulsion=True)],[['boost_start','start:boost_loop'],['stop:boost_loop'],['mechanical_fail','engine_cutout'],[],['boost_start','start:boost_loop']]);test('boost without propulsion silent',[event('boost',active=True,propulsion=False)],[[]]);test('scrape speed threshold',[event('scrape',moving_contact=True,relative_speed_mps=.2)],[[]]);test('same hit after reset',[hit(outcome='hit'),event('reset'),hit(outcome='hit')],[['fight_light'],[],['fight_light']]);test('new activation new hit',[hit(outcome='hit',activation='1'),hit(outcome='hit',activation='2')],[['fight_light'],['fight_light']]);assert all(x['pass'] for x in results);return {'count':len(results),'passed':sum(x['pass'] for x in results),'scope':'local adapter reference only, not actual runtime; production scheduler separate','tests':results}
if __name__=='__main__':print(json.dumps(tests(),indent=2))

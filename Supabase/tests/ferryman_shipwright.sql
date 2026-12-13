begin;
create function pg_temp.cmd(p uuid,op text,t text default '', extras jsonb default '{}') returns jsonb language sql as $$
 select public.ship_command(p,gen_random_uuid(),jsonb_build_object('action',op,'target',t,'revision',(public.ship_state(p)->>'revision')::int)||extras)
$$;
do $$
declare a uuid:=gen_random_uuid(); b uuid:=gen_random_uuid(); p uuid; k text; s jsonb; req jsonb; rid uuid:=gen_random_uuid();
 heat jsonb; race uuid; sailors uuid[]; i int; before_count int;
begin
 insert into public.player_profiles(player_profile_id) values(a),(b);
 update public.hub_settings set multiplayer_unlocked=true where settings_id=1;
 if public.hub_enqueue_allowed(a) is null or (public.hub_unlock_service(a)->>'success')::boolean then raise exception 'legacy grant'; end if;
 begin perform pg_temp.cmd(a,'accept');raise exception 'premature accept';exception when others then if sqlerrm<>'ship_repair_required' then raise; end if;end;
 foreach k in array array['sewer_wood','bent_brackets','frayed_rope','torn_tarp'] loop perform pg_temp.cmd(b,'collect',k);end loop;
 begin perform pg_temp.cmd(b,'collect','sewer_wood');raise exception 'duplicate salvage';exception when others then if sqlerrm<>'ship_objective_unavailable' then raise;end if;end;
 -- A resolved sewer battle grants one persistent raw salvage even before repair.
 insert into public.authoritative_pve_battles(battle_id,player_profile_id,start_command_id,status,battle_kind,seed,manifest_hash,config_hash,encounter_id,reward_tier,reward_config_version,reward_config_hash,expires_at,state_json)
 values(rid,b,'salvage-test','active','boss',1,'test','test','sewer_clog_final','standard',1,repeat('0',64),now()+interval '1 hour','{}');
 update public.authoritative_pve_battles set status='completed',terminal_outcome='victory',terminal_at=now() where battle_id=rid;
 update public.authoritative_pve_battles set status='completed' where battle_id=rid;
 if (select sum(quantity) from public.equipment_materials where player_profile_id=b)<>21 then raise exception 'sewer battle reward replay'; end if;
 insert into public.equipment_workbench(player_profile_id,luminarian_repaired_at) values(a,now()),(b,now());
 perform pg_temp.cmd(a,'accept');
 begin perform pg_temp.cmd(a,'launch');raise exception 'premature launch';exception when others then if sqlerrm<>'ship_wrong_stage' then raise; end if;end;
 begin perform pg_temp.cmd(a,'deliver','hull');raise exception 'free hull';exception when others then if sqlerrm<>'ship_materials_required' then raise; end if;end;
 foreach k in array array['sewer_wood','bent_brackets','frayed_rope','torn_tarp'] loop perform pg_temp.cmd(a,'collect',k);end loop;
 perform pg_temp.cmd(a,'deliver','hull');s:=pg_temp.cmd(a,'deliver','rig','{"sail":"moss"}');
 if s->>'sail'<>'moss' or public.hub_enqueue_allowed(a) is null then raise exception 'rig delivery';end if;
 perform pg_temp.cmd(a,'launch');
 if public.hub_enqueue_allowed(a) is not null or public.hub_enqueue_allowed(b) is null then raise exception 'profile launch';end if;
 perform pg_temp.cmd(a,'cross','harbor');
 begin perform pg_temp.cmd(a,'cross','shoals');raise exception 'crossed on cutter';exception when others then if sqlerrm<>'ship_route_locked' then raise;end if;end;
 insert into public.equipment_materials values (a,'mined','raw',6),(a,'staked','refined',3),(a,'gas','refined',2)
 on conflict(player_profile_id,affinity,grade) do update set quantity=excluded.quantity;
 begin perform pg_temp.cmd(a,'build','shoalrunner','{"hull":"shoalrunner","pennant":"glasswater"}');raise exception 'unearned flag';exception when others then if sqlerrm<>'ship_part_locked' then raise;end if;end;
 req:=jsonb_build_object('action','build','target','shoalrunner','hull','shoalrunner','pennant','bare','revision',(public.ship_state(a)->>'revision')::int);
 rid:=gen_random_uuid(); perform public.ship_command(a,rid,req);perform public.ship_command(a,rid,req);
 if exists(select 1 from public.equipment_materials where player_profile_id=a and quantity<>0) then raise exception 'upgrade expense';end if;
 perform pg_temp.cmd(a,'fit','','{"hull":"cutter","sail":"ember","pennant":"bare"}');
 perform pg_temp.cmd(a,'cross','shoals');perform pg_temp.cmd(a,'survey');perform pg_temp.cmd(a,'fit','','{"hull":"cutter","sail":"ember","pennant":"glasswater"}');
 perform pg_temp.cmd(a,'cross','loomville');
 if (public.ship_state(a)->>'port')<>'loomville' or public.ship_state(b)->>'stage'<>'0' then raise exception 'return or isolation';end if;
 update public.hub_settings set multiplayer_unlocked=false;
 if public.hub_enqueue_allowed(a) is null then raise exception 'disabled harbor';end if;
 update public.hub_settings set multiplayer_unlocked=true;
 -- A second player pre-stocked all raw materials without taking the supply caches.
 perform pg_temp.cmd(b,'accept');
 perform pg_temp.cmd(b,'deliver','hull');perform pg_temp.cmd(b,'deliver','rig');perform pg_temp.cmd(b,'launch');
 heat:=public.harbor_race_command(a,'join',null,'trial',1,0,false);race:=(heat->>'race')::uuid;
 if not (heat->>'started')::boolean or jsonb_array_length(heat->'course')<>6 then raise exception 'trial setup';end if;
 -- No completed leg or pennant from elapsed time alone.
 heat:=public.harbor_race_command(a,'helm',race,'trial',2,1,true);
 if (heat->'boats'->0->>'gate')::int<>0 then raise exception 'skipped buoy';end if;
 perform public.harbor_race_command(a,'leave',race,'trial',3,0,false);
 sailors:=array[a,b,gen_random_uuid(),gen_random_uuid(),gen_random_uuid()];
 for i in 1..5 loop
  p:=sailors[i];
  if i>2 then insert into public.player_profiles(player_profile_id) values(p);insert into public.profile_ships(player_profile_id,stage) values(p,4);end if;
  heat:=public.harbor_race_command(p,'join',null,'regatta',1,0,false);
  if i=1 then race:=(heat->>'race')::uuid;end if;
  if i<5 and (heat->>'race')::uuid<>race then raise exception 'split grid';end if;
  if (heat->>'started')::boolean<>(i=4) then raise exception 'four-skippers countdown';end if;
  if i=5 and (heat->>'race')::uuid=race then raise exception 'overfilled grid';end if;
 end loop;
 update public.harbor_races set starts_at=clock_timestamp()-interval '45 seconds' where id=race;
 -- Place the boat immediately before the last buoy and exercise the actual finish and reward writer.
 update public.harbor_racers set gate=5,x=-1,z=0,simulated=clock_timestamp()-interval '0.4 seconds' where race_id=race and player_profile_id=a;
 heat:=public.harbor_race_command(a,'helm',race,'regatta',4,0,false);
 if not (public.ship_state(a)->'recovered' ? 'regatta_finish') then raise exception 'regatta prize';end if;
 perform pg_temp.cmd(a,'fit','','{"hull":"cutter","sail":"linen","pennant":"regatta"}');
 if has_function_privilege('authenticated','public.ship_command(uuid,uuid,jsonb)','execute') or has_table_privilege('authenticated','public.profile_ships','update') then raise exception 'private profile writes';end if;
end $$;
rollback;

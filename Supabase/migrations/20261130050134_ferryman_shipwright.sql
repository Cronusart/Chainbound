-- The profile row is also the lock used by equipment and battle loot writers.
create table public.profile_ships (
    player_profile_id uuid primary key references public.player_profiles on delete cascade,
    stage int not null default 0 check (stage between 0 and 4),
    revision int not null default 0,
    recovered text[] not null default '{}',
    shoalrunner boolean not null default false,
    surveyed boolean not null default false,
    tracked text not null default '',
    port text not null default 'loomville',
    hull text not null default 'cutter',
    sail text not null default 'linen',
    pennant text not null default 'bare'
);
create table public.ship_requests (
    player_profile_id uuid references public.profile_ships on delete cascade,
    request_id uuid, command jsonb not null, primary key(player_profile_id,request_id)
);
create table public.ship_recipes (
    recipe text, affinity text, grade text references public.equipment_grades,
    quantity int not null check(quantity>0), primary key(recipe,affinity,grade)
);
insert into public.ship_recipes values
 ('hull','sewer_wood','raw',8),('hull','bent_brackets','raw',4),
 ('rig','frayed_rope','raw',5),('rig','torn_tarp','raw',3),
 ('shoalrunner','mined','raw',6),('shoalrunner','staked','refined',3),('shoalrunner','gas','refined',2);
alter table public.profile_ships enable row level security;
alter table public.ship_requests enable row level security;
alter table public.ship_recipes enable row level security;
revoke all on public.profile_ships,public.ship_requests,public.ship_recipes from public,anon,authenticated;
grant select,insert,update on public.profile_ships,public.ship_requests to service_role;
grant select on public.ship_recipes to service_role;

create function public.ship_state(p_profile_id uuid) returns jsonb language sql stable set search_path='' as $$
 select jsonb_build_object('success',true,'player_profile_id',p.player_profile_id,
   'repaired',w.luminarian_repaired_at is not null,'stage',coalesce(s.stage,0),'revision',coalesce(s.revision,0),
   'recovered',coalesce(s.recovered,'{}'),'shoalrunner',coalesce(s.shoalrunner,false),'surveyed',coalesce(s.surveyed,false),
   'tracked',coalesce(s.tracked,''),'port',coalesce(s.port,'loomville'),
   'hull',coalesce(s.hull,'cutter'),'sail',coalesce(s.sail,'linen'),'pennant',coalesce(s.pennant,'bare'),
   'ingredients',(select jsonb_agg(to_jsonb(r)||jsonb_build_object('owned',coalesce(m.quantity,0)) order by r.recipe,r.affinity)
      from public.ship_recipes r left join public.equipment_materials m on m.player_profile_id=p_profile_id
      and m.affinity=r.affinity and m.grade=r.grade))
 from public.player_profiles p left join public.equipment_workbench w using(player_profile_id)
 left join public.profile_ships s using(player_profile_id) where p.player_profile_id=p_profile_id
$$;

create or replace function public.hub_enqueue_allowed(p_profile_id uuid) returns text
language sql stable security definer set search_path='' as $$
 select case when not exists(select 1 from public.hub_settings where settings_id=1 and multiplayer_unlocked) then 'hub_locked'
             when not exists(select 1 from public.profile_ships where player_profile_id=p_profile_id and stage=4) then 'ship_required' end
$$;
create or replace function public.hub_config_service(p_profile_id uuid) returns jsonb
language sql stable security definer set search_path='' as $$
 select jsonb_build_object('success',true,'error','','multiplayer_unlocked',exists(select 1 from public.hub_settings where settings_id=1 and multiplayer_unlocked),
   'hub_unlocked',exists(select 1 from public.profile_ships where player_profile_id=p_profile_id and stage=4),
   'queue_open',public.hub_enqueue_allowed(p_profile_id) is null)
$$;
-- Legacy clients can check their existing permission here. Conversation cannot confer it.
create or replace function public.hub_unlock_service(p_profile_id uuid) returns jsonb
language sql stable security definer set search_path='' as $$
 select jsonb_build_object('success',gate is null,'error',coalesce(gate,'')) from public.hub_enqueue_allowed(p_profile_id) gate
$$;
alter function public.hub_presence_card_service(text) rename to hub_presence_card_with_wearables;
create function public.hub_presence_card_service(p_ugs_player_id text) returns jsonb
language sql stable security definer set search_path='' as $$
 select public.hub_presence_card_with_wearables(p_ugs_player_id) || jsonb_build_object('ship',
   (select jsonb_build_object('hull',s.hull,'sail',s.sail,'pennant',s.pennant,'revision',s.revision)
    from public.profile_ships s join public.hub_identities h using(player_profile_id)
    where s.stage=4 and h.ugs_player_id=btrim(p_ugs_player_id)))
$$;

create function public.ship_command(p_profile_id uuid,p_request_id uuid,p_command jsonb) returns jsonb
language plpgsql set search_path='' as $$
declare
 s public.profile_ships; previous jsonb; op text:=p_command->>'action'; target text:=p_command->>'target';
 bill text; ingredient public.ship_recipes; family text; amount int;
begin
 if op='state' then return public.ship_state(p_profile_id); end if;
 perform public.equipment_lock_profile(p_profile_id);
 if p_request_id is null then raise exception 'ship_request_required'; end if;
 if op<>'collect' and not exists(select 1 from public.equipment_workbench where player_profile_id=p_profile_id and luminarian_repaired_at is not null)
 then raise exception 'ship_repair_required'; end if;
 insert into public.profile_ships(player_profile_id) values(p_profile_id) on conflict do nothing;
 select * into strict s from public.profile_ships where player_profile_id=p_profile_id;
 select command into previous from public.ship_requests where player_profile_id=p_profile_id and request_id=p_request_id;
 if found then
   if previous<>p_command then raise exception 'ship_request_conflict'; end if;
   return public.ship_state(p_profile_id);
 end if;
 if (p_command->>'revision')::int is distinct from s.revision then raise exception 'ship_changed'; end if;

 case op
 when 'accept' then
   if s.stage<>0 then raise exception 'ship_wrong_stage'; end if;
   s.stage:=1;
 when 'collect' then
   if target is null or target not in ('sewer_wood','bent_brackets','frayed_rope','torn_tarp') or target=any(s.recovered)
     then raise exception 'ship_objective_unavailable'; end if;
   select quantity into strict amount from public.ship_recipes where affinity=target and recipe in ('hull','rig');
   s.recovered:=array_append(s.recovered,target);
   insert into public.equipment_materials values(p_profile_id,target,'raw',amount)
     on conflict(player_profile_id,affinity,grade) do update set quantity=equipment_materials.quantity+excluded.quantity;
 when 'deliver' then
   if s.stage=1 and target='hull' then bill:='hull';
   elsif s.stage=2 and target='rig' then bill:='rig';
   else raise exception 'ship_objectives_required'; end if;
   s.stage:=s.stage+1;
 when 'launch' then
   if s.stage<>3 then raise exception 'ship_wrong_stage'; end if;
   s.stage:=4;
 when 'track' then
   if target is null or target not in ('','hull','rig','shoalrunner') then raise exception 'ship_unknown_recipe'; end if;
   s.tracked:=target;
 when 'fit','build' then
   if s.stage<>4 then raise exception 'ship_launch_required'; end if;
   if op='build' then
     if target is distinct from 'shoalrunner' or s.shoalrunner then raise exception 'ship_wrong_stage'; end if;
     bill:='shoalrunner'; s.shoalrunner:=true;
   end if;
   s.hull:=p_command->>'hull'; s.pennant:=p_command->>'pennant';
   if s.hull is null or s.hull not in ('cutter','shoalrunner') or (s.hull='shoalrunner' and not s.shoalrunner)
      or s.pennant is null or s.pennant not in ('bare','glasswater','regatta') or (s.pennant='regatta' and not ('regatta_finish'=any(s.recovered))) or (s.pennant='glasswater' and not s.surveyed)
      then raise exception 'ship_part_locked'; end if;
 when 'cross' then
   if s.stage<>4 or target is null or target not in ('loomville','harbor','shoals') then raise exception 'ship_route_locked'; end if;
   if target='harbor' and public.hub_enqueue_allowed(p_profile_id) is not null then raise exception 'ship_harbor_closed'; end if;
   if target='shoals' and not s.shoalrunner then raise exception 'ship_route_locked'; end if;
   s.port:=target;
 when 'survey' then
   if s.stage<>4 or not s.shoalrunner or s.port<>'shoals' or s.surveyed then raise exception 'ship_objective_unavailable'; end if;
   s.surveyed:=true;
 else raise exception 'ship_unknown_action';
 end case;
 if op in ('fit','build','launch') or (op='deliver' and target='rig') then
   s.sail:=coalesce(nullif(p_command->>'sail',''),s.sail);
   if s.sail not in ('linen','tide','ember','moss') then raise exception 'ship_part_locked'; end if;
 end if;
 if bill is not null then
   for ingredient in select * from public.ship_recipes where recipe=bill order by affinity,grade loop
     update public.equipment_materials set quantity=quantity-ingredient.quantity where player_profile_id=p_profile_id
       and affinity=ingredient.affinity and grade=ingredient.grade and quantity>=ingredient.quantity;
     if not found then raise exception 'ship_materials_required'; end if;
   end loop;
   if s.tracked=bill then s.tracked:=''; end if;
 end if;
 update public.profile_ships set stage=s.stage,recovered=s.recovered,revision=s.revision+1,tracked=s.tracked,
  shoalrunner=s.shoalrunner,surveyed=s.surveyed,port=s.port,hull=s.hull,sail=s.sail,pennant=s.pennant where player_profile_id=p_profile_id;
 insert into public.ship_requests values(p_profile_id,p_request_id,p_command);
 return public.ship_state(p_profile_id);
end $$;
revoke all on function public.ship_state(uuid), public.ship_command(uuid,uuid,jsonb), public.hub_presence_card_service(text) from public,anon,authenticated;
grant execute on function public.ship_state(uuid), public.ship_command(uuid,uuid,jsonb), public.hub_presence_card_service(text) to service_role;

-- One salvage roll per resolved sewer encounter, independent of the Ferryman quest.
create table public.ship_sewer_drops(
 battle_id uuid primary key references public.authoritative_pve_battles on delete cascade,
 affinity text not null
);
alter table public.ship_sewer_drops enable row level security;
revoke all on public.ship_sewer_drops from public,anon,authenticated;
create function public.ship_award_sewer_drop() returns trigger language plpgsql security definer set search_path='' as $$
declare family text;
begin
 if new.status <> 'completed' or left(coalesce(new.encounter_id,''),6)<>'sewer_'
    or coalesce(new.terminal_outcome,new.state_json->>'defeatLootOutcome','') not in ('victory','capture') then return new; end if;
 perform public.equipment_lock_profile(new.player_profile_id);
 select affinity into strict family from public.ship_recipes where recipe in ('hull','rig') order by random() limit 1;
 insert into public.ship_sewer_drops values(new.battle_id,family) on conflict do nothing;
 if found then
   insert into public.equipment_materials values(new.player_profile_id,family,'raw',1)
   on conflict(player_profile_id,affinity,grade) do update set quantity=equipment_materials.quantity+excluded.quantity;
 end if;
 return new;
end $$;
revoke all on function public.ship_award_sewer_drop() from public,anon,authenticated;
create trigger ship_sewer_terminal after insert or update of status,terminal_outcome on public.authoritative_pve_battles
 for each row execute function public.ship_award_sewer_drop();

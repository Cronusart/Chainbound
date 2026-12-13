create table public.harbor_races(
 id uuid primary key default gen_random_uuid(), mode text not null check(mode in ('trial','regatta')),
 created_at timestamptz not null default now(), starts_at timestamptz,
 course jsonb not null default '[{"x":12,"z":0},{"x":14,"z":9},{"x":0,"z":12},{"x":-12,"z":6},{"x":-9,"z":-5},{"x":0,"z":0}]'
);
create table public.harbor_racers(
 race_id uuid references public.harbor_races on delete cascade, player_profile_id uuid references public.player_profiles on delete cascade,
 lane int not null check(lane between 0 and 3), x float8 not null default 0, z float8 not null, heading float8 not null default 0,
 turn int not null default 0, trimmed boolean not null default false, gate int not null default 0,
 finished_ms int, seen timestamptz not null default now(), simulated timestamptz not null default now(),
 seq int not null default 0, active boolean not null default true, look jsonb not null,
 primary key(race_id,player_profile_id)
);
create unique index harbor_active_racer on public.harbor_racers(player_profile_id) where active;
create unique index harbor_active_lane on public.harbor_racers(race_id,lane) where active;
create index harbor_waiting_grid on public.harbor_races(created_at) where starts_at is null and mode='regatta';
alter table public.harbor_races enable row level security;
alter table public.harbor_racers enable row level security;
revoke all on public.harbor_races,public.harbor_racers from public,anon,authenticated;
grant select,insert,update,delete on public.harbor_races,public.harbor_racers to service_role;

create function public.harbor_race_command(p_profile uuid,p_action text,p_race uuid,p_mode text,p_seq int,p_turn int,p_trim boolean)
returns jsonb language plpgsql set search_path='' as $$
declare
 race public.harbor_races; sailor public.harbor_racers; ship public.profile_ships;
 stamp timestamptz:=clock_timestamp(); elapsed float8; dt float8; speed float8; target jsonb; idx int; members int;
begin
 perform public.equipment_lock_profile(p_profile);
 if p_action<>'leave' and public.hub_enqueue_allowed(p_profile) is not null then raise exception 'race_harbor_closed'; end if;
 if p_action='join' then
   if p_mode is null or p_mode not in ('trial','regatta') then raise exception 'race_mode_invalid'; end if;
   -- Allocate the last seat and schedule the countdown as a single transaction.
   perform pg_advisory_xact_lock(188591,1);
   select r.* into race from public.harbor_races r join public.harbor_racers a on a.race_id=r.id
     where a.active and a.player_profile_id=p_profile for update of r;
   if found and (race.created_at<stamp-interval '12 minutes' or exists(select 1 from public.harbor_racers where race_id=race.id and player_profile_id=p_profile and seen<stamp-interval '30 seconds')) then
     update public.harbor_racers set active=false where race_id=race.id and player_profile_id=p_profile;
     race.id:=null;
   end if;
   if race.id is null then
     if p_mode='regatta' then
       select r.* into race from public.harbor_races r where r.starts_at is null and r.mode='regatta' and r.created_at>stamp-interval '10 minutes'
         and (select count(*) from public.harbor_racers a where a.race_id=r.id and a.active and a.seen>stamp-interval '30 seconds')<4
         order by r.created_at limit 1 for update;
     end if;
     if race.id is null then insert into public.harbor_races(mode) values(p_mode) returning * into race; end if;
     update public.harbor_racers set active=false where race_id=race.id and active and seen<stamp-interval '30 seconds';
     select min(i) into idx from generate_series(0,3) i where not exists
        (select 1 from public.harbor_racers a where a.race_id=race.id and a.active and a.lane=i);
     select * into strict ship from public.profile_ships where player_profile_id=p_profile;
     insert into public.harbor_racers(race_id,player_profile_id,lane,z,look) values(race.id,p_profile,idx,(idx-1.5)*.65,
       jsonb_build_object('hull',ship.hull,'sail',ship.sail,'pennant',ship.pennant))
       on conflict(race_id,player_profile_id) do update set lane=excluded.lane,z=excluded.z,active=true,seen=stamp,look=excluded.look;
     select count(*) into members from public.harbor_racers where race_id=race.id and active;
     if p_mode='trial' or members=4 then
       update public.harbor_races set starts_at=stamp+interval '3 seconds' where id=race.id returning * into race;
     end if;
   end if;
 else
   select r.* into race from public.harbor_races r join public.harbor_racers a on a.race_id=r.id
     where r.id=p_race and a.player_profile_id=p_profile and a.active for update of r;
   if not found then raise exception 'race_session_ended'; end if;
 end if;
 if p_action='leave' then
   update public.harbor_racers set active=false where race_id=race.id and player_profile_id=p_profile;
   if race.starts_at is null and not exists(select 1 from public.harbor_racers where race_id=race.id and active) then delete from public.harbor_races where id=race.id; end if;
   return jsonb_build_object('success',true);
 elsif p_action not in ('join','helm') then raise exception 'race_action_invalid'; end if;
 if race.created_at<stamp-interval '12 minutes' then raise exception 'race_session_ended'; end if;
 select * into strict sailor from public.harbor_racers where race_id=race.id and player_profile_id=p_profile;
 if race.starts_at is not null and stamp>race.starts_at and sailor.finished_ms is null then
   -- Only the server advances the course. Pausing packets stops the boat after one second.
   sailor.simulated:=greatest(sailor.simulated,race.starts_at);
   elapsed:=greatest(0,least(1.0,extract(epoch from stamp-sailor.simulated)));
   while elapsed>.00001 loop
     dt:=least(.08,elapsed); elapsed:=elapsed-dt;
     sailor.heading:=sailor.heading+sailor.turn*dt*1.85;
     speed:=case when not sailor.trimmed then 3.0 when abs(sin(sailor.heading))>.45 then 4.25 else 2.4 end;
     sailor.x:=greatest(-22,least(22,sailor.x+cos(sailor.heading)*dt*speed));
     sailor.z:=greatest(-14,least(17,sailor.z+sin(sailor.heading)*dt*speed));
     target:=race.course->sailor.gate;
     if (sailor.x-(target->>'x')::float8)^2+(sailor.z-(target->>'z')::float8)^2<=2.6^2 then
       sailor.gate:=sailor.gate+1;
       if sailor.gate=jsonb_array_length(race.course) then
          sailor.finished_ms:=round((extract(epoch from stamp-race.starts_at)-elapsed)*1000)::int;
          exit;
       end if;
     end if;
   end loop;
 end if;
 if p_action='helm' and p_seq>sailor.seq then
   sailor.turn:=greatest(-1,least(1,p_turn)); sailor.trimmed:=coalesce(p_trim,false); sailor.seq:=p_seq;
 end if;
 update public.harbor_racers set x=sailor.x,z=sailor.z,heading=sailor.heading,turn=sailor.turn,trimmed=sailor.trimmed,seq=sailor.seq,
   gate=sailor.gate,finished_ms=sailor.finished_ms,simulated=stamp,seen=stamp where race_id=race.id and player_profile_id=p_profile;
 if sailor.finished_ms is not null and race.mode='regatta' then
   update public.profile_ships set recovered=array_append(recovered,'regatta_finish'),revision=revision+1
      where player_profile_id=p_profile and not ('regatta_finish'=any(recovered));
 end if;
 return jsonb_build_object('success',true,'race',race.id,'mode',race.mode,'course',race.course,'seq',sailor.seq,
    'started',race.starts_at is not null,'elapsed',coalesce(extract(epoch from stamp-race.starts_at),0),
    'best_ms',(select min(a.finished_ms) from public.harbor_racers a join public.harbor_races r on r.id=a.race_id
               where a.player_profile_id=p_profile and r.mode=race.mode),
    'boats',(select jsonb_agg(jsonb_build_object('lane',a.lane,'mine',a.player_profile_id=p_profile,'look',a.look,'x',a.x,'z',a.z,
        'heading',a.heading,'gate',a.gate,'finished_ms',coalesce(a.finished_ms,0)) order by a.lane)
        from public.harbor_racers a where a.race_id=race.id and (a.active or a.finished_ms is not null)));
end $$;
revoke all on function public.harbor_race_command(uuid,text,uuid,text,int,int,boolean) from public,anon,authenticated;
grant execute on function public.harbor_race_command(uuid,text,uuid,text,int,int,boolean) to service_role;

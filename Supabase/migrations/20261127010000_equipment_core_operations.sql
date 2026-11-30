-- A prepared edit reserves ingredients and pins one roll until finalized. The wallet
-- can renew the signing transaction for that result after an expired blockhash.
create table public.equipment_chain_operations (
    operation_id uuid primary key, player_profile_id uuid not null references public.player_profiles on delete cascade,
    instance_id uuid not null references public.equipment_instances on delete cascade, wallet text not null, cluster text not null,
    slot integer not null check (slot between 1 and 2), pool text not null, removing boolean not null,
    revision integer not null, next_modifiers jsonb not null, confirmed boolean not null default false,
    unique(instance_id, revision)
);
create unique index equipment_one_pending_edit on public.equipment_chain_operations(instance_id) where not confirmed;
create index equipment_pending_by_profile on public.equipment_chain_operations(player_profile_id) where not confirmed;
alter table public.equipment_chain_operations enable row level security;
revoke all on public.equipment_chain_operations from public, anon, authenticated;
grant select on public.equipment_chain_operations to service_role;

create or replace function public.equipment_pending_edits(p_profile_id uuid) returns jsonb
language sql stable set search_path='' as $$
    select coalesce(jsonb_agg(jsonb_build_object(
        'action',case when removing then 'clear' else 'modify' end,'player_profile_id',player_profile_id,
        'instance_id',instance_id,'request_id',operation_id,'modifier_slot',slot,'pool',pool,'wallet',wallet)
        order by instance_id),'[]')
    from public.equipment_chain_operations where player_profile_id=p_profile_id and not confirmed
$$;

create function public.equipment_pending_edit_guard() returns trigger language plpgsql set search_path = '' as $$
begin
    if (new.equipped,new.locked_until,new.player_profile_id) is distinct from
       (old.equipped,old.locked_until,old.player_profile_id) and exists
       (select 1 from public.equipment_chain_operations where instance_id = old.instance_id and not confirmed)
    then raise exception 'equipment_craft_pending'; end if;
    return new;
end $$;
create trigger equipment_pending_edit_guard before update on public.equipment_instances
for each row execute function public.equipment_pending_edit_guard();

create function public.equipment_prepare_chain(p_profile uuid, p_operation uuid, p_instance uuid, p_wallet text,
    p_cluster text, p_slot int, p_pool text, p_remove boolean) returns jsonb
language plpgsql security definer set search_path='' as $$
declare
    i public.equipment_instances; d public.equipment_definitions; o public.equipment_chain_operations;
    e public.equipment_effects; next_mods jsonb; strength int; ingredient record; reserved_ram bigint;
begin
    perform public.equipment_lock_profile(p_profile);
    if not public.equipment_wallet_active(p_profile,p_wallet) then raise exception 'active_bound_wallet_required'; end if;
    select * into strict i from public.equipment_instances where player_profile_id=p_profile and instance_id=p_instance for update;
    if i.asset_address is not null and i.asset_wallet_address is distinct from p_wallet then raise exception 'equipment_wallet_mismatch'; end if;
    select * into strict d from public.equipment_definitions where definition_id=i.definition_id;
    select * into o from public.equipment_chain_operations where operation_id=p_operation;
    if found then
        if (o.player_profile_id,o.instance_id,o.wallet,o.cluster,o.slot,o.pool,o.removing) is distinct from
           (p_profile,p_instance,p_wallet,p_cluster,p_slot,p_pool,p_remove) then raise exception 'equipment_request_conflict'; end if;
    else
        if p_slot not in (1,2) or p_slot is null or p_pool is null or p_remove is null or p_cluster <> 'devnet'
            then raise exception 'invalid_equipment_edit'; end if;
        if i.locked_until>now() then raise exception 'equipment_slot_committed'; end if;
        if i.equipped then raise exception 'unequip_before_modifying'; end if;
        if exists (select 1 from public.equipment_chain_operations where instance_id=p_instance and not confirmed)
            then raise exception 'equipment_craft_pending'; end if;
        if p_remove then
            if i.asset_address is null or not exists (select 1 from jsonb_array_elements(i.modifiers) m
                where (m->>'modifier_slot')::int=p_slot) then raise exception 'equipment_slot_empty'; end if;
            select coalesce(jsonb_agg(m),'[]') into next_mods from jsonb_array_elements(i.modifiers) m
                where (m->>'modifier_slot')::int<>p_slot;
            update public.equipment_workbench set picks=picks-1 where player_profile_id=p_profile and picks>0;
            if not found then raise exception 'unstitching_pick_required'; end if;
            select coalesce(sum(r.amount),0) into reserved_ram from public.ram_ledger_reservations r
                join public.ram_ledger_operations op on op.id=r.operation_id where op.player_profile_id=p_profile
                and r.state='active' and r.expires_at>now();
            update public.player_profiles set ram_balance=ram_balance-15
                where player_profile_id=p_profile and ram_balance-reserved_ram>=15;
            if not found then raise exception 'insufficient_ram'; end if;
            insert into public.ram_ledger_operations(operation_id,player_profile_id,wallet_address,cluster,operation_kind,
                direction,amount,state,metadata_json,settled_at) values(p_operation,p_profile,p_wallet,p_cluster,
                'equipment_modifier_clear','debit',15,'settled',jsonb_build_object('instance',p_instance,'slot',p_slot),now());
        else
            if (p_slot=2 and i.asset_address is null) or exists(select 1 from jsonb_array_elements(i.modifiers) m
                where (m->>'modifier_slot')::int=p_slot) then raise exception 'equipment_slot_unavailable'; end if;
            select fx.* into e from public.equipment_effects fx join public.equipment_pools p using(effect_id)
            where p.pool=p_pool and fx.effect_id<>i.effect_id and not exists
                (select 1 from jsonb_array_elements(i.modifiers) m where m->>'effect_id'=fx.effect_id)
            order by random() limit 1;
            if not found then raise exception 'equipment_pool_empty'; end if;
            strength:=e.min_strength+floor(random()*(e.max_strength-e.min_strength+1))::int;
            next_mods:=i.modifiers||jsonb_build_array(jsonb_build_object('modifier_slot',p_slot,'effect_id',e.effect_id,'strength',strength));
            for ingredient in select * from (values ('refined',case when p_slot=1 then 4 else 8 end),
                ('pristine',p_slot),('resonant',case when p_slot=2 then 1 else 0 end)) as bill(grade,qty) where qty>0
            loop
                update public.equipment_materials set quantity=quantity-ingredient.qty where player_profile_id=p_profile and
                    affinity=d.primary_affinity and grade=ingredient.grade and quantity>=ingredient.qty;
                if not found then raise exception 'insufficient_materials'; end if;
            end loop;
        end if;
        insert into public.equipment_chain_operations(operation_id,player_profile_id,instance_id,wallet,cluster,slot,pool,
            removing,revision,next_modifiers) values(p_operation,p_profile,p_instance,p_wallet,p_cluster,p_slot,p_pool,
            p_remove,i.revision+1,next_mods) returning * into o;
    end if;
    return jsonb_build_object('operation',to_jsonb(o),'definition',i.definition_id,'name',d.display_name,
        'innate',i.effect_id,'strength',i.strength,'previousAsset',i.asset_address);
end $$;

create function public.equipment_confirm_chain(p_profile uuid,p_operation uuid,p_asset text) returns void
language plpgsql security definer set search_path='' as $$
declare o public.equipment_chain_operations;
begin
    perform public.equipment_lock_profile(p_profile);
    select * into strict o from public.equipment_chain_operations
        where operation_id=p_operation and player_profile_id=p_profile for update;
    if o.confirmed then return; end if;
    if nullif(btrim(p_asset),'') is null then raise exception 'equipment_asset_required'; end if;
    update public.equipment_instances set asset_address=p_asset,asset_wallet_address=o.wallet,revision=o.revision,modifiers=o.next_modifiers
        where instance_id=o.instance_id and player_profile_id=p_profile and revision=o.revision-1
        and (asset_address is null or asset_address=p_asset);
    if not found then raise exception 'equipment_revision_conflict'; end if;
    update public.equipment_chain_operations set confirmed=true where operation_id=p_operation;
end $$;
revoke all on function public.equipment_prepare_chain(uuid,uuid,uuid,text,text,int,text,boolean),
    public.equipment_confirm_chain(uuid,uuid,text), public.equipment_pending_edit_guard() from public,anon,authenticated;
grant execute on function public.equipment_prepare_chain(uuid,uuid,uuid,text,text,int,text,boolean),
    public.equipment_confirm_chain(uuid,uuid,text) to service_role;

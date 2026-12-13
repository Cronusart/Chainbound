import { serve } from "https://deno.land/std@0.177.0/http/server.ts";
import { JsonMap, jsonResponse, readJsonBody, requirePost, resolveAuthenticatedProfile, str, supabaseAdmin } from "../_shared/account_helpers.ts";
serve(async (req: Request) => {
  const early = requirePost(req);
  if (early) return early;
  const body = await readJsonBody<JsonMap>(req);
  if (!body) return jsonResponse({success:false,error:"invalid_json"},400);
  const db=supabaseAdmin();
  const profile=await resolveAuthenticatedProfile(req,db,body);
  if (!profile) return jsonResponse({success:false,error:"profile_required"},403);
  const action=str(body.action), race=str(body.race);
  if (!["join","helm","leave"].includes(action) || (action!=="join" && !/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(race)) ||
      ![-1,0,1].includes(Number(body.turn)) || !Number.isSafeInteger(body.seq)) return jsonResponse({success:false,error:"invalid_helm"},400);
  const {data,error}=await db.rpc("harbor_race_command",{p_profile:profile.player_profile_id,p_action:action,p_race:race||null,
      p_mode:str(body.mode),p_seq:body.seq,p_turn:body.turn,p_trim:body.trim===true});
  if(error) return jsonResponse({success:false,error:/^race_[a-z_]+$/.test(error.message)?error.message:"race_unavailable"},409);
  return jsonResponse(data);
});

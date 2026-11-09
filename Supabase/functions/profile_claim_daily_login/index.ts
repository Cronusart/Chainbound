import { dailyLoginHandler } from "../_shared/daily_login.ts";

Deno.serve(dailyLoginHandler("profile_claim_daily_login_tx"));

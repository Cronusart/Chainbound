import { dailyLoginHandler } from "../_shared/daily_login.ts";

Deno.serve(dailyLoginHandler("profile_get_daily_login_status_tx"));

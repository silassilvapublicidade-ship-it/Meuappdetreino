// Recebe do Atalho do iPhone os batimentos e as calorias do app Saúde (Apple Watch)
// e grava no treino que aconteceu naquele horário. Autenticação: chave pessoal gerada no app.
import { createClient } from "npm:@supabase/supabase-js@2";

const sb = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const TXT = { "content-type": "text/plain; charset=utf-8", "Access-Control-Allow-Origin": "*" };
const resp = (t: string, status = 200) => new Response(t, { status, headers: TXT });

async function sha256(t: string) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].map((x) => x.toString(16).padStart(2, "0")).join("");
}
const linhas = (v: unknown) => String(v ?? "").split(/\r?\n|;/).map((x) => x.trim()).filter(Boolean);
function numeros(v: unknown) {
  return linhas(v).map((x) => Number((x.match(/-?\d+(?:[.,]\d+)?/) || [""])[0].replace(",", "."))).filter((n) => Number.isFinite(n));
}

// Datas como o Atalhos escreve: ISO, 16/12/2026 14:05, "16 de dez. de 2026 às 14:05", "Dec 16, 2026 at 2:05 PM"
const MESES: Record<string, number> = { jan: 1, fev: 2, feb: 2, mar: 3, abr: 4, apr: 4, mai: 5, may: 5, jun: 6, jul: 7, ago: 8, aug: 8, set: 9, sep: 9, out: 10, oct: 10, nov: 11, dez: 12, dec: 12 };
function data(t: string): number | null {
  t = t.trim();
  if (/^\d{4}-\d{2}-\d{2}T/.test(t)) { const ms = Date.parse(t); return Number.isFinite(ms) ? ms : null; }
  let d: number, m: number, y: number;
  let r = t.match(/(\d{1,2})\/(\d{1,2})\/(\d{2,4})/);
  if (r) { d = +r[1]; m = +r[2]; y = +r[3]; }
  else if ((r = t.match(/(\d{1,2})\s+de\s+([a-zç]+)\.?\s+de\s+(\d{4})/i))) { d = +r[1]; m = MESES[r[2].slice(0, 3).toLowerCase()]; y = +r[3]; }
  else if ((r = t.match(/([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})/))) { m = MESES[r[1].toLowerCase()]; d = +r[2]; y = +r[3]; }
  else return null;
  if (!m) return null;
  if (y < 100) y += 2000;
  const h = t.match(/(\d{1,2})[:h.](\d{2})(?:[:.](\d{2}))?\s*([AaPp]\.?\s?[Mm]\.?)?/);
  if (!h) return null;
  let hh = +h[1];
  const mm = +h[2], ss = h[3] ? +h[3] : 0, ap = h[4] ? h[4][0].toLowerCase() : "";
  if (ap === "p" && hh < 12) hh += 12;
  if (ap === "a" && hh === 12) hh = 0;
  return Date.UTC(y, m - 1, d, hh + 3, mm, ss); // horário de Brasília (UTC-3)
}
const datas = (v: unknown) => linhas(v).map(data);

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: { ...TXT, "Access-Control-Allow-Headers": "content-type", "Access-Control-Allow-Methods": "POST, OPTIONS" } });
  if (req.method !== "POST") return resp("Use POST.", 405);
  let c: Record<string, unknown> = {};
  try {
    const tipo = req.headers.get("content-type") || "";
    if (tipo.includes("application/json")) c = await req.json();
    else { const f = await req.formData(); f.forEach((v, k) => { c[k] = typeof v === "string" ? v : ""; }); }
  } catch { return resp("Não entendi os dados enviados.", 400); }
  try {
    const chave = String(c.chave || "").trim();
    if (chave.length < 16) return resp("⚠️ Falta a chave. Cole a chave do app no campo \"chave\" do atalho.", 401);
    const { data: perfil } = await sb.from("profiles").select("id").eq("saude_chave_hash", await sha256(chave)).maybeSingle();
    if (!perfil) return resp("⚠️ Chave inválida. Gere uma nova no app (Perfil › Apple Watch) e cole no atalho.", 401);

    const fcV = numeros(c.fc), fcD = datas(c.fc_hora);
    const kV = numeros(c.kcal), kD = datas(c.kcal_hora);
    const fc = fcV.map((v, i) => ({ v, t: fcD[i] })).filter((x) => x.v > 25 && x.v < 250 && x.t != null) as { v: number; t: number }[];
    const kc = kV.map((v, i) => ({ v, t: kD[i] })).filter((x) => x.v >= 0 && x.v < 500 && x.t != null) as { v: number; t: number }[];
    if (!fcV.length) return resp("⚠️ Não chegou nenhum batimento. Confira o campo \"fc\" do atalho e se o Atalhos tem acesso ao app Saúde.");
    if (!fc.length) return resp("⚠️ Chegaram batimentos, mas sem horário. Confira o campo \"fc_hora\" (Data de Início das amostras).");

    const desde = new Date(Date.now() - 36 * 3600e3).toISOString();
    const { data: treinos } = await sb.from("sessions").select("id,letter,workout_name,started_at,ended_at,dur_s")
      .eq("user_id", perfil.id).gte("started_at", desde).order("started_at", { ascending: false });
    for (const s of treinos || []) {
      const ini = Date.parse(s.started_at) - 120e3;
      const fim = (s.ended_at ? Date.parse(s.ended_at) : Date.parse(s.started_at) + (s.dur_s || 0) * 1000) + 120e3;
      const dentro = fc.filter((x) => x.t >= ini && x.t <= fim);
      if (dentro.length < 3) continue;
      const med = Math.round(dentro.reduce((a, x) => a + x.v, 0) / dentro.length);
      const max = Math.round(Math.max(...dentro.map((x) => x.v)));
      const kcal = Math.round(kc.filter((x) => x.t >= ini && x.t <= fim).reduce((a, x) => a + x.v, 0));
      const kcN = kc.filter((x) => x.t >= ini && x.t <= fim).length;
      const saude = { fc_med: med, fc_max: max, kcal: kcal || null, n: dentro.length, kcal_n: kcN, fonte: "apple", em: new Date().toISOString() };
      console.log("saude", JSON.stringify({ fcV: fcV.length, fcD: fcD.filter((x) => x != null).length, kV: kV.length, kD: kD.filter((x) => x != null).length, kcN, ex_kcal: String(c.kcal ?? "").slice(0, 60), ex_kh: String(c.kcal_hora ?? "").slice(0, 60) }));
      const { error } = await sb.from("sessions").update({ saude }).eq("id", s.id);
      if (error) throw error;
      const nome = s.letter === "CARDIO" ? String(s.workout_name || "Cardio") : `Treino ${s.letter}${s.workout_name ? " · " + s.workout_name : ""}`;
      const dica = dentro.length < 60 ? "\nℹ️ Poucas medições: inicie o treino de Musculação no Apple Watch para medir o tempo todo." : "";
      const semKcal = kcal ? "" : `\n🔥 Calorias: ${kV.length ? `recebi ${kV.length} amostras, ${kD.filter((x) => x != null).length} com horário, ${kcN} no treino` : "não recebi nenhuma (confira o campo kcal)"}`;
      return resp(`✅ ${nome}\n❤️ ${med} bpm de média (pico ${max})${kcal ? ` · 🔥 ${kcal} kcal` : ""}${semKcal}${dica}`);
    }
    return resp((treinos || []).length
      ? "⚠️ Não achei batimentos no horário do seu último treino. Inicie o treino de Musculação no Apple Watch e rode o atalho depois de salvar o treino no app."
      : "⚠️ Não achei treino salvo no app nas últimas 36 horas. Salve o treino primeiro e depois rode o atalho.");
  } catch (e) {
    console.error("saude", String((e as Error).message || e).slice(0, 300));
    return resp("⚠️ Deu um erro no servidor. Tente de novo em instantes.", 500);
  }
});

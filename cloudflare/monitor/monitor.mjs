import { DurableObject } from "cloudflare:workers";
import { needsNotification, nextState } from "./state.mjs";

const TIMEOUT_MS = 5_000;

function readConfig(env) {
  const sites = JSON.parse(env.MONITOR_SITES ?? "[]");
  const hostnamePattern = /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+hhan24\.org$/;
  const seen = new Set();
  if (!Array.isArray(sites) || !sites.length || sites.length > 25) throw new Error("Invalid monitor site count");
  for (const site of sites) {
    if (typeof site?.hostname !== "string" || site.hostname.length > 253 ||
        !hostnamePattern.test(site.hostname) || seen.has(site.hostname) ||
        typeof site.name !== "string" || !site.name.trim() || /[\x00-\x1f\x7f]/.test(site.name) || site.name.length > 100 ||
        typeof site.chatId !== "string" || !/^-?[1-9]\d{0,18}$/.test(site.chatId) ||
        (site.threadId !== undefined && (!Number.isSafeInteger(site.threadId) || site.threadId < 1))) {
      throw new Error("Invalid monitor site configuration");
    }
    seen.add(site.hostname);
  }
  if (typeof env.TELEGRAM_BOT_TOKEN !== "string" || !/^\d+:[A-Za-z0-9_-]+$/.test(env.TELEGRAM_BOT_TOKEN)) {
    throw new Error("Missing or invalid TELEGRAM_BOT_TOKEN");
  }
  return sites;
}

async function probe(hostname) {
  try {
    const url = new URL(`https://${hostname}/api/ping`);
    url.searchParams.set("_monitor", crypto.randomUUID());
    const res = await fetch(url, {
      headers: { Accept: "application/json", "Cache-Control": "no-cache" },
      cf: { cacheTtl: 0 },
      redirect: "error",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (res.status !== 200 || !/^application\/json\b/i.test(res.headers.get("content-type") ?? "")) {
      await res.body?.cancel();
      return false;
    }
    const data = await res.json();
    return data?.status === "ok" && Number.isFinite(data.time);
  } catch {
    return false;
  }
}

async function notify(env, site, reachable) {
  const text = reachable
    ? "✅ Máy chủ Cambida đã kết nối lại"
    : "🚨 Máy chủ Cambida mất kết nối qua Cloudflare";
  try {
    const res = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: site.chatId, message_thread_id: site.threadId,
                             text: `🏪 ${site.name}\n${text}\n${site.hostname}` }),
      redirect: "error",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    if (!res.ok) {
      await res.body?.cancel();
      return false;
    }
    return (await res.json())?.ok === true;
  } catch {
    return false;
  }
}

export class SiteMonitor extends DurableObject {
  #tail = Promise.resolve();

  check(site, scheduledAt) {
    // A repeated/overlapping cron must not send the same transition concurrently.
    const run = this.#tail.then(() => this.#check(site, scheduledAt));
    this.#tail = run.catch(() => {});
    return run;
  }

  async #check(site, scheduledAt) {
    const previous = await this.ctx.storage.get("status");
    if (previous && scheduledAt <= previous.scheduledAt) return;
    const state = nextState(previous, await probe(site.hostname), scheduledAt);
    await this.ctx.storage.put("status", state);
    if (!needsNotification(state)) return;
    if (!await notify(this.env, site, state.stableReachable)) {
      throw new Error("Telegram notification failed");
    }
    state.notifiedReachable = state.stableReachable;
    await this.ctx.storage.put("status", state);
  }
}

export default {
  async scheduled(event, env) {
    const sites = readConfig(env);
    const results = await Promise.allSettled(sites.map(async (site) => {
      return env.SITE_MONITOR.get(env.SITE_MONITOR.idFromName(site.hostname)).check(site, event.scheduledTime);
    }));
    const failed = sites.filter((_, index) => results[index].status === "rejected");
    if (failed.length) throw new Error(`Monitor check failed: ${failed.map((site) => site.hostname).join(", ")}`);
  },
};

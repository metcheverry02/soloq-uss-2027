from __future__ import annotations

import os
import sys
import time
from datetime import datetime, timezone
from urllib.parse import quote

import requests

from config import APEX_TIERS, PLATFORM, REGIONAL, calc_lp_score

RIOT_API_KEY = os.environ.get("RIOT_API_KEY", "").strip()
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
SLEEP_SEC = float(os.environ.get("RATE_LIMIT_SLEEP", "1.3"))


def riot_get(url: str, headers: dict):
    for intento in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=15)
        except requests.RequestException as exc:
            print(f"  Error de red ({intento + 1}/3): {exc}")
            time.sleep(3)
            continue

        if r.status_code == 200:
            return r.json()
        if r.status_code == 404:
            return None
        if r.status_code == 429:
            try:
                espera = max(1.0, float(r.headers.get("Retry-After", 5)))
            except ValueError:
                espera = 5.0
            print(f"  Rate limit (429). Esperando {espera:.1f}s...")
            time.sleep(espera)
            continue
        if r.status_code in (401, 403):
            print(f"FATAL: Riot API devolvió {r.status_code}. Revisa RIOT_API_KEY.")
            sys.exit(1)

        print(f"  Error HTTP {r.status_code} en {url}: {r.text[:200]}")
        time.sleep(2)
    return None


def update_sync_status(
    sb_headers: dict, players_checked: int, changes_saved: int
) -> None:
    fin_iso = datetime.now(timezone.utc).isoformat()
    resp = requests.post(
        f"{SUPABASE_URL}/rest/v1/sync_status?on_conflict=id",
        headers={
            **sb_headers,
            "Prefer": "resolution=merge-duplicates,return=minimal",
        },
        json={
            "id": 1,
            "last_sync_at": fin_iso,
            "players_checked": players_checked,
            "changes_saved": changes_saved,
        },
        timeout=15,
    )
    if not resp.ok:
        print(f"[WARN] No se pudo actualizar sync_status: {resp.status_code} {resp.text}")


def main():
    if not RIOT_API_KEY or not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        print("FATAL: Faltan variables RIOT_API_KEY, SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY.")
        sys.exit(1)

    sb_headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }
    riot_headers = {"X-Riot-Token": RIOT_API_KEY}

    # 1. Leer jugadores activos
    resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/players"
        "?active=eq.true&select=id,full_name,riot_game_name,riot_tag_line,puuid",
        headers=sb_headers,
        timeout=15,
    )
    if not resp.ok:
        print(f"FATAL leyendo players: {resp.status_code} {resp.text}")
        sys.exit(1)

    players = resp.json()
    print(f"Jugadores activos: {len(players)}")
    if not players:
        update_sync_status(sb_headers, 0, 0)
        return

    # 2. Leer último snapshot de todos en una sola consulta
    latest_resp = requests.get(
        f"{SUPABASE_URL}/rest/v1/public_leaderboard"
        "?select=player_id,tier,division,lp,wins,losses,hot_streak,captured_at",
        headers=sb_headers,
        timeout=15,
    )
    if not latest_resp.ok:
        print(f"FATAL leyendo public_leaderboard: {latest_resp.status_code} {latest_resp.text}")
        sys.exit(1)

    latest_by_player = {row["player_id"]: row for row in latest_resp.json()}

    snapshots = []
    sin_cambios = 0

    for p in players:
        pid = p["id"]
        gname = p["riot_game_name"].strip()
        tagline = p["riot_tag_line"].strip().lstrip("#")
        puuid = (p.get("puuid") or "").strip()

        if not puuid:
            acc_url = (
                f"https://{REGIONAL}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
                f"{quote(gname, safe='')}/{quote(tagline, safe='')}"
            )
            acc = riot_get(acc_url, riot_headers)
            time.sleep(SLEEP_SEC)
            if not acc or "puuid" not in acc:
                print(f"[SKIP] No se encontró Riot ID: {gname}#{tagline}")
                continue
            puuid = acc["puuid"]
            requests.patch(
                f"{SUPABASE_URL}/rest/v1/players?id=eq.{pid}",
                headers=sb_headers,
                json={
                    "puuid": puuid,
                    "riot_game_name": acc.get("gameName", gname),
                    "riot_tag_line": acc.get("tagLine", tagline),
                },
                timeout=15,
            )

        league_url = (
            f"https://{PLATFORM}.api.riotgames.com/lol/league/v4/entries/by-puuid/"
            f"{quote(puuid, safe='')}"
        )
        entries = riot_get(league_url, riot_headers)
        time.sleep(SLEEP_SEC)
        if entries is None:
            print(f"[SKIP] Sin respuesta league-v4 para {gname}#{tagline}")
            continue

        soloq = next((e for e in entries if e.get("queueType") == "RANKED_SOLO_5x5"), None)
        if soloq:
            tier = soloq.get("tier", "UNRANKED")
            division = None if tier in APEX_TIERS else (soloq.get("rank") or None)
            lp = int(soloq.get("leaguePoints", 0))
            wins = int(soloq.get("wins", 0))
            losses = int(soloq.get("losses", 0))
            hot_streak = bool(soloq.get("hotStreak", False))
        else:
            tier, division, lp, wins, losses, hot_streak = "UNRANKED", None, 0, 0, 0, False

        prev = latest_by_player.get(pid)
        sin_snapshot = (prev is None) or (prev.get("captured_at") is None)
        estado_nuevo = (tier, division, lp, wins, losses, hot_streak)

        if not sin_snapshot:
            estado_prev = (
                prev.get("tier") or "UNRANKED",
                prev.get("division") or None,
                int(prev.get("lp") or 0),
                int(prev.get("wins") or 0),
                int(prev.get("losses") or 0),
                bool(prev.get("hot_streak", False)),
            )
            if estado_nuevo == estado_prev:
                sin_cambios += 1
                continue

        snapshots.append(
            {
                "player_id": pid,
                "tier": tier,
                "division": division,
                "lp": lp,
                "lp_score": calc_lp_score(tier, division, lp),
                "wins": wins,
                "losses": losses,
                "hot_streak": hot_streak,
                "captured_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        print(f"[CAMBIO] {gname}#{tagline} -> {tier} {division or ''} {lp} LP ({wins}V/{losses}D)")

    if snapshots:
        ins = requests.post(
            f"{SUPABASE_URL}/rest/v1/rank_snapshots",
            headers={**sb_headers, "Prefer": "return=minimal"},
            json=snapshots,
            timeout=20,
        )
        if not ins.ok:
            print(f"FATAL insertando snapshots: {ins.status_code} {ins.text}")
            sys.exit(1)
        print(f"Listo: {len(snapshots)} cambio(s) guardado(s), {sin_cambios} sin cambios.")
    else:
        print(f"Listo: sin cambios ({sin_cambios} jugador(es) revisados).")

    update_sync_status(sb_headers, len(players), len(snapshots))


if __name__ == "__main__":
    main()

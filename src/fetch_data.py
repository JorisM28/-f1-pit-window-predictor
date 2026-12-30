import time
from pathlib import Path
import pandas as pd
import requests

BASE_URL = "https://api.openf1.org/v1"
OUTPUT_DIR = Path("data/raw")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def fetch_json(endpoint: str, params: dict) -> list[dict]:
    """Effectue une requête GET vers OpenF1 en respectant la limite de 3 req/s."""
    url = f"{BASE_URL}/{endpoint}"
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    time.sleep(0.4)  # Pause de sécurité pour rester sous les 3 req/s
    return response.json()


def get_race_session_key(year: int, country_name: str) -> int:
    """Récupère le session_key de la course ('Race') pour une année et un pays donnés."""
    sessions = fetch_json(
        "sessions",
        {
            "year": year,
            "country_name": country_name,
            "session_name": "Race",
        },
    )
    if not sessions:
        raise ValueError(f"Aucune course trouvée pour {year} - {country_name}")
    return sessions[0]["session_key"]


def download_race(year: int, country_name: str) -> None:
    print(f"Recherche de la course : {year} - {country_name}...")
    session_key = get_race_session_key(year, country_name)
    print(f"session_key trouvé : {session_key}")

    endpoints = ["laps", "stints", "pit", "weather"]
    prefix = f"{year}_{country_name.lower().replace(' ', '_')}"

    for endpoint in endpoints:
        print(f"  -> Téléchargement de '{endpoint}'...")
        data = fetch_json(endpoint, {"session_key": session_key})
        df = pd.DataFrame(data)

        if df.empty:
            print(f"     [Attention] Aucune donnée retournée pour '{endpoint}'.")
            continue

        out_path = OUTPUT_DIR / f"{prefix}_{endpoint}.parquet"
        df.to_parquet(out_path, index=False)
        print(f"     Sauvegardé ({len(df)} lignes) -> {out_path}")


if __name__ == "__main__":
    races_to_download = [
        (2024, "Bahrain"),
        (2024, "Monaco"),
        (2024, "Spain"),
    ]

    for year, country_name in races_to_download:
        prefix = f"{year}_{country_name.lower().replace(' ', '_')}"
        expected_laps = OUTPUT_DIR / f"{prefix}_laps.parquet"

        if expected_laps.exists():
            print(f"[Ignoré] {year} - {country_name} est déjà présent dans {OUTPUT_DIR}.")
            continue

        download_race(year, country_name)
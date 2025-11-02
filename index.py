from flask import Flask, request, render_template
import requests
import unicodedata

app = Flask(__name__)

# (optionnel) petites aides FR -> EN
FR_TO_EN = {
    "bulbizarre": "bulbasaur",
    "salameche": "charmander", "salamèche": "charmander",
    "carapuce": "squirtle",
    "evoli": "eevee", "évoli": "eevee",
}

def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

def normalize_name(name: str) -> str:
    return strip_accents(name.strip().lower())

# ---------- API helpers ----------
OFFICIAL_ART_URL = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/{id}.png"

def get_pokemon_main_info(pokemon_name):
    """
    Retourne un dict: { 'name': str, 'id': int, 'types': [str], 'image': str }
    ou None si introuvable.
    """
    try:
        r = requests.get(f"https://pokeapi.co/api/v2/pokemon/{pokemon_name}", timeout=10)
        if r.status_code != 200:
            return None
        data = r.json()
        pid = data["id"]
        types = [t["type"]["name"] for t in data["types"]]
        return {
            "name": data["name"],
            "id": pid,
            "types": types,
            "image": OFFICIAL_ART_URL.format(id=pid)
        }
    except requests.RequestException:
        return None

def get_pokemon_by_type(pokemon_type, limit=120):
    """
    Retourne une liste de { 'name': str, 'id': int, 'image': str }.
    On extrait l'ID depuis l'URL déjà fournie par l'API 'type' ⇒ pas besoin de nouveaux appels.
    """
    try:
        r = requests.get(f"https://pokeapi.co/api/v2/type/{pokemon_type}", timeout=10)
        if r.status_code != 200:
            return []
        data = r.json()
        items = []
        for entry in data["pokemon"][:limit]:
            p = entry["pokemon"]
            name = p["name"]
            # URL sous forme: https://pokeapi.co/api/v2/pokemon/1/
            url = p["url"].rstrip("/")
            pid = int(url.split("/")[-1])
            items.append({
                "name": name,
                "id": pid,
                "image": OFFICIAL_ART_URL.format(id=pid)
            })
        return items
    except requests.RequestException:
        return []

# ---------- Routes ----------
@app.route("/", methods=["GET", "POST"])
def index():
    pokemon_input = None
    main = None            # dict avec name/id/types/image
    by_type = {}           # { type: [ {name,id,image}, ... ] }
    error = False
    error_msg = None

    if request.method == "POST":
        pokemon_input = normalize_name(request.form["pokemon"])

        # Essai direct EN
        main = get_pokemon_main_info(pokemon_input)

        # Essai FR -> EN si besoin
        if not main:
            translated = FR_TO_EN.get(pokemon_input)
            if translated:
                main = get_pokemon_main_info(translated)

        if main:
            for t in main["types"]:
                by_type[t] = get_pokemon_by_type(t, limit=120)  # ajuste le limit si tu veux
        else:
            error = True
            error_msg = "Pokémon introuvable. Essaie le nom anglais (ex: bulbasaur)."

    return render_template(
        "index.html",
        pokemon_input=pokemon_input,
        main=main,
        by_type=by_type,
        error=error,
        error_msg=error_msg
    )

if __name__ == "__main__":
    app.run(debug=True)

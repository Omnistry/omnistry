# omnistry.nl

Nederlands staat op `omnistry.nl`, Engels op `omnistry.nl/en/`.
Notes schrijf je in het CMS op `omnistry.nl/admin/`.

## Wat staat waar

| Map / bestand | Wat |
|---|---|
| `src/home.html` | De homepage (één bestand voor NL en EN) |
| `src/page.html` | Sjabloon voor de notes-pagina's |
| `content/notes/` | De notes, één `.md`-bestand per note |
| `static/` | Alles wat zo op de site komt: logo, favicon, CMS, uploads |
| `build.py` | Maakt van dit alles de site in `_site/` |
| `.github/workflows/deploy.yml` | Bouwt en publiceert bij elke wijziging op `main` |

## Eenmalig instellen

1. **Repo maken.** Maak op GitHub een nieuwe repository, bijvoorbeeld `omnistry` (mag public).
2. **Bestanden uploaden.** Upload de inhoud van deze map (dus `src`, `content`, `static`, `.github`, `build.py`, enz.) naar de branch `main`. Let op: de map `.github` is verborgen op je Mac/pc; sleep de hele map in één keer, of gebruik GitHub Desktop.
3. **CMS koppelen aan je repo.** Open `static/admin/config.yml` en vervang `GITHUB-Omnistry/omnistry` door jouw gebruikersnaam en reponaam.
4. **Pages aanzetten.** Repo → Settings → Pages → bij *Source* kies **GitHub Actions**.
5. **Eerste publicatie.** Ga naar het tabblad Actions. De workflow *Publiceer site* draait vanzelf (of klik *Run workflow*). Na een minuut staat de site op `GEBRUIKERSNAAM.github.io/omnistry`.
6. **Domein bij mijndomein.** DNS-beheer van omnistry.nl:
   - 4 A-records voor `@`: `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - CNAME-record `www` naar `GEBRUIKERSNAAM.github.io`
   - Haal eventuele oude A-records of een parkeerpagina weg.
7. **Domein bij GitHub.** Settings → Pages → *Custom domain*: `omnistry.nl` → Save. Wacht tot de DNS-check groen is (kan tot 24 uur duren) en zet dan **Enforce HTTPS** aan.

## Inloggen op het CMS

Het CMS is [Sveltia CMS](https://github.com/sveltia/sveltia-cms), een opvolger van Decap CMS die dezelfde instellingen gebruikt.
Je logt in met een persoonlijk GitHub-token, dus je hebt geen eigen server nodig.

1. GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token.
2. Naam: `Omnistry CMS`. Vervaldatum: bijvoorbeeld 1 jaar.
3. Repository access: **Only select repositories** → kies `omnistry`.
4. Permissions → Repository permissions → **Contents: Read and write**. (Metadata: Read gaat automatisch mee.)
5. Generate token en kopieer hem.
6. Ga naar `omnistry.nl/admin/` → **Sign in with token** → plak de token.

De token blijft in die browser bewaard. Op een andere computer of telefoon log je op dezelfde manier in.
Deel de token met niemand: wie hem heeft, kan je repo aanpassen. Verloopt hij, maak dan een nieuwe.

## Een note schrijven

1. `omnistry.nl/admin/` → Notes → Nieuw.
2. Vul titel, datum, samenvatting en tekst in. Engels is optioneel: laat je dat leeg, dan toont de Engelse site de Nederlandse note met een korte melding.
3. Zet **Concept** aan als hij nog niet live mag.
4. Opslaan. Het CMS zet de note in de repo, GitHub bouwt de site opnieuw, en na ongeveer een minuut staat hij live: op de homepage, in het Notes-menu en op `/notes/`.

## Lokaal bekijken (optioneel)

```
pip install markdown pyyaml
python build.py
cd _site && python -m http.server 8000
```

Open dan `http://localhost:8000`.

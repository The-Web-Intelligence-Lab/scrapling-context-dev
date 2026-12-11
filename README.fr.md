# scrapling-context-dev

<p align="center">
  <img src="docs/assets/banner.svg" alt="scrapling-context-dev — rendu keyless pour les spiders Scrapling" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev/actions/workflows/ci.yml">
    <img src="https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-2563EB?logo=python&logoColor=white" alt="Python 3.11–3.13" />
  <img src="https://img.shields.io/badge/Scrapling-0.5.3%2B-0EA5E9" alt="Scrapling 0.5.3+" />
  <img src="https://img.shields.io/badge/Licence-Apache--2.0-0F172A" alt="Licence Apache-2.0" />
  <img src="https://img.shields.io/badge/Auth-Keyless%20%7C%20Clé%20API-1D4ED8" alt="Keyless ou clé API" />
</p>

<p align="center">
  <strong>Rendez les pages JavaScript dans Scrapling tout en conservant le fetcher natif et les sélecteurs Scrapling.</strong>
</p>

Les utilisateurs de Scrapling ont besoin d'un DOM rendu lorsque le contenu utile est créé en JavaScript, mais Playwright local n'est pas toujours pratique à déployer. `scrapling-context-dev` route les sessions choisies vers [Context.dev](https://www.context.dev/), une API hébergée d'extraction Web, tandis que Scrapling conserve la réponse, les sélecteurs, le Markdown et le pipeline de spiders.

Il s'agit d'un package indépendant de Web Intelligence Lab, et non d'un projet officiel de Scrapling ou Context.dev. La version du dépôt est `0.1.2` et le package n'est pas encore publié sur PyPI.

<p align="center">
  <a href="README.md">English README</a> ·
  <a href="docs/CLI.md">CLI</a> ·
  <a href="docs/SETTINGS.md">Session et métadonnées</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture et mesures</a> ·
  <a href="docs/fr/GUIDE.md">Guide français</a>
</p>

---

> **Projet communautaire indépendant.** `scrapling-context-dev` est un package open source de **Web Intelligence Lab**. Il n’est pas maintenu par Context.dev ni par Scrapling. Le mainteneur (Jerry Davis NDJANA MENGUE) est ambassadeur Context.dev. Le package reste neutre : il documente ce que Context.dev apporte, et les pages où le HTTP natif suffit. Aucune pull request n’est envoyée dans le cœur de Scrapling.

Le package n’est pas encore sur PyPI. Installez-le depuis GitHub.

---

## Pourquoi ce package

- **Session opt-in.** `AsyncContextSession` à côté de `FetcherSession`. Les URL statiques restent sur le fetcher HTTP. Les URL JavaScript utilisent `sid="context"`.
- **Démarrage sans compte.** `auth_mode="anonymous"` n’envoie pas d’en-tête `Authorization` et ignore `CONTEXT_DEV_API_KEY`.
- **Clé API quand le quota keyless est atteint.** `api_key` ou `auto`. Un échec authentifié n’est pas rétrogradé en anonyme.
- **Les mêmes sélecteurs.** `.css()`, `.xpath()`, `relocate()` et `response.markdown()` s’appliquent au DOM rendu.
- **HTTP honnête.** Cookies, `Authorization` et proxys sont refusés, pas transmis. `Response.status` vaut `200` synthétique. Le statut cible est `None`. Un échec de rendu lève `ContextDevTargetError`.
- **Le quota n’est pas zéro citation.** `429 KEYLESS_LIMIT_REACHED` lève `ContextDevAPIError`. Le code est dans le texte de l’exception. La CLI sort en `1`.

## Preuve et limites

Sur `https://quotes.toscrape.com/js/`, la comparaison enregistrée le 2026-12-10 trouve **0** correspondance `.quote` avec le fetcher HTTP natif et **10** avec `AsyncContextSession`, à sélecteur égal. Cela montre la différence de rendu, pas une supériorité universelle : Scrapling natif reste adapté aux pages statiques et le parsing adaptatif vient de Scrapling, pas de cet adaptateur.

---

## Démarrage en 60 secondes

```bash
pip install "scrapling-context-dev @ git+https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev.git"
scrapling-context scrape https://quotes.toscrape.com/js/ --markdown --mode anonymous
```

![Aide de scrapling-context](docs/assets/cli/scrapling-context-help.png)

![scrapling-context doctor](docs/assets/cli/scrapling-context-doctor.png)

![scrapling-context capabilities](docs/assets/cli/scrapling-context-capabilities.png)

> **Keyless.** L’accès anonyme dépend de l’IP, du VPN et du quota journalier Context.dev (`KEYLESS_UNAVAILABLE`, `KEYLESS_LIMIT_REACHED`).
>
> **Page vide et quota.** Une page rendue sans nœud `.quote` reste un `Response`. L’erreur de quota n’arrive pas dans `parse`.

### SessionManager

```python
import asyncio
from scrapling.spiders import Request, SessionManager
from scrapling_context_dev import AsyncContextSession, ContextDevAPIError

async def main() -> None:
    manager = SessionManager()
    manager.add("context", AsyncContextSession(auth_mode="anonymous"), default=True)
    async with manager:
        try:
            page = await manager.fetch(Request("https://quotes.toscrape.com/js/"))
        except ContextDevAPIError as exc:
            print(f"{exc.error_code} : échec de quota, pas un catalogue vide")
            return
        print(page.css(".quote .text::text").getall())

asyncio.run(main())
```

### Spider natif et Context.dev

`examples/compare_spider.py`. Appelez `spider.start()` depuis du code synchrone. Un appel depuis une boucle asyncio déjà ouverte lève `RuntimeError`.

Le 2026-12-10, le HTTP natif a trouvé **0** citation sur `/js/`. Context.dev en a trouvé **10**. `relocate()` a retrouvé les autres nœuds à partir du premier. Tableau : [docs/BENCHMARK.md](docs/BENCHMARK.md).

---

## Passer à une clé API

```bash
export CONTEXT_DEV_API_KEY="ctxt_..."
scrapling-context scrape https://quotes.toscrape.com/js/ --mode api_key
```

Ce package n’a pas de login OAuth navigateur. L’usage authentifié passe par une clé API. `scrapling-context auth status` indique si une clé est présente, sans l’afficher.

![scrapling-context auth status](docs/assets/cli/scrapling-context-auth-status.png)

Sur le banc du 2026-12-10, un appel HTML ou Markdown authentifié a coûté **1 crédit**. La valeur est dans `meta["context_dev"]["credits_consumed"]`.

| Mode | Identifiant | Lit `CONTEXT_DEV_API_KEY` ? | Après `401` / `402` |
|---|---|---|---|
| `"anonymous"` | Aucun | Non | Reste anonyme. L’erreur est levée. |
| `"api_key"` | Argument ou variable | Oui | Levée. Pas de bascule anonyme. |
| `"auto"` | Variable si elle existe, sinon anonyme | Seulement si elle est définie | Levée. Pas de bascule silencieuse. |

---

## Ce que contient la `Response`

| Champ | Sens |
|---|---|
| `response.status` | `200` synthétique après un rendu réussi |
| `meta["context_dev"]["status_is_synthetic"]` | `True` |
| `meta["context_dev"]["target_status_code"]` | `None` |
| `meta["context_dev"]["markdown"]` | Markdown Context.dev, ou `None` |
| `meta["context_dev"]["credits_consumed"]` | Entier facturé, ou `None` en keyless |
| `meta["context_dev"]["request_id"]` | Identifiant de requête |
| `response.markdown()` | Convertisseur Scrapling |
| `response.relocate(...)` | Recherche adaptative dans ce DOM |

---

## Documentation

- [CLI](docs/CLI.md)
- [Session et métadonnées](docs/SETTINGS.md)
- [Architecture et mesures](docs/ARCHITECTURE.md)
- [Dépannage](docs/TROUBLESHOOTING.md)
- [CI et usage headless](docs/DEPLOYMENT.md)
- [Guide français détaillé](docs/fr/GUIDE.md)
- [Confidentialité](PRIVACY.md)

Licence Apache-2.0. Voir [LICENSE](LICENSE).

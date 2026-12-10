# Guide — `scrapling-context-dev`

> **Context.dev soutient ces travaux** à travers son programme d'ambassadeur. Ces outils appellent Context.dev quand une page a besoin d'un navigateur rendu, de Markdown ou d'une extraction structurée. Les nouveaux comptes Context.dev ont **25 % de réduction pendant 6 mois** avec le code `DAVIS25OFF` ou [ce lien](https://link.context.dev/davis-jerry).


## Installer

```bash
pip install "scrapling-context-dev @ git+https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev.git"
```

Le package n’est pas sur PyPI. Il tire `scrapling[fetchers,rag]` : le moteur HTTP Scrapling, Patchright, et `markdownify`.

![Aide de scrapling-context](../assets/cli/scrapling-context-help.png)

![scrapling-context doctor](../assets/cli/scrapling-context-doctor.png)

![scrapling-context capabilities](../assets/cli/scrapling-context-capabilities.png)

![scrapling-context auth status](../assets/cli/scrapling-context-auth-status.png)

## Choisir la session

Dans `configure_sessions` :

- `FetcherSession` sous l’id `native` pour le HTML déjà complet.
- `AsyncContextSession` sous l’id `context` pour les pages dont le contenu arrive par JavaScript.

Le même spider, les mêmes callbacks CSS. Seul `Request(..., sid="context")` passe par Context.dev.

## Lire le résultat

```python
quotes = response.css(".quote .text::text").getall()
meta = response.meta["context_dev"]
```

`len(quotes) == 0` avec une réponse context est un catalogue rendu sans cette classe. Ce n’est pas un quota. Le quota arrive dans `on_error` avec `ContextDevAPIError` et le code `KEYLESS_LIMIT_REACHED`.

`response.markdown()` est le convertisseur Scrapling. `meta["markdown"]` est celui de Context.dev. Sur `/js/`, les deux faisaient environ 1 600 caractères. Sur la page statique, Context.dev était plus long (4 395 contre 3 001).

`response.relocate(response.css(".quote").first)` retrouve les nœuds semblables. Sur les deux pages de citations, il en a trouvé 10.

## Clé API

```bash
export CONTEXT_DEV_API_KEY="ctxt_..."
```

`auth_mode="auto"` l’utilise si elle est définie. `auth_mode="anonymous"` ne la lit jamais.

## Ce que le package refuse

`POST`, cookies, en-têtes d’autorisation, proxys, URL privées. Le statut HTTP du site cible n’est pas inventé : `target_status_code` reste `None`.

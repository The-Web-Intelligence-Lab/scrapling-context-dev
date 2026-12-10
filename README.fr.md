# scrapling-context-dev

Session Scrapling indépendante pour Context.dev. Elle n'est pas maintenue par Scrapling ni par Context.dev. Projet de [The Web Intelligence Lab](https://github.com/The-Web-Intelligence-Lab).

```bash
pip install scrapling-context-dev
scrapling-context scrape https://example.com --mode anonymous
```

Une page rendue sans correspondance de sélecteur est un `Response` réussi. `KEYLESS_LIMIT_REACHED` lève `ContextDevAPIError`. Le statut HTTP `200` est synthétique : Context.dev ne renvoie pas le statut du site cible. Les cookies, en-têtes et proxys de la requête ne sont pas transmis.

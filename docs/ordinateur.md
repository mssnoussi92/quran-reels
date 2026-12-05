# Une session sur son ordinateur

Depuis le 2026-12-05 le propriétaire a un ordinateur portable, sous Linux. Une session Claude Code peut y tourner sur
un clone du dépôt, en plus des sessions cloud. Les règles de `CLAUDE.md` et les skills sont les mêmes. Cette page dit
ce qui ne s'y fait jamais, ce qu'il faut installer et comment vérifier. La même page existe dans quran-themes-demo
(`docs/local-environment.md`), avec les outils de ce dépôt-là.

## Ce qui ne se fait jamais sur l'ordinateur

- **Publier.** `daily`, `themes`, `images`, `on-demand`, `publish-test`, `long-video`, `playlists` et `insights`
  tournent dans GitHub Actions, avec les secrets du dépôt et l'état de la branche `state`. Un portable dort : rien de
  ce qui sort à 10 h et à 16 h ne dépend de lui.
- **Poser un jeton sur la machine.** Les jetons (Meta, TikTok, YouTube, `GH_SECRETS_TOKEN`) restent des secrets
  GitHub. `quran-reels publish`, `daily`, `meta-check` ou `insights collect` ne se lancent donc pas ici, même à blanc.
- **Écrire la branche `state`.** Seuls les workflows l'écrivent (`save-state.sh`) ; un créneau se rouvre et une
  publication à la main s'enregistre par les commandes du skill `republish`, dans un workflow.
- **Arrêter les tâches planifiées.** Le planificateur (`prepare`, `daily`, `themes`, `images`, la revue du dimanche) est
  une session cloud réveillée par des tâches planifiées Claude (claude.ai/code/routines) : elles continuent, qu'il
  travaille dans le cloud ou chez lui.

« Seul le propriétaire » vaut ici comme ailleurs : sur sa machine, `gh` agit sous son compte. Une session n'y poste
aucune commande de ticket (`/publier`, `/essai`, `/mots`, `/youtube`), ne lance pas `publish-test.yml` en `mode:
publish`, ne pousse pas sur `main`, ne supprime rien, sauf sur sa demande explicite pour cette action.

## Installer (une fois)

Python 3.11 ou plus (3.12 dans la CI), git, `gh` connecté (`gh auth login`), ffmpeg, Claude Code.

```bash
git clone https://github.com/mssnoussi92/quran-reels && cd quran-reels
python3 -m venv .venv && . .venv/bin/activate
PIP_CONSTRAINT=constraints.txt pip install -e ".[dev]"       # les versions des workflows
python -m playwright install chromium                         # --with-deps s'il ne démarre pas
sudo apt install ffmpeg                                       # ou imageio-ffmpeg==0.8.1, comme la CI
```

La reconnaissance qui vérifie les découpes (`quran-reels split`, extra `asr` : torch, transformers) ne s'installe que
pour travailler sur un récitateur ; le workflow `prepare` la fait chaque nuit.

## Vérifier

1. `ruff check src tests` et `python -m pytest -q` : tout passe, sans réseau (un test dessine une image avec Chromium).
2. `quran-reels ingest`, puis `quran-reels render 93:1-3` : un MP4 dans `out/`, qu'il ouvre depuis son disque.
3. `quran-reels calendar --days 14` : ce que les 14 prochains jours publieraient (lecture seule).
4. `gh api "repos/mssnoussi92/quran-reels/actions/workflows/daily.yml/runs?per_page=5" --jq '.workflow_runs[] | [.id, .created_at, .conclusion] | @tsv'` : GitHub répond.

## Ce qui change pour une session

- **Rien ne lui est envoyé** : un fichier rendu est sur son disque, la session donne son chemin (`out/…`).
- **Une branche à elle** (`work/<sujet>`, partie de `main`), jamais `main` ; tout passe par une PR, que la session
  suit et fusionne comme dit `CLAUDE.md`. Quand une session cloud travaille en même temps : une branche par endroit,
  `git pull` avant de commencer, jamais de force push.
- **GitHub par `gh`**, les mêmes commandes que dans une session cloud :
  lancer un workflow permis (`gh api -X POST repos/mssnoussi92/quran-reels/actions/workflows/<fichier>.yml/dispatches -f ref=main`),
  attendre un run (`gh api repos/mssnoussi92/quran-reels/actions/runs/<id> --jq '.status + " " + (.conclusion // "")'`),
  les checks d'une PR (`gh api repos/mssnoussi92/quran-reels/commits/<sha>/check-runs --jq '.check_runs[] | [.name, .status, .conclusion] | @tsv'`),
  la fusionner (`gh api -X PUT repos/mssnoussi92/quran-reels/pulls/<n>/merge -f merge_method=merge`).
- **La mémoire de Claude est locale à la machine** : ce qui doit durer va dans le dépôt (`CLAUDE.md`, `docs/`).

## Ce dépôt reste public

Mesuré le 2026-12-05, quand il a pensé rendre ses dépôts privés (sa décision pour quran-themes-demo : pas maintenant).
Celui-ci ne peut pas l'être avec un compte GitHub gratuit sans arrêter la Page :

- son site est sur GitHub Pages (catalogue, « À publier », statistiques, pages de connexion TikTok et YouTube,
  conditions et confidentialité des applications), réservé aux dépôts publics pour un compte gratuit ;
- Instagram va chercher chaque MP4 par l'adresse publique de la release `reels` ;
- les minutes d'Actions, gratuites sans limite pour un dépôt public, seraient comptées : plus de 2 700 en 30 jours ici.

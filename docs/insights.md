# Statistiques de la Page

Décidé avec le propriétaire le 2026-11-15 (« je valide tes recommandations »). Il veut un tableau de bord des
statistiques, lisible sur son téléphone, qui sert aussi à décider du calendrier des reels et des vidéos
thématiques (quran-themes-demo, la même Page). **Lecture seule** : rien n'est publié, modifié ni supprimé.

## Ce qui tourne

| Pièce | Où | Quand |
|---|---|---|
| Relevé Facebook et Instagram | `quran-reels insights collect`, workflow `insights.yml` | chaque nuit, à la fin de `prepare-splits` (lancé à 02:41 par le planificateur) |
| Données | `insights.json` sur la branche `state` | écrit par le workflow, jamais à la main |
| Page | `catalog/stats.html` (« Statistiques »), construite par `catalog.yml` | après chaque relevé |
| Calendrier commun | section « Calendrier » du catalogue : les reels, et les vidéos thématiques lues dans `docs/retention/calendar.md` de quran-themes-demo | à chaque construction |
| Relevé du dimanche : TikTok, impressions YouTube, portée des reels Facebook | dépôt privé `mssnoussi92/quran-words-daily-stats` (relevé dans le Chrome du propriétaire), importé par `quran-reels insights import-stats`, workflow `insights.yml` avec `manual` | le dimanche, relevé l'après-midi, importé par la revue de 20:23 |
| Captures (en secours) | `quran-reels insights add`, workflow `insights.yml` avec `manual` | un dimanche sans relevé |

**Public** (choix du propriétaire, 2026-11-15) : le dépôt, la branche `state` et le catalogue le sont. On y voit la
portée, l'accroche et la durée regardée de chaque vidéo de la Page ; aucune donnée personnelle (ni pays, ni âge, ni
liste d'abonnés).

## Le relevé

1. Contrôle du jeton (`meta-check`) ; sans `read_insights` ou `instagram_manage_insights`, une note dans le relevé.
2. Abonnés : Facebook (`followers_count`), Instagram (`followers_count`), un relevé par jour (heure de Paris).
3. Publications des 35 derniers jours : `/{page}/video_reels`, `/{page}/videos` (les films en 9:16 publiés à la
   main), les posts du Word of the day (identifiants d'`images.json`), `/{ig-user}/media`.
4. Chaque publication est reconnue (`insights/classify.py`), la même vidéo a la même clé sur les deux plateformes :
   - un créneau de `published.json` (`slot:2026-11-16/morning`, y compris `removed`), une demande (`od:39`) ;
   - un Word of the day d'`images.json` (`word:2026-11-15`) ;
   - une vidéo thématique : la première ligne de sa légende est le titre anglais d'une section de
     `docs/retention/publication-*.md` de quran-themes-demo (`theme:dua/short-1`) ; le film 16:9 (YouTube) et le
     film 9:16 (Facebook) ont le même titre, la plateforme les départage ;
   - le reste : « Autre publication ».
5. Relevés : à **48 h**, **7 jours** et **28 jours**, gardés pour de bon la première nuit après cet âge (jamais
   rattrapés plus de 48 h après : on compare des vidéos au même âge) ; et chaque nuit jusqu'à 8 jours, le « dernier
   relevé ».
6. **Budget d'appels** : l'app Meta a environ 200 appels par heure, partagés avec les publications (le 2026-11-13,
   un run les a tous pris). Le relevé s'arrête dès que Meta annonce 75 % (`X-App-Usage`) ou après 150 appels,
   garde ce qu'il a, et reprend la nuit suivante. Ordinaire : une trentaine d'appels.

Réglages : `config/insights.yaml`.

## Les chiffres

Ceux de la fiche du propriétaire (`docs/retention/calendar.md` de quran-themes-demo, « Les mesures ») :

| Chiffre | Instagram | Facebook |
|---|---|---|
| Vues | `views` | `blue_reels_play_count` (reel), `total_video_views` (vidéo), `post_media_view` (photo) |
| Personnes | `reach` | — (refusé pour les reels, 0 faux pour les photos) |
| **Passent 3 s** (l'accroche) | 100 − `reels_skip_rate` | — (courbe de rétention gardée brute, non lue) |
| **Durée moyenne regardée** et % de la durée | `ig_reels_avg_watch_time` | `post_video_avg_time_watched` |
| Encore là à 0:30 (films) | — | — (même courbe) |
| Partages, enregistrements | `shares`, `saved` | partages (`post_video_social_actions`) |
| Abonnés gagnés | — (seulement pour le compte, par jour) | `post_video_followers` |

**Premier vrai relevé (2026-11-15, 61 publications, 89 appels, aucune erreur)**, et ce qu'il a corrigé :

- La **courbe de rétention de Facebook** a 41 points quelle que soit la durée, et reste à 100 % jusqu'à
  3 s sur des reels regardés 4 à 8 s en moyenne : ni « secondes » ni « 40 intervalles » ne colle. Elle est
  gardée brute (`retention`), plus lue ; les accroches Facebook du premier relevé (81 à 100 %) sont retirées
  (`insights.json` version 2). À reprendre le jour où une courbe est comparée à Meta Business Suite.
- **Portée Facebook** : `post_impressions_unique` refusé pour les reels (code 100), `post_total_media_view_unique`
  à 0 pour des photos vues 7 à 25 fois : pas de portée sur Facebook.
- `/{page}/videos` renvoie aussi ce qui n'est pas public : neuf vidéos à 0 vue (brouillons laissés par des
  essais) et le short 3 de Moussa et al-Khadir, programmé. Elles sont écartées (`published`), et la page ne
  montre que ce que le dernier relevé a trouvé (`listed`, `seen`).
- **Attention en comparant les plateformes** : Facebook et Instagram comptent chaque lecture commencée
  (un défilement compte), YouTube Studio donne la durée moyenne des seules « vues engagées ». Une durée
  moyenne de 8 s sur Facebook et de 1:08 sur YouTube ne disent pas la même chose : on compare une vidéo à une
  autre sur la même plateforme.

- Un chiffre que Meta ne donne pas reste vide (« — »), jamais 0. Meta marque plusieurs de ces chiffres « en
  développement » et Instagram peut avoir 48 h de retard.
- Un nom de chiffre refusé par Meta pour un type de publication (erreur 100) est appris une fois (chaque chiffre
  demandé seul), rangé dans `unsupported` et plus jamais demandé.
- La durée d'une vidéo Instagram (que l'API ne donne pas) est celle de sa jumelle Facebook, ou celle écrite dans
  `publication-*.md`.
- La courbe de rétention brute est gardée (`retention`) : sa lecture (secondes ou 40 intervalles, fraction ou
  pourcentage) se corrige sans relire Meta.

## Le tableau de bord (choix du propriétaire, 2026-11-21)

La page « Statistiques » commence par un tableau de bord, fait d'après la maquette qu'il a validée le 2026-11-21
(« un dashboard complet, bien classé, utile aux autres sessions pour faire des audits et voir ce qui marche et ce qui
ne marche pas, avec des courbes ») : `catalog/dashboard.py` calcule, `catalog/charts.py` dessine (SVG dans la page,
une info-bulle au toucher sur chaque point, couleurs vérifiées sur le fond de la page).

- **Vue d'ensemble** : les abonnés de chaque plateforme et leur courbe.
- **Ce qui marche** : chaque type de vidéo, un point par vidéo à 48 h, la médiane en trait blanc : vues (Facebook,
  Instagram, YouTube), vues engagées de YouTube, part regardée, taux de clics des miniatures (exports de Studio) ;
  sous la courbe, les médianes en chiffres (le tableau d'avant).
- **Audits** : par récitateur, par fond, par durée, par série, par jour de la semaine, version courte contre short
  entier ; puis **avant / après** chaque changement de `trials` (`config/insights.yaml`).
- **YouTube en détail** (`youtube-detail.json`, chaque nuit) : d'où viennent les vues, les pays, la rétention médiane,
  ce qu'on tape pour nous trouver. **Facebook** : sa courbe de rétention, seconde par seconde. **TikTok** : les
  dernières captures.
- **Essais en cours** et **Données manquantes** (`trials`, `missing` de `config/insights.yaml`, avec la date du dernier
  envoi) : une session ajoute un essai le jour où un changement part, et une source le jour où elle en trouve une.
- **Pour les sessions** : `catalog/dataset.json`, une ligne par vidéo et par plateforme avec tout ce qu'on sait d'elle
  et ses chiffres à 48 h, 7 jours, 28 jours et au dernier relevé. Les audits de la revue et des sessions partent de
  ce fichier, avec la règle ci-dessous.

## Comparer sans se tromper

La page compare chaque type de vidéo (reel du matin, du vendredi, série du dimanche, Word of the day, film,
short d'histoire, épisode de série) **à 48 heures**, en médianes, avec le nombre de vidéos. Moins de 3 vidéos ou
moins de 12 points d'écart : ce n'est pas une différence (`compare` de `config/insights.yaml`, d'après
`docs/retention.md` de quran-themes-demo, « Mesurer »). Chaque type a son jour fixe dans la grille : le jour et le
type se confondent, à garder en tête.

## Version courte d'un short (Facebook, Instagram)

Depuis l'essai du 24 novembre 2026 (docs/themes.md), Facebook et Instagram peuvent recevoir la version courte d'un
short de quran-themes-demo. `classify.Classifier` la reconnaît par `themes.json` (`cut` du jour, identifiants des
publications) : même clé que le short (`theme:qarnayn/short-1`), son propre type (`theme-short-cut`, « Thème : short,
version courte ») et sa propre durée. La carte du short garde le type et la durée du short entier.

## YouTube, lu chaque nuit (choix du propriétaire, 2026-11-15)

Plutôt qu'une capture de YouTube Studio chaque dimanche, le workflow `insights` lit la chaîne lui-même, en
**lecture seule** (`insights/youtube.py`, étape « Read YouTube », sans effet tant que les secrets manquent) :

- **YouTube Data API** (`youtube.readonly`) : les vidéos publiques des `days` derniers jours, avec leurs vues, likes
  et commentaires (compteurs en direct) ;
- **YouTube Analytics API** (`yt-analytics.readonly`) : durée moyenne regardée (`avg_watch`), pourcentage regardé
  (`watch_pct`), partages, abonnés gagnés (`follows`), calculés par YouTube avec un ou deux jours de retard ; et les
  mêmes chiffres **jour par jour** (vues, likes, commentaires compris).

Chaque vidéo publique devient une publication comme celles de Facebook et Instagram (`youtube:<id>`, son lien, son
dernier relevé, refait chaque nuit), et les abonnés de la chaîne s'ajoutent à ceux de la Page. **Ses relevés à 48 h,
7 jours et 28 jours sont comptés sur les jours de YouTube Analytics** (2026-11-15, `youtube.window` et `total`) : du
jour de la publication au premier jour à la fin duquel la vidéo a l'âge voulu, en heure du Pacifique (celle de
YouTube) ; pour 48 h, de 49 à 72 heures, comme le relevé de nuit de Meta (48 à 72 h). Ils sont comptés quand le dernier
de ces jours a `youtube.lag_days` jours (2 : YouTube remplit ses jours avec retard), puis recomptés chaque nuit tant
que la vidéo est dans les `days` derniers jours (YouTube affine ses chiffres). Ainsi les vidéos publiées avant la
lecture automatique ont aussi leurs 48 h, et la comparaison « à 48 h » de YouTube porte sur toutes. Les moyennes
(`avg_watch`, `watch_pct`) sont pondérées par les vues de chaque jour. Sans les chiffres par jour (une erreur de
YouTube Analytics), les relevés se prennent comme sur Meta, à l'âge de la vidéo la nuit du relevé (`collect.due`).
Sur YouTube, un Short qui repart en boucle compte encore : son `watch_pct` dépasse souvent 100 %. Elle se range avec son reel ou sa vidéo thématique : la
référence d'un reel dans le titre ou dans la ligne « Surah … (9:51) » de la description collée depuis reel.html, sinon
les noms de son titre (« Surah Al-Masad · سورة المسد » ; une sourate en plusieurs passages : le dernier publié avant) ;
le titre d'une vidéo thématique, le film en 16:9 avec sa version verticale de Facebook ; à défaut, un reel publié à
la main (`hand:93:1-11` : une publication de Meta hors du calendrier dont la légende porte la référence, ses captures
avec elle). Le premier soir (2026-11-15),
les chiffres ont été rangés comme des captures (source `youtube-api`) : ces entrées sont retirées au relevé suivant. Une panne de YouTube ne fait jamais perdre les chiffres de Meta (étape
à part, `continue-on-error`). Ce qu'aucune API ne donne (impressions, taux de clics, « regardées » contre
« balayées » des Shorts) reste dans YouTube Studio. Mise en place : docs/plateformes.md, « Statistiques YouTube ».

**Vues engagées et part de la recherche** (choix du propriétaire, 2026-11-21) : sur YouTube, les « vues » d'un Short
comptent chaque lecture, boucles comprises : un reel de 17 à 30 s qui repart en boucle paraît bien plus fort qu'un
short thématique de 2 minutes. Le relevé de nuit garde donc aussi `engaged` (`engagedViews` d'YouTube Analytics : les
vues qui dépassent les premières secondes ; dans le dernier relevé, par vidéo, et dans les relevés 48 h / 7 j / 28 j
comptés sur les jours) et `search_pct` (100 × les vues venues de la recherche YouTube, `YT_SEARCH`, sur toutes les
vues, une décimale ; une requête par vidéo, de son jour de publication à aujourd'hui, dans le dernier relevé
seulement). Si YouTube refuse la requête à cause d'`engagedViews` (HTTP 400), elle est refaite sans ce chiffre ; une
requête de la recherche refusée ne coûte que son chiffre. La page « Statistiques » les montre (« vues engagées »,
« par la recherche (%) ») ; la comparaison des Shorts YouTube se fait toujours sur les vues, la revue du dimanche
décidera si elle passe aux vues engagées.

**À la demande, le détail** (demande du propriétaire, 2026-11-21 : « vois si tu peux récupérer plus d'info ») :
`insights.yml` lancé avec `youtube_detail` lit seulement YouTube, avec le même jeton en lecture seule
(`insights/youtube_detail.py`) : pour chaque vidéo des 30 derniers jours, d'où viennent ses vues (fil des Shorts,
recherche, vidéos suggérées, accueil…), les pays de ses spectateurs, sa courbe de rétention et, si YouTube les
donne, ses vues « engagées » ; pour la chaîne, ses sources, ses pays, les recherches et les vidéos qui l'amènent.
Le résultat est un artefact du run (`youtube-detail`, 3 jours) qu'une session lit ; rien n'est écrit sur `state`,
et le journal ne montre ni les recherches ni rien d'autre que nos titres et des chiffres.

**Maintenant chaque nuit** (choix du propriétaire, 2026-11-21, pour le tableau de bord de la page « Statistiques ») : le
relevé de nuit (étape « Read YouTube ») lance aussi `quran-reels insights youtube-detail --days 35` et garde le
résultat dans `youtube-detail.json` sur la branche `state` (compact, sans indentation) ; s'il échoue, un avertissement,
le fichier d'avant reste et rien d'autre n'est perdu. Le mode à la demande (artefact) ne change pas.

## Le relevé du dimanche (dépôt stats)

**Décision du propriétaire, 2026-12-06** (questions à choix) : le dépôt privé `mssnoussi92/quran-words-daily-stats`
**remplace les captures TikTok et l'export de YouTube Studio**, et **complète ce que l'API ne donne pas** ; la revue de la
semaine le lit avec `insights.json`. Chaque dimanche, une session de ce dépôt relit TikTok Studio, YouTube Studio et Meta
Business Suite dans le Chrome du propriétaire (skill `weekly-stats` de ce dépôt), écrit `<plateforme>/snapshots/<jour>/`
(un CSV par plateforme, `summary.json`, ses propres tableaux de bord) et un rapport de faits, `reports/<jour>.md`.

- **Ce qui fait foi** : pour Facebook, Instagram et YouTube, ce que l'API lit chaque nuit (`insights.json`, relevés à
  48 h / 7 j / 28 j, comparables à âge égal) ; le dépôt stats pour **TikTok** (tout : il n'y a pas d'API pour nous) et
  pour ce que l'API n'a pas : impressions et taux de clics YouTube (et « Ont choisi de regarder » quand l'extraction
  l'aura), « Spectateurs » des reels Facebook, pris pour leur **portée** (son choix, 2026-12-06 : Meta a renommé ainsi
  la portée, l'API la refuse pour les reels), sources de trafic et pays TikTok, audience de la chaîne.
- **Dans la page « Statistiques »** (son choix : un seul jeu de données pour la page, `dataset.json` et les essais) :
  la revue lance `quran-reels insights import-stats --stats <dépôt stats> --state <branche state>` (le relevé le plus
  récent de chaque plateforme, `--date` pour un autre ; les vidéos publiées dans les 35 jours, `--days`), qui imprime
  **une ligne de JSON** pour `insights.yml` (`manual`), sans demander : le chiffre vient d'un fichier, pas d'une lecture à
  l'œil. Rattachement : une vidéo thématique par son titre anglais (`publication-*.md`, comme sur Facebook ; celles de la
  chaîne TikTok à part sont `tiktok/short-N`, rangées sous « Relevés sans vidéo de la Page »), un reel par le passage de
  son titre et son jour (le dernier créneau de ce passage publié avant), une vidéo YouTube par son identifiant, un reel
  Facebook par son heure de publication (Paris, 3 minutes de part et d'autre, un seul post). Ce qui ne se rattache pas
  est listé sur stderr et laissé de côté, jamais deviné ; au-delà de 60 000 caractères (une entrée de workflow en tient
  65 535), la commande s'arrête et demande un `--days` plus petit. Essai du 2026-12-06 : 172 entrées (53 TikTok,
  63 YouTube, 56 Facebook), 36 444 caractères ; laissées de côté : la bande-annonce TikTok (titre réécrit par la session
  du relevé), Al-Kahf 4/36 sur YouTube (privée), 91:1-15 (publiée après le relevé de la nuit), le film du du'a (mis en
  ligne à la main).
- **Ce que la revue y lit en plus**, sans l'importer : le rapport de la semaine (faits et chiffres), les pays et les
  sources de trafic, et les colonnes que l'extraction ajoute (avis « Qualité du contenu » des reels Meta, seconde où l'on
  décroche sur TikTok).
- **À ajouter à l'extraction** (constaté le 2026-12-06 ; le propriétaire les ajoute lui-même dans sa session du dépôt
  stats, son choix) : `viewed_pct` par Short YouTube (« Ont choisi de regarder »), `hook_3s_pct` par vidéo TikTok (% encore
  là à 0:03) et `drop_at_s`, `quality` des reels Facebook et Instagram (« Qualité du contenu » du « Récapitulatif »), et
  la **première ligne exacte de la légende** TikTok comme titre (une remarque de la session, « (pinned) », à part, dans
  `note`). L'import lit `viewed_pct` et `hook_3s_pct` dès qu'ils sont là.
- **Les pistes de contenu sont dans la revue seulement** (son choix, 2026-12-06) : le rapport du dépôt stats donne les
  faits ; la revue, qui connaît ses décisions, les essais et les deux calendriers, propose. Son rapport du 2026-12-06
  proposait le nom arabe d'abord dans les titres YouTube (fait depuis le 2026-11-21), des récitations de moins de 30 s
  (contre son format d'environ 1 minute) et Instagram l'après-midi sur « 73 vues le matin contre 239 » (le matin des
  récitations, l'après-midi surtout des vidéos thématiques et la bande-annonce ; à type égal, récitations : médiane 115
  le matin, n = 29, contre 194, n = 10).
- **L'heure** : la revue automatique passe au **dimanche 20:23** (son choix, 2026-12-06 ; avant 09:23, elle aurait lu le
  relevé de la semaine d'avant). Sans relevé du jour ou de la veille, elle le dit en premier et travaille avec l'API.

## Captures (en secours) et ce que l'API YouTube ne donne pas

Depuis le 2026-12-06, **le relevé du dimanche les remplace** (ci-dessus) : on ne les demande plus. Une capture envoyée
quand même (un dimanche sans relevé, une vidéo qui compte) s'enregistre comme avant, **dans n'importe quelle
session** (sa demande, 2026-11-15), quran-reels, quran-themes-demo ou le planificateur : de préférence la liste « Contenu » de TikTok Studio (toutes les vidéos d'un coup), et
pour une vidéo qui compte, sa page de statistiques. La marche à suivre est le skill **`record-stats`**
(`.claude/skills/record-stats/`, et son renvoi dans quran-themes-demo) : la session reconnaît chaque vidéo, lit les
chiffres sur l'image, les montre au propriétaire et demande, puis lance `insights.yml` sur `main` avec `manual` :

```json
[{"platform": "youtube", "video": "dua/short-1", "published": "2026-11-17", "seen": "2026-11-22",
  "metrics": {"views": 340, "hook": 61, "avg_watch": 41, "watch_pct": 38, "shares": 2, "follows": 1}}]
```

- `video` : l'identifiant d'une vidéo thématique (`<publication>/<short-N|film>`, voir la page), le passage d'un
  reel (`106:1-4`) ou un titre ; une entrée non reconnue est listée à part (« Relevés sans vidéo de la Page »).
- `metrics` : `views`, `hook` (% qui passent 3 s ; TikTok : 100 − « taux de saut » s'il est affiché ; YouTube :
  « Ont choisi de regarder » va dans `viewed_pct` depuis le 2026-11-21, une entrée plus ancienne garde `hook`), `avg_watch` (s), `watch_pct`, `kept_30s`, `finished` (% qui ont regardé jusqu'au bout ; TikTok :
  « A regardé la vidéo en entier »), `shares`, `saves`, `comments`, `likes`, `follows`, `reach` (Facebook : une
  exportation de Meta Business Suite, l'API ne le donne pas pour les reels), et trois chiffres des exportations de
  YouTube Studio, que l'API n'a pas : `impressions` (impressions de miniatures), `ctr` (taux de clics sur la miniature,
  en %), `viewed_pct` (Shorts : « Ont choisi de regarder » / « Viewed (vs. swiped away) », en %).
- **Exportation « Contenu » de YouTube Studio** (en secours, comme les captures ; Analytics → Mode avancé → exporter, un zip de CSV) : le propriétaire
  envoie le zip, `quran-reels insights import-youtube --zip FICHIER.zip --state <branche state> --seen AAAA-MM-JJ`
  (ou `--csv` pour le seul tableau « Informations relatives aux tableaux ») lit une ligne par vidéo, ne garde que
  `impressions`, `ctr` et, si la colonne existe, `viewed_pct`, et imprime **une ligne de JSON** : la liste à donner à
  `insights.yml` (`manual`). `video` y est la clé de la vidéo dans `insights.json` (`slot:…`, `theme:…`) ; un
  identifiant que l'état ne connaît pas est listé sur stderr et laissé de côté ; la ligne « Total » est ignorée.
  En-têtes français ou anglais, virgule décimale comprise.
- La même plateforme, la même vidéo et le même jour de capture remplacent l'entrée d'avant ; avec
  `"remove": true` (sans `metrics`), l'entrée de ce jour est retirée (une capture rangée sous une mauvaise vidéo).
- Aucun chiffre deviné : ce qui n'est pas sur la capture n'est pas écrit.

## Ce que les statistiques ne disent pas encore

- **L'heure et le jour** : à une centaine de vues, presque toutes d'inconnus, et avec un type par jour, aucun
  relevé ne départage deux heures. Instagram ne donne la répartition des abonnés (pays, heures) qu'à partir de
  100 abonnés.
- **TikTok** : une fois par semaine, le relevé du dimanche (dépôt stats, depuis le 2026-12-06 ; avant, les captures du
  propriétaire) : des vidéos de 1 à 7 jours, jamais à 48 h ; elles se comparent à âge égal (`published`, `seen`) ou par ce
  qu'elles gagnent dans la semaine (`tools/compare_snapshots.py` du dépôt stats). YouTube est lu chaque nuit depuis le
  2026-11-15 (ci-dessus).

## À regarder à la prochaine revue (2026-11-15)

- **Trois reels presque pas montrés par Instagram**, quand Facebook les a montrés comme les autres : 109:1-6
  (11 nov., Minshawi : 8 vues sur Instagram, 293 sur Facebook), 18:15-16 (13 nov., Minshawi : 2 et 228), 107:1-7
  (14 nov., Fares Abbad : 5 et 298) ; les 11 autres : 124 à 789 vues sur Instagram. Rien ne les distingue dans nos
  données (récitateurs, heures, fonds, publication sans reprise ni erreur), et les captures du propriétaire donnent
  les mêmes chiffres que l'API. « Statut du compte » d'Instagram est au vert pour les recommandations (seule la
  monétisation est en attente : « Présence établie », un compte trop récent). Hypothèse non prouvée : l'audio reconnu
  après la publication. **Un quatrième le 2026-11-16** : 106:1-4 (Tawfiq As-Sayegh : 6 vues sur Instagram en 43 h,
  295 sur Facebook), soit 4 des 7 reels publiés du 11 au 17 novembre, avec trois récitateurs différents. **Réponse
  du propriétaire (2026-11-18, question à choix)** : dans l'app, 106:1-4 et 107:1-7 n'affichent **aucune mention**
  (ni « Audio indisponible » ni « Ce reel est limité »). L'audio reconnu devient moins probable ; la cause reste
  inconnue. À suivre à chaque revue : combien de reels Instagram restent sous 10 vues.
  **À la revue du 2026-11-22** : 6 des 10 reels publiés par le run depuis le 11 novembre (109:1-6, 18:15-16, 107:1-7,
  106:1-4, 104:1-9, 102:1-8 : 3 à 8 vues) ; les 4 autres font 132 à 360 vues, les 6 shorts thématiques 110 à 147 (tous),
  18:17-18 publié à la main 130. Rien ne les départage (récitateur, fond, heure, basmala) ; seul indice faible, les 5 reels de
  plus de 35 s sont tous dans le lot. **Hypothèse du propriétaire** (question à choix) : les versets de la légende, dont
  certains mots seraient refusés par Instagram ; elle explique aussi les shorts thématiques, dont la légende n'a jamais eu de
  verset. La légende Instagram n'a plus les versets depuis le 2026-11-22 (35:2 le premier) : à la revue du 29 novembre, on
  compte les reels publiés depuis le 22 qui restent sous 10 vues. **S'il y en a encore, essai la semaine suivante** (son
  choix) : le run envoie les reels à Instagram comme les vidéos thématiques (`video_url` de la release `reels`, une image de
  couverture), au lieu du fichier (`upload_type: resumable`), et on compte de nouveau.
  **À la revue du 2026-11-29** : l'hypothèse de la légende ne tient pas. Des 6 reels publiés du 22 au 26 novembre sans
  versets dans la légende, 3 restent à 6 vues (100:1-11, 99:1-8, 98:1-5) ; 101:1-11, 35:2-2 et 98:6-8 font 125 à 129. L'envoi
  par `video_url` est parti le 27 : 97:1-5, 122 vues en 19 h (n = 1), et aucun échec au premier run les 28 et 29 (le reel du 27,
  18:19-20, supprimé le 28, ne compte pas). **Recompte à la revue du 6 décembre**, sur les reels envoyés par `video_url`.
- **Word of the day en pause** depuis le 2026-11-15 (choix du propriétaire : 4 vues en médiane par publication sur
  Instagram, 21 vues en tout sur Facebook en 9 jours) ; ses relevés restent pour comparer s'il revient.

## À la revue du dimanche 22 novembre : l'ordre des langues dans les titres

**Décidé par le propriétaire le 2026-11-21 : l'arabe d'abord partout**, titres et descriptions, sur toutes les
plateformes (« je veux l'arabe d'abord partout titres et description »). Une session avait compris « l'anglais d'abord
sur Facebook, Instagram et TikTok » et l'avait appliqué (PR #100 ; quran-themes-demo PR #83) : c'est corrigé le même jour.
Rien à décider à la revue ; on mesure (`trials` de `config/insights.yaml`, « avant / après »).

- **Ce qui manque pour en juger** : la langue du public sur Facebook, Instagram et TikTok. Aucune API lue ici ne la
  donne. Instagram ne donne la répartition par pays qu'à partir de 100 abonnés. Il faut donc des captures, si les
  applications les montrent : l'onglet « Audience » de Meta Business Suite (pays, Facebook et Instagram) et l'onglet
  « Spectateurs » de TikTok Studio (pays).
- **Pas d'essai A/B possible** : un même titre ne sort pas dans deux ordres. La comparaison se fait avant / après, à
  type de vidéo égal, avec la prudence de la page.
- **Réponse de la revue (2026-11-22), TikTok** : les captures « Spectateurs » du propriétaire. Le public TikTok est en
  Europe : sur le compte (7 jours), Royaume-Uni 33,4 %, Pays-Bas 12,9 %, Allemagne 10,5 %, Suède 5,3 %, Belgique 4,4 %,
  Italie 3,9 %, France 3,8 % ; 72 % de femmes ; 100 % de non-abonnés. 101:1-11, publié le 22 avec la légende en arabe
  d'abord, est vu à 47 % au Royaume-Uni comme les autres : **la langue de la légende ne décide pas du public TikTok** (une
  vidéo, 13 heures ; à revoir sur celles de la semaine). Sur YouTube, l'inverse : Algérie 22 %, Syrie, Maroc, Irak, Égypte.
  Facebook et Instagram : toujours inconnus (Meta Business Suite, onglet « Audience », si le propriétaire l'envoie).

## La question du mot (essai à partir du 24 novembre)

**Ce qu'on a vu** (le soir du 2026-11-22, captures du propriétaire et relevés de la Page) : le même reel ne va
pas au même public selon la plateforme.

| Plateforme | Public d'un reel du matin | Ce qui le décide |
| --- | --- | --- |
| YouTube | arabe : 85 % des vues en médiane (Algérie, Maroc, Syrie, Irak, Jordanie ; 105:1-5 : 93 %) | le contenu |
| Instagram | Inde, Iran, Turquie, Ouzbékistan, Pakistan (101:1-11) ; Iran 21 %, Maroc 13 %, Turquie, Inde (105:1-5) | **la langue parlée dans la vidéo** |
| TikTok | Europe : Royaume-Uni 47 % (101:1-11), puis la Suède, l'Allemagne, l'Italie ; 76 % de femmes | **la région du compte** |

- **Instagram** : la récitation y est lue comme « Coran pour tous les musulmans » ; dès que la vidéo parle arabe, elle va
  aux pays arabes : le short « كلمة واحدة » (voix égyptienne) en Syrie 20 %, au Maroc 15 %, en Jordanie, en Irak, en
  Arabie ; la bande-annonce (voix et question en arabe) au Maroc, en Irak, en Syrie, en Algérie, en Jordanie.
- **Toucher les arabophones ne suffit pas** : ce short a fait 120 vues, 8 j'aime, 1 partage, comme tous les shorts
  thématiques (110 à 147 vues). La bande-annonce, elle, a eu **8 partages et 6 enregistrements en 10 h**, quand aucune des
  39 publications Instagram d'avant n'avait dépassé 1 partage et 3 enregistrements à 48 h. Ce qui la distingue : son
  ouverture, une question sur un mot (« «أبابيل»… تعرف معناها؟ »), la promesse même des reels, qu'ils ne disent pas au début.
- **TikTok** : la bande-annonce, voix arabe, question en arabe, légende en arabe d'abord et lieu « Cairo », est partie
  comme le reel : Royaume-Uni 28 %, Allemagne 14 %, Pays-Bas 9 %, Suède, Italie, Belgique, Espagne ; aucun pays arabe dans
  les dix premiers. Ni la vidéo, ni la légende, ni le lieu ne changent le public : sans doute la région attachée au compte.
  Ce public aime (78 j'aime pour 673 vues sur 101:1-11) mais part au bout de 3 s (2,9 à 3,6 s en moyenne).

**L'essai** (choix du propriétaire, 2026-11-23 : « question du mot + hashtags arabes », puis, sur la maquette, « comme
dans la bande-annonce : le mot avec la narration dans un écran séparé, ensuite la récitation », trois phrases de voix
validées, une requête) : les reels du matin s'ouvrent sur un écran à part d'environ 3 s, le mot en grand, « تعرف معناها؟ »
et la ligne anglaise, la voix du narrateur qui pose la question sans dire le mot, puis le premier verset en fondu
(`video.hook` de project.yaml, docs/rendu.md) ; le mot est le premier expliqué après le premier verset, sa réponse arrive
dans le reel ; la récitation commence donc environ 3 s plus tard, et les légendes disent la voix de synthèse.
Facebook, Instagram et TikTok ; **YouTube sans** (sa version est refaite sans l'écran) : il sert de témoin. Hashtags
arabes en premier sur Instagram et TikTok (`platforms.<nom>.hashtags: arabic_first`). Mesure : les trois lignes de
`trials` (config/insights.yaml).

**Et sur TikTok, une semaine de légende tout en arabe** (idée du propriétaire, 2026-11-23 : « tester si les pays de
l'audience changent » ; son choix : « dès mardi, en même temps » que l'écran du mot) : du 24 au 30 novembre, la légende
TikTok des reels est en arabe seulement (la sourate et sa référence, les versets, les crédits en arabe, la ligne de la
voix en arabe, seulement des hashtags arabes : `platforms.tiktok.arabic_only`, `render.arabic_caption`), puis on revient
à l'arabe d'abord. Avis de la session, donné avant : les pays ne changeront sans doute pas (la bande-annonce avait déjà
voix, question et légende arabes et le lieu « Cairo »), et les deux changements du même jour ne se sépareront pas ; mais
l'essai ne coûte rien et répond net. Mesure : l'onglet « Spectateurs → Emplacements » de 2 ou 3 reels de la semaine,
contre 101:1-11 (Royaume-Uni 47 %).

**À la revue du 29 novembre** (premier regard, 5 ou 6 reels) puis **du 6 décembre** (la semaine entière) :

- Instagram : partages et enregistrements à 48 h, contre les reels d'avant ; et les **pays** sur 2 ou 3 reels (captures
  « Audience ») : la question écrite suffit-elle à Instagram pour les montrer aux pays arabes ? Le même jour, le compte des
  reels Instagram sous 10 vues (légende sans versets, ci-dessus) : les deux changements se recouvrent sur Instagram à
  partir du 24 ; ils ne mesurent pas la même chose (montrés ou non ; à qui et avec quels partages).
- TikTok : la durée moyenne regardée et les vues complètes (captures), contre 2,9 à 3,6 s ; et les pays de la semaine
  de la légende en arabe (captures « Spectateurs ») : si les pays arabes y entrent, la garder ; sinon, le contenu ne
  choisit pas le public de TikTok, et on adapte TikTok au public européen qu'il donne.
- Facebook contre YouTube (sans la question) : les vues à 48 h des deux, pour ne pas prendre une semaine creuse pour un
  effet.
- **La question à poser au propriétaire** (choix) : garder la question, la changer (la taille, le mot choisi), ou revenir
  sans ; YouTube aussi, si elle aide ailleurs.

**Premier regard, revue du 2026-11-29** (3 à 5 reels avec la question) : pas encore de différence. Facebook : 248 vues à 48 h
contre 269 (n = 3 et 14) ; le 4e point de la courbe Facebook (unité incertaine, mais comparable d'une vidéo à l'autre) à
77 % contre 82 % (n = 5 et 11), le 10e à 54 % contre 51 %. Instagram : 0 partage (n = 3), et 2 des 3 reels font partie des
reels presque pas montrés (ci-dessus). YouTube (témoin) : 962 (n = 1). TikTok (captures du propriétaire du 29 novembre,
pages de 99:1-8, 98:6-8 et 97:1-5) : 3,5, 2,7 et 3,0 s regardées en moyenne contre 2,9 à 3,6 s avant, vues complètes 0,8 à
1,9 % comme avant : pas de différence (n = 3).
**Son choix** : garder la question jusqu'à la revue du 6 décembre (la semaine entière, avec les captures TikTok), puis
décider.
**Jugée à la revue du 6 décembre : aucun gain** (médianes à 48 h, page « Statistiques ») : Facebook 248 vues (n = 11)
contre 269 avant (n = 14), temps regardé 5,9 s des deux côtés ; Instagram 0 partage avant comme après (n = 13 et 10) ;
YouTube, sans la question, ne dit rien d'elle (sa baisse vient des envois par le run, le 22 novembre) ; TikTok n'a plus de
reels depuis le 29. **Choix du propriétaire** (question à choix : « La retirer le 20 », puis, le même soir, « Enlève la
question ») : le reel du 6 décembre est le dernier avec elle (`video.hook.until` : 2026-12-06, project.yaml) ; Al-Kahf des
vendredis 11 et 18 part sans elle, comme le retour des reels du matin le 20.

**La légende TikTok tout en arabe (24 au 30 novembre), revue du 2026-11-29** : les pays ne changent pas. Aucun pays arabe
dans les dix premiers des trois reels de la semaine : 99:1-8 Royaume-Uni 26,3 %, Pays-Bas 14,1 %, Allemagne 10,3 % ; 98:6-8
France 35,6 %, Royaume-Uni 16,4 % ; 97:1-5 Royaume-Uni 33,1 %, Pays-Bas 9,1 %. Le compte du 21 au 27 novembre : Royaume-Uni
36 %. Avant l'essai, 101:1-11 Royaume-Uni 47 %, 35:2-2 Royaume-Uni 54,5 % (et l'Irak 2,9 %). Ce que la session avait dit
avant : sur TikTok, la région du compte choisit le public, pas la langue de la vidéo ni de la légende. L'essai finit le 30 ;
la légende revient à l'arabe d'abord, comme prévu.

## À la revue du dimanche 29 novembre : l'essai de la version courte

Décidé avec le propriétaire le 2026-11-17 : « on fait le point dimanche ». Les shorts 1, 2 et 3 de Dhul-Qarnayn sont
partis en version courte sur Facebook et Instagram les 24, 25 et 26 novembre (73, 73 et 79 s, au lieu de 125, 114 et
111 s ; TikTok et YouTube en short entier ; docs/themes.md). Leurs relevés à 48 h sont tous faits la nuit du 28 au 29.

- **Ce qu'on compare** : sur la page, « Thème : short, version courte » (n = 3) contre « Thème : short d'histoire »
  (les shorts entiers des semaines d'avant), Facebook, Instagram et **YouTube** à part. YouTube est dans l'essai depuis
  le 2026-11-18 (choix du propriétaire) : le propriétaire y met la version courte, celle de la page « À publier » ; la
  page la reconnaît à sa durée. Sur YouTube, les shorts entiers d'avant faisaient 279 vues en médiane à leur dernier
  relevé (n = 3, regardés à 47 %), contre 904 pour un reel (n = 18) ; si le propriétaire a mis en ligne le short
  entier, la page le range avec les shorts entiers, et YouTube ne compte pas dans l'essai.
- **Le piège** : un short plus court a mécaniquement un « % regardé » plus haut. On compare surtout les **secondes
  regardées**, « passent 3 s » (Instagram), les vues (la plateforme le montre-t-elle davantage ?), les partages et
  les abonnés. Le pourcentage n'est qu'un indice.
- **La prudence** : 3 vidéos, des sujets différents des shorts d'avant. Sous 12 points d'écart, aucune différence n'est
  affirmée ; un écart net est une piste à confirmer sur d'autres coupes, pas une règle.
- **La question à poser au propriétaire** (choix) : couper le reste du stock pour Facebook et Instagram, refaire
  l'essai sur trois autres shorts, ou en rester au short entier.

**Résultat (revue du 2026-11-29)** : aucun gain. Facebook : 203 vues à 48 h contre 207 pour les shorts entiers, 7 s
regardées contre 5,5. Instagram : 115 vues contre 130, « passent 3 s » 23 % contre 27 %, 6 s regardées contre 10. YouTube :
les vues tiennent (387 à 48 h ; le barrage, 961 à 57 h), mais la vidéo n'est regardée qu'à 26 et 36 % contre 55 %, avec 14 et
17 % de vues engagées contre 38 %. Placer la question la plus forte au début (`open_with`) n'a pas non plus fait passer plus de
monde les 3 premières secondes. **Son choix : rester au short entier** ; plus de version courte pour le stock.

### Couper la fin des vidéos thématiques sur YouTube ? (question du propriétaire, 2026-11-28)

Son idée : « personne ne regarde la fin, la supprimer augmenterait la rétention ». Lue sur `youtube-detail.json` du
2026-11-28 (8 shorts thématiques entiers de 94 à 125 s, `retention` : fraction des vues encore là, par centième) :

- **On perd les gens au début, pas à la fin** : en médiane, 65 % encore là au quart, 39 % aux trois quarts, 23 % à la
  dernière seconde ; **de ceux encore là aux trois quarts, 70 % vont jusqu'au bout**. Le premier quart va de 85 %
  (« They walked out of the Friday sermon ») à 25 % (« Why did he tear a hole in the boat? »).
- **Couper les 10 dernières secondes** (annonce et « تابعنا… ») : « % regardé » médian de 55,5 à 57,5 (+ 2 points,
  l'effet mécanique), 3 s regardées de moins par vue. Une chute nette n'y est visible que sur deux shorts : « One sentence
  could have disproved the Quran » (42 → 24 % sur « الحلقة الجاية… تابعنا ») et « His hair turned white » (31 → 16 %) ;
  ailleurs 3 à 6 points.
- **Les versions courtes de Dhul-Qarnayn sur YouTube** (82 s) : regardées à 26 et 36 %, 14 et 17 % de vues engagées,
  contre 55,5 % et 38 % pour les shorts entiers (n = 2, autre histoire, autre ouverture : à lire avec l'essai ci-dessus).
- **Son choix, le 2026-11-28** : garder les fins, en parler à cette revue. Recommandation de la session : travailler
  les 10 premières secondes (l'écart entre ouvertures est de 60 points au quart) ; si la fin doit être essayée, retirer
  seulement « تابعنا… » sur 3 shorts (`drop`, sans requête de voix) et mesurer la fin et les abonnés.
- **À la revue du 2026-11-29** : on garde les fins. Sur Facebook aussi, le début est le point faible : au 4e point de la
  courbe, un reel garde 82 % de ses spectateurs, une vidéo thématique 40 % (médianes, n = 11 et 12). La seule vidéo qui a
  percé sur Instagram, la bande-annonce (1 304 vues, 10 partages, 6 enregistrements), s'ouvre sur une question sur un mot.
  **Son choix : un essai d'ouverture sur 3 shorts du stock** (le mot ou le verset à l'écran, une question courte), que la
  session propose dans quran-themes-demo et qu'il valide avant toute voix ou tout rendu ; mesuré au début de la courbe
  Facebook, à « passent 3 s » sur Instagram et au premier quart sur YouTube.

Aussi à cette revue (décidé à celle du 22 novembre) :

- **Instagram** : combien des reels publiés depuis le 22 novembre (légende sans versets) restent sous 10 vues. **L'envoi
  par `video_url` est parti plus tôt, le 27** (choix du propriétaire, 2026-11-26) : le premier run des reels échouait sur
  Instagram 5 matins sur 8 depuis le 19, les vidéos thématiques envoyées ainsi jamais. Les reels du 22 au 26 sont donc
  envoyés comme avant et ceux à partir du 27 par `video_url` : compter les deux lots à part, et les échecs du premier run
  après le 27.
- **Les trois captures TikTok du 22 novembre non rattachées** le soir même (101:1-11, 35:2-2, la bande-annonce
  `trailer-9x16/film`) : publiées le jour même, elles n'avaient pas encore de publication relevée par la Page ; elles doivent
  être sous leur vidéo après le relevé de la nuit, plus sous « Captures sans vidéo reconnue ».
- **Les légendes Facebook en 400 caractères** (ligne de la voix IA plus courte sur Facebook, trois accroches resserrées ;
  quran-themes-demo, PR #89) : premier regard, sans conclure (`trials`).

**Réponses de la revue du 2026-11-29** : Instagram, voir « À regarder à la prochaine revue » (3 reels sur 6 encore à 6 vues,
recompte le 6 décembre) ; les trois captures TikTok du 22 novembre sont sous leur vidéo ; légendes Facebook en 400
caractères : 198,5 vues contre 222,5 (n = 4 et 10), pas de différence (l'heure change aussi le 27). Aussi lu ce jour-là :

- **YouTube, Shorts mis en ligne par le run** (depuis le 22 novembre) : 612,5 vues à 48 h contre 953 avant (n = 4 et 17),
  tirée par 101:1-11 (68 vues, le fil Shorts ne lui a donné que 22 % de ses vues) et 100:1-11 (282) ; les autres font 808 à
  985. Une piste, pas une conclusion : à relire le 6 décembre.
- **Vidéos thématiques à 13:00** (depuis le 27) : sur YouTube, 381 vues en 38 h et 512 en 14 h, contre 371 à 48 h en médiane
  avant (n = 9) ; trop tôt (n = 2).

## Revue du dimanche 6 décembre (faite) : la question du mot, Instagram, l'ouverture

**Décidé le 6 décembre** (revue faite avec le propriétaire, ticket « 📊 Revue de la semaine du 6 décembre ») :

- **La question du mot** : retirée tout de suite, Al-Kahf du 11 et du 18 compris (ci-dessus, « La question du mot »).
- **Instagram** : la release `reels` (`video_url`) a réglé les échecs d'envoi (le reel du matin publié chaque jour depuis le
  27 novembre), pas la diffusion : 5 reels du matin sur 9 depuis le 27 sous 10 vues (13 sur 29 sur le mois, d'après le
  relevé du dimanche), contre 1 sur 10 l'après-midi et le soir. C'est tout ou rien (≈ 125 vues ou ≈ 5) ; ni le récitateur,
  ni le fond, ni la durée ne l'expliquent dans les données. **Son choix** : il regarde l'appli Instagram (Paramètres →
  Statut du compte, puis les statistiques de 94:1-8 du 2 décembre et de 92:12-21 du 5) ; ce qu'il y voit se lit à la revue
  du 20. **Vu le même soir** : le compte est « Recommandable ». Et ce n'est pas la question du mot : les reels du matin à
  moins de 10 vues commencent le 11 novembre (109:1-6, 8 vues), 7 sur 12 du 11 au 23 novembre, avant elle ; ces quelques
  vues regardent le plus souvent plus longtemps (15 à 48 s contre 3 à 10 s) : des abonnés, sans diffusion au-delà.
- **YouTube** : les reels mis en ligne par le run, 622 vues (n = 11) contre 953 à la main (n = 17) ; heure, langue et
  sous-titres ont changé le même jour. 10:00 depuis le 3 : trop tôt. Les reels du du'a de 18:00 (à partir du 7) le
  diront à la revue du 20.
- **L'ouverture des 3 shorts** : au calendrier (`trials`, « Écran du mot avant 3 shorts thématiques », à partir du
  12 décembre) ; un autre contexte que les reels (les vidéos thématiques perdent 60 % à 3 s sur Facebook), il reste.

Ce qui était à regarder :

- **La question du mot** : la semaine entière (Facebook, Instagram, YouTube témoin) et les captures TikTok de la semaine
  de la légende tout en arabe (« Contenu », « Spectateurs → Emplacements » de 2 ou 3 reels) ; décider avec le propriétaire
  (garder, changer, revenir sans).
- **Instagram** : combien des reels envoyés par `video_url` (depuis le 27 novembre) restent sous 10 vues.
- **YouTube** : les Shorts mis en ligne par le run, avant / après, avec une semaine de plus.
- **L'essai d'ouverture** : où en est la proposition des 3 shorts (quran-themes-demo).

## Revue du dimanche 6 décembre (faite) : les bordures

**Jugé le 6 décembre** : Facebook 218 vues à 48 h pour les trois shorts de la caverne (n = 3) contre 211 pour les shorts
thématiques d'avant (n = 10) : pas de différence ; l'avis « Qualité du contenu » ne s'affiche que dans les applis (relevé du
dimanche), pas sur le web. **Choix du propriétaire** (question à choix : « En rester là ») : pas de refonte du stock ; les
séries nouvelles (bonshommes, sketches) sont dessinées plein cadre.

Ce qui était à regarder :

Facebook a noté « Qualité du contenu : vidéo avec bordures » sur deux vidéos (captures du propriétaire à la revue du
2026-11-22) et « légendes de qualité » sur une autre (la bande-annonce, 408 caractères). Mesuré par la session le même soir :
les vidéos thématiques ont une bande sombre qui ne bouge pas en bas de l'image (sous les sous-titres : 170 px en médiane,
jusqu'à 590 px sur 1920 ; le short 3 du du'a, Abou Lahab, la caravane) et souvent un ciel presque noir en haut (264 px) ; la
bande-annonce est une carte au milieu d'un fond uni. Les trois derniers reels récités n'en ont aucune (corrigé pour eux le
13 novembre, la colline de la scène de nuit). Sur Facebook à 48 h, cette semaine : reels 270 vues (n = 4), shorts thématiques
207 (n = 4), sous le seuil de la page.

- **Décidé par le propriétaire le 2026-11-22** (question à choix) : le gabarit de quran-themes-demo corrigé (la scène descend
  sous les sous-titres, éclairée, texturée, en mouvement), **essai sur les trois shorts de la caverne** (1er au 3 décembre),
  validés par lui sur images avant ; pas sur Dhul-Qarnayn (24 au 26 novembre), déjà dans l'essai de la version courte.
- **Ce qu'on regarde** : la remarque « bordures » de Meta sur ces trois shorts (captures du propriétaire, « Récapitulatif » de
  chaque reel), leurs vues à 48 h sur Facebook contre les shorts thématiques d'avant. Trois vidéos, des sujets différents et
  l'heure changée le 27 novembre (13:00) : un écart net est une piste, pas une règle.
- **La question à poser au propriétaire** (choix) : refaire le reste du stock sans la bande, ou en rester là.

## Revue du dimanche 6 décembre (faite) : une Page ou deux

**Close le 6 décembre, par sa règle** : aucune des trois conditions n'est vraie. (1) Sur YouTube, les shorts thématiques
font 530 vues à 48 h (n = 3, depuis le 27 novembre) contre 622 pour un reel (n = 11) : pas sous le tiers. (2) La baisse des
reels sur YouTube part du 22 novembre, le jour des envois par le run, pas du 12 (les reels du 14 au 21 : 999 vues en
médiane). (3) Le public de la chaîne est arabe (Algérie 19,6 %, Irak 14,5 %, Égypte 11,8 %, Syrie 11,8 %). **Une seule
Page** ; la question ne revient que si les chiffres changent.

Ce qui était à regarder :

Question du propriétaire (2026-11-18) : créer de nouveaux comptes pour les vidéos thématiques et ne garder que les reels
récités sur Quran Words Daily ? **Sa décision, le même jour (question à choix) : une seule Page pour l'instant, la
décision à cette revue**, avec la règle écrite d'avance.

Les chiffres du 2026-11-18 (vidéos d'au moins 48 h, médianes des vues au dernier relevé) :

| | Reel récité | Short thématique |
|---|---|---|
| YouTube | 904 (n = 18), regardé à 105 %, 8 abonnés pour 1 000 vues | 279 (n = 3), regardé à 47 %, 4 pour 1 000 vues |
| TikTok (capture du 15 nov.) | ≈ 740 (n = 18) | 699 et 732 (n = 2) |
| Facebook | 299 (n = 14) | 176 (n = 3) ; le film du du'a : 20 partages en 32 h (7 pour les 14 reels réunis) |
| Instagram | 142 (n = 14) | 132 (n = 3) ; les films : 9 et 2 vues (plus de film sur Instagram depuis le 2026-11-17) |

Abonnés : YouTube 152 (118 le 15 novembre), Facebook 48, Instagram 15. Depuis l'arrivée des vidéos thématiques
(12 novembre), les reels du matin n'ont pas baissé sur YouTube (996, 1 078, 963, 1 376 vues, contre 702 à 1 309 avant).
Avis de la session : l'écart n'existe que sur YouTube, et sa cause probable est la durée (un reel de 20 à 60 s est
revu en boucle, un short de 2 min ne l'est pas), pas le mélange ; une nouvelle chaîne aurait le même problème en
partant de zéro, pour un prix élevé (quatre comptes, connexions et secrets, publication automatique à refaire,
mises en ligne à la main doublées).

**La règle** : une deuxième chaîne **YouTube seulement** (Facebook, Instagram et TikTok restent ensemble) si l'une de
ces trois choses est vraie :

1. sur YouTube, les vidéos thématiques (shorts entiers et version courte de l'essai du 24 novembre) restent **sous le
   tiers des vues d'un reel** (médianes, au moins 3 vidéos de chaque) ;
2. les **reels baissent sur YouTube** les jours qui suivent une vidéo thématique (comparer les reels du matin à ceux
   d'avant le 12 novembre) ;
3. le **public YouTube des reels ne parle pas arabe** : YouTube Studio → Audience → « Principaux pays » (capture
   demandée au propriétaire le 2026-11-18 ; la narration en égyptien ne se comprend pas hors du monde arabe).

Sinon : une seule Page, et la question ne revient que si les chiffres changent. La séparation de tout (quatre comptes)
n'est pas proposée : sur Instagram et TikTok un short thématique fait autant qu'un reel.

**Pour Meta, la réponse est venue avant cette revue** : la page test « معاك 5 ثواني » (ci-dessous) fait les mêmes chiffres que
la Page, et le propriétaire a choisi une seule Page le 2026-11-29. Le 6 décembre, il reste la règle YouTube ci-dessus.

## Revue du dimanche 6 décembre (faite) : la chaîne TikTok, son pilote et la suite

**Jugé le 6 décembre, relevé du jour** : les 7 vidéos de la chaîne (30 novembre au 6 décembre) font 4,2 s regardées en
médiane contre 3,1 s pour celles de la Page passées sur TikTok : **+37 %, pas le double** du critère ; 18 % encore là à 3 s
contre 12 % (récitations) et 14 % (histoires) ; 633 vues en médiane, comme la Page ; 28 abonnés, dont 26 sur « The heart ».
D'après la règle écrite d'avance, la langue n'était pas le problème principal : c'est la première seconde (43 % encore là à
0:01, tous formats). **Choix du propriétaire** (question à choix : « Rien de neuf, juger le 20 ») : plus de vidéo en
anglais produite après le 14 ; les six accroches en anglais (9 au 14 décembre, une autre forme : le bonhomme) se jugent à la
revue du 20 ; le du'a de 18:00 continue en brouillon.

Ce qui était à regarder :

La chaîne TikTok à part (quran-themes-demo, `docs/tiktok.md`) envoie un brouillon chaque jour à 11:00 depuis le
30 novembre (`config/themes-tiktok.yaml`, `themes-tiktok.json` sur `state`) ; le propriétaire publie depuis l'application.

- **Le critère du pilote**, écrit d'avance (`docs/tiktok.md`, « Le pilote ») : **le temps regardé au moins doublé**, contre
  1,9 à 3,8 s pour les vidéos de la Page passées sur TikTok ; sinon, la langue n'était pas le problème.
- **Le relevé du 5 décembre** (dépôt stats), lu par la session le 6 : les 6 vidéos de la chaîne (30 novembre au 5 décembre,
  âgées de 1 à 6 jours) font 618 vues en médiane, 4,0 s regardées, 0,55 % vues en entier, pour 77 s ; les 48 vidéos de la
  Page passées sur TikTok en novembre, 672 vues, 3,1 s, 1,4 %, pour 51 s. **+30 % de temps regardé, pas le double** ; des
  totaux au jour du relevé, à reprendre à âge égal (`tools/compare_snapshots.py`). « The heart » (Short 5, « خريطة كلمة »
  en anglais) fait 2 168 vues et 26 abonnés, les autres 0 ou 1 : une seule vidéo, une piste au mieux.
- **Le stock** : `docs/retention/calendar-tiktok.md` finit avec le Short 15, le lundi 14 décembre ; à partir du 15, rien ne
  part. La voix gratuite permet 3 à 5 vidéos de la chaîne par semaine au plus.
- **Choix du propriétaire, 2026-12-06** (question à choix : « La revue de ce soir ») : la suite à partir du 15 se décide à
  cette revue.
- **Le même compte reçoit aussi, à partir du lundi 7, le reel du du'a de 18:00 en brouillon** (son choix du même soir,
  « Avec TikTok aussi », contre l'avis de la session : TikTok avait quitté les récitations le 29 novembre) : le pilote se
  juge sur les vidéos en anglais seules, les récitations à part (`trials`, « Un reel du du'a chaque soir à 18:00 »).
- **La question à lui poser** (choix), avec les chiffres à âge égal : continuer (quelles vidéos en anglais, combien par
  semaine), changer la forme au vu du critère, ou rien après le 14 jusqu'à ce que les chiffres tranchent.

## Revue du dimanche 13 décembre (faite le 20) : placer les séries sans date

Trois séries de quran-themes-demo sont validées et sans date ; son calendrier (`docs/retention/calendar.md`) est plein
jusqu'au mardi 26 janvier, une vidéo par jour, les dimanches de janvier libres.

- **« فيه ناس كده » · Some People** : cinq sketches dialogués (1:59, 1:16, 1:16, 1:16, 1:31), validés les 5 et
  6 décembre. **Choix du propriétaire, 2026-12-06** (question à choix : « Decide at the review of 13 December ») : sa
  date se choisit à cette revue. La session recommandait les dimanches libres à partir du 3 janvier, un sketch par
  semaine : une série d'un genre nouveau (des voix de personnages, 40 à 55 s de sketch avant la partie sourcée) se
  mesure mieux seule, le même jour chaque semaine. **Placée le soir même** (son choix, 2026-12-06 : « on continue comme
  ça la semaine du 14 aussi sans récitation du matin et on publie les sketch validés », « Les 5 sketch pour le moment
  et on crée 2 autres avant samedi ») : à 10 h, à la place du reel, du lundi 14 au jeudi 17 et le samedi 19
  (`calendar-matin.md` de quran-themes-demo) ; Al-Kahf le vendredi 18 ; le dimanche 20, l'épisode 6, « أبو وشّين!! » (validé par lui le
  2026-12-07), le reel de retour le lundi 21 ; l'épisode 7, « يوم نحس!! » (validé le 2026-12-08), placé à la revue du 20. **À cette revue : YouTube** (son choix, « Partout, revu le 13 ») : si les accroches du
  7 au 13 font nettement moins sur YouTube que les reels du matin (907 vues à 48 h en médiane au 2 décembre, contre 276
  pour un short thématique, à d'autres heures), lui proposer (choix) de garder le reel sur YouTube du 14 au 19.
- **« فاهمينها غلط » · Got It Wrong** : quatre shorts, validés le 3 décembre ; date à cette revue (son choix).
- **« الصاحب ساحب »** : trois shorts sans narration, validés le 19 novembre ; en réserve, placés à la revue (son choix).

**Placées à la revue du 20 décembre** (choix du propriétaire, question à choix : « Ép. 7 le 3, Ghalat ensuite ») : « فيه ناس
كده » 7 le dimanche 3 janvier à 16:00, « فاهمينها غلط » les dimanches 10, 17, 24 et 31 janvier à 16:00 (`calendar.md` de
quran-themes-demo), sans retirer de reel ; « الصاحب ساحب » reste en réserve.

Ce qu'il faut pour décider :

- **Les places** : les dimanches 3, 10, 17 et 24 janvier (« بس ربنا قال » finit le 27 décembre) ; puis à partir du
  mercredi 27 janvier, après le stock. Douze vidéos pour quatre dimanches : tout ne passe pas avant la fin du stock,
  la question est donc l'ordre.
- **Ce qu'on regarde** : les premiers chiffres des bonshommes à 48 h (« بس ربنا قال » 1, le 6 décembre, sur Facebook,
  Instagram et YouTube ; les six shorts du pilote des accroches, le matin du 7 au 13) contre les shorts thématiques
  d'avant : une vidéo jouée par un bonhomme passe-t-elle mieux les 3 premières secondes ? Sous 3 vidéos ou 12 points
  d'écart, rien n'est affirmé ; le 13, le pilote n'a pas fini de sortir : une piste au mieux.
- **La question à poser au propriétaire** (choix) : quelle série prend les dimanches de janvier (recommandation de la
  session le 6 décembre, avant les chiffres : « فيه ناس كده », la plus différente du reste), et où vont les deux
  autres (après le 26 janvier, ou à la place d'une série déjà datée).
- **Une fois datée** : les lignes du calendrier dans quran-themes-demo (PR, sa validation) et une entrée `trials` dans
  `config/insights.yaml` ; les fichiers de « فيه ناس كده » sont publics (`page-nas`, 2026-12-06) et ses cinq textes
  se lisent « ready ».
- **Sa page « Films et shorts à publier »** est près de la limite d'un artefact (249,7 Mio sur 256 le 6 décembre, les
  cinq sketches compris). Les quiz 4 à 6, publiés sur la page test en novembre, en sont sortis le même jour, à sa
  demande (« u can delete the quiz from the page ») : la question n'est plus à poser. Une série de plus n'y entre
  qu'à mesure que les vidéos publiées en sortent (≈ 3 à 4 Mio par short).

## À la revue du dimanche 13 décembre : le premier relevé du dimanche importé

La première revue de 20:23 avec le dépôt stats (ci-dessus, « Le relevé du dimanche ») : le relevé du jour est-il là
(TikTok, YouTube, Meta), combien d'entrées l'import a rangées par plateforme et lesquelles il a laissées de côté ; sur la
page, TikTok sous chaque vidéo (« relevé du … ») et la ligne « Portée des reels Facebook » des données manquantes remplie.
Puis les colonnes que le propriétaire ajoute à l'extraction : `viewed_pct` (YouTube), `hook_3s_pct` et `drop_at_s`
(TikTok), `quality` (Meta), la légende exacte des vidéos TikTok ; celles qui manquent encore, le dire dans le ticket.

## Revue du dimanche 20 décembre (faite) : les décisions

Ticket #166 ; le propriétaire a répondu le soir même (questions à choix) :

- **Un clip filmé pour tous les reels, du 21 décembre au 3 janvier** (« Tous les reels » ; une semaine d'abord, **prolongée
  jusqu'au 3 janvier** à la revue du 27, ticket #171 : sur Instagram, 8 reels sur 8 entre 122 et 178 vues à 48 h, 15 sur 21
  sous 12 vues sur une scène générée) : sur Instagram depuis le 26 novembre,
  14 reels sur 20 sur une scène générée sont restés sous 12 vues (10 sur 10 au-delà de 35 s), 0 sur 7 sur un clip ;
  `clips_only` de config/backgrounds.yaml, `trials` ; jugé le 3 janvier.
- **Les dimanches de janvier à 16:00** : « فيه ناس كده » 7 le 3, « فاهمينها غلط » du 10 au 31 (ci-dessus).
- **La production après le 26 janvier : décidée le 3 janvier** (« Décider le 3 janvier »), contre la recommandation de
  la session (des sketches en shorts, sans film 16:9 : 1 218 vues à 48 h en médiane sur YouTube pour les sketches,
  n = 5, contre 410 pour les autres shorts de 16:00, n = 10 ; les cinq films du run, 31 vues au plus).
- **La chaîne TikTok : les brouillons du du'a seulement**, rien de neuf en anglais (« Du'a seulement ») : les accroches
  anglaises n'ont pas doublé le temps regardé (3,4 s contre 3,8 s, n = 4), environ 600 vues par vidéo quelle qu'en soit
  la forme.
- **Brouillons TikTok « still processing »** : du 15 au 17, TikTok traitait encore le fichier après 600 s ; 10/38 et
  11/38 sont arrivés quand même (publiés par lui le 17 et le 18), et chaque run suivant les avait renvoyés. Depuis, un
  fichier envoyé en entier et encore en traitement compte comme un brouillon (`publishers/tiktok.py`), sans autre envoi.

## À la revue du dimanche 3 janvier

- **L'essai du clip filmé** (`trials`) : les reels Instagram sous 12 vues du 21 décembre au 3 janvier (au 27 : 0 sur 8 à
  48 h ; le du'a 20/38 du 25 à 6 vues à suivre), contre 14 sur 20 sur une scène
  générée depuis le 26 novembre ; Facebook et YouTube ne doivent pas baisser. Puis la question (choix) : garder les clips,
  revenir aux scènes, ou les scènes seulement pour les reels courts.
- **La production après le 26 janvier** (son choix du 20 décembre) : des sketches en shorts sans film 16:9, ou un film
  chaque lundi ; avec deux films de plus mesurés (« وتحسبونه هيّنًا » le 21, « سؤال صعب » le 28). Depuis le 28 décembre, le
  stock va jusqu'au jeudi 11 février (« الصاحب ساحب » du 1er au 3, « ذكر وحكايته » du 4 au 6, « رمضان داخل!! » le dimanche 7,
  les adhkar à lire du 8 au 10, « الكوتش ولعة » 4 le 11 ; ses choix du 28) ; plus aucune vidéo validée n'attend de date.
- **Le reste du ramadan, à décider avec lui ce jour-là** (sa réponse du 28 décembre : « on le fait 3 janvier ») : il commence
  vers le lundi 8 février 2027 (selon l'annonce) et finit vers le 9 mars ; rien n'est produit après le 11 février. Une idée déjà
  écrite et mise de côté : « أنا صايم!! », un sketch de « فيه ناس كده » sur la colère du jeûneur (Bukhari 1904, 2:183).
- **L'abeille en 3D**, sortie la veille (2 janvier) : trop tôt pour la juger, elle l'est à la revue du 10.
- **book-vs-science reprend** (son choix du 27 décembre, question à choix : « book-vs-science élargie », une seule chaîne
  de savoir plutôt que cinq chaînes par niche ; `docs/conception.md` §11 de ce dépôt-là) : son temps de validation et la
  voix (10 requêtes par jour partagées, 3 au plus pour cette chaîne tant que la clé est la même) comptent dans la
  décision de production après le 26 janvier. **Deux questions à lui reposer à cette revue** (ses réponses du
  27 décembre : « Décider le 3 janvier », « Après la revue du 3 janvier ») : qui enregistre le narrateur, une voix
  humaine avant la première publication (lui au téléphone, un proche, ou garder la voix de synthèse ; 54 répliques,
  environ 4 minutes pour les 7 vidéos) ; et quand la session commence à préparer leur publication (noms proposés pour
  la chaîne, textes à valider, outil pour importer la voix). Rien ne bouge dans ce dépôt-là avant sa réponse.
- **Les reels du matin à 10:00 et sans la question du mot**, de retour depuis le 21 (`trials`).
- **La revendication YouTube du 10 décembre** (« A two-letter word the Prophet ﷺ warned against », gwtzNWZLpJI) :
  **répondu par le propriétaire le 2026-12-28**. Elle porte sur la récitation d'al-Hadid (57:22, Tawfiq As-Sayegh), pas sur la
  lecture du hadith ; il a coupé le son de cette partie dans Studio. C'est la première revendication vue sur ce récitateur
  (docs/plateformes.md). « سجود السهو » (4 au 8 janvier) et « ذكر وحكايته » 1 (4 février) ne sont donc pas touchés. **Une seule
  vidéo datée récite encore cette sourate** : « ذكر وحكايته » 3, le 6 février (57:21, plus d'une minute, donc bloquée partout si
  elle est revendiquée) : ce que donne son essai en privé dans Studio, ou la récitation à changer. Déjà en ligne avec elle :
  « بس ربنا قال » 1 (57:23, zQQ5YQgQmdU) et le film « مخيّر ولا مسيّر؟ » (57:22-23, URT-fUrzQZY), sans alerte signalée.
- **TikTok** : plus de brouillon en double après un « still processing ».
- **TikTok : trois sketches en arabe** (« تخيّل لو… » 1 à 3, brouillons des 23, 24 et 25 décembre ; son choix du
  20 décembre, `trials`) : dans le relevé du dimanche, à âge égal, contre les ≈ 600 vues de chaque vidéo de la chaîne en
  anglais et les 522 du du'a. Le double ou plus : la question (choix) de versions anglaises des sketches ; sinon le du'a
  seul.
- **Le reel du du'a à 19:00** (son choix du 20 décembre, à partir du 21 ; `trials`) : les vidéos thématiques de 16:00
  avant / après, par plateforme. Au 20 décembre, rien ne montrait que le reel de 18:00 les freinait (Instagram
  1 399 vues à 48 h en médiane avec lui, 263 sans ; Facebook 177 contre 212, YouTube 410 contre 497, 4 vidéos sans) ; les
  vidéos qui « ne circulent pas » tombent sur une seule plateforme à la fois (le 15 décembre : 18 vues sur Facebook,
  4 098 sur YouTube). L'essai des clips filmés change le fond des reels la même semaine : il se lit d'abord sur ceux du
  matin.

## À la revue du dimanche 10 janvier

- **L'abeille en 3D** (« أعطى كل شيء خلقه » 1, 2 janvier ; `trials`) : au niveau des sketches ou au-dessus à 3 s sur Instagram,
  la question (choix) de lancer l'épisode 2, l'éléphant sans sa trompe ; sinon, dire ce que la 3D coûte (une heure de
  quatorze machines par rendu) pour ce qu'elle rapporte.
- **Les quiz 4 à 6 sur Instagram** (lundis 4, 11 et 18 janvier ; `trials`) : le quiz 4 à 48 h, à côté des quiz 7 (21 décembre) et 8
  (28 décembre).
- **« الكوتش ولعة » 1**, sorti la veille (9 janvier) : la série se juge à la revue du 24, après ses trois épisodes.

## À la revue du dimanche 20 décembre : TikTok, Instagram, YouTube

- **TikTok** : les six accroches en anglais (« Short 10 » à « 15 », 9 au 14 décembre) contre les sept premières vidéos de la
  chaîne, à âge égal (`tools/compare_snapshots.py`) : temps regardé, part encore là à 3 s, abonnés. Une forme nouvelle
  double-t-elle le temps regardé ? Puis la question (choix) : reprendre la production en anglais (laquelle, combien par
  semaine) ou laisser la chaîne au du'a de 18:00.
- **Instagram** : le compte est « Recommandable » (vu le 6 décembre) ; ce qu'il a vu dans les statistiques des deux reels
  à moins de 10 vues, et le compte des reels sous 10 vues de la semaine (les du'a de 18:00, Al-Kahf du 11).
- **YouTube** : les reels du du'a à 18:00 (à partir du 7) contre ceux du matin à 07:30 par le run (622 vues) et à la main
  (953) : l'heure compte-t-elle ?
- **Les reels du matin sans la question du mot** (Al-Kahf les 11 et 18, puis le retour du 21) : `trials`, à juger à la
  revue du 3 janvier.
- La ligne YouTube « non rattachée » du 27 novembre (18:19-20) est une vidéo **privée** sur YouTube (le propriétaire,
  6 décembre ; republiée le 4 décembre) : l'import la laisse de côté chaque semaine, ce n'est pas une erreur.
- **« فيه ناس كده » 7, « يوم نحس!! »** (1:34, validé par le propriétaire le 2026-12-08, fichiers publics `page-nas`) : **sa
  date se choisit à cette revue** (son choix, 2026-12-08 : « En réserve, placé à la revue du 20 »). Ce qu'on regarde : les
  cinq sketchs du matin du 14 au 19, à 48 h, contre les reels du matin (YouTube : 907 vues à 48 h en médiane au
  2 décembre) et contre les accroches du 7 au 13 ; la question (choix) : un matin à la place du reel, comme l'épisode 6 le
  20, un dimanche à 16:00 après « بس ربنا قال » (fini le 27), ou avec la série si elle prend les dimanches de janvier.
  Une fois daté : sa ligne dans le calendrier de quran-themes-demo (`calendar-matin.md` ou `calendar.md`), et, pour un
  matin, le jour retiré du créneau du matin dans `config/schedule.yaml`.

## Les heures 10:00 et 16:00 (depuis le 3 décembre)

**Choix du propriétaire, 2026-12-02** (question à choix : « changer les heures pour 10h et 16h », dès le lendemain) : les
reels du matin à **10:00** (07:30 avant), la semaine des accroches comprise ; les vidéos thématiques à **16:00** (13:00
depuis le 27 novembre, 18:00 avant), dimanche compris. Les chiffres du jour, en médiane à 48 h :

- **Reels du matin sur YouTube** : 443 vues vers 07:30 par le run (n = 4) contre ≈ 950 à 1 100 de 9 h à 12 h, quand il les
  mettait en ligne à la main avant le 21 novembre (n = 12) ; la langue déclarée et les sous-titres ont changé le même jour
  que l'heure : une piste, pas une preuve. Sur Facebook, l'heure ne change rien (252 vers 07:30, 240 à 300 ailleurs) ; sur
  Instagram, 6 vers 07:30.
- **Vidéos thématiques** : 13:00 n'avait que 1 ou 2 vidéos par plateforme (Facebook 195, Instagram 142, YouTube 406, contre
  207, 126, 387 à 18:00) ; l'essai de 13:00 s'arrête là, sans réponse. La session l'a dit : 16:00 tombe à la fin de la plage
  où ses spectateurs YouTube sont là (14 h à 16 h en semaine), pas au début.

**Quand le lire** : à la revue du 6 décembre, un premier regard seulement (3 ou 4 vidéos par heure) ; du 7 au 13, le matin
n'a pas de reel (les accroches, à 10:00) ; le jugement des reels à 10:00 à la revue du 20 décembre, celui des vidéos
thématiques à 16:00 à celle du 13. `trials` : « Reels du matin à 10:00 et vidéos thématiques à 16:00 ».

## Essai d'une deuxième page Meta : « معاك 5 ثواني » (quiz 4 à 6)

Décidé avec le propriétaire le 2026-11-18 (questions à choix), après la question « une Page ou deux » ci-dessus : son
doute porte surtout sur Meta. Avis de la session, donné avant : sur Instagram un short thématique fait déjà autant qu'un
reel (132 vues contre 142), le point faible de Meta est le même partout (72 % partent avant 3 s) ; mieux valait
attendre l'essai de la version courte ; jamais les mêmes vidéos sur deux pages (Meta réduit la diffusion de ce qu'il
voit comme des copies). **Son choix : l'essai propre, avec les quiz en réserve.**

- **La page test** : Facebook et Instagram (Créateur), nommée « معاك 5 ثواني · You Have 5 Seconds » (son choix), faite
  par le propriétaire ; **publiée à la main**, sans l'app Meta ni les secrets de quran-reels.
- **Ce qu'elle publie** : les quiz 4, 5 et 6 de quran-themes-demo (`dabba` 0:58, `sabr` 0:58, `hudhud` 1:01), qui ne
  sortent nulle part ailleurs ; ses textes validés (`publication-quiz.md`, « Short 4 » à « Short 6 », légende courte
  d'Instagram et de Facebook). **Rendus de nouveau, signés du nom de la page test** (son choix : signés
  `@quran_words_daily`, ils ressembleraient à une vidéo reprise et la page test partirait désavantagée) ; le @ exact
  est attendu du propriétaire, le rendu se fait dans quran-themes-demo (`handles` de content/publish.yaml).
- **Le calendrier** : chaque quiz de la page test le même jour, à la même heure (19:00, Paris) que son pendant sur
  Instagram de la page principale : quiz 4 et quiz 1 le lundi 23 novembre, quiz 5 et quiz 2 le 30 novembre, quiz 6 et
  quiz 3 le 28 décembre.
- **Ce qu'on compare** : Instagram, à 48 h, vues, « passent 3 s » (100 − taux de saut) et durée moyenne regardée, la
  page test contre la page principale, paire par paire. Les chiffres de la page principale sont relevés seuls chaque
  nuit ; ceux de la page test viennent des **captures du propriétaire** (statistiques de chaque reel dans l'app
  Instagram, à 48 h), rangés dans le tableau ci-dessous, **jamais dans `insights.json`** (la page « Statistiques » ne
  montre que la Page principale). Facebook de la page test : noté s'il est publié, comparé aux shorts thématiques de la
  page principale seulement à titre d'indice.
- **La prudence** : trois paires, des épisodes différents, et un compte neuf, souvent moins montré au début. Sous 12
  points d'écart, ou si la page test fait moins bien, rien n'est affirmé. Premier regard à la revue du 6 décembre (deux
  paires), conclusion vers le 30 décembre.
- **La question à poser au propriétaire** (choix) après la troisième paire : garder une seule Page, ou donner une page
  à part aux vidéos thématiques sur Meta.

**Changé le 2026-11-18 au soir (choix du propriétaire, questions à choix)** : il a publié le quiz 4 **dès le 18
novembre**, et la page test publie désormais **un quiz par jour** : le quiz 5 le 19, le 6 le 20, puis un lot de 7 quiz
nouveaux, du 21 au 27 novembre (série `ma3ak` de quran-themes-demo, signée `@ma3ak.5.thawani`, jamais sur la Page ;
`docs/scripts/quiz.md`), sans numéro d'épisode. Ce que ça change :

- **Le 23 novembre ne fait qu'une paire** : le quiz 1 de la Page (Instagram) contre le quiz 9 de la page test (`dhahib`),
  publiés à la même heure. Une paire seule ne dit rien.
- **La vraie lecture** : quand la page test a une semaine de quiz quotidiens (vers le 27 novembre), sa médiane Instagram
  à 48 h contre celle de la Page : ses quiz (1 le 23, 2 le 30) et ses shorts thématiques. Même seuil : sous 3 vidéos ou
  12 points d'écart, aucune différence n'est affirmée.
- **Le biais à garder en tête** : la page test publie chaque jour un quiz, la Page un reel le matin et une vidéo
  thématique le soir ; l'âge des comptes diffère d'un mois.
- Les quiz 2 et 3 de la Page (30 novembre, 28 décembre) restent comparés à ceux de la page test du même jour.

| Quiz | Publié le | Page | Vues à 48 h | Passent 3 s | Durée moyenne regardée |
|---|---|---|---|---|---|
| 4 `dabba` | 18 nov. | test | | | |
| 5 `sabr` | 19 nov. | test | | | |
| 6 `hudhud` | 20 nov. | test | | | |
| 7 `qitr` | 21 nov. | test | | | |
| 8 `marah` | 22 nov. | test | | | |
| 1 `sayyara` | 23 nov. | principale | | | |
| 9 `dhahib` | 23 nov. | test | | | |
| 10 `abb` | 24 nov. | test | | | |
| 11 `khashi` | 25 nov. | test | | | |
| 12 `faqir` | 26 nov. | test | | | |
| 13 `yamm` | 27 nov. | test | | | |
| 2 `khatima` | 30 nov. | principale | | | |
| 3 `qalaha` | 28 déc. | principale | | | |

**Changé le 2026-11-19 (demande du propriétaire)** : la page test est **publiée par quran-reels, chaque jour à 18 h**
(Paris), à partir du quiz 5 le 19 novembre, et **relevée seule chaque nuit** avec son jeton (`META_PAGE_TOKEN_5`). Ce que
ça change :

- **Publication** : le workflow `themes` avec `page: ma3ak` (`config/themes-ma3ak.yaml`, le calendrier
  `docs/retention/calendar-ma3ak.md` de quran-themes-demo, l'état `themes-ma3ak.json`, son ticket d'échec « ⚠️ Page test
  « معاك 5 ثواني » en échec »), Facebook et Instagram après la vérification des droits de Meta, comme sur la Page ; lancé
  par la session planificateur à 17:42, après le run de la Page. Le stock finit le 27 novembre (quiz 13).
- **Chiffres** : le workflow `insights` lit la page test avant la Page (elles partagent le budget d'appels de l'app
  Meta) et range ses chiffres dans **`insights-ma3ak.json`** (branche `state`), jamais dans `insights.json` : la page
  « Statistiques » ne montre toujours que la Page. Les relevés à 48 h, 7 et 28 jours sont les mêmes. Le tableau
  ci-dessus se remplit depuis ce fichier ; plus besoin de captures, sauf pour le quiz 4 (publié le 18, avant le jeton :
  relevé lui aussi s'il a moins de 35 jours).
- **L'heure** : 18 h sur les deux pages (la Page passe aussi à 18 h le même jour, à la demande du propriétaire) ; la
  Page sort d'abord, la page test 5 à 30 min après (les runs passent l'un après l'autre).

**Conclusion (revue du 2026-11-29)** : une page d'un seul type de vidéo ne fait pas mieux sur Meta. Médianes à 48 h, les
9 quiz de la page test (4 à 12 ; le 13, du 27, pas encore à 48 h) contre les 12 shorts thématiques de la Page : Instagram
123 vues contre 125, Facebook 210 contre 207. Ses quiz passent les 3 premières secondes sur Instagram à 9 à 50 %, comme
la Page. Les deux pages butent sur le même plafond, environ 120 vues sur Instagram et 200 sur Facebook, quels que soient
les abonnés (3 contre plus de 50). **Son choix : une seule Page** ; plus rien n'est produit pour la page test, sa tâche
planifiée de 17:42 est désactivée le même jour, la page reste en ligne telle quelle et son relevé de nuit continue tant que
ses publications ont moins de 35 jours. Les quiz 2 et 3 de la Page (30 novembre, 7 décembre) sortent comme prévus, sans paire.

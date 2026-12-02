# Vidéos thématiques sur la Page (publication automatique)

Décidé avec le propriétaire le 2026-11-15 (« je valide ») : les vidéos de quran-themes-demo (films, shorts
d'histoire, épisodes de séries) sortent sur la Page à **18:00, heure de France** (19:00 jusqu'au 2026-11-19, sa demande), **16:00 à partir du jeudi 3 décembre** (son choix du 2026-12-02 : « changer les heures pour 10h et 16h », dimanche compris ; les reels du matin passent à 10:00 le même jour), 13:00 du vendredi 27 novembre au 2 décembre (son choix du 2026-11-21 : ses spectateurs YouTube sont là surtout de 14 h à 16 h en semaine, d'après Studio ; après les versions courtes de Dhul-Qarnayn, 24-26, pour ne pas mélanger les deux essais ; toutes les plateformes, le run publie d'un coup ; `times` de config/themes.yaml), du lundi au samedi, sans geste de sa
part, à partir du **jeudi 19 novembre** (le short 3 du du'a ; son choix du 2026-11-19, au lieu du lundi 23,
le film de Dhul-Qarnayn). Avant, il les publie à la main.

| Plateforme | Ce qui part |
|---|---|
| Facebook | la vidéo (le film en 9:16, ou le short), son texte Facebook validé, sa couverture |
| Instagram | le short, son texte Instagram validé, sa couverture (pas les films : leur texte ne prévoit pas Instagram) |
| TikTok | la version signée `@quran.words.daily`, en **brouillon** dans la boîte : le propriétaire la publie, le texte est sur la page « À publier » (publier.html ; aussi dans le ticket « 📋 Légendes à copier ») |
| YouTube | **mis en ligne par le run depuis le 2026-11-21** (choix du propriétaire : shorts et films ; à la main avant) : le short (ou sa version courte) ou le film 16:9, **public**, avec son titre et sa description validés, suivie de ses hashtags (aussi en tags), **jamais les crédits** (son choix, 2026-11-21) et sa miniature (la vignette du film, la couverture du short), après la vérification de Meta (ci-dessous). La page « À publier » montre « YouTube ✓ » et le lien ; quand la mise en ligne n'a pas abouti, elle donne comme avant le MP4, la miniature et les textes à copier (`themes files` : `theme/<jour>/reel.json` sur `previews`) |

**Comme les reels** : Facebook et Instagram reçoivent d'abord la vidéo non publiée, Meta vérifie les droits sur les
deux ; si l'une des vérifications n'est pas propre, **rien ne part, TikTok et YouTube compris**, et le ticket
« ⚠️ Vidéo thématique en échec » le dit.

**YouTube** (choix du propriétaire, 2026-11-21, `publishers/youtube.py`, `themepub/run.py`, `to_youtube`) :

- **après** Facebook, Instagram et TikTok, seulement si Meta a vu la vidéo propre : le même fichier pour un short (ou
  sa version courte, comme Facebook) ; pour un **film 16:9**, la vérification de son jumeau 9:16 publié sur Facebook,
  même voix, même récitation, même ambiance (sa décision : Meta ne vérifie que les reels, verticaux). Une ligne qui ne
  prévoit ni Facebook ni Instagram n'a pas de vérification : YouTube y reste à la main.
- **réglages** (`youtube` de config/themes.yaml) : public, « pas conçue pour les enfants », **« contenu modifié ou
  synthétique » : non** (son choix : un narrateur de synthèse qui n'imite personne n'est pas le contenu réaliste que
  YouTube vise, et chaque description dit déjà que la voix est générée par IA) ; catégorie par défaut de YouTube.
- **jamais deux fois** : une vidéo de même titre parmi les 50 dernières de la chaîne (mise en ligne à la main) n'est
  pas remise ; un envoi qui n'a rien donné à YouTube est refait par le run suivant de la fenêtre, seul ; un envoi qui a
  un identifiant ne l'est jamais. Pas de titre ou de description YouTube dans le texte validé : rien n'est envoyé, le
  ticket le dit (la description déclare la voix IA).
- **à la main** : la « vidéo associée » d'un Short (le film), que l'API n'offre pas (dans Studio, 20 secondes).
- **le droit d'auteur de YouTube** (Content ID) ne se lit pas par l'API : à la main, l'étape « Vérifications » de Studio
  le montrait avant de publier ; maintenant, une revendication se voit après, dans les notifications de Studio.

## D'où vient chaque chose (quran-themes-demo, branche `main`, lue à chaque run)

- **Le jour** : `docs/retention/calendar.md`, section « Le calendrier », telle qu'elle est écrite. Pour chaque ligne :
  - la section vient de la colonne « Texte » (« Short N », « Le film ») ;
  - le texte de publication vient de la colonne « Texte » (`publication-<doc>.md`) ou, à défaut, de la colonne
    « Fichiers » (release `` `<doc>-candidate` ``) ; quand les deux en nomment un, ils doivent être d'accord ;
  - **jamais de la ligne d'avant** : les séries alternent (le 2026-11-15, la ligne du 25 décembre, « لاحظت الفرق؟ » 2,
    aurait pris le texte de « سنريهم آياتنا » écrit au-dessus) ;
  - les plateformes viennent de « Où » (« les quatre » : toutes) ; pour chacune, la vidéo du texte qui la prévoit
    (le film en 9:16 pour Facebook, le film 16:9 pour YouTube) ;
  - une ligne barrée est déjà publiée ; une ligne « à faire » n'a rien à publier.
  - **plusieurs lignes le même jour** (choix du propriétaire, 2026-11-17 : le quiz « معاك 5 ثواني » sur Instagram les
    lundis d'un film, qu'Instagram ne reçoit pas) : chacune sort, dans l'ordre du tableau, au même créneau de 18:00 ;
    elles ne partagent aucune plateforme (une ligne qui nomme une plateforme déjà prise ce jour-là est signalée et ne
    sort pas : une seule vidéo par plateforme et par jour). L'entrée du jour de `themes.json` garde le résultat de
    chaque plateforme ; la deuxième vidéo du jour a sa clé, `theme:<jour>-2` (ticket des légendes, page « À publier »).
- **Les textes** : `docs/retention/publication-<doc>.md`, bloc par plateforme (« **Facebook** », « **Instagram** »,
  « **TikTok** », « **Titre YouTube** »), mot pour mot : rien n'est coupé, ajouté ni réécrit ici.
- **Les fichiers** : la pré-release publique `page-<doc>` (workflow `page-files` de quran-themes-demo, lancé une fois
  les vidéos validées), noms écrits sur la ligne de fichier de chaque section (vidéo, version `-tiktok`,
  couverture `-cover.jpg`).

## Facebook : toujours en reel, même un film

Essais à blanc du 2026-11-15 :
- **en reel** (l'API Reels, `publishers/facebook.py`) : le short de 2:05 et le film de 8:24 sont acceptés, et la
  vérification des droits de Meta répond aussitôt « complete, aucune correspondance » ;
- **en vidéo de Page** (`/{page}/videos`, `publishers/facebook_video.py`) : Meta ne donne aucune vérification en
  10 minutes (« dernier état : aucun ») ; rien n'aurait été publié.

Toute vidéo jusqu'à `reels_max_seconds` (900 s) passe donc en reel. Au-delà, la voie des vidéos de Page reste dans le
code, mais sans vérification elle ne publie rien.

## Instagram : une copie réencodée, qu'il télécharge lui-même

Essais à blanc du 2026-11-15, short de 2:05 :
- envoyé à l'adresse d'envoi d'Instagram (`rupload`, comme les reels quotidiens), le fichier d'origine puis une copie
  réencodée : l'envoi échoue aussitôt (« ProcessingFailedError ») et le conteneur reste « IN_PROGRESS » 20 minutes,
  quatre fois ;
- donné par son adresse publique (`video_url`) : Instagram le télécharge lui-même, conteneur prêt en 2 minutes,
  vérification des droits « complete, aucune correspondance » en 32 s.

Instagram reçoit donc une copie réencodée comme les reels (H.264 High sans B-frames, AAC 48 kHz, faststart, sans
edit list : `for_instagram`, une minute pour 2 minutes de vidéo ; les vidéos de Remotion portent des edit lists,
qu'Instagram refusait déjà sur les reels, docs/rendu.md), mise dans la release publique `reels` (`host`, comme les MP4
des reels, effacée après 30 jours), et le conteneur est fait avec son adresse. Facebook et TikTok reçoivent le fichier
tel quel. Un seul conteneur, attendu jusqu'à `instagram_processing_seconds` (1 200 s).

## Version courte pour Facebook, Instagram et YouTube (essai, à partir du 24 novembre)

Premières mesures (2026-11-16) : sur Facebook et Instagram, on regarde un short de 2 minutes 4 à 8 secondes. La
session quran-themes-demo coupe donc un short en version courte (60 à 75 s, même voix, un verset ou une explication
en moins), validée par le propriétaire, et l'écrit sur la ligne des fichiers du short, après la couverture : « ·
version courte pour Facebook et Instagram : `qarnayn-short-1-west-cut.mp4`, 1:13 » (fichier public dans
`page-<doc>`).

- Facebook et Instagram reçoivent la version courte (`run.file_for`), avec les **mêmes textes** ; TikTok garde le
  short entier (sa version signée). **YouTube aussi la version courte** depuis le 2026-11-18 (choix du propriétaire,
  question à choix, après les premiers chiffres : sur YouTube, un short thématique faisait 279 vues en médiane contre
  904 pour un reel, regardé à 47 % contre 105 %, n = 3 et 18) : le MP4 du ticket et de la page « À publier » est la
  version courte, mise en ligne à la main avec les mêmes textes.
- `themes.json` note `cut` pour le jour ; la page « Statistiques » range ces publications sous leur short, avec leur
  durée (« version courte, 73 s »), et les compare à part (« Thème : short, version courte »). Sur YouTube, rien ne
  la nomme (mise en ligne à la main, sous le titre du short) : elle se reconnaît à sa durée, plus proche de celle de
  la version courte que du short entier (`ThemeVideo.is_cut`).
- **L'essai** (choix du propriétaire, 2026-11-16, question à choix) : les trois shorts de Dhul-Qarnayn, 24, 25 et 26
  novembre. Un seul n'aurait rien montré : sous 3 vidéos, la page n'affirme aucune différence. Les coupes des shorts
  2 et 3 sont à faire par quran-themes-demo ; sans elles, ces jours-là publient le short entier.

## Ce qui tourne

| Pièce | Où |
|---|---|
| Réglages | `config/themes.yaml` (`from`, heure, fenêtre, plateformes, `reels_max_seconds`) |
| Code | `src/quran_reels/themepub/` : `texts.py` (les textes), `calendar.py` (le jour → la vidéo), `run.py` (dû, téléchargement, publication, état, rapport) |
| Workflow | `.github/workflows/themes.yml`, groupe `accounts` ; lancé par le planificateur à 15:40 chaque jour à partir du 3 décembre (12:40 du 27 novembre au 2 décembre, 17:40 avant ; le run décide seul de ce qui est dû) |
| État | `themes.json` sur la branche `state` : une entrée par jour, un résultat par plateforme |
| Alerte | ticket « ⚠️ Vidéo thématique en échec » (`notify --alert themes`), le sien |

```bash
quran-reels themes check --days 14        # les 14 prochains jours : vidéo trouvée ? fichiers publics ?
quran-reels themes run --check            # une vidéo est-elle due maintenant ?
quran-reels themes run --dry-run --day 2026-11-24   # essai à blanc d'un jour : envoi, droits, effacement
```

- Une plateforme déjà faite pour le jour n'est jamais renvoyée ; une qui a échoué avant que rien ne lui parvienne
  est réessayée au run suivant de la fenêtre (18:00 − 20 min à 21:00 ; 12:40 à 16:00 du 27 novembre au 2 décembre ; 15:40 à 19:00 à partir du 3 décembre).
- L'essai à blanc ne publie rien, n'enregistre rien et n'envoie aucun brouillon TikTok (il arriverait dans la boîte).
- `themes check` sert à la revue du dimanche : un jour sans vidéo (« à faire »), une ligne non reliée ou un fichier
  absent de `page-<doc>` y apparaissent avant le jour.

## La page test « معاك 5 ثواني » (depuis le 2026-11-19)

Demande du propriétaire, 2026-11-19 : « commence la publication automatique chaque jour à 18h », sur la page test
Meta (`@ma3ak.5.thawani`, protocole : docs/insights.md), avec son propre jeton. Le même code, d'autres réglages :

| Pièce | Où |
|---|---|
| Réglages | `config/themes-ma3ak.yaml` : 18:00 chaque jour, Facebook et Instagram, à partir du 2026-11-19 |
| Calendrier et textes | `docs/retention/calendar-ma3ak.md` de quran-themes-demo ; `publication-quiz-ma3ak.md` (quiz 4 à 6, signés pour elle), `publication-ma3ak.md` (quiz 7 à 13) |
| Fichiers | pré-releases `page-quiz-ma3ak` et `page-ma3ak` (workflow `page-files`, `quiz-ma3ak:quiz ma3ak`) |
| Workflow | `themes.yml` avec `page: ma3ak` : une étape à part, qui n'a que le secret `META_PAGE_TOKEN_5` (la Page et son compte Instagram lus depuis le jeton, `META_IDS_FROM_TOKEN`) ; lancé par le planificateur à 17:42, chaque jour, après celui de la Page |
| État | `themes-ma3ak.json` sur la branche `state` |
| Alerte | ticket « ⚠️ Page test « معاك 5 ثواني » en échec » (`notify --alert ma3ak`) |
| Statistiques | `insights-ma3ak.json` (workflow `insights`, chaque nuit, avant la Page) |

```bash
quran-reels themes check --settings config/themes-ma3ak.yaml --days 14
quran-reels themes run --settings config/themes-ma3ak.yaml --dry-run --day 2026-11-21
```

- L'étape de la Page n'a jamais ce jeton, celle de la page test jamais ceux de la Page : un secret absent fait échouer
  le run, il ne publie jamais la vidéo de l'une sur l'autre.
- Ni TikTok, ni YouTube, ni la page « À publier », ni le ticket des légendes : la page test n'est que sur Meta.

## La chaîne TikTok (brouillons chaque jour à 11:00, depuis le 2026-11-30)

Demande du propriétaire, 2026-11-29 : « published automatically to draft in TikTok every day at 11AM ». Ses choix du même
jour (questions à choix) : chaque jour qui a une vidéo, tant qu'il y a du stock (« Daily while stock lasts »), à partir du
lundi 30 novembre, à 11:00 heure de Paris. La chaîne TikTok à part de quran-themes-demo (`docs/tiktok.md` : ses vidéos en
anglais, sous-titrées en français) ; le même code que la Page, d'autres réglages :

| Pièce | Où |
|---|---|
| Réglages | `config/themes-tiktok.yaml` : 11:00 chaque jour qui a une ligne, TikTok seul, sans vérification de Meta |
| Calendrier et textes | `docs/retention/calendar-tiktok.md` de quran-themes-demo ; `publication-tiktok.md` (validés par lui le 2026-11-29) |
| Fichiers | pré-release `page-tiktok` (workflow `page-files tiktok`, après sa validation de chaque vidéo) |
| Workflow | `themes.yml` avec `page: tiktok` : l'étape de la Page (ses secrets TikTok pour le brouillon) ; lancé par le planificateur à 10:42 Paris, chaque jour |
| État | `themes-tiktok.json` sur la branche `state` |
| Alerte | ticket « ⚠️ Brouillon TikTok en échec » (`notify --alert tiktok`) |

- **Directement en brouillon, sans la vérification de Meta** (décision du propriétaire, 2026-11-29 : « remove the check
  in meta, publish directly to draft TikTok » ; l'exception à la règle 6 pour cette chaîne seulement). Le Rights Manager
  de Meta ne dit rien de la détection de TikTok, la récitation est celle de Tawfiq As-Sayegh (jamais revendiquée), et il
  voit chaque brouillon avant de le publier. Le réglage `rights_check: [facebook, instagram]` la remettrait
  (`themepub/run.py`, `check_reels`, `publish_row(check_only=…)` : le fichier TikTok envoyé non publié à Facebook et à
  Instagram pour la vérification seulement, la copie Facebook supprimée ; le brouillon seulement si Facebook est propre
  et que rien n'a de correspondance, Instagram laissé de côté comme pour les reels).
- **Le brouillon** arrive dans la boîte de réception TikTok du compte `@quran.words.daily` ; **le propriétaire le
  publie depuis l'application**, avec la légende de la page « À publier » (refaite par le run, `themes files`).
- Un jour sans ligne au calendrier n'envoie rien, sans alerte. Une vidéo n'y entre qu'une fois validée et publique.

```bash
quran-reels themes check --settings config/themes-tiktok.yaml --days 14
quran-reels themes run --settings config/themes-tiktok.yaml --dry-run --day 2026-11-30
```

## Le matin, à la place du reel (7 au 13 décembre)

Décision du propriétaire, 2026-12-02 : « pauser pendant une semaine les reels de récitation la semaine prochaine et
tester ces vidéos thématiques à partir du lundi ». Ses choix du même jour (questions à choix) : **partout**, YouTube
compris, contre l'avis de la session (sur YouTube, le reel du matin fait 907 vues à 48 h en médiane, un short thématique
276 ; sur Instagram 6 contre 128) ; les matins du **lundi 7 au jeudi 10, du samedi 12 et du dimanche 13**, Al-Kahf
garde son vendredi 11 ; le dimanche 13 au soir, pas de reel non plus. Les six shorts du pilote des accroches de
quran-themes-demo (`docs/scripts/accroches.md` : le défi, la croyance, l'aveu, chacun en bonhomme puis dans un autre
style) sortent à **10:00**, à l'heure du reel (07:30 jusqu'à son choix du même soir : « changer les heures pour 10h et 16h ») ;
la vidéo thématique de 16:00 continue (son calendrier n'en prend qu'une par
plateforme et par jour : le matin a le sien).

| Pièce | Où |
|---|---|
| Pas de reel | `days` des créneaux de `config/schedule.yaml` : le 7 au 10, le 12 et le 13 hors des périodes ; les files attendent |
| Réglages | `config/themes-matin.yaml` : 10:00, Facebook, Instagram et YouTube, la vérification de Meta avant tout, comme à 16:00 |
| Calendrier et textes | `docs/retention/calendar-matin.md` de quran-themes-demo ; `publication-accroches.md` et `publication-nabi.md` (validés par lui le 2026-12-02) |
| Fichiers | pré-releases `page-accroches` et `page-nabi` |
| Workflow | `themes.yml` avec `page: matin` : l'étape de la Page ; lancé par le planificateur à 09:43 Paris ces jours-là, après `daily.yml` |
| État | `themes-matin.json` sur la branche `state` |
| Alerte | ticket « ⚠️ Vidéo thématique du matin en échec » (`notify --alert matin`) |

Sa propre entrée sur la page « À publier » (`key_suffix: matin`), sinon le run de 16:00 la remplacerait. Le
lundi 14, les reels reviennent ; `calendar-matin.md` n'a plus de ligne, le run du matin n'a rien à faire.

```bash
quran-reels themes check --settings config/themes-matin.yaml --days 14
quran-reels themes run --settings config/themes-matin.yaml --dry-run --day 2026-12-07
```

## À savoir

- **Légendes courtes** (choix du propriétaire, 2026-11-15 : « un petit texte attirant, 3 à 5 hashtags ») : Facebook,
  Instagram et TikTok reçoivent le titre, une accroche en égyptien et en anglais (reprise de la description validée),
  « 🎙️ AI-generated voice · صوت مولَّد بالذكاء الاصطناعي » et les hashtags (3 sur Facebook, 5 ailleurs), moins de
  400 caractères ; YouTube garde la description entière (sources et liens, chapitres, crédits). Tant que le texte
  d'un fichier dit « pas encore validé(e)s » (`tools/trial/publish.py` l'écrit tant que le propriétaire n'a pas
  validé les accroches), rien n'en est publié : `themes check` et le run le disent.
- Les statistiques de ces vidéos sont relevées comme les autres (docs/insights.md) ; elles sont reconnues par la
  première ligne de leur légende.

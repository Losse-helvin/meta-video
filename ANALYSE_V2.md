# HelloLead V2 — rapport d'application de l'analyse

**Fichier livré : `HelloLead-V2.mp4`** (1920×1080, 30 i/s, **32,9 s**, H.264 + AAC)
Construit à partir de `HelloLead-V1.mp4` (28,1 s) selon les recommandations du document
*« Analyse ChatGPT de la vidéo »*.

---

## 1. Les 3 priorités de l'analyse — appliquées

| Priorité de l'analyse | Application dans la V2 |
|---|---|
| **1. Revoir l'accroche** | « Tout commence sur Internet. » → **« Un clic ne fait pas un client. »** (sous-titre 0–1,5 s + grande barre hook 1,7–4,3 s, la préférence du document). |
| **2. Valoriser la qualification humaine** | 12–16,9 s : **« Nos consultants contactent les prospects et qualifient leur projet d'achat. »** sur toute la séquence consultant + appel. |
| **3. Ajouter la livraison du lead** | **Nouvelle séquence de 4,5 s (24,0–28,5 s)** : le lead qualifié (Thomas Martin, C4 Business Électrique) arrive dans le *CRM concessionnaire*, statut **QUALIFIÉ / LIVRÉ AU CONCESSIONNAIRE**. Texte : « Vous recevez des contacts qualifiés, directement exploitables. » |

## 2. Signature finale

« De la publicité à la confirmation. » → **« Du clic à l'opportunité commerciale. »** (9/10 dans le document).
Le trait bleu et la ligne de valeur d'origine ont été conservés.

## 3. Nouveau script (voix off + sous-titres)

L'ancienne voix off parlait l'ancien texte : elle a été **entièrement régénérée** (nouvelle prise,
8 lignes, une seule et même voix, ton publicitaire), synchronisée sur les découpes réelles de la
vidéo. Tous les sous-titres ont été remplacés par le nouveau script, dans un style homogène
(pill sombre, Montserrat SemiBold) :

| Temps | Texte |
|---|---|
| 0,4–2,2 s | Un clic ne fait pas un client. |
| 4,2–7,3 s | Nous transformons l'intérêt en demande de contact. |
| 8,3–12,1 s | Chaque demande est intégrée en temps réel dans notre plateforme. |
| 12,5–16,3 s | Nos consultants contactent les prospects et qualifient leur projet d'achat. |
| 17,2–19,5 s | Leur demande est confirmée par SMS. |
| 20,5–24,1 s | De la publicité à la qualification : un seul processus. |
| 24,7–28,2 s | Vous recevez des contacts qualifiés, directement exploitables. |
| 28,9–32,1 s | HelloLead. Du clic à l'opportunité commerciale. |

## 4. Identité graphique (point D de l'analyse)

- **Logo transparent** : la boîte blanche a été retirée (inpainting) sur toutes les séquences où
  elle était visible ; le logo est recomposé avec un halo blanc discret, lisible sur fond clair
  comme sur fond sombre. Les scènes « navigateur » (CRM, appel) et la carte finale, qui
  n'affichaient pas la boîte, sont intactes.
- **Anciens sous-titres V1 supprimés** : les textes incrustés d'origine (contour noir) ont tous
  été neutralisés — effacés au fond propre du plan quand la caméra est fixe (scène 1), recouverts
  par le nouveau pill opaque (scènes « landing », CRM, SMS). Il ne reste qu'un seul niveau de
  texte à l'écran, y compris sur les anciens « quote pills » et les chips « CITROËN » /
  « H HelloLead ».
- Sous-titres homogènes en typographie (Montserrat), pill opaque, une seule hauteur de pill par
  scène ; le pill s'élargit ponctuellement pour couvrir un ancien bandeau V1 plus large.

## 5. Audio

- Nappe ambiante synthétisée (accords lents, très discrète, ≈ le niveau de la musique d'origine)
  remplace la piste d'origine, qui mélangeait ancienne voix off + musique et n'était donc pas
  réutilisable telle quelle.
- Les silences internes des prises sont resserrés (les pauses > 160 ms sont ramenées à
  90–200 ms selon la ponctuation), têtes et queues de clip coupées : la voix ne traîne plus.
- Mix final : RMS ≈ −18,9 dBFS, crête ≈ −2,4 dB, limiteur doux (tanh) pour éviter l'écrêtage
  AAC, fondu de fin sur la carte signature.

## 6. Points NON appliqués (volontairement)

- **Chiffres de réassurance** (nombre de leads/an, marques accompagnées…) : le document exige
  des « chiffres vérifiables » ; aucune donnée fournie → rien n'a été inventé. À ajouter en V3
  dès que vous me donnez 1 ou 2 chiffres officiels.
- Le ciblage précis « Citroën C3 / C4 harmonisé » (séquence 4–8 s) : le modèle est une capture
  d'écran figée, non modifiable sans refaire le visuel.
- Durée finale 32,9 s → dans la fourchette 30–35 s recommandée.

## 7. Reproductibilité

- `build_v2.py` — traitement image par image (nettoyage des anciens textes, pills, barre hook,
  logo, signature, scène livraison) ; encodage H.264 1080p30, 8,6 Mb/s CBR (≥ source V1)
- `build_audio.py` — plan de voix off + nappe + mux
- Polices Montserrat (OFL) dans `assets/fonts/`, prises de voix dans `work/vo_new/` (prise
  actuelle, une par ligne) ; `work/vo1..vo10.mp3` = prise précédente, conservée pour comparaison

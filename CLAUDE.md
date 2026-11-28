# howthingswork.px : production quotidienne

Chaîne « how it works » en anglais (TikTok, Instagram, YouTube Shorts), vidéos 3D cartoon de ~30 s.
Chaque exécution produit UNE vidéo et la dépose en BROUILLON dans Buffer. Ne jamais publier ni mettre en file : Max valide lui-même dans Buffer.

## Étapes
1. Lire `topics.md` (sujets déjà faits). Choisir un nouveau sujet mécanique/physique visuel (serrure, chasse d'eau, frein à disque, montre, pompe, turbine, fermeture éclair, stylo à bille, etc.). Une recherche web rapide sur ce qui marche en ce moment est bienvenue. Pas de doublon.
2. Installer Blender : `pip download bpy --no-deps -d /tmp/bpy && pip install --break-system-packages /tmp/bpy/bpy-*.whl`. Si l'installation est refusée, s'arrêter et le signaler.
3. Copier `pipeline/` dans un dossier de travail. Le moteur de voiture (vidéo 001) est l'exemple de référence :
   - `t3d.py` : timeline (SCENES, theta, TITLES, POPS, LABELS, chemins), partagé.
   - `scene3d.py` : construit la scène Blender (matériaux toon via le groupe `Toon`, ne pas changer ce rendu) + `cam_at(t)` + `update(t)`. Lancer : `OUTDIR=frames2 python3 scene3d.py 0 930` (ou `test` pour 7 images).
   - `comp.py` : contours, fond, HUD pixel (police maison de `lock.py`), bannières, pops, son (`audio`), assemblage (`render`). Lit `frames2/`.
   Réécrire `t3d.py` et la partie modèle/animation de `scene3d.py` pour le nouveau sujet. Garder : 1080x1920, 30 fps, ~31 s, Cycles CPU samples 4 sans débruitage, filter_width 0.6, matériaux Toon, fond transparent.
4. Structure de la vidéo : 5 à 6 chapitres numérotés (titre cartoon + sous-titre + phrase courte), HUD (SLOW-MO, étape, jauge adaptée au sujet), watermark `@HOWTHINGSWORK.PX`, mots « pop » géants, fin « WHAT SHOULD I EXPLAIN NEXT? ». Plans OBLIGATOIRES : tour de caméra autour de l'objet, approche, au moins une entrée DANS l'objet, recul rapide, tour final. Contenu utile entre y=120 et y=384 sur la grille 270x480 (le haut est le HUD, le bas est caché par l'interface des applis).
5. Avant le rendu complet (~20-25 min, lancer en arrière-plan et attendre par tranches de 10 min) : rendre `test`, composer un aperçu (`python3 comp.py preview ...`) et VÉRIFIER les images (cadrage, écran vide, objet hors champ, textes lisibles). Corriger puis rendre.
6. `python3 comp.py audio && python3 comp.py render`, puis ffmpeg : vidéo + `a3d.wav`, AAC 160k, `-movflags +faststart` vers `videos/NNN-slug.mp4` (NNN = numéro suivant). Vérifier la durée.
7. Commit + push sur `main` (`git -c push.negotiate=true push origin main`). URL publique : `https://raw.githubusercontent.com/maxmortuaire-a11y/howthingswork-media/main/videos/NNN-slug.mp4`. Vérifier qu'elle répond 200.
8. Buffer (organisation « My organization », id 6b0ab155c7eeba6642a6dc14) : `create_post` avec `saveToDraft: true`, `schedulingType: automatic`, sur les 3 canaux :
   - TikTok 6b0ab8958541f09ecbd1e320 : metadata.tiktok {isAiGenerated: true, title}
   - Instagram 6b0ab7b88541f09ecbd1da76 : metadata.instagram {type: reel, shouldShareToFeed: true, isAiGenerated: true}
   - YouTube 6b0ab8388541f09ecbd1df9a : metadata.youtube {type: short, title, categoryId: "27", isAiGenerated: true, madeForKids: false}
   Légende en anglais, 2 phrases + question finale + 4 à 6 hashtags. Pas d'emojis, pas de tirets longs.
9. Ajouter le sujet à `topics.md` (numéro, date, titre), commit + push.
10. Message final court en français : sujet, lien de la vidéo, « 3 brouillons prêts dans Buffer : ouvre Buffer et appuie sur Ajouter à la file pour chacun ».

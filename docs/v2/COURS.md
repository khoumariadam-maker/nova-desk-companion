# NOVA V2 · Du geste à l'expression

**Travaux pratiques de systèmes embarqués · niveau master · 20 décembre 2026**

Comment garder un visage fluide si un capteur cesse de répondre au moment où l'on touche le robot ? Cette question relie l'électronique, l'ordonnancement, le traitement du signal et la validation. Les expériences suivantes se font hors ligne, sans brancher de carte.

| Nature du résultat | Exemple | Portée |
|---|---|---|
| Calcul | Temps de transmission d'une image | Résultat sous hypothèses |
| Simulation | Position angulaire dans le jumeau numérique | Comportement du modèle |
| Essai logiciel | Prédictions identiques en Python, JavaScript et C++ | Cohérence des programmes sur des données synthétiques |
| Mesure physique | Courant de blocage, température, précision | Aucune mesure de NOVA disponible |

## 1. Partager le travail entre le robot et le studio

Le micrologiciel compilé utilise une boucle autonome. Le [studio](../../studio/brain.js) possède une personnalité plus riche, une mémoire persistante dans le navigateur et un modèle de mouvement. La liaison USB échange des données et quelques commandes strictement définies. Les organes mécaniques, l'alimentation sur accumulateur et les interfaces d'extension sont à l'étude.

```text
 Toucher ─────────────┐
 MPU-6050 ── I²C ─────┼──► validation ──► automate ──► OLED, joues, piézo
 BME280 ──── I²C ─────┘          │             ▲
                                 ├──► fenêtre de 32 points ──► classe indicative
                                 │             │
                                 └──► USB CDC ◄┴──► studio local
                                                       │
                                   personnalité, énergie, tête virtuelle
```

L'ESP32-S3 conserve les pilotes de V1 et fournit USB natif, entrées tactiles et interfaces série. La [variante N16R8](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html) offre 16 Mo de flash et 8 Mo de PSRAM. Une image RGB565 de 320 × 240 pixels occuperait 153 600 octets. Deux images demanderaient 307 200 octets avant même les piles de tâches. La PSRAM réserve donc une marge utile pour étudier la vision. La disponibilité des tampons DMA et leur débit restent à vérifier. Aucun modèle vocal ou visuel n'est embarqué.

Le [fichier de brochage](../../firmware/include/pins.h) évite les GPIO réservées à la mémoire et à l'USB. Les numéros de GPIO diffèrent de ceux des pastilles du module. Les 21 600 octets de RAM statique et les 310 057 octets de code et données en flash proviennent de [l'édition de liens](FIRMWARE.md). Le pic d'utilisation du tas reste inconnu. Avant d'ajouter un second processeur, mesurer les retards de la boucle lors de l'acquisition et de l'inférence simultanées.

## 2. Électronique et alimentation

### Dimensionner en énergie et en puissance

Une batterie doit fournir assez d'énergie sur la durée **et** assez de courant pendant les pointes. Dans le modèle du studio, prenons C = 2 Ah, U = 3,7 V, fraction exploitable f = 0,8 et rendement η = 0,85. Ce sont des hypothèses pédagogiques.

- Énergie disponible côté batterie, E = U C f = 5,92 Wh.
- En activité, pour l'indice 8, la charge modélisée vaut P = 830 + 25 × 8 = 1 030 mW.
- Autonomie idéale à pleine charge et à puissance constante, T = E η / P = 4,89 h avec P en watts.
- Si la charge atteint en permanence 3,33 W, la même estimation tombe à 1,51 h.

Une journée réelle mélange les états. Pour des durées relatives dᵢ dont la somme vaut 1, calculer P̄ = Σ dᵢ Pᵢ, puis substituer P̄ à P si le rendement reste comparable. Pour un convertisseur peu chargé, mesurer aussi le courant de repos. Les modes de veille profonde du simulateur ne sont pas des mesures du micrologiciel.

**TP 1.** Dans le laboratoire d'énergie, imposer un régime fixe, relever la capacité et l'état de charge, puis doubler la capacité. À puissance comparable, la durée attendue double. Passer ensuite en mode interactif. Vérifier la pente de décharge. Le modèle ignore la température des cellules, le vieillissement et les variations du rendement.

### Tenir les transitoires

Pour deux moteurs alimentés à Uₘ, la puissance de blocage simultané s'estime par Uₘ (I₁ + I₂). Utiliser les courants de blocage du modèle exact à cette tension. Sans ces valeurs, le dimensionnement reste ouvert. Une capacité seule subit approximativement ΔV = I Δt / C + I R_ESR. À titre purement illustratif, 0,5 A pendant 1 ms sur 470 µF donnent déjà 1,06 V avant la résistance série. Il faut également étudier la réponse du convertisseur, la section des pistes, le retour du courant et la coupure des actionneurs.

Pour un régulateur linéaire, P_perdue = (V_entrée − V_sortie) I. De 5 V à 3,3 V sous 0,2 A, il faut dissiper 0,34 W. La température dépend ensuite du boîtier et du cuivre. Pour l'option lithium, faire examiner séparément la cellule, ses protections, la charge, la surveillance thermique, le partage entre source et batterie et la limite de courant USB. Ce calcul ne valide aucun assemblage.

## 3. Choisir et chronométrer les bus

| Interface | Exemple NOVA | Point critique |
|---|---|---|
| I²C | OLED 0x3C, MPU-6050 0x68 et BME280 0x76 | SDA et SCL à drain ouvert, capacité totale et résistances de rappel |
| SPI | Option pour un futur écran plus rapide | Horloge, sélection individuelle, mode CPOL/CPHA et lignes disponibles |
| I²S | Projet de microphone et d'amplificateur numériques | BCLK, sélection de canal WS et alignement des mots |
| UART | Diagnostic asynchrone possible | Débit et format identiques aux deux extrémités |
| USB Serial/JTAG | Télémétrie V2 | Trames, identification et contrôle de validité |

**I²C.** Entre 30 et 70 % de la tension finale, [NXP](https://www.nxp.com/docs/en/user-guide/UM10204.pdf) donne tᵣ ≈ 0,8473 Rₚ Cᵦ. Pour Cᵦ = 100 pF et 300 ns de montée maximale en mode rapide, Rₚ ≤ 3,54 kΩ. Il existe aussi une borne basse, Rₚ ≥ (VDD − VOL,max) / IOL, à vérifier pour le composant le moins puissant. Plusieurs modules avec rappels en parallèle diminuent la résistance équivalente. Mesurer la montée sur l'assemblage final.

**Budget du visage.** À 128 × 64 pixels et un bit par pixel, une image occupe 1 024 octets. Avec l'acquittement, chaque octet consomme neuf cycles. À 400 kHz, il faut au moins 23,04 ms par image, soit 57,6 % du bus à 25 images/s. Avec 16 transferts de 64 octets, chaque transfert ajoute au moins une adresse et un octet de contrôle. On atteint déjà 23,76 ms hors commandes et changements d'état. Le [pilote](../../firmware/src/hardware.cpp) laisse la boucle traiter les entrées entre deux blocs. Le temps d'attente configuré par transaction reste de 12 ms en cas de défaut.

**SPI et I²S.** Sur un SPI hypothétique à 8 MHz, 1 024 octets prendraient 1,024 ms hors commandes, sous réserve de compatibilité de l'écran. En [I²S standard](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/i2s.html), deux créneaux de 32 bits à 16 kHz demandent BCLK = 16 000 × 2 × 32 = 1,024 MHz. En format Philips, le bit de poids fort arrive un cycle après la transition WS. La compatibilité temporelle des deux modules doit être vérifiée.

**UART.** En 8N1, chaque octet occupe dix bits avec départ et arrêt. À 115 200 bit/s, le plafond est de 11 520 octets/s. Une trame de 180 octets à 50 Hz en demanderait 9 000. Le [protocole V2](PROTOCOL.md) passe par USB natif. Cette limite UART sert uniquement à évaluer un éventuel pont série.

## 4. Temps réel, interruptions et FreeRTOS

Chronogramme **idéal** des échéances en millisecondes, sans garantie de temps d'exécution

```text
t                 0   10   20   30   40   50   60   70   80   90  100
Entrées           •    •    •    •    •    •    •    •    •    •    •
IMU               •         •         •         •         •         •
Image éveillée    •                   •                   •
Studio à 20 Hz    •                        •                        •
```

Ces deux horloges sont indépendantes. Le code Arduino s'exécute dans une tâche gérée par FreeRTOS. À chaque tour, il traite au plus 40 caractères de commande, lit les entrées arrivées à échéance et transmet une portion d'écran. `vTaskDelay(1)` cède un tick lorsque l'afficheur est libre. `taskYIELD()` permet un changement de tâche sans garantir une pause donnée. Les comparaisons par soustraction d'entiers non signés supportent le débordement de `millis()` pour ces intervalles courts.

Les pilotes assurent déjà certaines interruptions. Une évolution possible consiste à horodater un événement « donnée prête » dans une routine d'interruption et à réveiller une tâche par une [primitive FreeRTOS adaptée aux interruptions](https://docs.espressif.com/projects/esp-idf/en/v4.4/esp32s3/api-reference/system/freertos.html). Garder la compensation, la lecture I²C, le calcul du modèle et le journal hors de cette routine. Confier le bus à un seul propriétaire et compter les débordements de file. Une caméra future doit pouvoir abandonner une image périmée.

**TP 2.** Tracer les écarts Δt entre échantillons. Une pause de 45 ms peut correspondre à une transaction lente ou à une perte de télémétrie. Le capteur et la liaison doivent être instrumentés séparément pour départager ces causes. Le classifieur embarqué abandonne sa fenêtre si deux acquisitions sont espacées de plus de 30 ms.

## 5. Filtrage, automates et personnalité

Le filtre du premier ordre yₖ = yₖ₋₁ + α(xₖ − yₖ₋₁) atténue le bruit au prix d'un retard. Dans [l'automate embarqué](../../firmware/include/machine.h), α = 0,24 pour l'inclinaison. Pour un échelon de 0 à 0,8 g, les sorties successives sont 0,192, 0,338 et 0,449 g. Le seuil de 0,35 g est franchi à la troisième mise à jour. Le retour au neutre intervient sous 0,245 g. Cette hystérésis réduit les basculements près du seuil. Une mise à jour de l'automate peut réutiliser le dernier échantillon IMU.

L'automate impose 35 ms d'antirebond, compte les appuis dans une fenêtre glissante de 1,5 s et reconnaît un maintien de 1,2 s. Le studio utilise de son côté une simulation par pas de 50 ms. L'évolution lente d'une variable m vers une cible c suit m ← m + (c − m) Δt / τ, avec saturation entre 0 et 100. Par exemple, une irritation de 60 avec τ = 9 s et c = 0 tombe à 59,67 au pas suivant. Quand aucune priorité ne s'impose, le tirage pondéré utilise pᵢ = uᵢ / Σuⱼ.

**TP 3.** Repartir d'un état mémoire connu puis comparer un appui isolé, trois appuis rapides et une caresse. Observer l'irritation et la raison de la décision. Relancer avec la même graine, le même historique et les mêmes instants d'entrée. La graine seule ne suffit pas si les préférences changent. Ces règles constituent une adaptation programmée.

## 6. Commande virtuelle des servomoteurs

Le [générateur de trajectoires](../../studio/motion.js) utilise s = t/T, borné entre 0 et 1, puis q(t) = q₀ + Δq (10s³ − 15s⁴ + 6s⁵). La vitesse et l'accélération sont nulles aux deux extrémités. Le maximum de la vitesse vaut 1,875 |Δq| / T. Le coefficient maximal de l'accélération vaut environ 5,774. Le logiciel arrondit ce dernier par excès à 5,78.

**TP 4.** Demander 20° en 300 ms avec les valeurs par défaut de 80°/s et 280°/s². La contrainte de vitesse donne T ≥ 0,469 s, celle d'accélération T ≥ √(5,78 × 20 / 280) ≈ 0,643 s. Le segment doit donc durer environ 643 ms au minimum. Pour deux axes synchronisés, le plus grand déplacement fixe le temps commun.

L'angle virtuel ne définit aucune largeur d'impulsion réelle. Il reste à mesurer le neutre, le sens, la plage utile, les butées, le passage des câbles et le couple. En statique, une masse m à distance perpendiculaire d demande un couple m g d. Ajouter les frottements, l'inertie et une marge thermique avant de choisir un actionneur. Le micrologiciel ne génère aucune consigne moteur.

## 7. Traitement du signal et apprentissage embarqué

À 50 Hz, la limite de Nyquist vaut 25 Hz. Une percussion contient des composantes plus rapides. Étudier le filtrage avant décimation et la saturation. Les 32 échantillons décrivent une fenêtre nominale de 640 ms. On calcule notamment la norme a = √(x² + y² + z²), puis la valeur efficace √(Σ(aᵢ − 1)² / 32). Cette grandeur met en évidence les écarts à la pesanteur en unités g.

**TP 5.** Depuis NOVA, exécuter `python ml/verify.py` puis lire les [matrices de confusion](../../ml/metrics.json). Le modèle apprend deux prototypes par classe sur 336 fenêtres synthétiques. Le test réserve deux sessions entières, soit 84 fenêtres. Deux exemples de portage sont classés immobiles. Pour « porté », rappel = 10/12, précision = 10/10, F1 = 20/22. Les seuils réussissent les 84 cas de ce générateur. Conserver ces résultats comme référence logicielle et reprendre l'évaluation sur des personnes et séances distinctes. Voir [l'expérience complète](TINYML.md). Le temps mesuré sur le PC ne prédit pas celui du microcontrôleur.

## 8. Circuit imprimé et validation expérimentale

1. Vérifier la correspondance entre chaque fonction, GPIO, pastille, symbole et empreinte. Comparer les dimensions à la documentation fabricant.
2. Séparer le trajet des courants impulsionnels de celui des capteurs. Préserver un retour de masse continu sous les signaux rapides. Vérifier l'implantation du découplage.
3. Selon les [recommandations Espressif](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html), viser 90 Ω différentiels ±10 % sur USB. Demander l'empilage réel au fabricant. Éloigner batterie, câbles et métal de l'antenne, puis vérifier la portée dans le boîtier final.
4. Exécuter ERC, DRC, comparaison schéma-carte et contrôle des connexions. Ces vérifications ne démontrent ni l'intégrité du signal, ni la tenue thermique, ni la sécurité de charge.
5. Préparer une fiche par essai avec version, hypothèse, instrument, incertitude, critère fixé à l'avance, données brutes et décision.

| Hypothèse à tester ultérieurement | Instrument envisagé | Critère proposé |
|---|---|---|
| Le bus tient 400 kHz | Oscilloscope et sonde adaptée | Montée ≤ 300 ns et niveaux compatibles avec tous les clients |
| Les échantillons restent réguliers | Horodatage interne et analyseur logique | Relever médiane, 99e centile, maximum et fenêtres rejetées |
| La carte supporte les pointes | Mesure simultanée tension et courant sur banc qualifié | Respect des limites de chaque composant et absence de redémarrage |
| La classification se généralise | Sessions réelles annotées séparément | Comparer les F1 par classe et les faux positifs par heure |

Ces essais matériels restent à autoriser. Aucune mise sous tension, charge de cellule, programmation ou commande de moteur n'est requise pour ce cours.

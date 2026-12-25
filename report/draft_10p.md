# Centralités dans les réseaux urbains : application à quatre villes de la méthode de Crucitti, Latora et Porta (2006)

**Sujet :** Topic 01 — Centralities in urban networks

- Auteur : [À compléter]
- Formation : [À compléter]
- Date : [À compléter]

> **Statut :** Brouillon prêt pour mise en page

## Résumé

Crucitti, Latora et Porta (2006) étudient les réseaux de rues comme des graphes plongés dans l'espace et concluent que la distribution de certaines centralités sépare les villes auto-organisées des villes planifiées. Nous appliquons leurs quatre mesures (*betweenness*, *closeness*, *straightness*, *information*) à quatre villes absentes de leur échantillon : Toledo et Siena, au tissu auto-organisé, La Plata et Chandigarh, planifiées. Les réseaux proviennent d'OpenStreetMap et couvrent chacun environ 4 km². Les résultats de Toledo et de Siena sont compatibles avec ceux de l'article : *betweenness* proche d'une exponentielle, *information* à queue large. Ceux des villes planifiées ne le sont qu'en partie : la *betweenness* y suit mieux une exponentielle que la gaussienne attendue, et l'*information* de Chandigarh présente la queue large d'une ville auto-organisée. La petite taille des réseaux (moins de 500 nœuds) et la sensibilité des ajustements invitent à la prudence.

## 1. Introduction et contexte

### 1.1 Problématique

Certains carrefours sont plus importants que d'autres : on y passe plus souvent, on les atteint plus vite, ou leur fermeture désorganise tout un quartier. Les mesures de centralité cherchent à quantifier cette importance à partir de la seule structure du réseau. Les plus riches, fondées sur les plus courts chemins, tiennent compte de la position du nœud dans l'ensemble du réseau.

Un réseau de rues a une particularité que n'ont pas les réseaux sociaux ou le Web : ses nœuds occupent une position dans l'espace et ses arêtes ont une longueur. Deux questions se posent alors. Comment adapter les centralités à cette géométrie ? Et la distribution des valeurs obtenues garde-t-elle la trace de la manière dont la ville s'est construite, par sédimentation lente ou selon un plan d'ensemble ?

### 1.2 L'article de référence

Crucitti, Latora et Porta [1] répondent à ces questions à partir de dix-huit extraits urbains de 1 mile carré. Chaque extrait devient un graphe *primal* : les intersections sont les nœuds, les rues sont les arêtes, valuées par leur longueur. Les auteurs calculent quatre centralités et comparent leurs distributions cumulées. Trois de leurs résultats nous intéressent ici :

- les distributions de *closeness*, de *straightness* et de *betweenness* sont décrites comme assez semblables d'une classe de villes à l'autre ;
- la *betweenness* a une échelle caractéristique dans tous les cas, avec une décroissance exponentielle dans les villes auto-organisées et gaussienne dans les villes planifiées ;
- l'*information* distingue les deux classes : loi de puissance dans les villes auto-organisées, exponentielle dans les villes planifiées.

La Figure 2 de l'article illustre les deux derniers points sur Ahmedabad et Le Caire d'une part, Los Angeles et Richmond d'autre part.

### 1.3 Objectifs et choix des villes

Notre travail consiste à implémenter les quatre mesures, à les appliquer à des villes que l'article n'étudie pas, à construire l'équivalent de la Figure 2 et à évaluer la cohérence des résultats avec ceux des auteurs. Nous avons retenu deux villes par classe.

- **Toledo (Espagne)** et **Siena (Italie)** possèdent un centre historique médiéval, au tracé irrégulier. Elles représentent les tissus auto-organisés.
- **La Plata (Argentine)**, fondée en 1882, suit un plan en damier traversé de diagonales. **Chandigarh (Inde)** est une ville nouvelle du XXᵉ siècle, organisée en secteurs selon le plan de Le Corbusier. Elles représentent les tissus planifiés.

Les deux villes planifiées ne relèvent donc pas du même urbanisme : l'une repose sur une trame régulière et continue, l'autre sur une hiérarchie de voies autour de grands îlots. Le classement en deux catégories est une hypothèse de départ fondée sur l'histoire de ces villes, et non un résultat de nos calculs.

## 2. Cadre mathématique et protocole méthodologique

### 2.1 Du plan de rues au graphe

Les réseaux sont extraits d'OpenStreetMap (OSM) avec la bibliothèque OSMnx [3]. Pour chaque ville, nous retenons un carré centré sur un point fixe, avec un paramètre `dist_m = 1000`. Ce paramètre est un demi-côté : l'emprise est de 2 km × 2 km, soit 4 km². Le filtre `drive` conserve les voies ouvertes à la circulation automobile. OSMnx simplifie ensuite le graphe, de sorte que les nœuds correspondent aux intersections et aux extrémités d'impasses, et non aux points intermédiaires qui dessinent les courbes. Les coordonnées sont projetées dans le système UTM local, en mètres.

OSMnx fournit un multigraphe orienté, alors que l'article travaille sur un graphe non orienté et valué. Nous appliquons donc trois transformations.

1. **Suppression de l'orientation.** Les sens uniques sont ignorés. Outre la fidélité à l'article, ce choix évite un problème pratique : lors de notre audit, la plus grande composante *fortement* connexe de Siena ne couvrait que la moitié environ des nœuds.
2. **Fusion des arêtes multiples.** Lorsque plusieurs tronçons relient les deux mêmes nœuds, seul le plus court est conservé. Les longueurs des plus courts chemins n'en sont pas affectées. Les boucles, qui n'appartiennent à aucun plus court chemin, sont retirées.
3. **Restriction à la plus grande composante connexe** (GCC, *giant connected component*). La *closeness* n'est pas définie lorsqu'une distance est infinie ; les petits fragments isolés sont donc écartés et leur part est mesurée (section 3).

On note $N$ le nombre de nœuds du graphe obtenu, $d_{ij}$ la longueur du plus court chemin entre $i$ et $j$, en mètres le long des rues, et $d_{ij}^{\text{Eucl}}$ leur distance à vol d'oiseau.

### 2.2 Les quatre centralités

**Closeness.** Un nœud est central s'il est proche de tous les autres :

$$C^C_i = \frac{N-1}{\sum_{j \neq i} d_{ij}} \tag{1}$$

C'est l'inverse de la distance moyenne aux autres nœuds. Elle s'exprime ici en m⁻¹ et dépend donc de l'unité et de l'étendue de l'extrait.

**Betweenness.** Un nœud est central s'il se trouve sur de nombreux plus courts chemins :

$$C^B_i = \frac{1}{(N-1)(N-2)} \sum_{\substack{j \neq k \\ j,k \neq i}} \frac{n_{jk}(i)}{n_{jk}} \tag{2}$$

où $n_{jk}$ est le nombre de plus courts chemins entre $j$ et $k$, et $n_{jk}(i)$ le nombre de ceux qui passent par $i$. La valeur est comprise entre 0 et 1.

**Straightness.** Un nœud est central si l'on rejoint les autres presque en ligne droite :

$$C^S_i = \frac{1}{N-1} \sum_{j \neq i} \frac{d_{ij}^{\text{Eucl}}}{d_{ij}} \tag{3}$$

Une valeur proche de 1 signale l'absence de détours.

**Information.** Un nœud est central si sa désactivation dégrade le fonctionnement du réseau. On mesure la perte relative d'efficacité lorsque toutes les arêtes incidentes à $i$ sont retirées, ce qui donne le graphe $G'$ :

$$C^I_i = \frac{E[G] - E[G']}{E[G]}, \qquad E[G] = \frac{1}{N(N-1)} \sum_{i \neq j} \frac{d_{ij}^{\text{Eucl}}}{d_{ij}} \tag{4, 5}$$

Le nœud désactivé reste compté dans $N$, et une paire de nœuds séparés contribue pour 0. L'efficacité reste donc définie même si le retrait coupe le réseau en plusieurs morceaux.

### 2.3 Implémentation

Les quatre mesures sont programmées en Python sous forme de fonctions pures. *Betweenness* et *closeness* s'appuient sur NetworkX [4]. *Straightness* et *information* reposent sur les matrices de distances calculées par l'algorithme de Dijkstra de SciPy. L'*information* est de loin la plus coûteuse, puisqu'il faut recalculer tous les plus courts chemins pour chaque nœud retiré. Les durées enregistrées pour l'ensemble des mesures vont de 11,87 s (Siena) à 26,83 s (Chandigarh). Toutes les valeurs présentées ici proviennent de calculs complets, sans échantillonnage des nœuds.

Un contrôle a porté sur le rapport $d^{\text{Eucl}}_{ij}/d_{ij}$, qui ne devrait jamais dépasser 1. Son maximum atteint 1,0027 à Siena, et des valeurs comparables ailleurs. Cet excès s'explique par la différence entre le calcul des longueurs, effectué sur une sphère par OSMnx, et la projection UTM des coordonnées. Il ne concerne que des paires isolées : à l'échelle des nœuds, la *straightness* ne dépasse pas 0,907. Les valeurs n'ont pas été tronquées.

### 2.4 Distributions cumulées et courbes ajustées

Comme dans l'article, la distribution cumulée $P(C)$ est la part des nœuds dont la centralité est **supérieure ou égale** à $C$. Quatre formes sont ajustées :

- exponentielle, $P(C) = A\,e^{-C/s}$ ;
- gaussienne, $P(C) = A\,e^{-C^2/2\sigma^2}$ ;
- loi de puissance, $P(C) = A\,C^{-\gamma}$ ;
- loi normale, dont $P(C)$ est la fonction de survie, de moyenne $\mu$ et d'écart-type $\sigma$.

Les trois premières sont celles de l'article. Elles sont ajustées par moindres carrés sur $\log_{10} P(C)$, avec une amplitude $A$ libre et un point par valeur distincte. Pour la *betweenness*, tous les nœuds sont utilisés. Pour l'*information*, l'ajustement part de la médiane, car une loi de puissance ne décrit que la queue d'une distribution. Pour ces deux mesures, nous ajustons les deux formes concurrentes à chaque ville, afin de vérifier si celle que l'article associe à sa classe est bien la meilleure.

La *closeness* et la *straightness* ne sont pas représentées dans la Figure 2 de l'article. Nous leur appliquons une loi normale définie par la moyenne et l'écart-type observés ; **ce choix est le nôtre**.

Chaque ajustement est accompagné de son coefficient $R^2$, de l'écart maximal entre courbe et données (noté KS) et de deux avertissements. Le premier signale les réseaux de moins de 500 nœuds. Le second signale les ajustements dont le paramètre changerait de plus de 10 % sans les trois nœuds les plus centraux. Ce retrait est un test de sensibilité : aucun nœud n'est exclu des courbes ni des ajustements présentés.

### 2.5 Points à vérifier dans l'article

Nos définitions ont été lues dans le préprint arXiv [2], et non dans la version publiée. La vérification sur l'exemplaire publié (*Phys. Rev. E* 73, 036125 [1]) reste à faire. Plusieurs points sont ouverts ; ils sont signalés dans le code par la mention `TODO(paper-check)`.

- **Efficacité.** Dans le préprint, l'efficacité est la moyenne de $d^{\text{Eucl}}/d$ (équation 5), et non celle de $1/d$, forme courante pour les réseaux non spatiaux. Ce choix modifie les valeurs de l'*information* ; il faut confirmer que la version publiée le conserve.
- **Méthode d'ajustement.** Le préprint nomme les formes ajustées, mais ne précise ni la méthode, ni la plage de valeurs, ni le traitement de l'amplitude. Nos moindres carrés, l'amplitude libre et la borne à la médiane sont des choix personnels.
- **Panneaux de la Figure 2.** Le texte et la légende du préprint intervertissent les panneaux (d) et (e). Les formes associées à chaque classe de villes concordent néanmoins.
- **Préparation des graphes.** Le traitement des rues parallèles, des boucles et des composantes isolées n'est pas décrit.
- **Unités.** Les nœuds de l'article sont placés dans un carré unité, sans que l'unité des valeurs de *closeness* soit indiquée. Nos valeurs en m⁻¹ ne sont donc pas directement comparables.

### 2.6 Données et versions logicielles

Le serveur principal d'Overpass, qui distribue les données OSM, étant saturé, les quatre réseaux ont été téléchargés depuis le miroir `overpass.private.coffee`, le 21 décembre 2026 entre 23 h 17 et 23 h 35 UTC. Une requête de contrôle sur ce miroir indiquait un état des données au 24 juillet 2026. Cette date n'est pas inscrite dans les fichiers bruts, et nous la donnons à titre indicatif. Les graphes sont conservés dans `data/raw_cache/`, sans modification ultérieure. Les calculs utilisent OSMnx 2.2.0 et NetworkX 3.7 ; les autres dépendances sont figées dans `pyproject.toml`.

## 3. Audit topologique des réseaux extraits

Le tableau 1 décrit les graphes bruts, avant suppression de l'orientation et restriction à la GCC.

**Tableau 1. Audit des réseaux bruts** (source : `outputs/tables/pilot_audit.csv`)

| Ville | Type | Nœuds | Arcs | Composantes | Part de la plus grande | Boucles | Degré moyen (entrant + sortant) | Emprise (km²) |
|---|---|---|---|---|---|---|---|---|
| Toledo | auto-organisée | 478 | 872 | 9 | 94,6 % | 1 | 3,65 | 3,83 |
| Siena | auto-organisée | 416 | 734 | 3 | 99,3 % | 0 | 3,53 | 3,54 |
| La Plata | planifiée | 452 | 822 | 1 | 100,0 % | 0 | 3,64 | 4,00 |
| Chandigarh | planifiée | 520 | 1110 | 8 | 95,8 % | 2 | 4,27 | 4,03 |

Les quatre extraits ont des tailles voisines, de 416 à 520 nœuds, ce qui facilite les comparaisons. Dans l'article, le nombre de nœuds varie bien davantage, de 169 (Walnut Creek) à 2870 (Ahmedabad), pour une surface pourtant constante. L'emprise mesurée est celle de la boîte englobant les nœuds. À Siena, elle se limite à 3,54 km² : les nœuds n'atteignent pas tous les bords du carré de 4 km². Le léger dépassement de Chandigarh (4,03 km²) vient de la projection, qui incline un peu ce carré.

Le degré moyen de ce tableau doit être lu avec prudence. Il additionne les arcs entrants et sortants, si bien qu'une rue à double sens compte deux fois et une rue à sens unique une seule. La Plata, dont le réseau comporte presque uniquement des sens uniques, paraît ainsi proche de Toledo. Le graphe de travail, non orienté, donne une image plus fidèle (tableau 2).

**Tableau 2. Graphe de travail : non orienté, restreint à la GCC** (source : `data/processed/*_meta.json`, degré moyen calculé par $2K/N$)

| Ville | Nœuds $N$ | Arêtes $K$ | Nœuds conservés | Nœuds écartés | Degré moyen |
|---|---|---|---|---|---|
| Toledo | 452 | 584 | 94,6 % | 26 | 2,58 |
| Siena | 413 | 537 | 99,3 % | 3 | 2,60 |
| La Plata | 452 | 821 | 100,0 % | 0 | 3,63 |
| Chandigarh | 498 | 689 | 95,8 % | 22 | 2,77 |

La Plata se détache nettement, avec un degré moyen de 3,63 proche de la valeur 4 d'une grille idéale. Les trois autres villes se situent entre 2,58 et 2,77. **Chandigarh, bien que planifiée, est de ce point de vue plus proche de Toledo et de Siena que de La Plata.** Ses 689 arêtes pour 498 nœuds traduisent un réseau peu maillé, où les itinéraires de rechange sont moins nombreux que dans un damier.

La restriction à la GCC conserve entre 94,6 % et 100 % des nœuds. La perte est nulle à La Plata, réduite à trois nœuds à Siena, et atteint 22 nœuds à Chandigarh et 26 à Toledo. Dans ces deux villes, les fragments écartés sont probablement des voies dont le raccordement passe hors de la fenêtre ou emprunte des rues exclues par le filtre `drive` ; nous ne l'avons pas vérifié cas par cas. Avec des taux aussi élevés, l'effet sur l'allure générale des distributions est probablement faible, même si les nœuds perdus appartiennent aux parties les moins bien reliées.

## 4. Résultats

### 4.1 Vue d'ensemble

Le tableau 3 résume les quatre centralités. Tous les calculs portent sur la totalité des nœuds de la GCC.

**Tableau 3. Statistiques des centralités** (source : `outputs/tables/centralities_summary.csv` ; *closeness* en 10⁻³ m⁻¹)

| Mesure | Ville | Moyenne | Médiane | Écart-type | Min. | Max. |
|---|---|---|---|---|---|---|
| *Betweenness* | Toledo | 0,0377 | 0,0178 | 0,0524 | 0,0000 | 0,3691 |
| *Betweenness* | Siena | 0,0525 | 0,0148 | 0,0893 | 0,0000 | 0,5075 |
| *Betweenness* | La Plata | 0,0307 | 0,0223 | 0,0337 | 0,0000 | 0,2117 |
| *Betweenness* | Chandigarh | 0,0355 | 0,0167 | 0,0485 | 0,0000 | 0,2811 |
| *Closeness* | Toledo | 0,907 | 0,900 | 0,181 | 0,266 | 1,300 |
| *Closeness* | Siena | 0,641 | 0,632 | 0,138 | 0,362 | 0,929 |
| *Closeness* | La Plata | 0,877 | 0,840 | 0,167 | 0,563 | 1,195 |
| *Closeness* | Chandigarh | 0,669 | 0,660 | 0,115 | 0,456 | 0,881 |
| *Straightness* | Toledo | 0,667 | 0,686 | 0,070 | 0,392 | 0,790 |
| *Straightness* | Siena | 0,566 | 0,586 | 0,082 | 0,318 | 0,725 |
| *Straightness* | La Plata | 0,850 | 0,845 | 0,024 | 0,769 | 0,907 |
| *Straightness* | Chandigarh | 0,691 | 0,698 | 0,054 | 0,498 | 0,791 |
| *Information* | Toledo | 0,0100 | 0,0069 | 0,0094 | 0,0026 | 0,0948 |
| *Information* | Siena | 0,0158 | 0,0068 | 0,0391 | 0,0027 | 0,4208 |
| *Information* | La Plata | 0,0055 | 0,0051 | 0,0014 | 0,0040 | 0,0129 |
| *Information* | Chandigarh | 0,0079 | 0,0051 | 0,0087 | 0,0029 | 0,0721 |

**Straightness.** C'est la mesure qui ordonne le plus clairement les villes. La Plata atteint 0,850 en moyenne, avec une dispersion très faible (écart-type de 0,024) : où que l'on se trouve, les trajets restent proches de la ligne droite. Chandigarh suit avec 0,691, puis Toledo (0,667) et Siena (0,566). Les deux villes planifiées se placent en tête, mais l'écart entre Chandigarh et Toledo est faible au regard de leur dispersion.

**Closeness.** Toledo (0,907) et La Plata (0,877) devancent Chandigarh (0,669) et Siena (0,641). Ce classement ne recoupe pas la distinction entre villes planifiées et auto-organisées. Cette mesure dépend de l'étendue de chaque réseau autant que de sa forme, ce qui limite la portée de la comparaison.

**Betweenness.** Les distributions sont très asymétriques : dans chaque ville, la moyenne dépasse la médiane. Siena présente le maximum le plus élevé : le nœud le plus traversé y intercepte 0,508 des plus courts chemins, contre 0,212 à La Plata. Une part notable des nœuds a une *betweenness* nulle, soit 21,7 % à Toledo, 20,1 % à Siena, 15,9 % à Chandigarh et 5,8 % à La Plata. Il s'agit typiquement d'extrémités d'impasses, qu'aucun trajet entre deux autres nœuds ne traverse.

**Information.** Les médianes sont voisines, de 0,0051 à 0,0069, mais les maxima diffèrent fortement : 0,013 à La Plata, 0,072 à Chandigarh, 0,095 à Toledo et 0,421 à Siena. Désactiver un carrefour quelconque a partout peu d'effet ; les villes se distinguent par leurs carrefours exceptionnels. À La Plata, aucun nœud ne coûte plus de 1,3 % de l'efficacité.

L'*information* et la *betweenness* sont liées, avec une corrélation de rang de Spearman comprise entre 0,60 (Chandigarh) et 0,81 (La Plata). L'article relevait déjà la ressemblance de leurs cartes. Elles ne sont pas pour autant interchangeables : un nœud très traversé perd peu d'*information* si un itinéraire voisin peut le remplacer.

### 4.2 Équivalent de la Figure 2

![Distributions cumulées des quatre centralités pour les quatre villes](../outputs/figures/fig2_centralities.png)

**Figure 1. Équivalent de la Figure 2 de Crucitti et al. (2006).** Distributions cumulées $P(C)$, part des nœuds de centralité supérieure ou égale à $C$. À gauche, les villes auto-organisées : Toledo (ronds bleus) et Siena (triangles orange). À droite, les villes planifiées : La Plata (ronds verts) et Chandigarh (triangles violets). De haut en bas : *betweenness*, *closeness*, *straightness* et *information*, soit quatre mesures contre deux dans l'article. Les points sont les données ; les tirets, les courbes ajustées sur leur plage d'ajustement. Pour la *betweenness* et l'*information*, la forme tracée est celle que l'article associe à chaque classe de villes, même lorsqu'une autre convient mieux. L'astérisque signale un ajustement dont le paramètre varierait de plus de 10 % sans les trois nœuds les plus centraux. À Siena, ces trois nœuds sont annotés dans le panneau de l'*information* ; ils sont conservés. Échelles : semi-logarithmique pour la *betweenness* et l'*information* des villes planifiées, log-log pour l'*information* des villes auto-organisées, linéaire pour les deux autres mesures.

### 4.3 Betweenness et information

Le tableau 4 compare, pour chaque ville, la forme de l'article à sa concurrente.

**Tableau 4. Ajustements de la *betweenness* et de l'*information*** (source : `outputs/tables/fig2_fit_diagnostics.csv`). En gras, la forme de l'article, tracée dans la figure. La dernière colonne donne la variation du paramètre sans les trois nœuds les plus centraux ; l'astérisque marque un dépassement du seuil de 10 % avant arrondi.

| Mesure | Ville | Forme | Paramètre | $R^2$ | KS | Sans les 3 extrêmes |
|---|---|---|---|---|---|---|
| *Betweenness* | Toledo | **exponentielle** | $s$ = 0,0578 | **0,974** | 0,336 | −15 % \* |
| *Betweenness* | Toledo | gaussienne | $\sigma$ = 0,0953 | 0,692 | 0,629 | −23 % \* |
| *Betweenness* | Siena | **exponentielle** | $s$ = 0,1031 | **0,941** | 0,447 | −10 % |
| *Betweenness* | Siena | gaussienne | $\sigma$ = 0,1558 | 0,709 | 0,626 | −9 % |
| *Betweenness* | La Plata | **gaussienne** | $\sigma$ = 0,0569 | **0,742** | 0,510 | −11 % \* |
| *Betweenness* | La Plata | exponentielle | $s$ = 0,0356 | 0,957 | 0,126 | −9 % |
| *Betweenness* | Chandigarh | **gaussienne** | $\sigma$ = 0,0778 | **0,806** | 0,574 | −9 % |
| *Betweenness* | Chandigarh | exponentielle | $s$ = 0,0527 | 0,977 | 0,313 | −7 % |
| *Information* | Toledo | **loi de puissance** | $\gamma$ = 1,98 | **0,985** | 0,162 | +9 % |
| *Information* | Toledo | exponentielle | $s$ = 0,0124 | 0,873 | 0,138 | −33 % \* |
| *Information* | Siena | **loi de puissance** | $\gamma$ = 1,22 | **0,993** | 0,027 | +15 % \* |
| *Information* | Siena | exponentielle | $s$ = 0,0722 | 0,596 | 0,255 | −62 % \* |
| *Information* | La Plata | **exponentielle** | $s$ = 0,0018 | **0,921** | 0,133 | −10 % |
| *Information* | La Plata | loi de puissance | $\gamma$ = 4,37 | 0,949 | 0,076 | +8 % |
| *Information* | Chandigarh | **exponentielle** | $s$ = 0,0124 | **0,863** | 0,183 | −21 % \* |
| *Information* | Chandigarh | loi de puissance | $\gamma$ = 1,67 | 0,988 | 0,030 | +8 % |

Pour la **betweenness**, l'exponentielle l'emporte dans les quatre villes, avec un $R^2$ compris entre 0,941 et 0,977, contre 0,692 à 0,806 pour la gaussienne. Le résultat attendu est retrouvé à Toledo et à Siena, mais pas à La Plata ni à Chandigarh. Sur la figure, la gaussienne se courbe trop : elle surestime la part des nœuds de centralité intermédiaire, puis décroît trop vite.

L'exponentielle n'est pas pour autant une description parfaite. Son écart maximal aux données va de 0,126 à 0,447. Il se situe à l'origine, où la courbe ajustée part d'une amplitude inférieure à 1 et ne rend pas compte des nœuds de *betweenness* nulle.

Pour l'**information**, la loi de puissance s'ajuste très bien à Toledo ($R^2$ = 0,985, $\gamma$ = 1,98) et à Siena ($R^2$ = 0,993, $\gamma$ = 1,22), et l'exponentielle y convient nettement moins bien. Dans les villes planifiées, où l'article prévoit une exponentielle, la situation est contrastée. À La Plata, les deux formes sont proches (0,921 pour l'exponentielle, 0,949 pour la loi de puissance). À Chandigarh, la loi de puissance est clairement préférable (0,988 contre 0,863), avec un exposant de 1,67 compris entre ceux de Siena et de Toledo.

### 4.4 Closeness et straightness

**Tableau 5. Ajustements par une loi normale** (source : `outputs/tables/fig2_fit_diagnostics.csv` ; *closeness* en 10⁻³ m⁻¹). Le $R^2$ est calculé sur $P(C)$ et non sur son logarithme : il n'est pas comparable à ceux du tableau 4.

| Mesure | Ville | $\mu$ | $\sigma$ | $R^2$ | KS |
|---|---|---|---|---|---|
| *Closeness* | Toledo | 0,907 | 0,181 | 0,995 | 0,039 |
| *Closeness* | Siena | 0,641 | 0,138 | 0,986 | 0,062 |
| *Closeness* | La Plata | 0,877 | 0,167 | 0,969 | 0,110 |
| *Closeness* | Chandigarh | 0,669 | 0,115 | 0,984 | 0,063 |
| *Straightness* | Toledo | 0,667 | 0,070 | 0,920 | 0,127 |
| *Straightness* | Siena | 0,566 | 0,082 | 0,966 | 0,111 |
| *Straightness* | La Plata | 0,850 | 0,024 | 0,964 | 0,108 |
| *Straightness* | Chandigarh | 0,691 | 0,054 | 0,982 | 0,073 |

La loi normale décrit convenablement ces deux mesures, avec un $R^2$ supérieur ou égal à 0,920. Contrairement aux deux précédentes, elles n'ont pas de queue étendue : le retrait des trois nœuds les plus centraux ne modifie l'écart-type que de 2 % au plus. L'écart le plus visible concerne la *straightness* de Toledo, dont la distribution s'étire vers les faibles valeurs. Une loi symétrique ne peut pas restituer cette asymétrie.

## 5. Discussion : cohérence avec Crucitti et al. (2006)

### 5.1 Villes auto-organisées : des résultats compatibles

Les deux villes auto-organisées sont compatibles avec les formes décrites par l'article. La *betweenness* décroît à peu près exponentiellement, et l'*information* présente une queue large que la loi de puissance décrit mieux que l'exponentielle.

La comparaison des paramètres est plus délicate. L'article donne $\gamma$ = 2,74 pour Ahmedabad, 2,63 pour Le Caire et 1,49 pour Venise. Nos exposants (1,98 et 1,22) sont plus faibles que les deux premiers, ce qui correspond à une *information* encore plus inégalement répartie. Le cas le plus proche est celui de Venise, dont les auteurs attribuent le faible exposant aux contraintes du site. Un mécanisme analogue est envisageable pour Toledo, enserrée dans un méandre du Tage, et pour Siena, bâtie sur des collines : le relief et l'eau limitent le nombre de passages et concentrent l'importance sur quelques nœuds. Il s'agit d'une hypothèse, que nos données ne permettent pas de tester.

Pour la *betweenness*, nos échelles caractéristiques ($s$ = 0,058 et 0,103) dépassent celles d'Ahmedabad (0,016) et du Caire (0,022). La taille des réseaux peut y contribuer : ces deux extraits comptent 2870 et 1496 nœuds, contre moins de 500 ici, et la part des trajets passant par un nœud donné tend à diminuer lorsque le réseau s'agrandit.

### 5.2 Villes planifiées : la betweenness s'écarte de l'article

La divergence la plus nette concerne la *betweenness* de La Plata et de Chandigarh. L'article y prévoit une gaussienne ; nous observons une distribution mieux décrite par une exponentielle ($R^2$ de 0,957 contre 0,742 à La Plata, de 0,977 contre 0,806 à Chandigarh). L'écart est du même ordre dans les deux villes, malgré leurs plans très différents. Les valeurs de $\sigma$ obtenues (0,057 et 0,078) sont pourtant voisines de celles de Richmond (0,049) et de Los Angeles (0,078). C'est donc la forme de la distribution qui diffère, plus que son étendue.

Plusieurs explications sont possibles, sans que nous puissions trancher.

- **Une hiérarchie des voies.** Les diagonales de La Plata et les grands axes de Chandigarh offrent des raccourcis qui captent une part élevée des trajets.
- **La méthode d'ajustement.** Les moindres carrés sur $\log_{10} P(C)$ donnent beaucoup de poids aux quelques nœuds de la queue. Une autre méthode, ou une autre plage de valeurs, pourrait réduire l'avantage de l'exponentielle. L'article ne précisant pas la sienne, nous ne pouvons pas isoler cet effet.
- **La source des données.** Un graphe tiré d'OSM contient des détails de voirie, comme les chaussées séparées ou les bretelles, qui n'apparaissent pas nécessairement dans les plans utilisés par les auteurs.

### 5.3 Chandigarh : une ville planifiée à l'information très inégale

Le second écart porte sur l'*information* de Chandigarh. L'article fait de cette mesure le critère qui sépare le mieux les deux classes. Or Chandigarh, planifiée, présente la signature attendue d'une ville auto-organisée : une queue large, une loi de puissance préférable à l'exponentielle et un exposant intermédiaire entre ceux de nos deux villes médiévales. L'échelle exponentielle elle-même ($s$ = 0,0124) dépasse celles de Los Angeles (0,007) et de Richmond (0,002), alors que celle de La Plata (0,0018) est très proche de Richmond.

L'audit topologique suggère une explication. Avec un degré moyen de 2,77, le réseau de Chandigarh est presque aussi peu maillé que ceux de Toledo et de Siena. Dans une ville divisée en secteurs, la desserte intérieure débouche sur les grands axes par un nombre limité d'accès. Ces accès jouent le rôle de points de passage, et leur fermeture impose de longs détours. À La Plata, au contraire, un carrefour fermé se contourne par la rue voisine : le retrait du nœud le plus critique n'y coûte que 1,3 % de l'efficacité, contre 7,2 % à Chandigarh.

Cette lecture conduit à nuancer l'opposition entre villes planifiées et auto-organisées. Dans notre échantillon, la distribution de l'*information* semble refléter le **degré de maillage** du réseau plus directement que son **mode de production**. L'article va d'ailleurs dans ce sens, puisque sa classification fondée sur les coefficients de Gini isole Brasilia, Walnut Creek et New Delhi, qu'il rattache à une même formation moderniste planifiée à grande échelle. Avec une seule ville de ce type, notre observation reste une piste à explorer.

### 5.4 Sensibilité des ajustements

**Siena et ses trois nœuds de passage.** Trois carrefours de Siena ont une *information* supérieure à 0,41, alors que le quatrième n'atteint que 0,18. Un examen ponctuel du graphe montre que chacun est un point de passage obligé entre deux parties du réseau, d'environ 260 et 150 nœuds. Leur retrait sépare ces deux ensembles, d'où une perte de plus de 41 % de l'efficacité. Sans ces trois nœuds, l'exposant passerait de 1,22 à 1,40, soit une hausse de 15 %. La queue resterait large, mais la valeur de l'exposant dépend de moins de 1 % des nœuds. Nous les avons conservés, car ils ne résultent pas d'une erreur de calcul. En revanche, nous ne savons pas si ce goulot existe pour un automobiliste réel ou s'il provient du découpage de la fenêtre et du filtre `drive`.

**Toledo et la méthode d'estimation.** L'exposant de Toledo vaut 1,98 par moindres carrés et 1,55 par maximum de vraisemblance, sur les mêmes 226 nœuds. La seconde méthode, recommandée par Clauset et al. [5], pondère tous les nœuds de la même manière et n'accorde pas de poids excessif à la queue. Un tel écart indique que la distribution n'est pas exactement une loi de puissance au-delà de la médiane : sa pente s'accentue vers les grandes valeurs. À Siena (1,22 et 1,18) et à Chandigarh (1,67 et 1,65), les deux estimations concordent mieux. À La Plata, elles s'écartent de nouveau (4,37 et 5,30), ce qui va dans le sens d'une loi de puissance peu adaptée malgré son $R^2$ de 0,949.

**Portée du $R^2$.** Un $R^2$ élevé sur une distribution cumulée est facile à obtenir, car les points successifs ne sont pas indépendants et la courbe est monotone par construction. Il permet de classer deux formes ajustées aux mêmes points, mais non d'établir que l'une d'elles est la bonne. D'où notre formulation : *compatible avec*.

### 5.5 Synthèse

**Tableau 6. Cohérence avec l'article**

| Ville | *Betweenness* : attendu | *Betweenness* : observé | *Information* : attendu | *Information* : observé |
|---|---|---|---|---|
| Toledo | exponentielle | compatible | loi de puissance | compatible, exposant dépendant de la méthode |
| Siena | exponentielle | compatible | loi de puissance | compatible, sensible à trois nœuds |
| La Plata | gaussienne | **non retrouvé** : exponentielle préférable | exponentielle | non tranché : deux formes proches |
| Chandigarh | gaussienne | **non retrouvé** : exponentielle préférable | exponentielle | **non retrouvé** : queue large |

L'article indique aussi que *closeness* et *straightness* ont des distributions assez semblables dans les deux classes. Nos résultats sont compatibles avec cette remarque pour la forme générale, puisqu'une même loi normale convient aux quatre villes. Les niveaux, eux, diffèrent : la *straightness* moyenne va de 0,566 à 0,850.

## 6. Limites, reproductibilité et perspectives

### 6.1 Limites

- **Taille des réseaux.** Les quatre graphes de travail comptent moins de 500 nœuds, de 413 à 498. La queue d'une distribution y repose sur quelques unités, et tous les ajustements portent l'avertissement correspondant.
- **Nombre de villes.** Deux villes par classe ne permettent aucune généralisation. L'opposition entre La Plata et Chandigarh montre que la variabilité au sein d'une classe peut égaler celle qui sépare les classes.
- **Emprise.** Nos extraits couvrent 4 km², contre 1 mile carré (environ 2,6 km²) dans l'article. Nous avons conservé cette valeur, qui fournit davantage de nœuds. Elle rend cependant les paramètres moins comparables, puisque la *closeness* et la *betweenness* dépendent de l'étendue du réseau. Un carré de 1 mile de côté correspondrait à `dist_m = 805`.
- **Exclusion des rues piétonnes.** Le filtre `drive` écarte les ruelles et les escaliers, qui forment une partie importante des centres médiévaux. Le réseau réellement accessible à pied à Toledo et à Siena est sans doute plus maillé que celui que nous étudions. La queue de leur *information* pourrait donc être surestimée.
- **Effets de bord.** Les rues sont coupées aux limites de la fenêtre. Les nœuds périphériques paraissent moins centraux qu'ils ne le sont, et certains itinéraires de contournement disparaissent. L'article mentionne la même limite.
- **Orientation.** Ignorer les sens uniques est conforme à l'article, mais éloigne le modèle de la circulation automobile, en particulier à La Plata.

### 6.2 Reproductibilité

Le projet se reproduit depuis sa racine, avec Python 3.12 ou plus récent :

```bash
pip install -e ".[dev]"
pytest -q
python scripts/01_fetch_pilot.py
python scripts/02_compute_centralities.py
python scripts/03_make_figures.py
```

Le premier script lit les graphes en cache, ou les télécharge s'ils manquent, puis produit l'audit. Le deuxième calcule les centralités et le troisième produit la figure et les diagnostics. Les 33 tests fonctionnent sans réseau. Ils comparent notamment les quatre mesures à des valeurs calculées à la main sur un graphe en étoile, l'*information* à un calcul direct des équations (4) et (5), et les ajustements à des distributions synthétiques de paramètres connus.

Le cache doit être conservé avec le code, car un nouveau téléchargement pourrait donner des réseaux différents.

### 6.3 Perspectives

Quatre prolongements paraissent prioritaires :

1. refaire l'analyse avec `dist_m = 805`, puis avec un réseau piéton, pour mesurer l'effet de l'emprise et du filtre, notamment sur le goulot de Siena ;
2. élargir l'échantillon, avec plusieurs villes en damier et plusieurs villes modernistes, afin de tester l'hypothèse du maillage ;
3. remplacer les moindres carrés par le maximum de vraisemblance, avec un choix automatique de la borne de queue et des tests de comparaison entre lois [5] ;
4. calculer les coefficients de Gini et reproduire la classification hiérarchique de l'article, ainsi que son modèle théorique de grille perturbée.

## 7. Conclusion

Nous avons implémenté les quatre centralités de Crucitti, Latora et Porta, et les avons appliquées à quatre villes absentes de leur étude. Pour Toledo et Siena, les distributions obtenues sont compatibles avec les formes annoncées pour les villes auto-organisées : *betweenness* proche d'une exponentielle, *information* à queue large. Pour les villes planifiées, l'accord n'est que partiel. La *betweenness* gaussienne n'est retrouvée ni à La Plata ni à Chandigarh, et l'*information* de Chandigarh se comporte comme celle d'une ville auto-organisée.

Ce dernier cas est le plus instructif. Il suggère que ces centralités décrivent d'abord le maillage du réseau, et seulement de manière indirecte l'histoire de sa construction. La taille des réseaux, l'emprise retenue et l'incertitude sur la méthode d'ajustement des auteurs imposent de considérer cette interprétation comme une hypothèse de travail.

## Références

[1] P. Crucitti, V. Latora, S. Porta, « Centrality measures in spatial networks of urban streets », *Physical Review E*, 73(3), 036125, 2006. doi:10.1103/PhysRevE.73.036125

[2] P. Crucitti, V. Latora, S. Porta, « Centrality Measures in Spatial Networks of Urban Streets », préprint arXiv:physics/0504163v2, 2005.

[3] G. Boeing, « Modeling and Analyzing Urban Networks and Amenities with OSMnx », *Geographical Analysis*, 57(4), 567-577, 2025. doi:10.1111/gean.70009. Version logicielle utilisée : OSMnx 2.2.0.

[4] A. A. Hagberg, D. A. Schult, P. J. Swart, « Exploring network structure, dynamics, and function using NetworkX », *Proceedings of the 7th Python in Science Conference (SciPy 2008)*, 11-15, 2008. doi:10.25080/TCWV9851. Version logicielle utilisée : NetworkX 3.7.

[5] A. Clauset, C. R. Shalizi, M. E. J. Newman, « Power-law distributions in empirical data », *SIAM Review*, 51(4), 661-703, 2009. doi:10.1137/070710111

Données cartographiques : © les contributeurs d'OpenStreetMap, sous licence ODbL.

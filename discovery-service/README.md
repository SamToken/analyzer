# Discovery • analyse locale de parcours

Depuis la racine du dépôt, conserver la clé côté serveur uniquement.
Utiliser une clé aléatoire dédiée par session. Ne jamais la committer ou la mettre dans le JavaScript.

    export DISCOVERY_TOKEN="$(openssl rand -hex 32)"
    docker compose config --quiet
    docker compose up -d --build discovery-service
    curl -fsS http://127.0.0.1:8003/health
    docker compose up -d nginx
    docker compose exec nginx nginx -t
    docker compose exec nginx nginx -s reload
    curl -fsS http://127.0.0.1:8080/api/discovery/health

Nginx garde ses dépendances historiques et son port 8080. Restreindre son accès au réseau local autorisé. Vérifier la connectivité Windows/WSL. Utiliser TLS si la liaison sort du poste. Sans Docker, depuis discovery-service dans un venv Python 3.12 :

    python -m pip install -r requirements.txt httpx==0.28.1
    python -m unittest -v
    python -m uvicorn app.main:app --host 127.0.0.1 --port 8003

Contrat pour le backend client. Depuis discovery-service, pour tester via Nginx :

    curl -fsS -H "Authorization: Bearer $DISCOVERY_TOKEN" -H 'Content-Type: application/json' --data-binary @example.json http://127.0.0.1:8080/api/discovery/chat

En direct, remplacer le préfixe par http://127.0.0.1:8003. POST /analyze accepte le même objet sans question. POST /chat reconnaît par mots clés associations, variantes (champ anchor), parcours et échecs. Réponses locales, sans modèle externe ni mémoire. Aucun accès direct à une base de données. 503 si clé absente ou <32 caractères. 401 si jeton incorrect. 422 si contrat invalide.

Le serveur client vérifie les droits et filtre les événements avant envoi. Utiliser uniquement des identifiants pseudonymisés. L’exemple décrit des commandes fictives.

| Champ | Format |
| --- | --- |
| ticket | Identifiant local du dossier |
| activity | Code de l’activité |
| at | Horodatage ISO sans fuseau, précision à la seconde |
| channel | assistant, api ou unknown |
| success | true, false ou null |
| resource | Catégorie facultative, identique pour tout le dossier |
| parameter_set | Référence facultative du paramétrage courant |

Limites : 4 Mio via proxy, 10 000 lignes, 150 activités. Une paire est comptée une fois par ticket avec succès dans le lot entier, même entre canaux si lot mixte. Support minimal par défaut 3, confiances entre 0 et 1, lift calculé sur tickets avec succès. Les variantes regroupent les autres succès du ticket indépendamment de l'ordre. Les 30 premières variantes et séquences sont retournées. Les événements identiques à la seconde sont regroupés pour les séquences uniquement ; + signifie simultanéité apparente. Échecs comptés en lignes. Aucun jugement causal ni validation du paramétrage historique.

## Routage facultatif de /chat

Par défaut DISCOVERY_LLM=local. Pour utiliser OpenRAMA, exporter OPENRAMA_URL
(base HTTPS sans /chat/completions), OPENRAMA_TOKEN et OPENRAMA_MODEL côté serveur,
puis DISCOVERY_LLM=openrama et reconstruire le service. Par défaut, seule la question libre
accompagnée de la consigne de classement est envoyée. Éviter les identifiants
et données sensibles dans la question. Le modèle choisit une intention parmi sept.
Python produit la réponse et les chiffres sur le lot complet, sans filtrage
dynamique. mode=local indique aussi un repli si le routage échoue.
Le endpoint /analyze reste local. Tester avec le même exemple JSON sur /chat.

## Explication guidée par les résultats

Activer DISCOVERY_EXPLAIN=1 avec DISCOVERY_LLM=openrama uniquement si le fournisseur
est autorisé à traiter la question, les codes activité, les types de ressources,
les comptages et les motifs agrégés (y compris les groupes d'un seul ticket).
Le texte libre est transmis tel quel. Aucun identifiant de ticket, horodatage,
paramétrage ou événement brut n'est extrait pour le modèle.
Un seul appel remplace le classement. Le modèle sélectionne des faits et suggère
des libellés à vérifier. Python calcule les chiffres et rédige les phrases à partir
des faits sélectionnés. La sélection et la traduction peuvent être imparfaites.
Le catalogue est limité aux huit principaux groupes de ressources avec succès
de référence, douze succès, huit échecs, six associations et au premier parcours
si ses dix premières étapes sont simples et réussies. Les groupes sont calculés
sur le lot entier. Une réponse valide contient explanation=true. Sinon le service
revient au mode local. Afficher answer en texte brut. /analyze est inchangé.

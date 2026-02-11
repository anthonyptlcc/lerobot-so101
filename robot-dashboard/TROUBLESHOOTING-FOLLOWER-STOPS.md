# Le follower arrête de suivre après ~30 secondes

## Constat

Dans le code LeRobot (scripts, robots, motors), **il n’y a aucun timeout ni durée limitée à 30 secondes** pour la téléopération. La boucle tourne indéfiniment tant qu’aucune erreur ne se produit.

Si le follower s’arrête après ~30 s, la cause la plus probable est **en dehors du code** : la liaison USB entre Windows (usbipd) et WSL est coupée ou suspendue par Windows.

## Cause probable : gestion de l’alimentation USB (Windows)

Sous Windows, l’option **« USB selective suspend »** peut mettre en veille les ports USB inactifs. Avec **usbipd**, le bus USB est partagé avec WSL ; si Windows suspend le périphérique (souvent après une vingtaine de secondes d’« inactivité » perçue), le port côté WSL (`/dev/ttyACM0` ou `/dev/ttyACM1`) peut disparaître ou ne plus répondre. À la prochaine lecture/écriture série, LeRobot peut lever une exception et la boucle de téléop s’arrête, donc le follower ne suit plus.

## Que faire (sans toucher au code LeRobot)

### 1. Désactiver l’économie d’énergie USB (recommandé)

**Option A – Options d’alimentation**

1. Recherche Windows : **« Modifier les paramètres du mode d’alimentation »** (ou « Edit power plan »).
2. **Modifier les paramètres du mode d’alimentation** → **Paramètres d’alimentation avancés**.
3. Développer **Paramètres USB** → **Paramètre de suspension sélective USB**.
4. Mettre **Désactivé** pour **Sur secteur** et **Sur batterie**.
5. Valider.

**Option B – Gestionnaire de périphériques**

1. **Gestionnaire de périphériques** → **Contrôleurs de bus USB**.
2. Pour chaque **Concentrateur racine USB** (USB Root Hub) : clic droit → **Propriétés** → onglet **Gestion de l’alimentation**.
3. Décocher **Autoriser l’ordinateur à éteindre ce périphérique pour économiser l’énergie**.
4. Répéter pour tous les concentrateurs racine USB.

Cela évite que Windows coupe l’alimentation des ports USB et limite les déconnexions après ~30 s.

### 2. Vérifier que les deux bras restent attachés (usbipd)

Après avoir attaché les deux bus (4-1 et 4-2), ne pas fermer la fenêtre où tu as lancé `usbipd attach`. Garder une session WSL ouverte peut aussi aider à maintenir la connexion. Si un des deux devices se détache, le follower ou le leader ne répond plus.

### 3. Confirmer le diagnostic

- Lancer la téléopération comme d’habitude.
- Si après ~30 s le **processus Python s’arrête** avec une erreur du type **serial**, **port**, **ConnectionError** ou **PermissionError** sur `/dev/ttyACM0` (follower), c’est cohérent avec une déconnexion USB côté Windows/WSL.
- Après avoir désactivé la suspension USB (étapes ci‑dessus), refaire un test prolongé pour voir si le follower continue de suivre au‑delà de 30 s.

## Résumé

- Aucune modification du code source LeRobot n’est nécessaire.
- Le comportement « follower qui s’arrête après ~30 s » est très souvent dû à la **suspension USB** par Windows.
- **Désactiver « Paramètre de suspension sélective USB »** (et éventuellement la gestion de l’alimentation des concentrateurs USB) règle en général le problème.

# SO-101 Robot Dashboard

Petite app web locale pour simplifier les process avec le robot SO-101 (attacher USB, vérifier les conditions, lancer/arrêter la téléopération).

## Prérequis

- Python 3.10+
- Conda avec l’env `lerobot` (pour la téléop)
- Depuis WSL : `usbipd` installé sur **Windows** pour l’attache USB

## Installation

```bash
cd robot-dashboard
pip install -r requirements.txt
```

## Lancer le dashboard

```bash
cd /home/therobotproject/lerobot/robot-dashboard
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Ouvre **Chrome** et va sur : **http://localhost:8000**

### Ouvrir Chrome automatiquement (optionnel)

- **Sous Windows** (PowerShell) : `Start-Process chrome "http://localhost:8000"`
- **Sous WSL** (après avoir lancé uvicorn) :  
  `cmd.exe /c start chrome http://localhost:8000`

## Fonctionnalités

1. **Attacher les ports USB** – Envoie `usbipd attach --wsl --busid 4-1` et `4-2` (depuis WSL, appelle PowerShell sur Windows). Si ça échoue, lance les commandes à la main dans un terminal Windows.
2. **Vérifier les conditions** – Vérifie la présence de `/dev/ttyACM0` et `/dev/ttyACM1` et que l’env conda `lerobot` est OK.
3. **Démarrer / Arrêter la téléopération** – Lance ou arrête `lerobot-teleoperate` en arrière-plan.

Tu peux ajouter d’autres actions plus tard (ex. calibration, enregistrement de démos, etc.) en ajoutant des routes dans `main.py` et des boutons dans `static/index.html`.

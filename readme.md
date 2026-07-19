# Subway Runner

Un runner infini inspiré de *Subway Surfers*, écrit en Python avec **pygame**.
Esquive les trains, saute par-dessus les barrières, glisse sous les panneaux et
ramasse un max de pièces !

## Installation (Windows)

1. Installe Python depuis [python.org](https://www.python.org/downloads/windows/)
   (coche **« Add Python to PATH »** pendant l'installation).
2. Ouvre l'invite de commandes (`cmd`) et installe pygame :

```cmd
py -m pip install pygame
```

## Lancer le jeu

Place le fichier `subway_runner.py` dans un dossier, puis depuis ce dossier :

```cmd
py subway_runner.py
```

## Comment jouer

| Touche                  | Action                                    |
| ----------------------- | ----------------------------------------- |
| `←` / `→` (ou `A`/`D`)  | Changer de voie (gauche / droite)         |
| `↑` / `Espace` (ou `W`)  | Sauter par-dessus les barrières           |
| `↓` (ou `S`)            | Se glisser sous les panneaux hauts        |
| `M`                     | Activer / couper le son                   |
| `Espace`                | Démarrer / relancer la partie             |

**Règles :**
- 🟧 **Barrières** → saute par-dessus.
- 🟦 **Panneaux hauts** → glisse dessous.
- 🚆 **Trains** → change de voie (on ne peut ni sauter ni glisser).
- 🟡 **Pièces** → récupère-les pour augmenter ton score.
- ⚡ **Boost** → devient invincible quelques secondes et fracasse les obstacles.
- 🧲 **Magnet** → attire les pièces vers toi automatiquement.
- La vitesse et la difficulté augmentent avec le temps. Ton meilleur score est sauvegardé.

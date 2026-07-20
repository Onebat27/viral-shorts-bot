# Aura Analytics Engine

Service Windows autonome d'analyse de tendances YouTube/Google pour les chaînes
Aura Mindset.

## Installation du service Windows (une seule fois)

### Prérequis

- Python 3.10+ installé et accessible via la commande `python`
- Les dépendances Python installées (voir `requirements.txt` ou `pip install -r requirements.txt`)
- Windows 10 / 11

### Procédure

1. **Ouvrir PowerShell ou une invite de commandes en tant qu'Administrateur**
   - Cliquez droit sur le menu Démarrer → "Windows PowerShell (Admin)"
     ou "Terminal (Admin)"
   - Ou : clic droit sur `setup_service.bat` → "Exécuter en tant qu'administrateur"

2. **Exécuter le script d'installation**
   ```batch
   cd C:\Users\Onel Bat\Desktop\Aura_Mindset\analytics-engine
   setup_service.bat
   ```

   Le script va :
   - Télécharger automatiquement **NSSM** (Non-Sucking Service Manager) si nécessaire
   - Créer le service Windows **AuraAnalytics**
   - Configurer le démarrage automatique au boot
   - Configurer le redémarrage automatique en cas de crash
   - Démarrer le service immédiatement
   - Rediriger les logs vers `logs/service.log`

3. **Vérifier que le service tourne**
   - Ouvrez `services.msc` → recherchez "Aura Analytics Engine"
   - Ou accédez à [http://localhost:8100](http://localhost:8100) dans votre navigateur

### Gestion du service

| Action | Commande |
|---|---|
| Démarrer | `nssm start AuraAnalytics` |
| Arrêter | `nssm stop AuraAnalytics` |
| Redémarrer | `nssm restart AuraAnalytics` |
| Statut | `nssm status AuraAnalytics` |
| Désinstaller | `nssm remove AuraAnalytics confirm` |

> **Note :** Toutes ces commandes doivent être exécutées **en tant qu'Administrateur**.

### Raccourci bureau

Double-cliquez sur `Dashboard Aura Insights.url` dans le dossier `analytics-engine/`
pour ouvrir le dashboard dans votre navigateur par défaut. Vous pouvez copier ce
fichier sur votre bureau pour un accès rapide.

Le service doit déjà être en cours d'exécution pour que le dashboard fonctionne.
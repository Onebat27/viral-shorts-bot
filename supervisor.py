"""
╔══════════════════════════════════════════════════════════════════╗
║          SUPERVISEUR AURA MINDSET — Agent de Contrôle          ║
║         Auto-vérification / Correction / Rapport Précis        ║
╚══════════════════════════════════════════════════════════════════╝

Usage :
    python supervisor.py                → Rapport complet (console + fichier)
    python supervisor.py --fix          → Vérification + corrections auto
    python supervisor.py --fix --force  → Forcer toutes les corrections
"""

import os
import sys
import json
import sqlite3
import datetime
import subprocess
import importlib
import traceback
import argparse
from pathlib import Path

# ═══════════════════════════════════════════════════════════════
# CHEMINS ABSOLUS DU PROJET
# ═══════════════════════════════════════════════════════════════
BASE           = Path(__file__).parent.resolve()
AURA_DIR       = BASE
BOT_DIR        = BASE / "viral-shorts-bot"
ENGINE_DIR     = BOT_DIR / "engine"
ANALYTICS_DIR  = BASE / "analytics-engine"
CHANNELS_DIR   = BOT_DIR / "channels"
DASHBOARD_DB   = BOT_DIR / "dashboard" / "dashboard.db"
ANALYTICS_DB   = ANALYTICS_DIR / "data" / "analytics.db"
GEMINI_KEY     = BASE / "gemini_key.txt"
PEXELS_KEY     = BASE / "pexels_key.txt"
LOGS_DIR       = BASE / "supervisor_logs"

CHANNELS = ["Aura Mindset", "Beyond Human", "NextMind"]

# Dépendances Python requises (package_import_name, pip_name)
REQUIRED_PACKAGES = [
    ("fastapi",              "fastapi"),
    ("uvicorn",              "uvicorn"),
    ("google.genai",         "google-genai"),
    ("googleapiclient",      "google-api-python-client"),
    ("google_auth_oauthlib", "google-auth-oauthlib"),
    ("requests",             "requests"),
    ("schedule",             "schedule"),
    ("jinja2",               "jinja2"),
    ("multipart",            "python-multipart"),
]

REQUIRED_PACKAGES_ANALYTICS = [
    ("pytrends",   "pytrends"),
    ("pydantic",   "pydantic"),
]

# ═══════════════════════════════════════════════════════════════
# STRUCTURES DE RÉSULTAT
# ═══════════════════════════════════════════════════════════════
class Result:
    OK      = "✅ OK"
    WARN    = "⚠️  WARN"
    ERROR   = "❌ ERREUR"
    FIXED   = "🔧 CORRIGÉ"
    ACTION  = "🚨 ACTION REQUISE"

class Issue:
    def __init__(self, category, system, title, detail, fixable=False, fix_fn=None, action_needed=None):
        self.category     = category        # "dep" | "token" | "quota" | "config" | "db" | "api"
        self.system       = system          # "auto-publication" | "auto-analytics" | "global"
        self.title        = title
        self.detail       = detail
        self.fixable      = fixable
        self.fix_fn       = fix_fn
        self.action_needed= action_needed   # Instructions précises pour l'humain
        self.fixed        = False
        self.fix_error    = None

# ═══════════════════════════════════════════════════════════════
# LOGGER INTERNE
# ═══════════════════════════════════════════════════════════════
_report_lines = []

def r(msg=""):
    _report_lines.append(msg)
    print(msg)

def section(title):
    line = "─" * 60
    r(f"\n{line}")
    r(f"  {title}")
    r(line)

# ═══════════════════════════════════════════════════════════════
# ÉTAPE 1 — VÉRIFICATIONS
# ═══════════════════════════════════════════════════════════════

def check_python_dependencies(issues):
    """Vérifie toutes les dépendances Python requises."""
    section("1.1 Dépendances Python — Auto-Publication")
    missing = []
    for import_name, pip_name in REQUIRED_PACKAGES:
        try:
            importlib.import_module(import_name)
            r(f"  {Result.OK}  {pip_name}")
        except ImportError:
            r(f"  {Result.ERROR}  {pip_name} — NON INSTALLÉ")
            missing.append(pip_name)

    section("1.2 Dépendances Python — Auto-Analytics")
    for import_name, pip_name in REQUIRED_PACKAGES_ANALYTICS:
        try:
            importlib.import_module(import_name)
            r(f"  {Result.OK}  {pip_name}")
        except ImportError:
            r(f"  {Result.ERROR}  {pip_name} — NON INSTALLÉ")
            missing.append(pip_name)

    if missing:
        def fix_deps(pkgs=missing):
            subprocess.run(
                [sys.executable, "-m", "pip", "install"] + pkgs + ["--quiet"],
                check=True
            )
        issues.append(Issue(
            category="dep", system="global",
            title=f"{len(missing)} dépendance(s) manquante(s)",
            detail=f"Packages absents : {', '.join(missing)}",
            fixable=True, fix_fn=fix_deps
        ))


def check_api_keys(issues):
    """Vérifie la présence et la non-nullité des clés API."""
    section("1.3 Clés API")

    # Gemini
    if GEMINI_KEY.exists():
        key = GEMINI_KEY.read_text(encoding="utf-8").strip()
        if len(key) > 10:
            r(f"  {Result.OK}  gemini_key.txt — présente ({len(key)} chars)")
            
            # --- TEST DE L'API GEMINI ---
            try:
                from google import genai
                client = genai.Client(api_key=key)
                response = client.models.generate_content(
                    model='gemini-3.1-flash-lite', contents='Test'
                )
                r(f"  {Result.OK}  API Gemini — connexion réussie")
            except Exception as e:
                err_str = str(e).lower()
                if "429" in err_str or "quota" in err_str or "limit" in err_str:
                    r(f"  {Result.ERROR}  API Gemini — QUOTA DÉPASSÉ (429)")
                    def fix_gemini_quota():
                        print(f"\n  [ATTENTION] Le quota de votre clé Gemini est épuisé.")
                        print("  Veuillez générer une nouvelle clé sur https://aistudio.google.com/app/apikey")
                        new_key = input("  Collez la NOUVELLE CLÉ GEMINI ici : ").strip()
                        if len(new_key) > 10:
                            GEMINI_KEY.write_text(new_key, encoding="utf-8")
                            r(f"  {Result.FIXED}  Nouvelle clé Gemini enregistrée avec succès.")
                        else:
                            raise Exception("Clé invalide fournie. Annulation.")
                            
                    issues.append(Issue(
                        category="api", system="auto-publication",
                        title="Quota API Gemini dépassé",
                        detail="La clé actuelle ne peut plus faire de requêtes.",
                        fixable=True, fix_fn=fix_gemini_quota
                    ))
                elif "400" in err_str or "key" in err_str or "invalid" in err_str:
                    r(f"  {Result.ERROR}  API Gemini — CLÉ INVALIDE")
                    def fix_gemini_invalid():
                        print(f"\n  [ATTENTION] Votre clé Gemini est invalide.")
                        new_key = input("  Collez une NOUVELLE CLÉ GEMINI ici : ").strip()
                        if len(new_key) > 10:
                            GEMINI_KEY.write_text(new_key, encoding="utf-8")
                            r(f"  {Result.FIXED}  Nouvelle clé Gemini enregistrée avec succès.")
                        else:
                            raise Exception("Clé invalide fournie. Annulation.")
                            
                    issues.append(Issue(
                        category="api", system="auto-publication",
                        title="Clé API Gemini invalide",
                        detail="La clé a été rejetée par les serveurs de Google.",
                        fixable=True, fix_fn=fix_gemini_invalid
                    ))
                else:
                    r(f"  {Result.WARN}  API Gemini — Test échoué : {e}")
        else:
            r(f"  {Result.ERROR}  gemini_key.txt — VIDE ou invalide")
            issues.append(Issue(
                category="api", system="auto-publication",
                title="Clé Gemini absente ou vide",
                detail=f"Fichier : {GEMINI_KEY}",
                fixable=False,
                action_needed=(
                    "1. Ouvre https://aistudio.google.com/app/apikey\n"
                    "2. Clique 'Create API key'\n"
                    f"3. Copie la clé et colle-la dans : {GEMINI_KEY}\n"
                    "   (une seule ligne, pas d'espace)"
                )
            ))
    else:
        r(f"  {Result.ERROR}  gemini_key.txt — FICHIER MANQUANT")
        issues.append(Issue(
            category="api", system="auto-publication",
            title="Fichier gemini_key.txt introuvable",
            detail=f"Chemin attendu : {GEMINI_KEY}",
            fixable=False,
            action_needed=(
                "1. Ouvre https://aistudio.google.com/app/apikey\n"
                "2. Clique 'Create API key'\n"
                f"3. Crée le fichier {GEMINI_KEY} et colle la clé dedans"
            )
        ))

    # Pexels
    if PEXELS_KEY.exists():
        key = PEXELS_KEY.read_text(encoding="utf-8").strip()
        if len(key) > 10:
            r(f"  {Result.OK}  pexels_key.txt — présente ({len(key)} chars)")
        else:
            r(f"  {Result.WARN}  pexels_key.txt — vide (B-rolls Pexels désactivés)")
    else:
        r(f"  {Result.WARN}  pexels_key.txt — absente (B-rolls Pexels désactivés pour Aura Mindset)")


def check_tokens(issues):
    """Vérifie les tokens OAuth YouTube de chaque chaîne."""
    section("1.4 Tokens OAuth YouTube (par chaîne)")
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    for ch in CHANNELS:
        token_path = CHANNELS_DIR / ch / "token.json"
        client_path = CHANNELS_DIR / ch / "oauth_client.json"

        if not token_path.exists():
            r(f"  {Result.ERROR}  [{ch}] token.json MANQUANT")
            issues.append(Issue(
                category="token", system="auto-publication",
                title=f"Token OAuth manquant — {ch}",
                detail=f"Chemin : {token_path}",
                fixable=False,
                action_needed=(
                    f"La chaîne '{ch}' n'a pas de token d'authentification YouTube.\n"
                    f"1. Assure-toi que {client_path} est bien présent\n"
                    f"2. Lance : python viral-shorts-bot/final_pipeline.py \"{ch}\"\n"
                    f"   → Une fenêtre de connexion Google s'ouvrira\n"
                    f"3. Connecte-toi avec le compte Google lié à '{ch}'\n"
                    f"4. Le token.json sera créé automatiquement"
                )
            ))
            continue

        if not client_path.exists():
            r(f"  {Result.ERROR}  [{ch}] oauth_client.json MANQUANT")
            issues.append(Issue(
                category="token", system="auto-publication",
                title=f"oauth_client.json manquant — {ch}",
                detail=f"Chemin attendu : {client_path}",
                fixable=False,
                action_needed=(
                    f"1. Va sur https://console.cloud.google.com/apis/credentials\n"
                    f"2. Télécharge les credentials OAuth 2.0 de type 'Application de bureau'\n"
                    f"3. Renomme le fichier téléchargé en 'oauth_client.json'\n"
                    f"4. Copie-le dans : {CHANNELS_DIR / ch}/"
                )
            ))
            continue

        # Charger et valider le token
        try:
            creds = Credentials.from_authorized_user_file(str(token_path))
            if creds.valid:
                r(f"  {Result.OK}  [{ch}] token.json — valide")
            elif creds.expired and creds.refresh_token:
                r(f"  {Result.WARN}  [{ch}] token.json — expiré, tentative de renouvellement...")

                def try_refresh(c=creds, tp=token_path, ch_name=ch):
                    c.refresh(Request())
                    tp.write_text(c.to_json(), encoding="utf-8")
                    r(f"  {Result.FIXED}  [{ch_name}] Token renouvelé automatiquement")

                issues.append(Issue(
                    category="token", system="auto-publication",
                    title=f"Token expiré — {ch}",
                    detail=f"Le token peut être rafraîchi automatiquement via refresh_token",
                    fixable=True, fix_fn=try_refresh
                ))
            else:
                r(f"  {Result.ERROR}  [{ch}] token.json — invalide (pas de refresh_token)")
                issues.append(Issue(
                    category="token", system="auto-publication",
                    title=f"Token invalide sans refresh_token — {ch}",
                    detail=f"Token expiré et non renouvelable : {token_path}",
                    fixable=False,
                    action_needed=(
                        f"Le token de '{ch}' ne peut pas être renouvelé automatiquement.\n"
                        f"1. Supprime ce fichier : {token_path}\n"
                        f"2. Lance : python viral-shorts-bot/final_pipeline.py \"{ch}\"\n"
                        f"3. Connecte-toi avec le compte Google de '{ch}' quand la fenêtre s'ouvre\n"
                        f"4. Un nouveau token sera généré"
                    )
                ))
        except Exception as e:
            r(f"  {Result.ERROR}  [{ch}] token.json — CORROMPU ({e})")
            issues.append(Issue(
                category="token", system="auto-publication",
                title=f"Token corrompu — {ch}",
                detail=str(e),
                fixable=False,
                action_needed=(
                    f"Le fichier token.json de '{ch}' est corrompu.\n"
                    f"1. Supprime : {token_path}\n"
                    f"2. Lance : python viral-shorts-bot/final_pipeline.py \"{ch}\"\n"
                    f"3. Reconnecte le compte Google de '{ch}'"
                )
            ))


def check_ffmpeg(issues):
    """Vérifie que FFmpeg est installé et accessible."""
    section("1.5 FFmpeg (montage vidéo)")
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"], capture_output=True, text=True, timeout=10
        )
        version_line = result.stdout.split("\n")[0]
        r(f"  {Result.OK}  FFmpeg — {version_line[:60]}")
    except FileNotFoundError:
        r(f"  {Result.ERROR}  FFmpeg — NON TROUVÉ dans le PATH")
        issues.append(Issue(
            category="dep", system="auto-publication",
            title="FFmpeg absent du système",
            detail="FFmpeg est requis pour le montage vidéo",
            fixable=False,
            action_needed=(
                "1. Télécharge FFmpeg : https://ffmpeg.org/download.html\n"
                "   (Windows : prends 'ffmpeg-release-essentials.zip')\n"
                "2. Extrais le ZIP, copie le dossier 'bin' dans C:\\ffmpeg\\\n"
                "3. Ajoute C:\\ffmpeg\\bin au PATH système :\n"
                "   Panneau de config → Variables d'environnement → PATH → Modifier\n"
                "4. Redémarre la console et relance ce superviseur"
            )
        ))
    except subprocess.TimeoutExpired:
        r(f"  {Result.WARN}  FFmpeg — timeout lors de la vérification")


def check_databases(issues):
    """Vérifie l'intégrité des bases de données SQLite."""
    section("1.6 Bases de données SQLite")

    # Dashboard DB
    if DASHBOARD_DB.exists():
        try:
            conn = sqlite3.connect(str(DASHBOARD_DB))
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            required_tables = {"channels", "videos", "analytics", "logs"}
            missing_tables = required_tables - set(tables)
            if missing_tables:
                r(f"  {Result.WARN}  dashboard.db — tables manquantes : {missing_tables}")

                def fix_db():
                    subprocess.run(
                        [sys.executable, str(BOT_DIR / "init_db.py")], check=True, cwd=str(BOT_DIR)
                    )
                    subprocess.run(
                        [sys.executable, "-X", "utf8", str(BOT_DIR / "seed_channels.py")],
                        check=True, cwd=str(BOT_DIR)
                    )
                issues.append(Issue(
                    category="db", system="auto-publication",
                    title="Tables manquantes dans dashboard.db",
                    detail=f"Manquantes : {missing_tables}",
                    fixable=True, fix_fn=fix_db
                ))
            else:
                # Vérifier que les chaînes sont bien enregistrées
                ch_count = conn.execute("SELECT COUNT(*) FROM channels").fetchone()[0]
                vid_count = conn.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
                log_count = conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
                r(f"  {Result.OK}  dashboard.db — {ch_count} chaînes, {vid_count} vidéos, {log_count} logs")
                if ch_count == 0:
                    r(f"  {Result.WARN}  dashboard.db — Aucune chaîne enregistrée !")
                    def fix_seed():
                        subprocess.run(
                            [sys.executable, "-X", "utf8", str(BOT_DIR / "seed_channels.py")],
                            check=True, cwd=str(BOT_DIR)
                        )
                    issues.append(Issue(
                        category="db", system="auto-publication",
                        title="Aucune chaîne dans dashboard.db",
                        detail="Les chaînes ne s'affichent pas dans le Dashboard",
                        fixable=True, fix_fn=fix_seed
                    ))
            conn.close()
        except sqlite3.DatabaseError as e:
            r(f"  {Result.ERROR}  dashboard.db — CORROMPUE : {e}")
            issues.append(Issue(
                category="db", system="auto-publication",
                title="dashboard.db corrompue",
                detail=str(e),
                fixable=True,
                fix_fn=lambda: [
                    DASHBOARD_DB.unlink(missing_ok=True),
                    subprocess.run([sys.executable, str(BOT_DIR / "init_db.py")], check=True, cwd=str(BOT_DIR)),
                    subprocess.run([sys.executable, "-X", "utf8", str(BOT_DIR / "seed_channels.py")], check=True, cwd=str(BOT_DIR))
                ]
            ))
    else:
        r(f"  {Result.WARN}  dashboard.db — ABSENTE (sera créée au premier lancement du Dashboard)")

    # Analytics DB
    if ANALYTICS_DB.exists():
        try:
            conn = sqlite3.connect(str(ANALYTICS_DB))
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
            r(f"  {Result.OK}  analytics.db — tables : {', '.join(tables) or 'aucune'}")
            conn.close()
        except sqlite3.DatabaseError as e:
            r(f"  {Result.ERROR}  analytics.db — CORROMPUE : {e}")
            issues.append(Issue(
                category="db", system="auto-analytics",
                title="analytics.db corrompue",
                detail=str(e),
                fixable=True,
                fix_fn=lambda: ANALYTICS_DB.unlink(missing_ok=True)
            ))
    else:
        r(f"  {Result.WARN}  analytics.db — absente (normal si l'analytics-engine n'a pas encore tourné)")


def check_channel_configs(issues):
    """Vérifie les config.json de chaque chaîne."""
    section("1.7 Configuration des chaînes")
    for ch in CHANNELS:
        config_path = CHANNELS_DIR / ch / "config.json"
        if not config_path.exists():
            r(f"  {Result.WARN}  [{ch}] config.json ABSENT")
            def fix_config(ch_name=ch, cp=config_path):
                cp.parent.mkdir(parents=True, exist_ok=True)
                default = {"maturity": "exploration", "niche": "Dark Motivation", "language": "fr", "voice_name": "Charon"}
                cp.write_text(json.dumps(default, indent=2), encoding="utf-8")
            issues.append(Issue(
                category="config", system="auto-publication",
                title=f"config.json absent pour {ch}",
                detail=f"Chemin : {config_path}",
                fixable=True, fix_fn=fix_config
            ))
        else:
            try:
                cfg = json.loads(config_path.read_text(encoding="utf-8"))
                maturity = cfg.get("maturity", "?")
                voice    = cfg.get("voice_name", "?")
                r(f"  {Result.OK}  [{ch}] config.json — Mode: {maturity.upper()}, Voix: {voice}")
            except json.JSONDecodeError as e:
                r(f"  {Result.ERROR}  [{ch}] config.json — JSON INVALIDE : {e}")
                def fix_json(ch_name=ch, cp=config_path):
                    default = {"maturity": "exploration", "niche": "Dark Motivation", "language": "fr", "voice_name": "Charon"}
                    cp.write_text(json.dumps(default, indent=2), encoding="utf-8")
                issues.append(Issue(
                    category="config", system="auto-publication",
                    title=f"config.json corrompu pour {ch}",
                    detail=str(e), fixable=True, fix_fn=fix_json
                ))


def check_temp_files(issues):
    """Détecte et nettoie les fichiers temporaires orphelins."""
    section("1.8 Fichiers temporaires orphelins")
    tmp_patterns = ["tmp_voice_*.mp3", "tmp_subs_*.ass", "tmp_voice_*.pcm"]
    found = []
    for pattern in tmp_patterns:
        found += list(AURA_DIR.glob(pattern))

    if found:
        total_mb = sum(f.stat().st_size for f in found) / 1024 / 1024
        r(f"  {Result.WARN}  {len(found)} fichier(s) temporaires orphelins ({total_mb:.1f} MB)")
        for f in found:
            r(f"         {f.name}")

        def cleanup_tmp(files=found):
            for f in files:
                try:
                    f.unlink()
                except Exception:
                    pass
        issues.append(Issue(
            category="config", system="auto-publication",
            title=f"{len(found)} fichier(s) temporaires orphelins ({total_mb:.1f} MB)",
            detail="Restes d'encodages interrompus",
            fixable=True, fix_fn=cleanup_tmp
        ))
    else:
        r(f"  {Result.OK}  Aucun fichier temporaire orphelin")


def check_youtube_api_quota(issues):
    """Tente de faire un appel YouTube API léger pour détecter les problèmes de quota."""
    section("1.9 Connectivité YouTube API (test quota)")
    for ch in CHANNELS:
        token_path = CHANNELS_DIR / ch / "token.json"
        if not token_path.exists():
            continue
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            import googleapiclient.discovery

            creds = Credentials.from_authorized_user_file(str(token_path))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                token_path.write_text(creds.to_json(), encoding="utf-8")
                r(f"  {Result.FIXED}  [{ch}] Token rafraîchi et sauvegardé sur disque")

            yt = googleapiclient.discovery.build("youtube", "v3", credentials=creds, cache_discovery=False)
            # Requête minimaliste (1 unité de quota)
            resp = yt.channels().list(part="id", mine=True).execute()
            ch_id = resp.get("items", [{}])[0].get("id", "?")
            r(f"  {Result.OK}  [{ch}] API YouTube OK — channel_id: {ch_id}")

        except Exception as e:
            err = str(e).lower()
            if "quota" in err or "quotaexceeded" in err or "429" in err:
                r(f"  {Result.ERROR}  [{ch}] QUOTA DÉPASSÉ")
                issues.append(Issue(
                    category="quota", system="auto-publication",
                    title=f"Quota YouTube API dépassé — {ch}",
                    detail=str(e),
                    fixable=False,
                    action_needed=(
                        f"Le quota journalier YouTube Data API v3 est épuisé pour '{ch}'.\n"
                        "Il se réinitialise automatiquement à MINUIT (heure du Pacifique = 09:00 Paris).\n"
                        "Actions possibles maintenant :\n"
                        "  Option A — Attendre minuit Pacifique (recommandé, gratuit)\n"
                        "  Option B — Créer un nouveau projet Google Cloud :\n"
                        "    1. Va sur https://console.cloud.google.com/\n"
                        "    2. Crée un nouveau projet\n"
                        "    3. Active 'YouTube Data API v3'\n"
                        "    4. Crée de nouveaux credentials OAuth 2.0\n"
                        f"    5. Remplace oauth_client.json dans {CHANNELS_DIR / ch}/"
                    )
                ))
            elif "invalid_grant" in err or "token" in err:
                r(f"  {Result.ERROR}  [{ch}] Token révoqué ou invalide (invalid_grant)")
                issues.append(Issue(
                    category="token", system="auto-publication",
                    title=f"Token révoqué côté Google — {ch}",
                    detail=str(e),
                    fixable=False,
                    action_needed=(
                        f"Google a révoqué l'accès de '{ch}'. Le token ne peut plus être rafraîchi.\n"
                        f"1. Supprime : {token_path}\n"
                        f"2. Lance : python viral-shorts-bot/final_pipeline.py \"{ch}\"\n"
                        f"3. Reconnecte le compte Google de '{ch}'"
                    )
                ))
            elif "403" in err or "forbidden" in err:
                r(f"  {Result.ERROR}  [{ch}] Accès refusé (403) — Scopes insuffisants ?")
                issues.append(Issue(
                    category="api", system="auto-publication",
                    title=f"Erreur 403 Forbidden — {ch}",
                    detail=str(e),
                    fixable=False,
                    action_needed=(
                        f"L'accès à l'API YouTube pour '{ch}' est refusé.\n"
                        "Causes possibles :\n"
                        "  • L'application n'a pas les scopes youtube.upload et youtube.readonly\n"
                        "  • La chaîne YouTube est en mode brouillon ou limitée\n"
                        "Actions :\n"
                        f"  1. Supprime : {token_path}\n"
                        f"  2. Vérifie sur https://console.cloud.google.com que l'API YouTube Data v3 est activée\n"
                        f"  3. Relance : python viral-shorts-bot/final_pipeline.py \"{ch}\"\n"
                        "  4. Autorise tous les scopes demandés lors de la connexion Google"
                    )
                ))
            else:
                r(f"  {Result.WARN}  [{ch}] Erreur API (non critique) : {str(e)[:80]}")


def check_recent_errors(issues):
    """Analyse les logs récents pour détecter des erreurs répétées."""
    section("1.10 Analyse des logs récents (48h)")
    if not DASHBOARD_DB.exists():
        r(f"  {Result.WARN}  dashboard.db absente — logs inaccessibles")
        return

    try:
        conn = sqlite3.connect(str(DASHBOARD_DB))
        cutoff = (datetime.datetime.now() - datetime.timedelta(hours=48)).strftime("%Y-%m-%d %H:%M:%S")
        errors = conn.execute(
            "SELECT channel_name, action, details, timestamp FROM logs WHERE status='ERROR' AND timestamp > ? ORDER BY timestamp DESC LIMIT 20",
            (cutoff,)
        ).fetchall()
        conn.close()

        if not errors:
            r(f"  {Result.OK}  Aucune erreur dans les dernières 48h")
        else:
            r(f"  {Result.WARN}  {len(errors)} erreur(s) dans les 48 dernières heures :")
            seen = set()
            for ch, action, details, ts in errors:
                key = f"{ch}:{action}"
                if key not in seen:
                    seen.add(key)
                    r(f"         [{ts[11:16]}] {ch} | {action} | {str(details)[:80]}")
    except Exception as e:
        r(f"  {Result.WARN}  Impossible de lire les logs : {e}")


def check_analytics_engine(issues):
    """Vérifie l'état de l'analytics-engine."""
    section("1.11 Système Auto-Analytics")

    config_path = ANALYTICS_DIR / "config.json"
    server_path = ANALYTICS_DIR / "server.py"

    if not config_path.exists():
        r(f"  {Result.ERROR}  config.json analytics-engine — MANQUANT")
        issues.append(Issue(
            category="config", system="auto-analytics",
            title="config.json de l'analytics-engine absent",
            detail=f"Chemin : {config_path}",
            fixable=False,
            action_needed=f"Le fichier de configuration principal de l'analytics-engine est manquant : {config_path}"
        ))
    else:
        try:
            cfg = json.loads(config_path.read_text(encoding="utf-8"))
            port = cfg.get("server", {}).get("port", 8100)
            channels_count = len(cfg.get("modules", {}).get("collector", {}).get("channels", []))
            r(f"  {Result.OK}  config.json — {channels_count} chaînes configurées, port {port}")

            # Vérifier que les token_paths référencés existent
            for ch_cfg in cfg.get("modules", {}).get("collector", {}).get("channels", []):
                tp = (ANALYTICS_DIR / ch_cfg.get("token_path", "")).resolve()
                if tp.exists():
                    r(f"  {Result.OK}  [{ch_cfg['name']}] token résolu → {tp.name}")
                else:
                    r(f"  {Result.WARN}  [{ch_cfg['name']}] token_path non résolu : {tp}")
        except Exception as e:
            r(f"  {Result.ERROR}  config.json — JSON invalide : {e}")

    if not server_path.exists():
        r(f"  {Result.ERROR}  server.py analytics-engine — MANQUANT")
    else:
        r(f"  {Result.OK}  server.py — présent")


def check_desktop_shortcuts(issues):
    """Vérifie l'intégrité du raccourci Dashboard Aura Insights sur le bureau."""
    section("1.12 Raccourci Dashboard Aura Insights")
    desktop_dir = Path(os.environ.get("USERPROFILE", "")) / "Desktop"
    url_file = desktop_dir / "Dashboard Aura Insights.url"
    
    expected_content = "[InternetShortcut]\nURL=http://localhost:8100\nIconFile=%SystemRoot%\\System32\\shell32.dll\nIconIndex=14"
    
    if url_file.exists():
        content = url_file.read_text(encoding="utf-8", errors="ignore").strip()
        if "http://localhost:8100" in content or "http://127.0.0.1:8100" in content:
            r(f"  {Result.OK}  Dashboard Aura Insights.url — présent et valide")
        else:
            r(f"  {Result.ERROR}  Dashboard Aura Insights.url — CORROMPU (mauvaise URL)")
            def fix_url(f=url_file, c=expected_content):
                f.write_text(c, encoding="utf-8")
            issues.append(Issue(
                category="config", system="global",
                title="Raccourci Dashboard Aura Insights corrompu",
                detail="L'URL pointée est incorrecte.",
                fixable=True, fix_fn=fix_url
            ))
    else:
        r(f"  {Result.ERROR}  Dashboard Aura Insights.url — MANQUANT")
        def fix_url(f=url_file, c=expected_content):
            f.write_text(c, encoding="utf-8")
        issues.append(Issue(
            category="config", system="global",
            title="Raccourci Dashboard Aura Insights manquant",
            detail="Le raccourci a été supprimé ou déplacé.",
            fixable=True, fix_fn=fix_url
        ))


# ═══════════════════════════════════════════════════════════════
# ÉTAPE 2 — CORRECTIONS AUTO
# ═══════════════════════════════════════════════════════════════

def apply_fixes(issues, force=False):
    """Applique toutes les corrections automatiques disponibles."""
    fixable = [i for i in issues if i.fixable and not i.fixed]
    if not fixable:
        return

    section(f"2. CORRECTIONS AUTOMATIQUES ({len(fixable)} à appliquer)")

    for issue in fixable:
        r(f"\n  🔧 Correction : {issue.title}")
        try:
            issue.fix_fn()
            issue.fixed = True
            r(f"  {Result.FIXED}  {issue.title}")
        except Exception as e:
            issue.fix_error = str(e)
            r(f"  {Result.ERROR}  Échec correction : {e}")


# ═══════════════════════════════════════════════════════════════
# ÉTAPE 3 — RAPPORT FINAL
# ═══════════════════════════════════════════════════════════════

def generate_report(issues, fix_mode):
    """Génère le rapport final structuré."""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    ok_count    = sum(1 for i in issues if i.fixed)
    manual_count= sum(1 for i in issues if not i.fixable and i.action_needed)
    error_count = sum(1 for i in issues if not i.fixable and not i.action_needed)

    r("\n")
    r("╔══════════════════════════════════════════════════════════════════╗")
    r("║                    RAPPORT DE SUPERVISION                       ║")
    r(f"║  Généré le : {now}                         ║")
    r("╚══════════════════════════════════════════════════════════════════╝")

    total_issues = len(issues)
    if total_issues == 0:
        r("\n  ✅ TOUS LES SYSTÈMES SONT OPÉRATIONNELS — Aucun problème détecté.")
    else:
        r(f"\n  Problèmes détectés    : {total_issues}")
        r(f"  Corrigés automatiq.   : {ok_count}")
        r(f"  À corriger manuellement: {manual_count}")
        r(f"  Autres erreurs        : {error_count}")

    # ── Problèmes nécessitant une action humaine (toujours en premier) ──
    manual_issues = [i for i in issues if not i.fixable and i.action_needed]
    if manual_issues:
        r("\n")
        r("╔══════════════════════════════════════════════════════════════════╗")
        r("║          🚨 ACTIONS REQUISES DE TA PART (BLOQUANT)              ║")
        r("╚══════════════════════════════════════════════════════════════════╝")
        for idx, issue in enumerate(manual_issues, 1):
            r(f"\n  [{idx}] {issue.title}")
            r(f"       Système : {issue.system} | Catégorie : {issue.category}")
            r(f"       Détail  : {issue.detail}")
            r(f"\n       ━━━ CE QUE TU DOIS FAIRE EXACTEMENT ━━━")
            for line in issue.action_needed.split("\n"):
                r(f"       {line}")
            r("")

    # ── Corrections appliquées ──
    fixed_issues = [i for i in issues if i.fixed]
    if fixed_issues:
        r("\n  ── Corrections appliquées automatiquement ──────────────────────")
        for issue in fixed_issues:
            r(f"  {Result.FIXED}  {issue.title}")

    # ── Échecs de correction ──
    failed_fixes = [i for i in issues if i.fixable and not i.fixed and i.fix_error]
    if failed_fixes:
        r("\n  ── Corrections échouées ────────────────────────────────────────")
        for issue in failed_fixes:
            r(f"  {Result.ERROR}  {issue.title} → {issue.fix_error}")

    # Sauvegarde du rapport
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"supervisor_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_file.write_text("\n".join(_report_lines), encoding="utf-8")
    r(f"\n  📄 Rapport sauvegardé : {log_file}")

    return manual_count == 0 and error_count == 0


# ═══════════════════════════════════════════════════════════════
# POINT D'ENTRÉE
# ═══════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Superviseur Aura Mindset")
    parser.add_argument("--fix",   action="store_true", help="Appliquer les corrections automatiques")
    parser.add_argument("--force", action="store_true", help="Forcer toutes les corrections")
    args = parser.parse_args()

    r("╔══════════════════════════════════════════════════════════════════╗")
    r("║          SUPERVISEUR AURA MINDSET  —  Démarrage               ║")
    r(f"║  {datetime.datetime.now().strftime('%A %d %B %Y  %H:%M:%S')}                              ║")
    r("╚══════════════════════════════════════════════════════════════════╝")
    r(f"  Répertoire projet : {AURA_DIR}")
    r(f"  Mode : {'VÉRIFICATION + CORRECTION AUTO' if args.fix else 'VÉRIFICATION SEULE'}")

    issues = []

    # ── PHASE 1 : VÉRIFICATIONS ──
    r("\n")
    r("╔══════════════════════════════════════════════════════════════════╗")
    r("║                   PHASE 1 — VÉRIFICATIONS                      ║")
    r("╚══════════════════════════════════════════════════════════════════╝")

    check_python_dependencies(issues)
    check_api_keys(issues)
    check_tokens(issues)
    check_ffmpeg(issues)
    check_databases(issues)
    check_channel_configs(issues)
    check_temp_files(issues)
    check_youtube_api_quota(issues)
    check_recent_errors(issues)
    check_analytics_engine(issues)
    check_desktop_shortcuts(issues)

    # ── PHASE 2 : CORRECTIONS ──
    if args.fix:
        r("\n")
        r("╔══════════════════════════════════════════════════════════════════╗")
        r("║              PHASE 2 — CORRECTIONS AUTOMATIQUES                ║")
        r("╚══════════════════════════════════════════════════════════════════╝")
        apply_fixes(issues, force=args.force)

    # ── PHASE 3 : RAPPORT ──
    r("\n")
    r("╔══════════════════════════════════════════════════════════════════╗")
    r("║                    PHASE 3 — RAPPORT FINAL                     ║")
    r("╚══════════════════════════════════════════════════════════════════╝")
    all_good = generate_report(issues, args.fix)

    if not args.fix and any(i.fixable for i in issues):
        fixable_count = sum(1 for i in issues if i.fixable)
        r(f"\n  💡 {fixable_count} problème(s) peuvent être corrigés automatiquement.")
        r(f"     Relance avec : python supervisor.py --fix")

    sys.exit(0 if all_good else 1)


if __name__ == "__main__":
    main()

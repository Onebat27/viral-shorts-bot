import os
import psycopg2
from psycopg2.extras import DictCursor

def get_db_connection():
    """
    Établit une connexion avec la base de données Supabase PostgreSQL.
    Retourne l'objet de connexion.
    Utilise DictCursor par défaut pour permettre l'accès aux colonnes par nom (comme sqlite3.Row).
    """
    conn_string = os.environ.get("SUPABASE_CONNECTION_STRING")
    if not conn_string:
        raise ValueError("ERREUR: La variable d'environnement SUPABASE_CONNECTION_STRING est manquante. "
                         "Veuillez définir cette variable avec l'URL PostgreSQL de Supabase.")
    
    # Établir la connexion
    # cursor_factory=DictCursor permet d'accéder aux résultats comme avec sqlite3.Row
    conn = psycopg2.connect(conn_string, cursor_factory=DictCursor)
    return conn
